from collections import deque
from time import monotonic
import unittest


class KeyValueStore:
    WINDOW_SEC = 300

    def __init__(self, clock=monotonic):
        self._cache: dict[str, str] = {}
        self._put_queries = deque()
        self._get_queries = deque()
        self._clock = clock

    def put(self, key: str, value: str) -> None:
        self._put_queries.append(self._clock())
        self._prune_window(self._put_queries)
        self._cache[key] = value

    def get(self, key: str) -> str | None:
        self._get_queries.append(self._clock())
        self._prune_window(self._get_queries)
        return self._cache.get(key)

    def _prune_window(self, qs: deque) -> None:
        cutoff = self._clock() - self.WINDOW_SEC
        # (lower excluded, now included], half open
        while qs and qs[0] <= cutoff:
            qs.popleft()

    def measure_put_load(self) -> float:
        self._prune_window(self._put_queries)
        return len(self._put_queries) / self.WINDOW_SEC

    def measure_get_load(self) -> float:
        self._prune_window(self._get_queries)
        return len(self._get_queries) / self.WINDOW_SEC


# ===== testcases


class TestKeyValueStore(unittest.TestCase):
    def test_put_load(self):
        now = 0
        kv = KeyValueStore(clock=lambda: now)

        kv.put("a", "1")
        self.assertEqual(kv.measure_put_load(), 1 / 300)

        now = 305
        self.assertEqual(kv.measure_put_load(), 0)

    def test_get_load(self):
        now = 0
        kv = KeyValueStore(clock=lambda: now)

        for idx in range(300):
            kv.get(str(idx))

        self.assertEqual(kv.measure_get_load(), 1)

        now = 305
        self.assertEqual(kv.measure_get_load(), 0)

    def test_partial_expiration(self):
        now = 0
        kv = KeyValueStore(clock=lambda: now)

        for idx in range(300):
            now = idx + 1
            kv.get(str(idx))

        self.assertEqual(kv.measure_get_load(), 1)

        now = 450
        # only half of requests will remain
        self.assertEqual(kv.measure_get_load(), 0.5)


if __name__ == "__main__":
    unittest.main()
