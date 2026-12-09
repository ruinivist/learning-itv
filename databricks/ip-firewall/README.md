# IP Firewall / CIDR Matching

Implement an IP firewall that determines whether an IPv4 address is permitted based on an ordered list of ALLOW and DENY rules in CIDR notation.

```python
class IPFirewall:
    def __init__(self, rules: list[list[str]]):
        pass

    def is_allowed(self, ip: str) -> bool:
        pass
```

Example rules:

```plaintext
ALLOW 192.168.100.0/24
DENY  192.168.0.5/30
ALLOW 192.168.1.1/22
```

- The first matching rule takes precedence.
- If no rule matches, deny by default.
- CIDR addresses may contain non-zero host bits.
- Assume valid IPv4 addresses and CIDR notation.
- Implement without using the `ipaddress` library.
- Write tests too.

## Follow-up Questions

1. How would you optimize repeated IP lookups?
2. How would you handle overlapping CIDR ranges while preserving rule precedence?
3. How would you determine whether an entire CIDR range is permitted?
4. Implement a trie-based solution that preserves rule priority.
5. What are the time and space complexities of each approach?

## Related Practice

- [LC 751 — IP to CIDR](https://leetcode.com/problems/ip-to-cidr/)
- Bit manipulation, interval processing and tries.

## Solutions

Just go for the trie impl from the start

- do not overwrite rules at same node
- rem to mask cidr ips, cannot assume 0 there
- go for the dfs even for the straight path, it's easier to extend
