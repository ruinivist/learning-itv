from pathlib import Path
from zlib import crc32
import os
import threading
from queue import Empty, Queue
from concurrent.futures import Future
from time import monotonic


class DurableKV:
    def __init__(self, dir_path: Path):
        # assumption: all my keys and values can live in memory
        # and all I need to implement is the durability aspect of it
        self._dir_path = dir_path
        self._map: dict[str, str] = {}
        self._lock = threading.Lock()
        self._queue = Queue[tuple[str, str | None, Future]]()
        self._failure = None
        self._batch_timeout_ms = 100
        self._batch_size = 10

        # NOTE: use futures internally, future = thread-safe container + API to wait for it

        # NOTE: invariant you want is every modification is persisted to WAL before ack
        self._wal = WAL(self._dir_path)
        # keep recovery explicit in aggregate root, hiding replay automatically inside of WAL ctor
        # is too much magic
        for key, val in self._wal.replay():
            if val is None:
                # DELETE is idempotent: deleting a missing key is a successful no-op.
                # Recovery must use the same semantics as the live store.
                self._map.pop(key, None)
            else:
                self._map[key] = val

        # setting daemon True allows me to skip handling for stopping
        # graceful shutdown is an optional improvement
        self._writer = threading.Thread(target=self._writer_loop, daemon=True)
        self._writer.start()  # start only after recovery has completed

    def _collect_batch(self) -> list:
        """
        empty queue? block till the first request arrives, mark that time to start a timeout
        and then collect up to batch_size or wait till the timeout ends
        """

        batch = [self._queue.get()]  # blocking till something comes

        # now that we have ONE, the timeout must begin, in seconds
        # we only care about difference so this will do
        # deadline is fixed once we get here
        deadline = monotonic() + self._batch_timeout_ms / 1_000

        while len(batch) < self._batch_size:
            remaining = deadline - monotonic()
            if remaining <= 0:
                break

            try:
                batch.append(self._queue.get(timeout=remaining))
            except Empty:
                break

        return batch

    def _writer_loop(self):
        while True:
            batch = self._collect_batch()
            self._process_batch(batch)

    def _process_batch(self, batch):
        # Only the writer thread accesses _failure, so no additional lock is needed.
        # Check here rather than in put or delete.
        if self._failure is not None:
            for _, _, fut in batch:
                fut.set_exception(RuntimeError("kv store is in a failed state"))
            return

        try:
            # Phase 1: Append all operations to the WAL in queue order.
            # DELETE no longer throws for missing keys, so there is no need
            # for existence checks, a temporary overlay, or rejected requests.
            # No lock here, so readers can continue reading.
            for key, val, _ in batch:
                self._wal.append(key, val)

            # Group commit: one fsync for the entire non-empty batch.
            self._wal.sync()

            # Phase 2: Publish changes to the live map in the same order.
            # Do not expose uncommitted changes to readers.
            # Hold the lock for the whole batch so readers cannot see a partial batch.
            with self._lock:
                for key, val, _ in batch:
                    if val is None:
                        self._map.pop(key, None)
                    else:
                        self._map[key] = val

        except Exception as e:
            # A failure in WAL append or sync must not leave
            # any future blocked forever.
            self._failure = e

            for _, _, fut in batch:
                fut.set_exception(e)

            # Don't terminate the writer thread. Instead,
            # reject subsequent batches without writing to the WAL.
            return

        # Phase 3: Acknowledge requests.
        # Invariant: every successful modification is
        # persisted to the WAL before acknowledgement.
        for _, _, fut in batch:
            fut.set_result(None)

    def get(self, key: str):
        with self._lock:
            return self._map[key]

    def put(self, key: str, value: str):
        if value is None:
            raise ValueError("value cannot be None")

        fut = Future()
        self._queue.put((key, value, fut))
        fut.result()  # this will block

    def delete(self, key: str):
        # Deleting a missing key succeeds; no KeyError. I/O failures still raise.
        fut = Future()
        self._queue.put((key, None, fut))
        fut.result()  # this will block


# ==== WAL


class WALCorruptionError(ValueError):
    pass


class WAL:
    # class level constants
    OP_PUT = 1
    OP_DEL = 0

    type WALRecord = tuple[str, str | None]

    def __init__(self, dir_path: Path):
        self._dir_path = dir_path
        self._wal_file_path = self._dir_path / "wal"
        # ab is "append binary", ab+ allows reads as well, the + just adds read capabilities
        self._wal = open(self._wal_file_path, "ab")

        # NOTE: a really crazy case, that file exists but the directory entry for it does not
        # how modern fs like ext4 work with is have journalling but information can possible be lost
        # as in the filename can be lost. This is upto the fielsytem we work with, to keep it agnostic
        # of those things, handle it yourself like this

        # From: https://man7.org/linux/man-pages/man2/fsync.2.html
        # Calling fsync() does not necessarily ensure that the entry in the
        # directory containing the file has also reached disk.  For that an
        # explicit fsync() on a file descriptor for the directory is also
        # needed.

        # fsync the parent directory so the WAL filename itself is durable.
        # Assumes dir_path is an existing, durable directory on a POSIX filesystem.

        # NOTE: this is not open, you can't to "rd" like things, this is much lower level
        dir_fd = os.open(self._dir_path, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(dir_fd)
        finally:
            os.close(dir_fd)

    def _serialize(self, key: str, value: str | None) -> bytes:
        """
        Length prefixed binary encoding

        The format that we use is
        [Payload len, 4 bytes][Op type, 1 byte][key len, 4 bytes][key][value][checksum, 4 bytes]
        value is absent for delete op

        The payload len helps me to identify boundaries. Checksum is 4 bytes because we use CRC32, it
        is 32 bits = 4 bytes.
        Note that payload len excludes the len of payload itself and the checksum bytes
        checksum is over everything except the checksum
        """

        # NOTE: bytes is immutable, bytearray is mutable

        # essentials on bytearray
        # append -> one byte
        # extend multiple
        # str.encode("utf8") returns bytes
        ret = bytearray()

        # why use None? idiomatic, faster. If a class overrides __eq__, and == check can be wrong
        op = self.OP_DEL if value is None else self.OP_PUT
        key_bytes = key.encode("utf-8")
        val_bytes = value.encode("utf-8") if value is not None else bytes()

        payload_len = 5 + len(key_bytes) + len(val_bytes)

        # by default these are big-endians, most significant byte first.
        ret.extend(payload_len.to_bytes(4))
        ret.append(op)
        ret.extend(len(key_bytes).to_bytes(4))
        ret.extend(key_bytes)
        ret.extend(val_bytes)

        crc = crc32(ret)
        ret.extend(crc.to_bytes(4))

        return bytes(ret)

    def _deserialize(self, record: bytes) -> WALRecord:
        # some sanity checks
        # the total size of fixed size fields is 13 bytes so I use verify that at least
        # note that at exactly 13 you get an empty string key with an empty string value
        # or a del op on an empty key
        if len(record) < 13:
            raise WALCorruptionError("record is too short")

        # do the checksum first
        if crc32(record[:-4]) != int.from_bytes(record[-4:]):
            raise WALCorruptionError("checksum does not match")

        payload_len = int.from_bytes(record[:4])
        # more checks
        if len(record) != payload_len + 8:
            raise WALCorruptionError("invalid payload size")

        # indexing a bytes object like this offsets by bytes and returns the int rep of that byte
        op_type = record[4]
        if op_type not in (self.OP_DEL, self.OP_PUT):
            raise WALCorruptionError("invalid op")

        key_len = int.from_bytes(record[5:9])

        # check index of end, 9 + key_len <= len(record) - 4
        if 13 + key_len > len(record):
            raise WALCorruptionError("invalid key len")
        key = record[9 : 9 + key_len].decode("utf-8")

        val_len = payload_len - 5 - key_len

        if op_type == self.OP_DEL and val_len != 0:
            raise WALCorruptionError("delete op with non-zero value")

        val = (
            record[9 + key_len : 9 + key_len + val_len].decode("utf-8")
            if op_type == self.OP_PUT
            else None
        )

        return (key, val)

    def replay(self):
        def truncate(offset):
            os.truncate(self._wal_file_path, offset)
            # you still need to commit the truncation to disk
            self.sync()

        with open(self._wal_file_path, "rb") as wal:
            while True:
                # save offset where this starts
                offset = wal.tell()

                payload_len_bytes = wal.read(4)
                if not payload_len_bytes:
                    # this is a clean EOF
                    return
                if len(payload_len_bytes) != 4:
                    # this is a crash mid write
                    truncate(offset)
                    return

                payload_len = int.from_bytes(payload_len_bytes)
                payload = wal.read(payload_len + 4)

                # rem that read can get you UPTO n bytes
                if len(payload) != payload_len + 4:
                    truncate(offset)
                    return

                # let the WAL corruption error propagate
                # Incomplete tail writes are expected (short reads).
                # A full read with failed deserialization is treated conservatively
                # as corruption, even if a crash could have caused it.
                yield self._deserialize(payload_len_bytes + payload)

    def append(self, key: str, value: str | None):
        # a delete is just append with value None
        seril = self._serialize(key, value)
        self._wal.write(seril)

    def sync(self):
        # push the stuff from python buffers to os buffers
        self._wal.flush()
        # force the os to flush that to the hardware
        os.fsync(self._wal.fileno())


if __name__ == "__main__":
    from tempfile import TemporaryDirectory

    # test serialization/deserialization roundtrip without touching a real WAL
    with TemporaryDirectory() as directory:
        wal = WAL(Path(directory))
        assert wal._deserialize(wal._serialize("key", "value")) == ("key", "value")
        assert wal._deserialize(wal._serialize("key", None)) == ("key", None)
        wal._wal.close()
