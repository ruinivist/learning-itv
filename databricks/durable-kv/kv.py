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

        # NOTE: use futures interally, future = thread safe container + api to wait for it

        # NOTE: invariant you want is every modification is persisted to WAL before ack
        self._wal = WAL(self._dir_path)
        # keep recovery explicit in aggregate root, hiding replay automatically inside of WAL ctor
        # is too much magic
        for key, val in self._wal.replay():
            if val is None:
                # I can use pop(key, None) too but that can silently mask an inconsistency
                # my delete api does not allow deletions where key does not exist
                # so ideally a del will always work unless there's some corruption
                del self._map[key]
            else:
                self._map[key] = val

        # setting daemon True allows me to skip handling for stopping
        # graceful shutdown is an optional improvment
        self._writer = threading.Thread(target=self._writer_loop, daemon=True)
        self._writer.start()

    def _collect_batch(self) -> list:
        """
        empty q? block till the first request arrrives, mark that time to start a timeout
        and then collect upto 100 or wait till timeout ends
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
        # This is better than checking for failure inside put or
        # delete, as then you need a lock there too.
        if self._failure is not None:
            for _, _, fut in batch:
                fut.set_exception(RuntimeError("kv store is in a failed state"))
            return

        # Temporary overlay containing uncommitted changes.
        # None represents a deletion.
        changes = {}

        valid_requests = []
        rejected_requests = []

        try:
            # Phase 1: Validate and stage operations.
            with self._lock:
                for key, val, fut in batch:
                    # NOTE: this can be radically simpler if you drop the throw requirement on del

                    # Since delete itself is non-blocking on the queue,
                    # the invariant that the key must exist moves here.
                    # Consider two threads deleting the same key, both
                    # of which were able to enqueue their requests.

                    # Check staged changes first because an earlier
                    # operation in this batch may have modified the key.
                    exists = (
                        changes[key] is not None if key in changes else key in self._map
                    )

                    if val is None and not exists:
                        rejected_requests.append((fut, KeyError(key)))
                        continue

                    changes[key] = val
                    valid_requests.append((key, val, fut))

            # Phase 2: Persist all valid operations.
            # No lock here, so readers can continue reading.
            for key, val, fut in valid_requests:
                self._wal.append(key, val)

            # Group commit: one fsync for the entire batch.
            if valid_requests:
                self._wal.sync()

            # Phase 3: Publish changes to the live map.
            # Do not expose uncommitted changes to readers.
            with self._lock:
                for key, val in changes.items():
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

            # You can't terminate the writer thread. Instead,
            # fail fast for any subsequent requests.
            return

        # Phase 4: Acknowledge requests.
        # Invariant: every successful modification is
        # persisted to the WAL before acknowledgement.
        for _, _, fut in valid_requests:
            fut.set_result(None)

        # Defer rejected responses too, since their validation
        # may depend on earlier operations in this batch.
        for fut, error in rejected_requests:
            fut.set_exception(error)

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

    def _serialize(self, key: str, value: str | None) -> bytes:
        """
        Length prefixed binary encoding

        The format that we use is
        [Payload len, 4 bytes][Op type, 1 byte][key len, 4 bytes][key][value][checksum, 4 bytes]
        value is absent for delete op

        The payload len helps me to identiy boundaries. Checksum is 4 bytes because we use CRC32, it
        is 32 bits = 4 bytes.
        Note that payload len excludes the len of payload itself and the checksum bytes
        checksum is over everything except the checksum
        """

        # NOTE: bytes is immutable, bytearray is mutable

        # essentials on bytearray
        # append -> one byte
        # extend multiple
        # str.encoded("utf8") returns bytes
        ret = bytearray()

        # why use None? idiomatic, faster. If a class overrrides __eq__, and == check can be wrong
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
        # the total size of fixed size fields is 13 bytes so I use verify that atlest
        # note that at exactly 13 you get an empty string key with an empty string value
        # of a del op on an empty key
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
            raise WALCorruptionError("delete op with non zero value")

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

                # let the wal corruptione error propagate
                # incomplete tail writes are expected ( short reads )
                # but a full read and a desel fail is some corruption not a partial tail due to a
                # crash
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
    # test seril deseril roundtrip
    wal = WAL(Path("."))
    assert wal._deserialize(wal._serialize("key", "value")) == ("key", "value")
    assert wal._deserialize(wal._serialize("key", None)) == ("key", None)
