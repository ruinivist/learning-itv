# Fibonacci Tree — Shortest Path Between Nodes

A Fibonacci tree of order `n` is defined recursively:

- A tree of order `0` or `1` contains a single node.
- For `n >= 2`, the left subtree is a Fibonacci tree of order `n-2`, and the right subtree is a Fibonacci tree of order `n-1`.
- Each node is assigned a unique zero-based ID using preorder traversal (Root → Left → Right).

Given the order of a Fibonacci tree and two node IDs, return the shortest path from the source node to the destination node.

```python
def get_directions(n: int, source: int, destination: int) -> str:
    pass
```

The path should consist of the following characters:

- `U` — Move to the parent.
- `L` — Move to the left child.
- `R` — Move to the right child.

Example Fibonacci tree of order `4`:

```plaintext
            0
          /   \
         1     4
        / \   / \
       2   3 5   6
                / \
               7   8
```

Example inputs and outputs:

```python
get_directions(4, 3, 7)  # "UURRL"
get_directions(4, 2, 3)  # "UR"
get_directions(4, 0, 8)  # "RRR"
get_directions(4, 8, 0)  # "UUU"
get_directions(4, 4, 7)  # "RL"
get_directions(4, 5, 5)  # ""
```

- Assume `n` is a non-negative integer.
- Assume both node IDs are valid.
- Return an empty string if the source and destination are the same.
- Do not construct the entire tree.

**Follow-ups:**

- Handle very large tree orders where the number of nodes exceeds the 64-bit integer limit.
- Optimize auxiliary space without storing all subtree sizes.
- Modify the implementation to support inorder numbering (Left → Root → Right).

**Practice:** [LC 2096 — Step-By-Step Directions From a Binary Tree Node to Another](https://leetcode.com/problems/step-by-step-directions-from-a-binary-tree-node-to-another/)

**Reference:** [Finding a Path Between Two Nodes in a K-th Order Fibonacci Tree](https://stackoverflow.com/questions/76142856/finding-a-path-between-two-nodes-in-a-k-th-order-fibonacci-tree)
