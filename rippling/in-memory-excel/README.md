# In-Memory Excel Spreadsheet

Design an in-memory spreadsheet that supports storing values
and evaluating formulas across cells.

Each cell is identified by a reference such as "A1", "B2", or "C3".

## Part 1 — Basic Cell Operations

Implement the following APIs:

```python
set_cell(cell_id: str, value: str)
get_cell(cell_id: str) -> int
reset_cell(cell_id: str)
print_spreadsheet()
```

### Requirements

- Cells can store integer values.
- Setting an existing cell overwrites its previous value.
- Uninitialized and reset cells have a default value of 0.
- `print_spreadsheet()` displays the populated cells and their values.

## Part 2 — Formula Evaluation

Extend the system to support arithmetic expressions as cell values.

```python
set_cell("A1", "=5+9-8")
get_cell("A1")  # 6
```

### Requirements

- Formulas begin with an "=" character.
- Support addition and subtraction.
- `get_cell()` returns the evaluated result of the formula.

## Part 3 — Cell References

Extend formula support to allow references to other cells.

```python
set_cell("A1", "10")
set_cell("A2", "=A1+5")
set_cell("A3", "=A1+A2")

get_cell("A3")  # 25

set_cell("A1", "20")

get_cell("A3")  # 45
```

### Requirements

- Formulas may reference multiple cells.
- Formulas may reference cells containing other formulas.
- Updating or resetting a cell must be reflected in all
  dependent cells.
- Handle circular dependencies.

## Constraints

- The system is entirely in-memory.
- You may choose the class structure and internal representation.
- Thread safety and persistence are not required.
- Optimize cell updates and formula evaluation.

# Solution

- keep cell light, initially I put too much of internal state within the cell, particularly the eval layer too
- Excel class owns
  - Cells
  - Parser
  - Graph
- how to store `A1 + 5 - B2`?
  - if you store it as tuples of (sign, constant/reference), because then you can just have the decomposed into a constant
    term and a list of references, when you need the result, sum over everything
- if a cell is not cached, all its deps MUST be non cached, use that invariant to optimise
  - except the VERY first cell, there YOU are MAKING it non cached so you must recurse one level deep
