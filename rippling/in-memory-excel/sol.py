from dataclasses import dataclass


@dataclass
class Cell:
    raw_value: str
    cached_value: int = 0
    dirty: bool = True

    @property
    def is_formula(self) -> bool:
        return self.raw_value.startswith("=")


class Excel:
    def __init__(self):
        self._sheet: dict[str, Cell] = {}
        self._deps: dict[str, list[str]] = {}
