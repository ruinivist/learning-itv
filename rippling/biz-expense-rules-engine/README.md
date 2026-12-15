# Business Expense Rules Engine

A company needs an expense evaluation system that identifies
violations of its corporate expense policies.

Each expense contains the following attributes:

```python
expense_id: str
trip_id: str
expense_type: str
vendor_type: str
vendor_name: str
amount: float
```

## Part 1 — Individual Expense Rules

Implement an expense evaluation system that accepts a collection
of expenses and rules and returns all policy violations.

```python
evaluate_rules(rules, expenses)
```

Support the following rules:

- Restaurant expenses must not exceed $75.
- Airfare expenses are not allowed.
- Entertainment expenses are not allowed.
- No individual expense may exceed $250.

### Requirements

- An expense may violate multiple rules.
- Report every violation along with its associated expense ID.
- The system must be extensible to support new rules without
  modifying the existing evaluation logic.

## Part 2 — Aggregate Expense Rules

Extend the system to support rules that apply to a collection
of expenses rather than individual expenses.

Support the following additional rules:

- Total expenses for a single trip must not exceed $2000.
- Total meal expenses for a single trip must not exceed $200.

### Requirements

- Expenses belonging to different trips must be evaluated separately.
- Aggregate rules and individual rules must coexist within the
  same evaluation system.
- Report aggregate violations along with their associated trip IDs.
- Adding new aggregate rules should require minimal changes
  to the existing system.

## Constraints

- The system is entirely in-memory.
- Assume valid expense data.
- You may choose the class structure, rule representation,
  and violation output format.
- Thread safety and persistence are not required.

## Solutions

- 5 entities, composition over inheritances, strategy
- rule is abstract, takes a list of expenses to check, TripRule, ExpenseRule
- violation is by a base violation class that is extensible ( please don't inherit, compose instead )
- immutable and stateless rule classes so caller's can't incorrectly modify those rules
  - singleton by construction and reuse for rules not an actual singleton like pattern
- followup: in here I just assume rules are passed to me. How would they be built?
  - a PolicyResolver that takes a policy, looks up a Rules catalog and builds those rule instances
- "SOLID reduces cost of change, not eliminate it entirely", rem this if you're wary of chaning stuff, let's not always extend for no reason
- what does an abstract rule buy us?
  - inheritance allows us to support different evaluation mechanisms and within those we use composition
  - why not just go for composition all the way? just "pass in a god function"
    - that would lead to duplication of the aggregation logic, you would then have in a decoupled state, some "function" generator function that makes the aggregation if you want to reuse. A type couples the reusable pattern to a variant.
    - "encapsulate common evaluation mechanisms in reusable classes"
- list interface? no way to do single?
  - it'll be worse to have multiple functions, one that do a list vs one that just works for one expense
