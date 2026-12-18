# Effective-Dated Employee Changes

Design an in-memory employee directory that supports scheduling profile updates and reading an employee's profile as of a given date.

Each employee has an ID, a hire date, an optional termination date, and a profile with four fields: `manager_id`, `department`, `salary`, and `job_title`.

## Part 1 — Basic Employee Operations

Implement the following APIs:

```python
add_employee(
    employee_id: str,
    hire_date: date,
    profile: dict[str, str | int | None],
    termination_date: date | None = None,
) -> None
get_employee(employee_id: str, as_of: date) -> dict[str, str | int | None]
```

### Requirements

- The initial profile takes effect on the hire date.
- Reject duplicate employee IDs.
- Reject reads for unknown employees or dates outside their employment period. Both endpoints are inclusive; a missing termination date means there is no upper bound.

## Part 2 — Schedule Profile Changes

```python
schedule_change(
    employee_id: str,
    effective_date: date,
    changes: dict[str, str | int | None],
) -> None
```

### Requirements

- A change takes effect on its effective date, not when it is submitted.
- An update modifies only the fields it includes. For example, omitting `manager_id` leaves it unchanged; setting it to `None` clears it.
- Updates can be submitted out of order. Read the profile as of a date by applying changes in effective-date order, including changes on the requested date.
- Reject updates to unknown employees, unsupported fields, or effective dates outside the employment period.

## Part 3 — Merge Same-Date Changes

For the same employee and effective date, merge updates field by field. If two submissions update the same field, the last submission wins for that field only.

```python
add_employee("E1", date(2025, 1, 1), {
    "manager_id": "M1", "department": "Engineering",
    "salary": 100_000, "job_title": "Software Engineer",
})

nov_12 = date(2025, 11, 12)
schedule_change("E1", nov_12, {"manager_id": "M2"})
schedule_change("E1", nov_12, {"salary": 120_000})
schedule_change("E1", nov_12, {"manager_id": "M3"})

get_employee("E1", date(2025, 11, 11))  # manager_id: M1, salary: 100000
get_employee("E1", nov_12)              # manager_id: M3, salary: 120000
```

## Follow-up — Change History

Add `get_history(employee_id)`. Return one entry per effective date, sorted by date. Each entry should contain the merged changes for that date, not the full profile. Include scheduled changes that have not yet taken effect.

## Constraints

- The system is entirely in-memory. No UI, persistence, or thread safety is required.
- Dates are supplied as Python `date` objects. No background jobs or system clock are needed.
- Cancellation and validation of manager relationships are out of scope.

# Solution

- these are the kinds of problems where python not having sorted maps causes problems, for the ideal solution here is to use some sortedcontainers -> sorteddict
- validate fields before you mutate
