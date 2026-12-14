# Transactional Key-Value Store

Design an in-memory key-value store that supports basic CRUD
operations and transactions. Both keys and values are strings.

## Part 1 — Basic Operations

Implement the following APIs:

```python
set(key: str, value: str)
get(key: str) -> str | None
delete(key: str)
```

### Requirements

- `set()` inserts or updates a key-value pair.
- `get()` returns the associated value or `None` if the key
  does not exist.
- `delete()` removes a key. Deleting a nonexistent key is a no-op.

## Part 2 — Transactions

Implement the following additional APIs:

```python
begin()
commit()
rollback()
```

### Requirements

- `begin()` starts a new transaction.
- `commit()` permanently applies the transaction's changes.
- `rollback()` discards the transaction's changes.
- Reads must reflect uncommitted changes.
- Only one transaction can be active at a time.
- Handle commit and rollback when no transaction is active.

## Part 3 — Nested Transactions

Extend the system to support nested transactions using the
existing APIs.

### Requirements

- Calling `begin()` within a transaction starts a nested transaction.
- Reads must reflect the latest visible value across all transactions.
- `rollback()` discards only the innermost transaction.
- `commit()` merges the innermost transaction into its parent.
- Committing the outermost transaction permanently applies changes.
- Rolling back a parent also discards changes from committed children.

### Example

```python
set("a", "10")

begin()
set("a", "20")

begin()
set("a", "30")
commit()

get("a")  # "30"

rollback()
get("a")  # "10"
```

## Constraints

- The store is entirely in-memory.
- Thread safety and persistence are not required.
- Support arbitrary levels of nested transactions.

## Solution

- deletes are to be like "tombstones" ( just like SS tables ), so you store a None
- uptill part 2 it's simple, you can just keep a single `_transaction` dict which is None when not in a transaction
- for nested transactions, keep a stack of changes, the stack will ALWAYS have the root dict ( which is the no transaction case ), this allows gets to fall through naturally
  - but tombstones can ONLY belong to > 0 index
  - commit must throw if we are at index 0
- fancy thing
  - what is the time complexity of rollback? O(1) since it's just a list pop... well if you take into account the memory reclamation that cpython would need to do internally it can be O(keys)
  - commits?
    - O(distinct keys)

This solution above the "obvious" solution, a little bit of impl and there's that.

_undo logging_ is the alternate solution which is quite interesting as well

- optimistic application of all changes, a rollback "undo log" is kept in case a rollback is needed
- note that a nested commit MUST NOT clear the undo log just in case the outermost transaction is rolled back
- the log can just be a list of (key, prev value)
  - don't store TRANSACTION_START markers within the list, it might be tempting but it breaks commits where you have to remove the marker from the middle of the list and still keep the undo log in case it's a nested transaction; just go with a separate list storing offsets
- outermost commit has to clean the undo log so it'll be O(mutations)
  - any nested commit is O(1)
  - to optim for outermost commit too, can go with lazy deletion ( soft deletion )
- rollbacks become O(mutations)
