class TransactionalKVError(Exception): ...


class NoTransaction(TransactionalKVError): ...


class TransactionalKV:
    def __init__(self) -> None:
        self._kv: dict[str, str] = {}
        self._undo_log: list[tuple[str, str | None]] = []
        self._transaction_offsets: list[int] = []

    def set(self, key: str, value: str) -> None:
        """O(1)"""
        # NOTE: only append to log IF there is a transaction
        if self._transaction_offsets:
            self._undo_log.append((key, self._kv.get(key)))
        self._kv[key] = value

    def get(self, key: str) -> str | None:
        """O(1)"""
        return self._kv.get(key)

    def delete(self, key: str) -> None:
        """O(1)"""
        if key in self._kv:
            if self._transaction_offsets:
                self._undo_log.append((key, self._kv.get(key)))
            del self._kv[key]

    def begin(self) -> None:
        """O(1)"""
        self._transaction_offsets.append(len(self._undo_log))

    def rollback(self) -> None:
        """O(mutations)"""
        if not self._transaction_offsets:
            raise NoTransaction

        rollback_till = self._transaction_offsets.pop()
        # ^ this index MUST NOT be there in the log so that becomes the len I need
        while len(self._undo_log) > rollback_till:
            k, v = self._undo_log.pop()
            if v is None:
                del self._kv[k]
            else:
                self._kv[k] = v

    def commit(self) -> None:
        """O(1) nested, O(m) outermost"""
        if not self._transaction_offsets:
            raise NoTransaction

        if len(self._transaction_offsets) == 1:
            # just clean the log
            self._undo_log.clear()

        # nested => you just pop the last marker in the log so a rollback now includes
        # the inner transaction's changes too
        # outermost => the log is all cleared already just remove the last one too
        self._transaction_offsets.pop()
