from dataclasses import dataclass, field
from math import inf


@dataclass
class TrieNode:
    children: dict[int, TrieNode] = field(default_factory=dict)
    action: str | None = None
    index: int | None = None


class IPFirewall:
    def __init__(self, rules: list[list[str]]):
        self._root = TrieNode()

        for idx, (action, rule) in enumerate(rules):
            ip_str, pref_len = rule.split("/")

            ip_num = self._ip_to_int(ip_str)
            pref_len = int(pref_len)
            ip_num >>= 32 - pref_len
            self._trie_add(ip_num, pref_len, action, idx)

    def _trie_add(self, ip: int, width: int, action: str, index: int) -> None:
        cur = self._root
        for i in range(width - 1, -1, -1):
            bit = (ip >> i) & 1

            cur.children.setdefault(bit, TrieNode())
            cur = cur.children[bit]

        # DO NOT OVERWRITE BLINDLY
        if cur.index is None or cur.index > index:
            cur.action = action
            cur.index = index

    def _ip_to_int(self, ip: str):
        num = 0
        for part in ip.split("."):
            num = (num << 8) | int(part)
        return num

    def is_allowed(self, ip: str) -> bool:
        # or just do is_cidr_allowed with 32 as prefix length

        ip_num = self._ip_to_int(ip)
        node = self._root

        best_index = inf
        action = "DENY"

        for bit_index in range(31, -2, -1):
            if node is None:
                break

            if node.index is not None and node.index < best_index:
                best_index = node.index
                action = node.action

            if bit_index == -1:
                break

            bit = (ip_num >> bit_index) & 1
            node = node.children.get(bit)

        return action == "ALLOW"

    def is_cidr_allowed(self, cidr: str) -> bool:
        ip, pref_len = cidr.split("/")
        pref_len = int(pref_len)
        ip_num = self._ip_to_int(ip)

        def dfs(node, depth, best_index=inf, action="DENY"):
            if node is None:
                return action == "ALLOW"

            if node.index is not None and node.index < best_index:
                best_index = node.index
                action = node.action

            if depth < pref_len:
                bit = (ip_num >> (31 - depth)) & 1
                return dfs(node.children.get(bit), depth + 1, best_index, action)

            return all(
                dfs(node.children.get(bit), depth + 1, best_index, action)
                for bit in (0, 1)
            )

        return dfs(self._root, 0)


def test_is_allowed():
    firewall = IPFirewall(
        [
            ["ALLOW", "192.168.100.0/24"],
            ["DENY", "192.168.0.5/30"],
            ["ALLOW", "192.168.1.1/22"],
        ]
    )

    cases = [
        ("192.168.100.0", True),
        ("192.168.100.255", True),
        ("192.168.0.0", True),
        ("192.168.0.3", True),
        ("192.168.0.4", False),
        ("192.168.0.5", False),
        ("192.168.0.7", False),
        ("192.168.0.8", True),
        ("192.168.1.10", True),
        ("192.168.3.255", True),
        ("192.168.4.0", False),
        ("8.8.8.8", False),
    ]

    for ip, expected in cases:
        assert firewall.is_allowed(ip) == expected, ip

    print("IP lookup tests passed")


def test_rule_priority():
    # Earlier broad rule wins
    firewall = IPFirewall(
        [
            ["ALLOW", "10.0.0.0/8"],
            ["DENY", "10.0.0.5/32"],
        ]
    )
    assert firewall.is_allowed("10.0.0.5") == True

    # Earlier specific rule wins
    firewall = IPFirewall(
        [
            ["DENY", "10.0.0.5/32"],
            ["ALLOW", "10.0.0.0/8"],
        ]
    )
    assert firewall.is_allowed("10.0.0.5") == False
    assert firewall.is_allowed("10.0.0.6") == True

    # Duplicate prefixes
    firewall = IPFirewall(
        [
            ["ALLOW", "10.0.0.0/24"],
            ["DENY", "10.0.0.0/24"],
        ]
    )
    assert firewall.is_allowed("10.0.0.5") == True

    print("Rule priority tests passed")


def test_edge_cases():
    # Empty rules
    firewall = IPFirewall([])
    assert firewall.is_allowed("1.2.3.4") == False

    # Exact match
    firewall = IPFirewall(
        [
            ["ALLOW", "10.0.0.1/32"],
        ]
    )
    assert firewall.is_allowed("10.0.0.1") == True
    assert firewall.is_allowed("10.0.0.2") == False

    # All IPv4 addresses, with non-zero host bits
    firewall = IPFirewall(
        [
            ["ALLOW", "255.255.255.255/0"],
        ]
    )
    assert firewall.is_allowed("0.0.0.0") == True
    assert firewall.is_allowed("255.255.255.255") == True

    # Root rule takes precedence
    firewall = IPFirewall(
        [
            ["DENY", "0.0.0.0/0"],
            ["ALLOW", "10.0.0.1/32"],
        ]
    )
    assert firewall.is_allowed("10.0.0.1") == False

    print("Edge case tests passed")


def test_is_cidr_allowed():
    firewall = IPFirewall(
        [
            ["DENY", "10.0.0.5/32"],
            ["ALLOW", "10.0.0.0/24"],
            ["ALLOW", "10.0.1.0/24"],
        ]
    )

    cases = [
        ("10.0.0.0/30", True),
        ("10.0.0.4/30", False),
        ("10.0.0.0/24", False),
        ("10.0.0.5/32", False),
        ("10.0.0.6/32", True),
        ("10.0.1.0/24", True),
        ("10.0.1.15/24", True),
        ("10.0.0.0/23", False),
        ("10.0.2.0/24", False),
    ]

    for cidr, expected in cases:
        assert firewall.is_cidr_allowed(cidr) == expected, cidr

    # Multiple rules collectively cover a CIDR
    firewall = IPFirewall(
        [
            ["ALLOW", "192.168.0.0/25"],
            ["ALLOW", "192.168.0.128/25"],
        ]
    )
    assert firewall.is_cidr_allowed("192.168.0.0/24") == True
    assert firewall.is_cidr_allowed("192.168.0.0/23") == False

    # Later deny is shadowed by earlier allow
    firewall = IPFirewall(
        [
            ["ALLOW", "10.0.0.0/8"],
            ["DENY", "10.0.0.5/32"],
        ]
    )
    assert firewall.is_cidr_allowed("10.0.0.0/24") == True

    # Entire IPv4 address space
    firewall = IPFirewall(
        [
            ["ALLOW", "0.0.0.0/0"],
        ]
    )
    assert firewall.is_cidr_allowed("0.0.0.0/0") == True

    # Single denied IP in the entire address space
    firewall = IPFirewall(
        [
            ["DENY", "10.0.0.5/32"],
            ["ALLOW", "0.0.0.0/0"],
        ]
    )
    assert firewall.is_cidr_allowed("0.0.0.0/0") == False

    # Empty firewall
    firewall = IPFirewall([])
    assert firewall.is_cidr_allowed("0.0.0.0/0") == False

    print("CIDR lookup tests passed")


if __name__ == "__main__":
    test_is_allowed()
    test_rule_priority()
    test_edge_cases()

    # Uncomment after completing the follow-up
    # test_is_cidr_allowed()

    print("All enabled tests passed!")
