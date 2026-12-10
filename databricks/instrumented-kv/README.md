# Instrumented KV

Implement an in-memory key-value store that supports standard GET and PUT operations along with instrumentation methods to measure the average request rate over a rolling five-minute window.

```python
class KeyValueStore:
    def put(self, key: str, value: str) -> None:
        pass

    def get(self, key: str) -> str | None:
        pass

    def measure_put_load(self) -> float:
        pass

    def measure_get_load(self) -> float:
        pass
```

- `put()` inserts or updates a key-value pair.
- `get()` retrieves the value associated with a key.
- `measure_put_load()` returns the average PUT requests per second over the last five minutes.
- `measure_get_load()` returns the average GET requests per second over the last five minutes.
- write some tests too, asserts fine but I should be prepared for more

## Follow-up Questions

1. How would you handle multiple GET and PUT requests arriving within fractions of a second?
2. How would you test the implementation with controlled timestamps?
3. How would you optimize memory usage under high request volumes?
4. Can all operations be performed in O(1) time?
5. How would you make the implementation thread-safe?
6. How would you maintain accuracy at subsecond granularity?
7. Extension to a distributed system?

## Solutions

There are three main approaches to all this.

- bucket counts
  - since it's 5 minutes, put 300 ( 1 for each second) sized array
  - if req at at time t seconds, mark current time of slot t%300 to be t, if it's already t, increase it
  - the idea is ifor 5 minutes, if it's the same second it will go to the same slot
  - then a qps is just O(300)

- deque
  - sorted by times
  - at any query, pop from the head so make the range valid
  - note that "amortised" it's still O(1)
- sorted array ( or even better, a ring buffer )
  - lazy compaction ( delete when half of range is bad ) can improve average performance but have larger tail latency

Favor either the deque or the bucket counts approach.
