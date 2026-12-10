def get_directions(n: int, src: int, dest: int) -> str:
    sizes = [1] * (n + 1)
    for i in range(2, n + 1):
        sizes[i] = sizes[i - 1] + sizes[i - 2] + 1

    # 1. find paths from root to src and dest
    # 2. remove the common prefix
    # 3. root to src, use that count and make it all "U"

    # NOTE: to is the "count" in the preorder numbering
    def find_path(n: int, to: int) -> list:
        path = []

        while to != 0:
            left_sz = sizes[n - 2]

            if to <= left_sz:
                n -= 2
                to -= 1
                path.append("L")
            else:
                path.append("R")
                to -= left_sz + 1
                n -= 1

        return path

    root_to_src = find_path(n, src)
    root_to_dst = find_path(n, dest)

    i = 0
    while (
        i < min(len(root_to_dst), len(root_to_src)) and root_to_dst[i] == root_to_src[i]
    ):
        i += 1
    root_to_src = root_to_src[i:]
    root_to_dst = root_to_dst[i:]

    return "U" * len(root_to_src) + "".join(root_to_dst)


def run_tests():
    # (order, source, destination, expected)
    tests = [
        # Base cases
        (0, 0, 0, ""),
        (1, 0, 0, ""),
        # Order-2 tree
        (2, 0, 1, "L"),
        (2, 0, 2, "R"),
        (2, 1, 0, "U"),
        (2, 1, 2, "UR"),
        (2, 2, 1, "UL"),
        # Same node
        (4, 5, 5, ""),
        (4, 8, 8, ""),
        # Root to descendant
        (4, 0, 2, "LL"),
        (4, 0, 8, "RRR"),
        (4, 0, 4, "R"),
        # Descendant to root
        (4, 8, 0, "UUU"),
        (4, 3, 0, "UU"),
        # Siblings
        (4, 2, 3, "UR"),
        (4, 7, 8, "UR"),
        (4, 8, 7, "UL"),
        # Different subtrees
        (4, 3, 7, "UURRL"),
        (4, 7, 3, "UUULR"),
        (4, 2, 8, "UURRR"),
        # Non-root ancestor
        (4, 4, 7, "RL"),
        (4, 7, 4, "UU"),
        (4, 6, 8, "R"),
        # Non-root lowest common ancestor
        (4, 5, 8, "URR"),
        (4, 8, 5, "UUL"),
        # Larger trees
        (5, 5, 7, "UUURL"),
        (10, 0, 176, "RRRRRRRRR"),
        (50, 0, 1, "L"),
        (100, 1, 0, "U"),
        (100, 1, 2, "L"),
    ]

    passed = 0

    for n, source, destination, expected in tests:
        try:
            actual = get_directions(n, source, destination)

            if actual == expected:
                passed += 1
                print(f"PASS: ({n}, {source}, {destination})")
            else:
                print(
                    f"FAIL: ({n}, {source}, {destination}) | "
                    f"Expected: {expected!r}, Got: {actual!r}"
                )

        except Exception as e:
            print(f"ERROR: ({n}, {source}, {destination}) | {e}")

    print(f"\nPassed {passed}/{len(tests)} tests")


if __name__ == "__main__":
    run_tests()
