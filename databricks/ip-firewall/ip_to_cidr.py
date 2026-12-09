"""LeetCode 751 - IP to CIDR (Medium).

Given a starting IPv4 address ip and an integer n, return the minimum
number of CIDR blocks that cover exactly n consecutive IP addresses
starting from ip. Return the blocks in any order.

A CIDR block with prefix length k covers 2 ** (32 - k) addresses
sharing the same first k bits.

Constraints:
    7 <= len(ip) <= 15
    ip is a valid IPv4 address.
    1 <= n <= 1000
    All requested IP addresses are valid IPv4 addresses.
"""


class Solution:
    def ipToCIDR(self, ip: str, n: int) -> list[str]:
        # the idea here is really simpler
        # view the ips as binary strings
        # a CIDR can only pick an ALL 0 suffix range so that is what you iterate over

        def ip_to_int(ip: str) -> int:
            num = 0
            for x in ip.split("."):
                num = (num << 8) | int(x)
            return num

        def int_to_ip(ip: int) -> str:
            ret = []
            for _ in range(4):
                last4 = ip & 255
                ip >>= 8
                ret.append(str(last4))

            ret.reverse()
            return ".".join(ret)

        ip_num = ip_to_int(ip)
        ret = []
        while n > 0:
            low_set = ip_num & -ip_num
            if ip_num == 0:
                # can start a block of ANY size
                low_set = 1 << 32

            while low_set > n:
                low_set >>= 1

            prefix = 32 - (low_set.bit_length() - 1)
            ret.append(int_to_ip(ip_num) + "/" + str(prefix))
            ip_num += low_set
            n -= low_set

        return ret


def run_tests() -> None:
    test_cases = [
        ("255.0.0.7", 10, ["255.0.0.7/32", "255.0.0.8/29", "255.0.0.16/32"]),
        (
            "117.145.102.62",
            8,
            ["117.145.102.62/31", "117.145.102.64/30", "117.145.102.68/31"],
        ),
        ("192.168.1.0", 256, ["192.168.1.0/24"]),
        ("1.2.3.4", 1, ["1.2.3.4/32"]),
        ("0.0.0.0", 8, ["0.0.0.0/29"]),
        ("192.168.0.255", 3, ["192.168.0.255/32", "192.168.1.0/31"]),
        ("255.255.255.255", 1, ["255.255.255.255/32"]),
        ("10.0.0.0", 7, ["10.0.0.0/30", "10.0.0.4/31", "10.0.0.6/32"]),
    ]

    solution = Solution()
    passed = 0
    for i, (ip, n, expected) in enumerate(test_cases, start=1):
        try:
            actual = solution.ipToCIDR(ip, n)
        except NotImplementedError:
            print("Implement ipToCIDR() before running the tests.")
            return
        if sorted(actual) == sorted(expected):
            print(f"Test {i}: PASS")
            passed += 1
        else:
            print(f"Test {i}: FAIL (ip={ip!r}, n={n})")
            print(f"  Expected: {expected}")
            print(f"  Actual:   {actual}")
    print(f"\n{passed}/{len(test_cases)} tests passed.")


if __name__ == "__main__":
    run_tests()
