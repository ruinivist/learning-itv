from collections import deque
from dataclasses import dataclass
from decimal import Decimal
from enum import IntEnum
from typing import Callable
from time import time
from itertools import groupby

type DriverId = str


class BillingSystemError(Exception): ...


class DriverNotUnique(BillingSystemError): ...


class DriverNotFound(BillingSystemError): ...


@dataclass(slots=True)
class Driver:
    id: DriverId
    hourly_rate: Decimal


@dataclass(frozen=True, slots=True)
# the cost is handled at delivery level when the object is created
class Delivery:
    # these are seconds since epoch
    start_time: float
    end_time: float
    driver_id: DriverId
    # cost: calcualted as of time with the then hourly rate
    cost: Decimal


class PaymentTracker:
    def __init__(self):
        # invariant assumed: deliveries are
        self._deliveries: deque[Delivery] = deque()
        self._total_cost = Decimal("0")
        self._paid_cost = Decimal("0")
        self._paid_upto = 0

    def add_delivery(self, delivery: Delivery) -> None:
        self._deliveries.append(delivery)
        # update running totals
        self._total_cost += delivery.cost

    # inclusive of pay_upto
    def pay_upto(self, pay_time: float) -> None:
        while self._deliveries and self._deliveries[0].end_time <= pay_time:
            self._paid_cost += self._deliveries.popleft().cost
        self._paid_upto = pay_time

    def get_total_cost_unpaid(self) -> Decimal:
        return self._total_cost - self._paid_cost

    def get_total_cost(self) -> Decimal:
        return self._total_cost


class ConcurrencyTracker:
    """
    This optimises for fast storage and slower max active drivers
    """

    def __init__(self, clock: Callable[[], float] = time):
        self._clock = clock
        self._deliveries: deque[Delivery] = deque()

    def _cutoff(self) -> float:
        return self._clock() - 24 * 60 * 60

    # this is amoritised O(1)
    def _prune(self, cutoff: float) -> None:
        # NOTE: delivery is active at start and not at end time
        # half open, this way we are removing "instant peaks" at
        # timestamp ties --- but that's not really true since even a ms
        # before will show up, this is fine, let's not overthink this
        # just rem: in event based, go for half open

        # rem: use <=, half open, at END delivery is exclusive
        while self._deliveries and self._deliveries[0].end_time <= cutoff:
            self._deliveries.popleft()

    def add_delivery(self, delivery: Delivery) -> None:
        self._deliveries.append(delivery)
        self._prune(self._cutoff())

    class _EventType(IntEnum):
        START = 0
        END = 1

    type _Event = tuple[float, _EventType, DriverId]

    def get_max_active_drivers_in_last_24_hours(self) -> int:
        cutoff = self._cutoff()
        self._prune(cutoff)

        events: list[ConcurrencyTracker._Event] = []

        for d in self._deliveries:
            # start events
            events.append(
                (
                    max(d.start_time, cutoff),
                    ConcurrencyTracker._EventType.START,
                    d.driver_id,
                )
            )
            # end events
            events.append((d.end_time, ConcurrencyTracker._EventType.END, d.driver_id))

        events.sort()

        active_drivers = {}
        max_active_drivers = 0

        # group by is easier here, remember that it NEEDS it to be sorted
        # group by is lazy and iterative

        for ts, group in groupby(events, key=lambda e: e[0]):
            for _ts, ev_type, driver_id in group:
                cur_dels = active_drivers.get(driver_id, 0)
                if ev_type is ConcurrencyTracker._EventType.START:
                    active_drivers[driver_id] = cur_dels + 1
                else:
                    # internal invariant: that should never happen so use and assert
                    assert cur_dels >= 1
                    if cur_dels == 1:
                        del active_drivers[driver_id]
                    else:
                        active_drivers[driver_id] = cur_dels - 1

            max_active_drivers = max(max_active_drivers, len(active_drivers))

        return max_active_drivers


# don't name it Billing -- it's too general, system implies it is the
# root aggregate
class BillingSystem:
    def __init__(self) -> None:
        self._payment_tracker = PaymentTracker()
        self._drivers: dict[DriverId, Driver] = {}
        self._concurrency_tracker = ConcurrencyTracker()

    def add_driver(self, driver_id: DriverId, usd_hourly_rate: Decimal) -> None:
        if driver_id in self._drivers:
            # python tip: you can aise the class itself, python auto creates the
            # objects, no perf diff
            raise DriverNotUnique(f"Driver {driver_id}")

        if not (0 < usd_hourly_rate < 100):
            raise ValueError(f"Invalid hourly rate for {driver_id}")

        self._drivers[driver_id] = Driver(driver_id, usd_hourly_rate)

    def record_delivery(
        self, driver_id: DriverId, start_time: float, end_time: float
    ) -> None:
        # this way you only do ONE lookup in map
        driver = self._drivers.get(driver_id)
        if driver == None:
            raise DriverNotFound(f"Driver {driver_id}")

        if start_time > end_time:
            raise ValueError(f"start time {start_time} is after end time {end_time}")

        delivery = Delivery(
            start_time,
            end_time,
            driver_id,
            # this we can quantize to cents but this is fine for now
            driver.hourly_rate * Decimal(str((end_time - start_time) / 3600)),
        )

        self._payment_tracker.add_delivery(delivery)
        self._concurrency_tracker.add_delivery(delivery)

    def get_total_cost(self) -> Decimal:
        return self._payment_tracker.get_total_cost()

    def get_total_cost_unpaid(self) -> Decimal:
        return self._payment_tracker.get_total_cost_unpaid()

    def pay_upto(self, pay_upto: float) -> None:
        return self._payment_tracker.pay_upto(pay_upto)

    def get_max_active_drivers_in_last_24_hours(self) -> int:
        return self._concurrency_tracker.get_max_active_drivers_in_last_24_hours()
