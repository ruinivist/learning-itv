from time import monotonic
from math import floor
from typing import Callable
import unittest


class KeyValueStore:
    WINDOW_SEC = 300

    def __init__(self, clock: Callable[[], float] = monotonic):
        self._cache: dict[str, str] = {}

        # Each bucket stores (timestamp, request_count)
        self._put_buckets: list[tuple[int, int]] = [(0, 0)] * self.WINDOW_SEC
        self._get_buckets: list[tuple[int, int]] = [(0, 0)] * self.WINDOW_SEC

        self._clock = clock

    def _record_request(self, buckets: list[tuple[int, int]]) -> None:
        now_s = floor(self._clock())
        bucket_idx = now_s % self.WINDOW_SEC

        last_access_s, count = buckets[bucket_idx]

        buckets[bucket_idx] = (
            now_s,
            count + 1 if now_s == last_access_s else 1,
        )

    def _measure_load(self, buckets: list[tuple[int, int]]) -> float:
        cutoff = floor(self._clock()) - self.WINDOW_SEC

        return (
            sum(count for access, count in buckets if access > cutoff) / self.WINDOW_SEC
        )

    def put(self, key: str, value: str) -> None:
        self._record_request(self._put_buckets)
        self._cache[key] = value

    def get(self, key: str) -> str | None:
        self._record_request(self._get_buckets)
        return self._cache.get(key)

    def measure_put_load(self) -> float:
        return self._measure_load(self._put_buckets)

    def measure_get_load(self) -> float:
        return self._measure_load(self._get_buckets)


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

    def test_bucket_reuse(self):
        now = 5
        kv = KeyValueStore(clock=lambda: now)

        for _ in range(10):
            kv.put("a", "1")

        self.assertEqual(kv.measure_put_load(), 10 / 300)

        now = 305
        kv.put("a", "2")

        self.assertEqual(kv.measure_put_load(), 1 / 300)


if __name__ == "__main__":
    unittest.main()
