from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass
from abc import ABC, abstractmethod
from enum import Enum
import unittest


@dataclass(frozen=True, slots=True)
class Expense:
    expense_id: str
    trip_id: str
    expense_type: str
    vendor_type: str
    vendor_name: str
    # ideally it should be Decimal but following the API
    amount: float


class ViolationScope(Enum):
    EXPENSE = "expense"
    TRIP = "trip"


@dataclass(frozen=True, slots=True)
class Violation:
    rule_name: str
    # expense or trip
    entity_type: ViolationScope
    # can be expense_id or trip_id
    # ideally you lock it down to a union type coupled to violation
    # scope
    entity_id: str


class Rule(ABC):
    def __init__(self, name: str) -> None:
        # ABC technically does not need it, ABC has no ctor
        super().__init__()
        self._name = name

    @property
    def name(self) -> str:
        return self._name

    @abstractmethod
    # check that one rule for multiple expenses -> multiple possoble violations
    # of the same type
    def check(self, expenses: list[Expense]) -> list[Violation]: ...


class SingleRule(Rule):
    # rule build the violation object, predicate just checks the condition
    # predictate -> True if the rule is good, False if it violates
    def __init__(self, name: str, predicate: Callable[[Expense], bool]) -> None:
        # NOTE: parent first
        super().__init__(name)
        self._predicate = predicate

    def check(self, expenses: list[Expense]) -> list[Violation]:
        return [
            Violation(self.name, ViolationScope.EXPENSE, exp.expense_id)
            for exp in expenses
            if not self._predicate(exp)
        ]


class TripRule(Rule):
    def __init__(self, name: str, predicate: Callable[[list[Expense]], bool]) -> None:
        super().__init__(name)
        self._predicate = predicate

    # group by trip and return one per failing trip
    def check(self, expenses: list[Expense]) -> list[Violation]:
        # sorted_exps = sorted(expenses, key=lambda x: x.trip_id)
        # ret = []
        # for trip_id, exps in groupby(sorted_exps, key=lambda x: x.trip_id):
        #     ok = self._predicate(list(exps))
        #     if not ok:
        #         ret.append(Violation(self.name, ViolationScope.TRIP, trip_id))
        # return ret

        # this ^ was fine but well... just use a hashmap
        trips = defaultdict(list)

        for exp in expenses:
            trips[exp.trip_id].append(exp)

        return [
            Violation(self.name, ViolationScope.TRIP, trip_id)
            for trip_id, trip_expenses in trips.items()
            if not self._predicate(trip_expenses)
        ]


def evaluate_rules(rules: list[Rule], expenses: list[Expense]) -> list[Violation]:
    # flatmap can be chain.from_iterable as well but this is simpler
    return [violation for rule in rules for violation in rule.check(expenses)]


# ==== tests =====


class TestExpenseRules(unittest.TestCase):
    def setUp(self):
        self.expenses = [
            Expense("e1", "t1", "meal", "restaurant", "A", 75.0),
            Expense("e2", "t2", "meal", "restaurant", "B", 40.0),
            Expense("e3", "t1", "meal", "restaurant", "C", 80.0),
            Expense("e4", "t2", "meal", "restaurant", "D", 60.0),
        ]

        self.single_rule = SingleRule("Expense limit", lambda e: e.amount <= 75)

        self.trip_rule = TripRule(
            "Trip limit", lambda exps: sum(e.amount for e in exps) <= 100
        )

    def test_evaluate_rules(self):
        self.assertEqual(
            evaluate_rules([self.single_rule, self.trip_rule], self.expenses),
            [
                Violation("Expense limit", ViolationScope.EXPENSE, "e3"),
                Violation("Trip limit", ViolationScope.TRIP, "t1"),
            ],
        )


if __name__ == "__main__":
    # main below is the entrypoint for the test runner, it's a fixed function
    unittest.main()
