# Sluggish Array

## Problem

Implement a class SluggishArray that takes an array of integers and supports two operations:

- map(function) — Returns a new SluggishArray representing the transformation, without actually executing the function.
- get_index_of(value) — Returns the first index of the given value after applying all pending transformations. Return -1 if not found.

Multiple map() operations can be chained.

```python
arr = SluggishArray([10, 20, 30, 40, 50])

arr.map(lambda x: x * 2).get_index_of(40)
# Output: 1

arr.map(lambda x: x * 2)\
   .map(lambda x: x + 10)\
   .get_index_of(70)
# Output: 2
```

**Followups**

- How do you guarantee that `map()` performs no computation?
- How do you minimize function executions when searching?
- How do you ensure different transformation chains remain independent?
- How do you write unit tests to verify lazy evaluation using function call counters?
- Can you make `map()` an O(1) operation?
- Can you cache results for repeated searches?
- Can you extend the implementation to support `filter()`, `get()`, and `reduce()`?

## Solution

- worst case you anyways need to evaluate everything
  - but you should avoid the worst case by solving one at a time
  - ig bring up vectorisation too here, one a time is theoretically faste but on average but may not practically be
- independent chaining should work
  - my initial impl applies transforms in place so I could not get independent chains, solution would be have a "clone" func but then map would become slow. Think something like copy on write
- the 3 levels of a solution here
  - don't cache at all, apply all the functions all the way
  - a bad mid: cache but then clone on map, choose from cloning or losing independent chains
  - best: structural sharing
- **persistent linked list**
- unshared chat: https://chatgpt.com/c/6b0f5ca5-2538-83ec-a5fe-388b7bcf5662
