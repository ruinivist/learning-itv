from dataclasses import dataclass, field
from datetime import date
from sortedcontainers import SortedDict


class EmployeeInfoError(Exception): ...


class EmployeeAlreadyExists(EmployeeInfoError): ...


class EmployeeNotFound(EmployeeInfoError): ...


@dataclass
class Employee:
    id: str
    hire_date: date
    _profile: dict[str, SortedDict] = field(default_factory=dict, init=False)
    term_date: date | None = None

    PROFILE_FIELDS = ("manager_id", "department", "salary", "job_title")

    def _get_profile_field_as_of(self, key: str, as_of: date):
        if key not in self.PROFILE_FIELDS or key not in self._profile:
            return None

        history = self._profile[key]
        index = history.bisect(as_of)
        return history.peekitem(index - 1)[1] if index else None

    def get_profile(self, as_of: date) -> dict:
        self._validate_as_of_request(as_of)
        return {k: self._get_profile_field_as_of(k, as_of) for k in self.PROFILE_FIELDS}

    def set_profile(self, profile: dict, as_of: date) -> None:
        self._validate_as_of_request(as_of)

        # validate fields BEFORE you mutate
        if unknown := profile.keys() - self.PROFILE_FIELDS:
            raise ValueError(f"Unknown keys: {unknown}")

        for k, v in profile.items():
            self._profile.setdefault(k, SortedDict())[as_of] = v

    def _validate_as_of_request(self, as_of: date):
        if (
            as_of < self.hire_date
            or self.term_date is not None
            and as_of > self.term_date
        ):
            raise ValueError("Date outside employement period")

    def get_history(self) -> list[tuple[date, dict]]:
        # a dated view of changes across fields
        history = {}

        for key, timeline in self._profile.items():
            for effective_date, value in timeline.items():
                history.setdefault(effective_date, {})[key] = value

        return sorted(history.items())


class EmployeeInfo:
    def __init__(self) -> None:
        self._employees: dict[str, Employee] = {}

    def _get_employee(self, employee_id: str) -> Employee:
        emp = self._employees.get(employee_id)
        if emp is None:
            raise EmployeeNotFound(f"Id {employee_id}")

        return emp

    def add_employee(
        self,
        employee_id: str,
        hire_date: date,
        profile: dict,
        term_date: date | None = None,
    ) -> None:
        if employee_id in self._employees:
            raise EmployeeAlreadyExists(f"Id {employee_id}")

        emp = Employee(employee_id, hire_date, term_date)
        emp.set_profile(profile, hire_date)
        self._employees[employee_id] = emp

    def get_employee_profile(self, employee_id: str, as_of: date) -> dict:
        return self._get_employee(employee_id).get_profile(as_of)

    def schedule_change(self, employee_id: str, effective_date: date, changes: dict):
        self._get_employee(employee_id).set_profile(changes, effective_date)

    def get_history(self, employee_id: str) -> list[tuple[date, dict]]:
        return self._get_employee(employee_id).get_history()
