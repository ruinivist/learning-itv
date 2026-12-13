# Delivery Driver Billing System

A food delivery company employs tens of thousands of drivers, each
completing hundreds of deliveries every week. Delivery information
is submitted immediately upon completion.

Each driver has an individual hourly payment rate. Drivers can perform
multiple deliveries simultaneously and receive payment for each
delivery independently.

For example, a driver earning $10 per hour receives $15 for a delivery
lasting 90 minutes.

## Part 1 — Delivery Cost Tracking

The accounting department needs a live dashboard displaying the total
cost of all deliveries.

Implement the following APIs:

```python
add_driver(driver_id: int, usd_hourly_rate: float)

record_delivery(driver_id: int, start_time, end_time)

get_total_cost()
```

### Assumption

- Deliveries are recorded immediately after completion
  - so this ensures that they come in "end time" sorted order
- Rates don't change

### Requirements

- Each driver has a unique ID.
- Drivers must be registered before recording deliveries.
- Newly registered drivers are not already in the system.
- Timestamps must support at least one-second precision.
- You may choose the timestamp representation.
- A delivery lasts no longer than three hours.
- Drivers may perform multiple deliveries simultaneously.
- Each delivery is compensated independently.
- `get_total_cost()` returns the cumulative cost of all recorded
  deliveries.
- Assume valid inputs.
- Exact output formatting is not required.
- Follow good object-oriented programming practices.

## Part 2 — Payment Tracking

The accounting department also needs to track outstanding payments
to drivers. Assume these APIs are for all drivers and not per driver.

Implement the following additional APIs.

```python
pay_up_to(pay_time)

get_total_cost_unpaid()
```

### Requirements

- `pay_up_to()` settles all unpaid deliveries completed at or before
  the specified timestamp.
- A delivery must not be paid more than once.
- `get_total_cost_unpaid()` returns the total cost of all unpaid
  deliveries.
- `get_total_cost()` continues to return the cumulative cost of all
  deliveries, regardless of their payment status.
- Thread safety is not required.

## Part 3 — Driver Concurrency

The company wants to understand peak driver utilization over the
preceding 24 hours.

Implement the following additional API:

```python
get_max_active_drivers_in_last_24_hours(current_time)
```

- use a clock, otherwise if you MUST keep it so, use end time as a proxy for current time

### Requirements

- Return the maximum number of distinct drivers simultaneously
  performing deliveries during the preceding 24 hours.
- Clarify any additional assumptions regarding overlapping deliveries
  and window boundaries before implementing.
  - start inclusive and end exclusive
  - simultaneous by "instant"

# Solution

- money handling!
  - even if you never quantise, still use decimal
- concurrency tracker
  - prune on both insert and get max active
- error handling
  - asserts for core logical invariants
  - else the usual exceptions
- observer pattern?
  - just two fixed consumers and NO DYNAMIC additions so a bit of an overkill here, skip till needed for dynamic subscriptions
- do not calculate cutoff twice
- TODO: tests
