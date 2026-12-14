class TransactionalKVError(Exception): ...


class NoTransaction(TransactionalKVError): ...


class TransactionalKV:
    def __init__(self) -> None:
        self._state: list[dict[str, str | None]] = [{}]

    def set(self, key: str, value: str) -> None:
        """O(1)"""
        self._state[-1][key] = value

    def get(self, key: str) -> str | None:
        """O(nesting depth)"""
        res = None
        for kv in reversed(self._state):
            if key in kv:
                return kv[key]
        return res

    def delete(self, key: str) -> None:
        """O(1)"""
        if len(self._state) == 1:
            self._state[-1].pop(key, None)
        else:
            self._state[-1][key] = None

    def begin(self) -> None:
        """O(1)"""
        self._state.append({})

    def rollback(self) -> None:
        """O(1), ignoring the mem reclamation time"""
        if len(self._state) == 1:
            raise NoTransaction

        self._state.pop()

    def commit(self) -> None:
        """O(distinct key)"""
        if len(self._state) == 1:
            raise NoTransaction

        prev, cur = self._state[-2:]
        prev_is_root = len(self._state) == 2

        # NOTE: don't forget the .items()
        for k, v in cur.items():
            if v == None and prev_is_root:
                # this is del op and it actually needs to be deleted
                prev.pop(k, None)
            else:
                # otherwise it's just the usual copy over
                prev[k] = v

        # NOTE: don't forget to pop
        self._state.pop()
