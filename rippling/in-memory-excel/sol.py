from collections.abc import Iterator
from dataclasses import dataclass, field


class ExcelError(Exception): ...


class CircularFormula(ExcelError): ...


@dataclass(frozen=True, slots=True)
class CellReference:
    sign: int
    cell_id: str


@dataclass
class Cell:
    constant: int = 0
    references: list[CellReference] = field(default_factory=list)
    cached_value: int | None = None

    @property
    def dependencies(self) -> set[str]:
        # why set? because same reference can be repeated in a formula
        return {r.cell_id for r in self.references}


class Excel:
    def __init__(self):
        self._cells: dict[str, Cell] = {}
        # deps: set = who reads the key
        self._deps: dict[str, set[str]] = {}

    def _signed_terms(self, value: str) -> Iterator[tuple[int, str]]:
        valid_ops = ("+", "-")
        tokens = value[1:].replace("+", " + ").replace("-", " - ").split()
        if not tokens:
            raise ExcelError("Incomplete formula")

        if tokens[0] not in valid_ops:
            tokens.insert(0, "+")

        if len(tokens) % 2 != 0:
            raise ExcelError(f"Missing operands in {value}")

        # NOTE: so when you need a YIELD
        # use it
        for i in range(0, len(tokens), 2):
            # NOTE: ^ don't forget, if you need step you need 3 args, can't just do
            # range(len(tokens), 2) as that'll be wrong
            op, operand = tokens[i], tokens[i + 1]
            if op not in valid_ops:
                raise ExcelError(f"Invalid operator {op}")

            sign = 1 if op == "+" else -1
            yield sign, operand

    def _parse(self, value: str) -> Cell:
        """from formula value to a cell instance"""
        if not value.startswith("="):
            # not a formula
            return Cell(constant=int(value))

        cell = Cell()
        for sign, operand in self._signed_terms(value):
            if operand.isdigit():
                cell.constant += sign * int(operand)
            else:
                cell.references.append(CellReference(sign, operand))
        return cell

    def _update_deps(self, cell_id: str, old: Cell | None, new: Cell | None) -> None:
        """
        cell_id = what cell im editing
        old = Cell for that cell id
        new = new cell for that same cell id
        """
        old_inputs = old.dependencies if old else set()
        new_inputs = new.dependencies if new else set()

        # delete any that are IN old and NOT in new
        # aka remove the old cell_id in deps here
        for src in old_inputs - new_inputs:
            # if we are removing, it MUST be in the deps earlier
            self._deps[src].remove(cell_id)
            if not self._deps[src]:
                del self._deps[src]

        # for this cell id, ADD any that are IN new and NOT IN old
        for src in new_inputs - old_inputs:
            self._deps.setdefault(src, set()).add(cell_id)

    def _invalidate_deps(self, cell_id, first=True) -> None:
        # invariant: is a cell has cached None then the entire subtree is None
        cell = self._cells.get(cell_id, None)

        # on first you MUST descend
        if not first and cell is not None and cell.cached_value is None:
            return

        if cell is not None:
            cell.cached_value = None
        for nxt in self._deps.get(cell_id, ()):
            self._invalidate_deps(nxt, False)

    def _replace(self, cell_id: str, new: Cell | None) -> None:
        old = self._cells.get(cell_id)
        if old == new:
            return

        self._update_deps(cell_id, old, new)
        if new is None:
            del self._cells[cell_id]
        else:
            self._cells[cell_id] = new

        # NOTE; don't forget to invalidate deps
        self._invalidate_deps(cell_id)

    def _evaluate(self, cell_id: str, visiting: set[str]) -> int:
        cell = self._cells.get(cell_id)
        if not cell:
            return 0

        if cell.cached_value is not None:
            return cell.cached_value

        if cell_id in visiting:
            raise CircularFormula(f"in cell id {cell_id}")

        visiting.add(cell_id)

        total = cell.constant
        for ref in cell.references:
            total += ref.sign * self._evaluate(ref.cell_id, visiting)

        # so a sibling can REUSE this result as cached, think 3 way formula
        visiting.remove(cell_id)
        cell.cached_value = total

        return total

    def set_cell(self, cell_id: str, value: str) -> None:
        self._replace(cell_id, self._parse(value))

    def get_cell(self, cell_id: str) -> int:
        return self._evaluate(cell_id, set())

    def reset_cell(self, cell_id: str) -> None:
        self._replace(cell_id, None)

    def print_spreadsheet(self) -> None:
        for cell_id in sorted(self._cells):
            print(f"{cell_id}: {self.get_cell(cell_id)}")
