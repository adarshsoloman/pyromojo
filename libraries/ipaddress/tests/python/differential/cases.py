"""Deterministic differential case generation for the ipaddress port.

Every case is produced from fixed, recorded seeds or explicit curated lists.
The same case description (``kind`` + ``args``) is executed by the CPython
3.12.3 oracle and (when supported) by the native Mojo framed CLI.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Any

import protocol

# Fixed, recorded seeds. Changing any of these changes the generated corpus.
IPV4_PARSE_SEED = 41001
IPV4_INT_SEED = 41002
IPV4_CLASSIFICATION_SEED = 41003
IPV4_CMP_SEED = 41004
IPV6_PARSE_SEED = 42001
IPV6_CONVERT_SEED = 42002
IPV6_CLASSIFICATION_SEED = 42003
IPV6_CMP_SEED = 42004
NETWORK_RANDOM_SEED = 43001
INTERFACE_RANDOM_SEED = 44001
UTILITY_RANDOM_SEED = 45001
SCOPE_RANDOM_SEED = 46001

ALL_SEEDS = {
    "ipv4_parse": IPV4_PARSE_SEED,
    "ipv4_int": IPV4_INT_SEED,
    "ipv4_classification": IPV4_CLASSIFICATION_SEED,
    "ipv4_cmp": IPV4_CMP_SEED,
    "ipv6_parse": IPV6_PARSE_SEED,
    "ipv6_convert": IPV6_CONVERT_SEED,
    "ipv6_classification": IPV6_CLASSIFICATION_SEED,
    "ipv6_cmp": IPV6_CMP_SEED,
    "network_random": NETWORK_RANDOM_SEED,
    "interface_random": INTERFACE_RANDOM_SEED,
    "utility_random": UTILITY_RANDOM_SEED,
    "scope_random": SCOPE_RANDOM_SEED,
}


@dataclass(frozen=True)
class Case:
    id: str
    group: str
    description: str
    kind: str
    args: dict[str, Any]
    mode: str
    request: bytes | None
    reference_kind: str | None = None
    reference_args: dict[str, Any] | None = None
    unsupported: dict[str, Any] | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


class _Builder:
    def __init__(self) -> None:
        self.cases: list[Case] = []
        self._counts: dict[str, int] = {}

    def add(
        self,
        group: str,
        kind: str,
        args: dict[str, Any],
        description: str,
        *,
        reference_kind: str | None = None,
        reference_args: dict[str, Any] | None = None,
        unsupported: dict[str, Any] | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        count = self._counts.get(group, 0) + 1
        self._counts[group] = count
        if unsupported is not None:
            request = None
            mode = "fields"
        else:
            request = protocol.encode_case(kind, args)
            mode = "lines" if kind in protocol.LINES_KINDS else "fields"
        self.cases.append(
            Case(
                id=f"{group}:{count:04d}",
                group=group,
                description=description,
                kind=kind,
                args=args,
                mode=mode,
                request=request,
                reference_kind=reference_kind,
                reference_args=reference_args,
                unsupported=unsupported,
                metadata=metadata or {},
            )
        )


# ---------------------------------------------------------------------------
# Formatting helpers (input generation only; never used as an oracle)
# ---------------------------------------------------------------------------


def _fmt4(value: int) -> str:
    return ".".join(str((value >> shift) & 0xFF) for shift in (24, 16, 8, 0))


def _fmt6(value: int) -> str:
    groups = [(value >> (112 - 16 * index)) & 0xFFFF for index in range(8)]
    best_start = -1
    best_len = 0
    run_start = -1
    run_len = 0
    for index, group in enumerate(groups):
        if group == 0:
            if run_start == -1:
                run_start = index
            run_len += 1
            if run_len > best_len:
                best_len = run_len
                best_start = run_start
        else:
            run_start = -1
            run_len = 0
    if best_len >= 2:
        left = ":".join(f"{group:x}" for group in groups[:best_start])
        right = ":".join(f"{group:x}" for group in groups[best_start + best_len :])
        return left + "::" + right
    return ":".join(f"{group:x}" for group in groups)


def _mask4(prefix: int) -> int:
    if prefix <= 0:
        return 0
    return ((1 << 32) - 1) ^ ((1 << (32 - prefix)) - 1)


def _mask6(prefix: int) -> int:
    if prefix <= 0:
        return 0
    return ((1 << 128) - 1) ^ ((1 << (128 - prefix)) - 1)


def _net4_text(address: int, prefix: int) -> str:
    return f"{_fmt4(address & _mask4(prefix))}/{prefix}"


def _net6_text(address: int, prefix: int) -> str:
    return f"{_fmt6(address & _mask6(prefix))}/{prefix}"


def _strip_scope(text: str) -> str:
    if "%" not in text:
        return text
    address_part, separator, mask = text.partition("/")
    address_only = address_part.split("%", 1)[0]
    if separator:
        return address_only + "/" + mask
    return address_only


def _address_part(text: str) -> str:
    return text.split("/", 1)[0]


def _hex4(value: int) -> str:
    return f"{value:08x}"


def _hex6(value: int) -> str:
    return f"{value:032x}"


# ---------------------------------------------------------------------------
# Address cases
# ---------------------------------------------------------------------------


def _add_address_group(
    builder: _Builder,
    *,
    group: str,
    version: int,
    valid: list[str],
    invalid: list[str],
    random_seed: int,
    random_count: int,
) -> None:
    for text in valid:
        builder.add(
            group,
            "address_parse",
            {"version": version, "text": text},
            f"address_parse({version}, {text!r})",
        )
    for text in invalid:
        builder.add(
            group,
            "address_parse",
            {"version": version, "text": text},
            f"address_parse({version}, {text!r}) invalid",
        )
    formatter = _fmt4 if version == 4 else _fmt6
    bits = 32 if version == 4 else 128
    rng = random.Random(random_seed)
    for index in range(random_count):
        value = rng.getrandbits(bits)
        text = formatter(value)
        builder.add(
            group,
            "address_parse",
            {"version": version, "text": text},
            f"address_parse({version}, random[{index}]={text})",
        )


def _add_ipv4_parse(builder: _Builder) -> None:
    valid = [
        "0.0.0.0",
        "0.0.0.1",
        "1.2.3.4",
        "8.8.8.8",
        "10.0.0.1",
        "100.64.0.1",
        "127.0.0.1",
        "169.254.1.2",
        "172.16.0.1",
        "192.0.0.9",
        "192.0.0.10",
        "192.0.2.1",
        "192.88.99.1",
        "192.168.1.10",
        "198.18.0.1",
        "198.51.100.7",
        "203.0.113.9",
        "224.0.0.1",
        "239.255.255.255",
        "240.0.0.1",
        "255.255.255.254",
        "255.255.255.255",
        "1.2.3.0",
        "1.2.3.255",
        "0.255.255.255",
        "255.0.0.0",
        "1.0.0.0",
    ]
    invalid = [
        "",
        "1.2.3",
        "1.2.3.4.5",
        "1.2.3.4.",
        ".1.2.3.4",
        "1..2.3",
        "1.2.3.4 ",
        " 1.2.3.4",
        "1.2.3.4\n",
        "01.2.3.4",
        "1.02.3.4",
        "1.2.3.004",
        "192.168.001.010",
        "256.1.1.1",
        "1.256.1.1",
        "1.1.1.256",
        "999.999.999.999",
        "-1.2.3.4",
        "+1.2.3.4",
        "0x01.2.3.4",
        "1.2.3.0x4",
        "1.2.3.a",
        "a.b.c.d",
        "1.2.3.4/24",
        "1.2.3.4/",
        "1.2.3.4/33",
        "1.2.3.4:80",
        "\u0661.2.3.4",
        "1234.1.1.1",
        "1.2.3.4.5.6",
        "1.2.3.4 5",
        "1.2.3.",
        ".1.2.3",
        "1.2.3.4.",
    ]
    for text in (
        "0.0.0.0",
        "192.168.1.10",
        "255.255.255.255",
        "100.64.0.1",
    ):
        builder.add(
            "ipv4_parse",
            "address_exploded",
            {"version": 4, "text": text},
            f"IPv4Address({text!r}).exploded()",
        )
        builder.add(
            "ipv4_parse",
            "address_reverse",
            {"version": 4, "text": text},
            f"IPv4Address({text!r}).reverse_pointer()",
        )
    _add_address_group(
        builder,
        group="ipv4_parse",
        version=4,
        valid=valid,
        invalid=invalid,
        random_seed=IPV4_PARSE_SEED,
        random_count=40,
    )


def _add_ipv4_convert(builder: _Builder) -> None:
    group = "ipv4_convert"
    values = [
        0,
        1,
        255,
        256,
        0x01020304,
        0x7F000001,
        0x80000000,
        0xC0A8010A,
        0xE0000001,
        0xF0000000,
        0xFFFFFFFE,
        0xFFFFFFFF,
    ]
    rng = random.Random(IPV4_INT_SEED)
    values.extend(rng.getrandbits(32) for _ in range(16))
    for value in values:
        builder.add(
            group,
            "address_int",
            {"version": 4, "value_hex": _hex4(value)},
            f"IPv4Address(int={value})",
        )
        builder.add(
            group,
            "packed_convert",
            {"version": 4, "value_hex": _hex4(value)},
            f"v4_int_to_packed({value})",
        )
    packed_values = [0, 1, 0x01020304, 0xFFFFFFFF, 0xC0A8010A]
    rng = random.Random(IPV4_INT_SEED + 1)
    packed_values.extend(rng.getrandbits(32) for _ in range(12))
    for value in packed_values:
        builder.add(
            group,
            "address_packed",
            {"version": 4, "packed_hex": _hex4(value)},
            f"IPv4Address(packed={_hex4(value)})",
        )
    for length in (0, 1, 2, 3, 5, 6, 7, 8, 12, 16, 32):
        builder.add(
            group,
            "address_packed",
            {"version": 4, "packed_hex": "ab" * length},
            f"IPv4Address(packed length {length}) invalid",
        )
    for text in ("192.168.1.10", "0.0.0.0", "255.255.255.255"):
        builder.add(
            group,
            "repeat",
            {
                "subject": "address",
                "version": 4,
                "text": text,
                "count": 25,
            },
            f"repeat IPv4Address({text!r}) x25",
        )


def _add_ipv4_classification(builder: _Builder) -> None:
    group = "ipv4_classification"
    texts = [
        "0.0.0.0",
        "0.0.0.1",
        "0.255.255.255",
        "1.0.0.0",
        "8.8.8.8",
        "9.255.255.255",
        "10.0.0.0",
        "10.0.0.1",
        "10.255.255.255",
        "11.0.0.0",
        "100.63.255.255",
        "100.64.0.0",
        "100.64.0.1",
        "100.127.255.255",
        "100.128.0.0",
        "126.255.255.255",
        "127.0.0.0",
        "127.0.0.1",
        "127.255.255.255",
        "128.0.0.0",
        "169.253.255.255",
        "169.254.0.0",
        "169.254.1.2",
        "169.254.255.255",
        "169.255.0.0",
        "172.15.255.255",
        "172.16.0.0",
        "172.31.255.255",
        "172.32.0.0",
        "192.0.0.0",
        "192.0.0.8",
        "192.0.0.9",
        "192.0.0.10",
        "192.0.0.11",
        "192.0.0.169",
        "192.0.0.170",
        "192.0.0.171",
        "192.0.0.255",
        "192.0.1.0",
        "192.0.2.0",
        "192.0.2.1",
        "192.0.2.255",
        "192.0.3.0",
        "192.88.99.0",
        "192.88.99.1",
        "192.168.0.0",
        "192.168.1.10",
        "198.17.255.255",
        "198.18.0.0",
        "198.19.255.255",
        "198.20.0.0",
        "198.51.100.0",
        "203.0.113.0",
        "223.255.255.255",
        "224.0.0.0",
        "224.0.0.1",
        "239.255.255.255",
        "240.0.0.0",
        "240.0.0.1",
        "255.255.255.254",
        "255.255.255.255",
    ]
    for text in texts:
        builder.add(
            group,
            "address_parse",
            {"version": 4, "text": text},
            f"classify IPv4 {text}",
        )
    rng = random.Random(IPV4_CLASSIFICATION_SEED)
    for index in range(30):
        text = _fmt4(rng.getrandbits(32))
        builder.add(
            group,
            "address_parse",
            {"version": 4, "text": text},
            f"classify random IPv4[{index}]={text}",
        )


def _add_ipv4_cmp(builder: _Builder) -> None:
    group = "ipv4_cmp"
    pairs = [
        ("0.0.0.0", "0.0.0.0"),
        ("0.0.0.0", "0.0.0.1"),
        ("0.0.0.1", "0.0.0.0"),
        ("1.2.3.4", "1.2.3.5"),
        ("1.2.3.5", "1.2.3.4"),
        ("9.255.255.255", "10.0.0.0"),
        ("10.0.0.0", "10.0.0.1"),
        ("100.64.0.0", "100.64.0.1"),
        ("127.0.0.1", "127.0.0.2"),
        ("169.254.0.1", "169.254.0.2"),
        ("172.16.0.1", "172.31.255.255"),
        ("192.168.1.10", "192.168.1.10"),
        ("192.168.1.10", "192.168.1.11"),
        ("192.168.1.11", "192.168.1.10"),
        ("255.255.255.254", "255.255.255.255"),
        ("255.255.255.255", "0.0.0.0"),
    ]
    for a, b in pairs:
        builder.add(
            group,
            "address_cmp",
            {"version": 4, "a": a, "b": b},
            f"IPv4Address cmp {a} vs {b}",
        )
    rng = random.Random(IPV4_CMP_SEED)
    for index in range(12):
        a = _fmt4(rng.getrandbits(32))
        b = _fmt4(rng.getrandbits(32))
        builder.add(
            group,
            "address_cmp",
            {"version": 4, "a": a, "b": b},
            f"random IPv4 cmp[{index}] {a} vs {b}",
        )
        builder.add(
            group,
            "address_cmp",
            {"version": 4, "a": b, "b": a},
            f"random IPv4 cmp[{index}] reversed {b} vs {a}",
        )


def _add_ipv6_parse(builder: _Builder) -> None:
    valid = [
        "::",
        "::1",
        "1::",
        "1::2",
        "fe80::",
        "fe80::1",
        "fe80::1%eth0",
        "fe80::1%2",
        "fe80::1%eth 0",
        "2001:0db8:0000:0000:0000:0000:0000:0001",
        "2001:DB8::1",
        "2001:db8::1",
        "2001:db8:0:0:1:0:0:1",
        "2001:db8::",
        "1:0:0:2:0:0:0:3",
        "1:0:0:0:2:0:0:3",
        "0:0:1:2:3:4:5:6",
        "1:2:3:4:5:6:0:0",
        "1:2:3:4:5:6:0:7",
        "0:0:0:0:0:0:0:0",
        "ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff",
        "::ffff:192.0.2.1",
        "::ffff:192.168.1.1",
        "2002:c000:0201::",
        "2001:0000:4136:e378:8000:63bf:3fff:fdd2",
        "2001::1",
        "2001::1.2.3.4",
        "::192.0.2.1",
        "1:2:3:4:5:6:1.2.3.4",
        "64:ff9b::1",
        "64:ff9b:1::1",
        "100::",
        "100::1",
        "2001:db8:85a3::8a2e:370:7334",
        "2001:1::1",
        "2001:1::2",
        "2001:3::1",
        "2001:4:112::1",
        "2001:20::1",
        "2001:30::1",
        "2001:2::1",
        "2002::1",
        "fc00::1",
        "fd00::1",
        "fec0::1",
        "ff02::1",
        "FE80::1%ETH0",
        "::ffff:192.0.2.1%eth0",
        "0:0:0:0:0:ffff:192.0.2.1",
    ]
    invalid = [
        "",
        ":",
        ":::",
        "::::",
        "1",
        "1:2",
        "1:2:3",
        "1:2:3:4:5:6:7",
        "1:2:3:4:5:6:7:8:9",
        "1:2:3:4:5:6:7:8:",
        ":1:2:3:4:5:6:7:8",
        "1::2::3",
        "1:2::3::4",
        ":1:2:3:4:5:6:7",
        "1:2:3:4:5:6:7:",
        "1::2:3:4:5:6:7:8",
        "1:2:3:4:5:6:7:8::",
        "::1:2:3:4:5:6:7:8",
        "2001:db8::g",
        "2001:db8::1::",
        "2001:db8::/64",
        "2001:db8::1%",
        "2001:db8::1%%",
        "2001:db8::1%eth0%1",
        "2001:db8::1%eth0/64",
        "2001:db8::1 ",
        " 2001:db8::1",
        "2001:db8::1\n",
        "1:2:3:4:5:6:7:1.2.3.4",
        "1:2:3:4:5:6:1.2.3.4:7",
        "::1.2.3.256",
        "::1.2.3",
        "::1.2.3.4.5",
        "::01.2.3.4",
        "12345::",
        "00001::",
        "1:2:3:4:5:6:7:12345",
        "1:2:3:4:5:6:7:00000",
        "::ffff:999.1.1.1",
        "1.2.3.4",
        "2001:db8::1%",
        "2001:db8::1.2.3.4.5",
        "fe80::1%eth0%",
    ]
    for text in (
        "::",
        "::1",
        "2001:db8::1",
        "ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff",
    ):
        builder.add(
            "ipv6_parse",
            "address_exploded",
            {"version": 6, "text": text},
            f"IPv6Address({text!r}).exploded()",
        )
        builder.add(
            "ipv6_parse",
            "address_reverse",
            {"version": 6, "text": text},
            f"IPv6Address({text!r}).reverse_pointer()",
        )
    _add_address_group(
        builder,
        group="ipv6_parse",
        version=6,
        valid=valid,
        invalid=invalid,
        random_seed=IPV6_PARSE_SEED,
        random_count=40,
    )


def _add_ipv6_convert(builder: _Builder) -> None:
    group = "ipv6_convert"
    values = [
        0,
        1,
        2,
        0xFFFF,
        0x10000,
        1 << 64,
        (1 << 128) - 2,
        (1 << 128) - 1,
        0x20010DB8000000000000000000000001,
        0x00000000000000000000FFFFC0000201,
        0x20020000C00002010000000000000000,
        0x200100004136E378800063BF3FFFFDD2,
    ]
    rng = random.Random(IPV6_CONVERT_SEED)
    values.extend(rng.getrandbits(128) for _ in range(16))
    for value in values:
        builder.add(
            group,
            "address_int",
            {"version": 6, "value_hex": _hex6(value)},
            f"IPv6Address(int=0x{value:032x})",
        )
        builder.add(
            group,
            "packed_convert",
            {"version": 6, "value_hex": _hex6(value)},
            f"v6_int_to_packed(0x{value:032x})",
        )
    packed_values = [
        0,
        1,
        (1 << 128) - 1,
        0x00000000000000000000FFFFC0000201,
        0x20010DB8000000000000000000000001,
    ]
    rng = random.Random(IPV6_CONVERT_SEED + 1)
    packed_values.extend(rng.getrandbits(128) for _ in range(12))
    for value in packed_values:
        builder.add(
            group,
            "address_packed",
            {"version": 6, "packed_hex": _hex6(value)},
            f"IPv6Address(packed=0x{value:032x})",
        )
    for length in (0, 1, 4, 8, 15, 17, 32):
        builder.add(
            group,
            "address_packed",
            {"version": 6, "packed_hex": "cd" * length},
            f"IPv6Address(packed length {length}) invalid",
        )
    embedded = [
        "::",
        "::1",
        "::ffff:0:0",
        "::ffff:192.0.2.1",
        "::ffff:192.168.1.1",
        "::ffff:8.8.8.8",
        "::ffff:192.0.2.1%eth0",
        "2002:c000:0201::",
        "2002:0102:0304::",
        "2002:ffff:ffff::",
        "2001:0000:4136:e378:8000:63bf:3fff:fdd2",
        "2001:0000:0000:0000:0000:0000:0000:0001",
        "2001::1",
        "2001:db8::1",
        "fe80::1%eth0",
        "ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff",
        "2001:0000:4136:e378:8000:63bf:ffff:fdd2",
    ]
    for text in embedded:
        builder.add(
            group,
            "address_embedded",
            {"text": text},
            f"IPv6Address({text!r}).ipv4_mapped/sixtofour/teredo",
        )
    for text in ("2001:db8::1", "::", "ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff"):
        builder.add(
            group,
            "repeat",
            {"subject": "address", "version": 6, "text": text, "count": 25},
            f"repeat IPv6Address({text!r}) x25",
        )


def _add_ipv6_classification(builder: _Builder) -> None:
    group = "ipv6_classification"
    texts = [
        "::",
        "::1",
        "::2",
        "::ffff:0:0",
        "::ffff:8.8.8.8",
        "::ffff:192.168.1.1",
        "::ffff:192.0.2.1",
        "64:ff9b::1",
        "64:ff9b:1::1",
        "64:ff9b:1:0:0:0:0:1",
        "64:ff9b:2::1",
        "100::",
        "100::1",
        "100:0:0:1::",
        "100:0:0:2::",
        "2000::1",
        "2000:ffff:ffff:ffff:ffff:ffff:ffff:ffff",
        "2001::1",
        "2001:1::1",
        "2001:1::2",
        "2001:1::3",
        "2001:2::1",
        "2001:3::1",
        "2001:4:112::1",
        "2001:20::1",
        "2001:30::1",
        "2001:1ff:ffff:ffff:ffff:ffff:ffff:ffff",
        "2001:200::1",
        "2001:db7:ffff::",
        "2001:db8::1",
        "2001:db8:ffff::",
        "2001:db9::",
        "2002::1",
        "2002:ffff::",
        "2003::1",
        "fc00::1",
        "fdff:ffff::",
        "fe00::1",
        "fe7f::",
        "fe80::",
        "fe80::1",
        "febf:ffff::",
        "fec0::1",
        "feff::1",
        "ff00::1",
        "ff02::1",
        "ffff:ffff::",
        "ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff",
    ]
    for text in texts:
        builder.add(
            group,
            "address_parse",
            {"version": 6, "text": text},
            f"classify IPv6 {text}",
        )
    rng = random.Random(IPV6_CLASSIFICATION_SEED)
    for index in range(30):
        text = _fmt6(rng.getrandbits(128))
        builder.add(
            group,
            "address_parse",
            {"version": 6, "text": text},
            f"classify random IPv6[{index}]={text}",
        )


def _add_ipv6_cmp(builder: _Builder) -> None:
    group = "ipv6_cmp"
    pairs = [
        ("::", "::"),
        ("::", "::1"),
        ("::1", "::"),
        ("::1", "::2"),
        ("fe80::1", "fe80::1"),
        ("fe80::1", "fe80::1%eth0"),
        ("fe80::1%eth0", "fe80::1"),
        ("fe80::1%eth0", "fe80::1%eth0"),
        ("fe80::1%eth0", "fe80::1%2"),
        ("fe80::1%2", "fe80::1%eth0"),
        ("::1", "::ffff:255.255.255.255"),
        ("2001:db8::", "2001:db8::1"),
        ("2001:db8::1", "2001:db8::"),
        ("2001:db8::ffff", "2001:db9::"),
    ]
    for a, b in pairs:
        builder.add(
            group,
            "address_cmp",
            {"version": 6, "a": a, "b": b},
            f"IPv6Address cmp {a} vs {b}",
        )
    rng = random.Random(IPV6_CMP_SEED)
    for index in range(12):
        a = _fmt6(rng.getrandbits(128))
        b = _fmt6(rng.getrandbits(128))
        builder.add(
            group,
            "address_cmp",
            {"version": 6, "a": a, "b": b},
            f"random IPv6 cmp[{index}] {a} vs {b}",
        )
        builder.add(
            group,
            "address_cmp",
            {"version": 6, "a": b, "b": a},
            f"random IPv6 cmp[{index}] reversed {b} vs {a}",
        )


# ---------------------------------------------------------------------------
# Network cases
# ---------------------------------------------------------------------------


def _add_network_parse_group(
    builder: _Builder,
    *,
    group: str,
    version: int,
    cases: list[tuple[str, bool, str]],
) -> None:
    for text, strict, label in cases:
        builder.add(
            group,
            "network_parse",
            {"version": version, "text": text, "strict": strict},
            f"network_parse({version}, {text!r}, strict={strict}) {label}",
        )


def _add_ipv4_network(builder: _Builder) -> None:
    group = "ipv4_network"
    parse_cases = [
        ("0.0.0.0/0", True, "ok"),
        ("0.0.0.0/1", True, "ok"),
        ("128.0.0.0/1", True, "ok"),
        ("10.0.0.0/8", True, "ok"),
        ("172.16.0.0/12", True, "ok"),
        ("192.168.0.0/16", True, "ok"),
        ("192.168.1.0/24", True, "ok"),
        ("192.168.1.128/25", True, "ok"),
        ("10.10.10.10/30", True, "ok"),
        ("192.168.1.0/31", True, "ok"),
        ("192.168.1.0/32", True, "ok"),
        ("255.255.255.255/32", True, "ok"),
        ("192.168.1.10/24", True, "host bits"),
        ("192.168.1.10/24", False, "masked"),
        ("1.2.3.4/24", True, "host bits"),
        ("1.2.3.4/24", False, "masked"),
        ("1.2.3.4", True, "bare"),
        ("1.2.3.4", False, "bare"),
        ("10.0.0.0/255.255.255.0", True, "netmask text"),
        ("10.0.0.0/0.0.0.255", True, "hostmask text"),
        ("10.0.0.10/255.255.255.0", False, "masked netmask text"),
        ("10.0.0.0/0.0.0.0", True, "zero dotted mask"),
        ("10.0.0.0/255.255.255.255", True, "all-ones dotted mask"),
        ("10.0.0.0/255.0.255.0", True, "non-contiguous mask"),
        ("10.0.0.0/33", True, "prefix out of range"),
        ("10.0.0.0/-1", True, "negative prefix"),
        ("10.0.0.0/+24", True, "signed prefix"),
        ("10.0.0.0/", True, "empty prefix"),
        ("10.0.0.0//24", True, "double slash"),
        ("", True, "empty"),
        ("/24", True, "missing address"),
        ("10.0.0.0/24/24", True, "extra slash"),
        ("not-a-network", True, "nonsense"),
        ("10.0.0.256/24", True, "bad octet"),
        ("10.0.0.0/255.255.0.255", True, "bad mask"),
        ("10.0.0.0/255.255.255.0 ", True, "trailing space mask"),
        ("10.0.0.0/024", True, "leading zero prefix"),
    ]
    _add_network_parse_group(builder, group=group, version=4, cases=parse_cases)
    for prefix in (0, 1, 7, 8, 9, 15, 16, 17, 23, 24, 25, 30, 31, 32):
        address = (0x0A000000 + 0x01020304) & _mask4(prefix)
        text = _net4_text(address, prefix)
        builder.add(
            group,
            "network_parse",
            {"version": 4, "text": text, "strict": True},
            f"IPv4 network prefix boundary /{prefix} {text}",
        )
    rng = random.Random(NETWORK_RANDOM_SEED)
    for index in range(20):
        address = rng.getrandbits(32)
        prefix = rng.randint(0, 32)
        text = _net4_text(address, prefix)
        builder.add(
            group,
            "network_parse",
            {"version": 4, "text": text, "strict": True},
            f"random IPv4 network[{index}]={text}",
        )
    typed_cases = [
        ("192.168.1.0", 24, True),
        ("192.168.1.10", 24, True),
        ("192.168.1.10", 24, False),
        ("192.168.1.10", 32, True),
        ("192.168.1.10", 32, False),
        ("0.0.0.0", 0, True),
        ("255.255.255.255", 32, True),
        ("10.0.0.0", -1, True),
        ("10.0.0.0", 33, True),
        ("10.0.0.0", 0, True),
        ("10.0.0.1", 24, True),
        ("not-an-address", 24, True),
    ]
    for address, prefix, strict in typed_cases:
        builder.add(
            group,
            "network_typed",
            {
                "version": 4,
                "address": address,
                "prefix": prefix,
                "strict": strict,
            },
            f"IPv4Network(IPv4Address({address!r}), {prefix}, {strict})",
        )
    rng = random.Random(NETWORK_RANDOM_SEED + 1)
    for index in range(10):
        address = _fmt4(rng.getrandbits(32))
        prefix = rng.randint(0, 32)
        builder.add(
            group,
            "network_typed",
            {
                "version": 4,
                "address": address,
                "prefix": prefix,
                "strict": False,
            },
            f"random typed IPv4 network[{index}] {address}/{prefix}",
        )
    cmp_pairs = [
        ("192.168.1.0/24", "192.168.1.0/24"),
        ("192.168.1.0/24", "192.168.1.0/25"),
        ("192.168.1.0/25", "192.168.1.0/24"),
        ("192.168.1.0/24", "192.168.1.128/25"),
        ("192.168.1.128/25", "192.168.1.0/24"),
        ("10.0.0.0/8", "10.0.0.0/16"),
        ("10.0.0.0/16", "10.1.0.0/16"),
        ("0.0.0.0/0", "128.0.0.0/1"),
        ("128.0.0.0/1", "0.0.0.0/0"),
        ("255.255.255.255/32", "0.0.0.0/0"),
    ]
    for a, b in cmp_pairs:
        builder.add(
            group,
            "network_cmp",
            {"version": 4, "a": a, "b": b},
            f"IPv4Network cmp {a} vs {b}",
        )
    rng = random.Random(NETWORK_RANDOM_SEED + 2)
    for index in range(10):
        a = _net4_text(rng.getrandbits(32), rng.randint(0, 32))
        b = _net4_text(rng.getrandbits(32), rng.randint(0, 32))
        builder.add(
            group,
            "network_cmp",
            {"version": 4, "a": a, "b": b},
            f"random IPv4 network cmp[{index}] {a} vs {b}",
        )
    contains_cases = [
        ("192.168.1.0/24", "192.168.1.0"),
        ("192.168.1.0/24", "192.168.1.255"),
        ("192.168.1.0/24", "192.168.1.5"),
        ("192.168.1.0/24", "192.168.2.5"),
        ("0.0.0.0/0", "255.255.255.255"),
        ("0.0.0.0/0", "0.0.0.0"),
        ("255.255.255.255/32", "255.255.255.255"),
        ("255.255.255.255/32", "255.255.255.254"),
        ("10.0.0.0/8", "10.255.255.255"),
        ("10.0.0.0/8", "11.0.0.0"),
        ("192.168.1.0/31", "192.168.1.1"),
        ("192.168.1.128/25", "192.168.1.127"),
    ]
    for network, address in contains_cases:
        builder.add(
            group,
            "network_contains",
            {"version": 4, "network": network, "address": address},
            f"{address} in {network}",
        )
    rng = random.Random(NETWORK_RANDOM_SEED + 3)
    for index in range(10):
        network = _net4_text(rng.getrandbits(32), rng.randint(0, 32))
        address = _fmt4(rng.getrandbits(32))
        builder.add(
            group,
            "network_contains",
            {"version": 4, "network": network, "address": address},
            f"random contains[{index}] {address} in {network}",
        )
    relation_pairs = [
        ("192.168.1.0/24", "192.168.1.0/24"),
        ("192.168.1.0/24", "192.168.1.0/25"),
        ("192.168.1.0/25", "192.168.1.0/24"),
        ("192.168.1.0/24", "192.168.1.128/25"),
        ("192.168.0.0/16", "192.168.1.0/24"),
        ("10.0.0.0/8", "11.0.0.0/8"),
        ("10.0.0.0/8", "10.255.255.0/24"),
        ("0.0.0.0/0", "128.0.0.0/1"),
        ("192.168.1.0/25", "192.168.1.128/25"),
        ("10.0.0.0/32", "10.0.0.0/32"),
    ]
    for a, b in relation_pairs:
        for relation in ("overlaps", "subnet_of", "supernet_of"):
            builder.add(
                group,
                "network_relation",
                {"version": 4, "a": a, "b": b, "relation": relation},
                f"IPv4Network {a}.{relation}({b})",
            )
    rng = random.Random(NETWORK_RANDOM_SEED + 4)
    for index in range(10):
        a = _net4_text(rng.getrandbits(32), rng.randint(0, 32))
        b = _net4_text(rng.getrandbits(32), rng.randint(0, 32))
        relation = rng.choice(["overlaps", "subnet_of", "supernet_of"])
        builder.add(
            group,
            "network_relation",
            {"version": 4, "a": a, "b": b, "relation": relation},
            f"random relation[{index}] {a}.{relation}({b})",
        )
    hosts_cases = [
        ("192.168.1.0/30", 8),
        ("192.168.1.0/31", 8),
        ("192.168.1.0/32", 8),
        ("192.168.1.0/29", 8),
        ("192.168.1.0/24", 5),
        ("0.0.0.0/0", 4),
        ("10.0.0.0/8", 3),
        ("0.0.0.0/32", 4),
        ("255.255.255.254/31", 4),
    ]
    for network, limit in hosts_cases:
        builder.add(
            group,
            "network_hosts",
            {"version": 4, "text": network, "limit": limit},
            f"hosts({network}) limit {limit}",
        )
    subnets_cases: list[tuple[str, int | None, int]] = [
        ("192.168.1.0/24", None, 4),
        ("192.168.1.0/24", 26, 8),
        ("192.168.1.0/24", 24, 4),
        ("192.168.1.0/24", 25, 4),
        ("192.168.1.0/24", 16, 4),
        ("192.168.1.0/24", 33, 4),
        ("192.168.1.0/24", -1, 4),
        ("0.0.0.0/0", None, 4),
        ("0.0.0.0/0", 0, 2),
        ("0.0.0.0/0", 32, 3),
        ("0.0.0.0/0", 33, 2),
        ("192.168.1.0/32", None, 2),
        ("192.168.1.0/32", 24, 2),
        ("192.168.1.0/32", 33, 2),
        ("192.168.1.0/31", None, 4),
        ("192.168.1.0/31", 31, 4),
        ("192.168.1.0/31", 30, 4),
        ("192.168.1.10/24", None, 4),
    ]
    for network, new_prefix, limit in subnets_cases:
        builder.add(
            group,
            "network_subnets",
            {
                "version": 4,
                "text": network,
                "new_prefix": new_prefix,
                "limit": limit,
            },
            f"subnets({network}, new_prefix={new_prefix}) limit {limit}",
        )
    supernet_cases: list[tuple[str, int | None]] = [
        ("192.168.1.0/24", None),
        ("192.168.1.0/24", 0),
        ("192.168.1.0/24", 1),
        ("192.168.1.0/24", 23),
        ("192.168.1.0/24", 24),
        ("192.168.1.0/24", 32),
        ("192.168.1.0/24", -1),
        ("0.0.0.0/0", None),
        ("0.0.0.0/0", 0),
        ("0.0.0.0/0", 32),
        ("192.168.1.0/32", None),
        ("192.168.1.0/32", 24),
        ("192.168.1.0/32", 32),
        ("192.168.1.0/31", None),
        ("192.168.1.0/31", 31),
        ("not-a-network", None),
    ]
    for network, new_prefix in supernet_cases:
        builder.add(
            group,
            "network_supernet",
            {"version": 4, "text": network, "new_prefix": new_prefix},
            f"supernet({network}, new_prefix={new_prefix})",
        )
    exclude_cases = [
        ("192.0.2.0/28", "192.0.2.1/32"),
        ("192.0.2.0/28", "192.0.2.0/29"),
        ("192.0.2.0/28", "192.0.2.0/28"),
        ("192.168.1.0/24", "192.168.1.128/25"),
        ("192.168.1.0/24", "192.168.1.5/32"),
        ("10.0.0.0/8", "10.1.0.0/16"),
        ("0.0.0.0/0", "128.0.0.0/1"),
        ("0.0.0.0/0", "0.0.0.0/1"),
        ("192.168.1.0/24", "10.0.0.0/8"),
        ("192.168.1.0/24", "not-a-network"),
    ]
    for network, other in exclude_cases:
        builder.add(
            group,
            "network_exclude",
            {"version": 4, "text": network, "other": other},
            f"{network}.address_exclude({other})",
        )
    rng = random.Random(NETWORK_RANDOM_SEED + 5)
    for index in range(6):
        network = _net4_text(rng.getrandbits(32), rng.randint(0, 30))
        other = _net4_text(rng.getrandbits(32), 32)
        builder.add(
            group,
            "network_exclude",
            {"version": 4, "text": network, "other": other},
            f"random exclude[{index}] {network} - {other}",
        )
    for network in (
        "192.168.1.0/24",
        "10.0.0.0/8",
        "0.0.0.0/0",
        "192.168.1.0/32",
    ):
        builder.add(
            group,
            "network_reverse",
            {"version": 4, "text": network},
            f"reverse_pointer({network})",
            reference_kind="address_reverse",
            reference_args={
                "version": 4,
                "text": _address_part(network),
            },
        )
    for network in ("192.168.1.0/24", "0.0.0.0/0", "10.0.0.0/8"):
        builder.add(
            group,
            "network_exploded",
            {"version": 4, "text": network},
            f"exploded({network})",
        )
    for text in ("192.168.1.0/24", "0.0.0.0/0"):
        builder.add(
            group,
            "repeat",
            {"subject": "network", "version": 4, "text": text, "count": 20},
            f"repeat IPv4Network({text!r}) x20",
        )


def _add_ipv4_network_classification(builder: _Builder) -> None:
    group = "ipv4_network_classification"
    networks = [
        "0.0.0.0/32",
        "0.0.0.0/8",
        "10.0.0.0/8",
        "100.64.0.0/10",
        "127.0.0.0/8",
        "169.254.0.0/16",
        "172.16.0.0/12",
        "192.0.0.0/24",
        "192.0.0.8/31",
        "192.0.0.9/32",
        "192.0.0.10/32",
        "192.0.2.0/24",
        "192.88.99.0/24",
        "192.168.0.0/15",
        "192.168.1.0/24",
        "224.0.0.0/4",
        "224.0.0.0/3",
        "240.0.0.0/4",
        "255.255.255.255/32",
        "0.0.0.0/0",
    ]
    _add_network_parse_group(
        builder,
        group=group,
        version=4,
        cases=[(text, True, "classification") for text in networks],
    )


def _add_ipv6_network(builder: _Builder) -> None:
    group = "ipv6_network"
    parse_cases = [
        ("::/0", True, "ok"),
        ("::/1", True, "ok"),
        ("8000::/1", True, "ok"),
        ("2001:db8::/32", True, "ok"),
        ("2001:db8:0:0::/64", True, "ok"),
        ("2001:db8::1/128", True, "ok"),
        ("::1/128", True, "ok"),
        ("::/128", True, "ok"),
        ("::/127", True, "ok"),
        ("::1/127", True, "host bits"),
        ("fe80::/10", True, "ok"),
        ("fec0::/10", True, "ok"),
        ("ff00::/8", True, "ok"),
        ("fc00::/7", True, "ok"),
        ("2001:db8::1/64", True, "host bits"),
        ("2001:db8::1/64", False, "masked"),
        ("2001:db8::", True, "bare"),
        ("2001:db8::", False, "bare"),
        ("2001:db8::/ffff:ffff::", True, "mask string invalid"),
        ("2001:db8::/129", True, "prefix out of range"),
        ("2001:db8::/-1", True, "negative prefix"),
        ("2001:db8::/+64", True, "signed prefix"),
        ("2001:db8::/", True, "empty prefix"),
        ("2001:db8:://64", True, "double slash"),
        ("", True, "empty"),
        ("/64", True, "missing address"),
        ("2001:db8::/64/64", True, "extra slash"),
        ("not-a-network", True, "nonsense"),
        ("2001:db8::/064", True, "leading zero prefix"),
        ("2001:db8::g/64", True, "bad hex"),
    ]
    _add_network_parse_group(builder, group=group, version=6, cases=parse_cases)
    for prefix in (0, 1, 7, 8, 16, 32, 48, 64, 96, 126, 127, 128):
        address = 0x20010DB8ABCDEF0123456789ABCDEF01 & _mask6(prefix)
        text = _net6_text(address, prefix)
        builder.add(
            group,
            "network_parse",
            {"version": 6, "text": text, "strict": True},
            f"IPv6 network prefix boundary /{prefix} {text}",
        )
    rng = random.Random(NETWORK_RANDOM_SEED + 10)
    for index in range(20):
        address = rng.getrandbits(128)
        prefix = rng.randint(0, 128)
        text = _net6_text(address, prefix)
        builder.add(
            group,
            "network_parse",
            {"version": 6, "text": text, "strict": True},
            f"random IPv6 network[{index}]={text}",
        )
    typed_cases = [
        ("2001:db8::", 32, True),
        ("2001:db8::", 128, True),
        ("2001:db8::1", 64, True),
        ("2001:db8::1", 64, False),
        ("::", 0, True),
        ("::1", 128, True),
        ("ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff", 128, True),
        ("2001:db8::", -1, True),
        ("2001:db8::", 129, True),
        ("not-an-address", 64, True),
    ]
    for address, prefix, strict in typed_cases:
        builder.add(
            group,
            "network_typed",
            {
                "version": 6,
                "address": address,
                "prefix": prefix,
                "strict": strict,
            },
            f"IPv6Network(IPv6Address({address!r}), {prefix}, {strict})",
        )
    rng = random.Random(NETWORK_RANDOM_SEED + 11)
    for index in range(10):
        address = _fmt6(rng.getrandbits(128))
        prefix = rng.randint(0, 128)
        builder.add(
            group,
            "network_typed",
            {
                "version": 6,
                "address": address,
                "prefix": prefix,
                "strict": False,
            },
            f"random typed IPv6 network[{index}] {address}/{prefix}",
        )
    cmp_pairs = [
        ("2001:db8::/32", "2001:db8::/32"),
        ("2001:db8::/32", "2001:db8::/33"),
        ("2001:db8::/33", "2001:db8::/32"),
        ("2001:db8::/32", "2001:db8:8000::/33"),
        ("2001:db8:8000::/33", "2001:db8::/32"),
        ("::/0", "8000::/1"),
        ("8000::/1", "::/0"),
        ("2001:db8::/64", "2001:db9::/64"),
        ("ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff/128", "::/0"),
    ]
    for a, b in cmp_pairs:
        builder.add(
            group,
            "network_cmp",
            {"version": 6, "a": a, "b": b},
            f"IPv6Network cmp {a} vs {b}",
        )
    rng = random.Random(NETWORK_RANDOM_SEED + 12)
    for index in range(10):
        a = _net6_text(rng.getrandbits(128), rng.randint(0, 128))
        b = _net6_text(rng.getrandbits(128), rng.randint(0, 128))
        builder.add(
            group,
            "network_cmp",
            {"version": 6, "a": a, "b": b},
            f"random IPv6 network cmp[{index}] {a} vs {b}",
        )
    contains_cases = [
        ("2001:db8::/32", "2001:db8::"),
        ("2001:db8::/32", "2001:db8::1"),
        ("2001:db8::/32", "2001:db8:ffff:ffff:ffff:ffff:ffff:ffff"),
        ("2001:db8::/32", "2001:db9::"),
        ("::/0", "ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff"),
        ("::/0", "::"),
        ("::1/128", "::1"),
        ("::1/128", "::"),
        ("2001:db8::/64", "2001:db8::ffff:ffff:ffff:ffff"),
        ("2001:db8::/64", "2001:db8:0:1::"),
    ]
    for network, address in contains_cases:
        builder.add(
            group,
            "network_contains",
            {"version": 6, "network": network, "address": address},
            f"{address} in {network}",
        )
    rng = random.Random(NETWORK_RANDOM_SEED + 13)
    for index in range(10):
        network = _net6_text(rng.getrandbits(128), rng.randint(0, 128))
        address = _fmt6(rng.getrandbits(128))
        builder.add(
            group,
            "network_contains",
            {"version": 6, "network": network, "address": address},
            f"random IPv6 contains[{index}] {address} in {network}",
        )
    relation_pairs = [
        ("2001:db8::/32", "2001:db8::/32"),
        ("2001:db8::/32", "2001:db8::/48"),
        ("2001:db8::/48", "2001:db8::/32"),
        ("2001:db8::/32", "2001:db8:8000::/33"),
        ("2001:db8::/32", "2001:db9::/32"),
        ("::/0", "8000::/1"),
        ("fe80::/10", "fe80::/64"),
        ("2001:db8::/127", "2001:db8::1/128"),
        ("2001:db8::1/128", "2001:db8::2/127"),
        ("ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff/128", "::/0"),
    ]
    for a, b in relation_pairs:
        for relation in ("overlaps", "subnet_of", "supernet_of"):
            builder.add(
                group,
                "network_relation",
                {"version": 6, "a": a, "b": b, "relation": relation},
                f"IPv6Network {a}.{relation}({b})",
            )
    rng = random.Random(NETWORK_RANDOM_SEED + 14)
    for index in range(10):
        a = _net6_text(rng.getrandbits(128), rng.randint(0, 128))
        b = _net6_text(rng.getrandbits(128), rng.randint(0, 128))
        relation = rng.choice(["overlaps", "subnet_of", "supernet_of"])
        builder.add(
            group,
            "network_relation",
            {"version": 6, "a": a, "b": b, "relation": relation},
            f"random IPv6 relation[{index}] {a}.{relation}({b})",
        )
    hosts_cases = [
        ("2001:db8::/126", 8),
        ("2001:db8::/127", 8),
        ("2001:db8::/128", 8),
        ("2001:db8::/64", 3),
        ("::/0", 4),
        ("::/126", 8),
        ("::/127", 8),
        ("::/128", 4),
        ("::1/128", 4),
        ("2001:db8::/125", 8),
    ]
    for network, limit in hosts_cases:
        builder.add(
            group,
            "network_hosts",
            {"version": 6, "text": network, "limit": limit},
            f"IPv6 hosts({network}) limit {limit}",
        )
    subnets_cases: list[tuple[str, int | None, int]] = [
        ("::/0", None, 3),
        ("::/0", 0, 2),
        ("::/0", 64, 2),
        ("::/0", 128, 2),
        ("::/0", 129, 2),
        ("::/0", -1, 2),
        ("2001:db8::/64", None, 3),
        ("2001:db8::/64", 64, 2),
        ("2001:db8::/64", 126, 3),
        ("2001:db8::/64", 127, 3),
        ("2001:db8::/64", 128, 2),
        ("2001:db8::/64", 129, 2),
        ("2001:db8::/64", 0, 2),
        ("::/128", None, 2),
        ("::/128", 24, 2),
        ("::/128", 128, 2),
        ("::/128", 129, 2),
        ("::/127", None, 4),
        ("::/127", 127, 2),
        ("::/127", 128, 4),
        ("::/127", 126, 2),
        ("not-a-network", None, 2),
    ]
    for network, new_prefix, limit in subnets_cases:
        builder.add(
            group,
            "network_subnets",
            {
                "version": 6,
                "text": network,
                "new_prefix": new_prefix,
                "limit": limit,
            },
            f"IPv6 subnets({network}, new_prefix={new_prefix}) limit {limit}",
        )
    supernet_cases: list[tuple[str, int | None]] = [
        ("::/0", None),
        ("::/0", 0),
        ("::/0", 128),
        ("2001:db8::/64", None),
        ("2001:db8::/64", 0),
        ("2001:db8::/64", 1),
        ("2001:db8::/64", 63),
        ("2001:db8::/64", 64),
        ("2001:db8::/64", 128),
        ("2001:db8::/64", -1),
        ("::/128", None),
        ("::/128", 0),
        ("::/128", 127),
        ("::/128", 128),
        ("::/127", None),
        ("not-a-network", None),
    ]
    for network, new_prefix in supernet_cases:
        builder.add(
            group,
            "network_supernet",
            {"version": 6, "text": network, "new_prefix": new_prefix},
            f"IPv6 supernet({network}, new_prefix={new_prefix})",
        )
    exclude_cases = [
        ("2001:db8::/126", "2001:db8::1/128"),
        ("2001:db8::/126", "2001:db8::/127"),
        ("2001:db8::/126", "2001:db8::/126"),
        ("2001:db8::/32", "2001:db8::1/128"),
        ("2001:db8::/32", "2001:db8:8000::/33"),
        ("::/0", "8000::/1"),
        ("::/0", "::/1"),
        ("2001:db8::/32", "2001:db9::/32"),
        ("2001:db8::/32", "not-a-network"),
    ]
    for network, other in exclude_cases:
        builder.add(
            group,
            "network_exclude",
            {"version": 6, "text": network, "other": other},
            f"{network}.address_exclude({other})",
        )
    for network in ("2001:db8::/32", "::/0", "fe80::/10"):
        builder.add(
            group,
            "network_reverse",
            {"version": 6, "text": network},
            f"reverse_pointer({network})",
            reference_kind="address_reverse",
            reference_args={
                "version": 6,
                "text": _address_part(network),
            },
        )
    for network in ("2001:db8::/32", "::/0", "fe80::/10"):
        builder.add(
            group,
            "network_exploded",
            {"version": 6, "text": network},
            f"exploded({network})",
        )
    for text in ("2001:db8::/32", "2001:db8::/64"):
        builder.add(
            group,
            "repeat",
            {"subject": "network", "version": 6, "text": text, "count": 20},
            f"repeat IPv6Network({text!r}) x20",
        )


def _add_ipv6_network_classification(builder: _Builder) -> None:
    group = "ipv6_network_classification"
    networks = [
        "::/0",
        "::/128",
        "::1/128",
        "fe80::/10",
        "fec0::/10",
        "ff00::/8",
        "2000::/3",
        "2001:db8::/32",
        "::ffff:0:0/96",
        "::ffff:8.8.8.0/120",
        "::ffff:192.168.0.0/112",
        "64:ff9b::/96",
        "64:ff9b:1::/48",
        "100::/64",
        "fc00::/7",
        "2002::/16",
        "2001::/23",
        "2001:1::1/128",
        "2001:3::/32",
        "2001:4:112::/48",
        "2001:20::/28",
        "2001:30::/28",
    ]
    _add_network_parse_group(
        builder,
        group=group,
        version=6,
        cases=[(text, True, "classification") for text in networks],
    )


# ---------------------------------------------------------------------------
# Interface cases
# ---------------------------------------------------------------------------


def _add_ipv4_interface(builder: _Builder) -> None:
    group = "ipv4_interface"
    parse_cases = [
        ("192.168.1.10/24", "ok"),
        ("192.168.1.10/32", "ok"),
        ("192.168.1.10/31", "ok"),
        ("192.168.1.10/30", "ok"),
        ("0.0.0.0/0", "ok"),
        ("0.0.0.0/32", "ok"),
        ("0.0.0.0/8", "ok"),
        ("0.0.0.0", "bare unspecified"),
        ("255.255.255.255/32", "ok"),
        ("192.168.1.10", "bare /32"),
        ("192.168.1.10/255.255.255.0", "netmask text"),
        ("192.168.1.10/0.0.0.255", "hostmask text"),
        ("192.168.1.10/0.0.0.0", "zero dotted mask"),
        ("192.168.1.10/255.255.255.255", "all-ones mask"),
        ("10.20.30.40/8", "host bits allowed"),
        ("", "empty"),
        ("not-an-address/24", "bad address"),
        ("192.168.1.10/33", "prefix out of range"),
        ("192.168.1.10/-1", "negative prefix"),
        ("192.168.1.10/+24", "signed prefix"),
        ("192.168.1.10/", "empty prefix"),
        ("192.168.1.10/24/24", "extra slash"),
        ("192.168.1.10/255.255.0.255", "non-contiguous mask"),
    ]
    for text, label in parse_cases:
        builder.add(
            group,
            "interface_parse",
            {"version": 4, "text": text},
            f"IPv4Interface({text!r}) {label}",
        )
    for text in (
        "192.168.1.10/24",
        "0.0.0.0/0",
        "255.255.255.255/32",
        "192.168.1.10",
    ):
        builder.add(
            group,
            "interface_ip",
            {"version": 4, "text": text},
            f"IPv4Interface({text!r}).ip()",
        )
        builder.add(
            group,
            "interface_with",
            {"version": 4, "text": text},
            f"IPv4Interface({text!r}).with_*",
        )
        builder.add(
            group,
            "interface_reverse",
            {"version": 4, "text": text},
            f"IPv4Interface({text!r}).reverse_pointer",
            reference_kind="address_reverse",
            reference_args={"version": 4, "text": _address_part(text)},
        )
    cmp_pairs = [
        ("192.168.1.10/24", "192.168.1.10/24"),
        ("192.168.1.10/24", "192.168.1.10/25"),
        ("192.168.1.10/25", "192.168.1.10/24"),
        ("192.168.1.10/24", "192.168.1.11/24"),
        ("192.168.1.11/24", "192.168.1.10/24"),
        ("192.168.1.10/24", "192.168.1.10/32"),
        ("10.0.0.1/8", "10.0.0.1/16"),
        ("0.0.0.0/0", "255.255.255.255/32"),
    ]
    for a, b in cmp_pairs:
        builder.add(
            group,
            "interface_cmp",
            {"version": 4, "a": a, "b": b},
            f"IPv4Interface cmp {a} vs {b}",
        )
    rng = random.Random(INTERFACE_RANDOM_SEED)
    for index in range(20):
        address = _fmt4(rng.getrandbits(32))
        prefix = rng.randint(0, 32)
        text = f"{address}/{prefix}"
        builder.add(
            group,
            "interface_parse",
            {"version": 4, "text": text},
            f"random IPv4Interface[{index}]={text}",
        )
    builder.add(
        group,
        "repeat",
        {
            "subject": "interface",
            "version": 4,
            "text": "192.168.1.10/24",
            "count": 20,
        },
        "repeat IPv4Interface('192.168.1.10/24') x20",
    )


def _add_ipv6_interface(builder: _Builder) -> None:
    group = "ipv6_interface"
    parse_cases = [
        ("2001:db8::1/64", "ok"),
        ("2001:db8::1/128", "ok"),
        ("2001:db8::/64", "ok"),
        ("::1/128", "ok"),
        ("::/0", "ok"),
        ("::/128", "ok"),
        ("::/127", "ok"),
        ("2001:db8::1", "bare /128"),
        ("::1", "bare /128"),
        ("::ffff:192.0.2.1/96", "mapped"),
        ("2002:c000:0201::1/48", "6to4"),
        ("2001:0000:4136:e378:8000:63bf:3fff:fdd2/32", "teredo"),
        ("2001:DB8::1/64", "uppercase"),
        ("fe80::1/10", "link local"),
        ("fec0::1/10", "site local"),
        ("ff02::1/8", "multicast"),
        ("", "empty"),
        ("not-an-address/64", "bad address"),
        ("2001:db8::1/129", "prefix out of range"),
        ("2001:db8::1/-1", "negative prefix"),
        ("2001:db8::1/+64", "signed prefix"),
        ("2001:db8::1/", "empty prefix"),
        ("2001:db8::1/64/64", "extra slash"),
        ("2001:db8::1/ffff:ffff::", "v6 mask string invalid"),
        ("2001:db8::1/064", "leading zero prefix"),
    ]
    for text, label in parse_cases:
        builder.add(
            group,
            "interface_parse",
            {"version": 6, "text": text},
            f"IPv6Interface({text!r}) {label}",
        )
    for text in (
        "2001:db8::1/64",
        "::1/128",
        "::/0",
        "::ffff:192.0.2.1/96",
    ):
        builder.add(
            group,
            "interface_ip",
            {"version": 6, "text": text},
            f"IPv6Interface({text!r}).ip()",
        )
        builder.add(
            group,
            "interface_with",
            {"version": 6, "text": text},
            f"IPv6Interface({text!r}).with_*",
        )
        builder.add(
            group,
            "interface_reverse",
            {"version": 6, "text": text},
            f"IPv6Interface({text!r}).reverse_pointer",
            reference_kind="address_reverse",
            reference_args={"version": 6, "text": _address_part(text)},
        )
    cmp_pairs = [
        ("2001:db8::1/64", "2001:db8::1/64"),
        ("2001:db8::1/64", "2001:db8::1/65"),
        ("2001:db8::1/65", "2001:db8::1/64"),
        ("2001:db8::1/64", "2001:db8::2/64"),
        ("2001:db8::2/64", "2001:db8::1/64"),
        ("::1/128", "::1/127"),
        ("::/0", "ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff/128"),
        ("2001:db8::1/64", "2001:db9::1/64"),
    ]
    for a, b in cmp_pairs:
        builder.add(
            group,
            "interface_cmp",
            {"version": 6, "a": a, "b": b},
            f"IPv6Interface cmp {a} vs {b}",
        )
    rng = random.Random(INTERFACE_RANDOM_SEED + 1)
    for index in range(16):
        address = _fmt6(rng.getrandbits(128))
        prefix = rng.randint(0, 128)
        text = f"{address}/{prefix}"
        builder.add(
            group,
            "interface_parse",
            {"version": 6, "text": text},
            f"random IPv6Interface[{index}]={text}",
        )
    builder.add(
        group,
        "repeat",
        {
            "subject": "interface",
            "version": 6,
            "text": "2001:db8::1/64",
            "count": 20,
        },
        "repeat IPv6Interface('2001:db8::1/64') x20",
    )


def _add_scoped_interface(builder: _Builder) -> None:
    group = "scoped_interface"
    parse_texts = [
        "fe80::1%eth0/64",
        "fe80::1%2/64",
        "fe80::%eth0/64",
        "fe80::1%eth0",
        "fe80::1%eth0/128",
        "fe80::1%eth0/0",
        "::1%lo/128",
        "::ffff:192.0.2.1%eth0/96",
        "2001:db8::1%eth 0/64",
        "FE80::1%ETH0/64",
        "fe80::1%eth0/64",
    ]
    for text in parse_texts:
        builder.add(
            group,
            "interface_parse",
            {"version": 6, "text": text},
            f"IPv6Interface({text!r}) scoped",
        )
    for text in ("fe80::1%eth0/64", "fe80::1%2/64", "fe80::%eth0/64"):
        builder.add(
            group,
            "interface_ip",
            {"version": 6, "text": text},
            f"IPv6Interface({text!r}).ip() scoped",
        )
        builder.add(
            group,
            "interface_with",
            {"version": 6, "text": text},
            f"IPv6Interface({text!r}).with_* scoped",
        )
        builder.add(
            group,
            "interface_reverse",
            {"version": 6, "text": text},
            f"IPv6Interface({text!r}).reverse_pointer scoped",
            reference_kind="address_reverse",
            reference_args={
                "version": 6,
                "text": _strip_scope(_address_part(text)),
            },
        )
    cmp_pairs = [
        ("fe80::1%eth0/64", "fe80::1%eth0/64"),
        ("fe80::1%eth0/64", "fe80::1/64"),
        ("fe80::1%eth0/64", "fe80::1%2/64"),
        ("fe80::1%2/64", "fe80::1%eth0/64"),
        ("fe80::1%eth0/64", "fe80::1%eth0/65"),
        ("fe80::%eth0/64", "fe80::/64"),
    ]
    for a, b in cmp_pairs:
        builder.add(
            group,
            "interface_cmp",
            {"version": 6, "a": a, "b": b},
            f"IPv6Interface cmp {a} vs {b} scoped",
        )
    for text in (
        "fe80::1%",
        "fe80::1%eth0%1",
        "fe80::1%eth0/64/64",
        "fe80::1%eth0/129",
    ):
        builder.add(
            group,
            "interface_parse",
            {"version": 6, "text": text},
            f"IPv6Interface({text!r}) invalid scope",
        )


# ---------------------------------------------------------------------------
# Scoped network cases (documented scope-dropping clarification)
# ---------------------------------------------------------------------------


def _add_scoped_network(builder: _Builder) -> None:
    group = "scoped_network"
    parse_cases = [
        ("fe80::%eth0/64", True),
        ("2001:db8::%eth0/64", True),
        ("::1%lo/128", True),
        ("fe80::%2/64", True),
        ("::%eth0/0", True),
        ("fe80::1%eth0/64", False),
        ("2001:db8::1%eth0/64", False),
    ]
    for text, strict in parse_cases:
        builder.add(
            group,
            "network_parse",
            {"version": 6, "text": text, "strict": strict},
            f"scoped IPv6Network({text!r}, strict={strict})",
            reference_args={
                "version": 6,
                "text": _strip_scope(text),
                "strict": strict,
            },
            metadata={"scoped_network": True},
        )
    for text, strict in (
        ("fe80::1%eth0/64", True),
        ("2001:db8::1%eth0/64", True),
    ):
        builder.add(
            group,
            "network_parse",
            {"version": 6, "text": text, "strict": strict},
            f"scoped IPv6Network({text!r}, strict={strict}) host bits",
        )
    typed_cases = [
        ("fe80::%eth0", 64, False),
        ("fe80::%eth0", 64, True),
        ("2001:db8::%eth0", 64, False),
    ]
    for address, prefix, strict in typed_cases:
        builder.add(
            group,
            "network_typed",
            {
                "version": 6,
                "address": address,
                "prefix": prefix,
                "strict": strict,
            },
            f"scoped typed IPv6Network({address!r}, {prefix}, {strict})",
            reference_args={
                "version": 6,
                "address": _strip_scope(address),
                "prefix": prefix,
                "strict": strict,
            },
            metadata={"scoped_network": True},
        )
    for text, strict in (("fe80::%eth0/64", True), ("2001:db8::%eth0/64", False)):
        builder.add(
            group,
            "factory_network",
            {"text": text, "strict": strict},
            f"ip_network({text!r}, strict={strict}) scoped",
            reference_args={"text": _strip_scope(text), "strict": strict},
            metadata={"scoped_network": True},
        )
    for text in ("fe80::%eth0/64", "2001:db8::%eth0/64"):
        builder.add(
            group,
            "network_exploded",
            {"version": 6, "text": text},
            f"scoped IPv6Network({text!r}).exploded()",
            reference_args={"version": 6, "text": _strip_scope(text)},
            metadata={"scoped_network": True},
        )
    cmp_pairs = [
        ("fe80::%eth0/64", "fe80::/64"),
        ("fe80::%eth0/64", "fe80::%2/64"),
    ]
    for a, b in cmp_pairs:
        builder.add(
            group,
            "network_cmp",
            {"version": 6, "a": a, "b": b},
            f"scoped IPv6Network cmp {a} vs {b}",
            reference_args={
                "version": 6,
                "a": _strip_scope(a),
                "b": _strip_scope(b),
            },
            metadata={"scoped_network": True},
        )
    builder.add(
        group,
        "network_subnets",
        {
            "version": 6,
            "text": "fe80::%eth0/64",
            "new_prefix": 65,
            "limit": 2,
        },
        "scoped IPv6Network subnets(65)",
        reference_args={
            "version": 6,
            "text": "fe80::/64",
            "new_prefix": 65,
            "limit": 2,
        },
        metadata={"scoped_network": True},
    )
    builder.add(
        group,
        "network_hosts",
        {"version": 6, "text": "fe80::%eth0/64", "limit": 3},
        "scoped IPv6Network hosts(limit=3)",
        reference_args={"version": 6, "text": "fe80::/64", "limit": 3},
        metadata={"scoped_network": True},
    )
    builder.add(
        group,
        "network_supernet",
        {"version": 6, "text": "fe80::%eth0/64", "new_prefix": None},
        "scoped IPv6Network supernet()",
        reference_args={
            "version": 6,
            "text": "fe80::/64",
            "new_prefix": None,
        },
        metadata={"scoped_network": True},
    )
    builder.add(
        group,
        "network_relation",
        {
            "version": 6,
            "a": "fe80::%eth0/64",
            "b": "fe80::/64",
            "relation": "subnet_of",
        },
        "scoped IPv6Network subtype relation",
        reference_args={
            "version": 6,
            "a": "fe80::/64",
            "b": "fe80::/64",
            "relation": "subnet_of",
        },
        metadata={"scoped_network": True},
    )
    builder.add(
        group,
        "network_reverse",
        {"version": 6, "text": "fe80::%eth0/64"},
        "scoped IPv6Network reverse_pointer",
        reference_kind="address_reverse",
        reference_args={"version": 6, "text": "fe80::"},
        metadata={"scoped_network": True},
    )


# ---------------------------------------------------------------------------
# Utilities and factories
# ---------------------------------------------------------------------------


def _add_summarize(builder: _Builder) -> None:
    group = "summarize"
    v4_ranges = [
        ("0.0.0.0", "0.0.0.0"),
        ("0.0.0.0", "0.0.0.255"),
        ("0.0.0.0", "255.255.255.255"),
        ("192.168.1.5", "192.168.1.10"),
        ("192.168.1.0", "192.168.1.255"),
        ("192.168.1.10", "192.168.1.5"),
        ("10.0.0.1", "10.0.0.1"),
        ("10.0.0.1", "10.0.0.2"),
        ("10.0.0.0", "10.0.0.255"),
        ("10.0.0.0", "10.0.1.255"),
        ("255.255.255.254", "255.255.255.255"),
        ("128.0.0.0", "255.255.255.255"),
        ("not-an-address", "10.0.0.1"),
    ]
    for first, last in v4_ranges:
        builder.add(
            group,
            "summarize",
            {"version": 4, "first": first, "last": last},
            f"summarize IPv4 {first}..{last}",
        )
    v6_ranges = [
        ("::", "::"),
        ("::", "::1"),
        ("::", "::ffff:ffff:ffff:ffff"),
        ("::", "ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff"),
        ("2001:db8::", "2001:db8::ff"),
        ("2001:db8::1", "2001:db8::10"),
        ("2001:db8::", "2001:db8::ffff"),
        ("ffff:ffff:ffff:ffff:ffff:ffff:ffff:fffe", "ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff"),
        ("ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff", "ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff"),
        ("2001:db8::10", "2001:db8::1"),
        ("not-an-address", "2001:db8::1"),
    ]
    for first, last in v6_ranges:
        builder.add(
            group,
            "summarize",
            {"version": 6, "first": first, "last": last},
            f"summarize IPv6 {first}..{last}",
        )
    rng = random.Random(UTILITY_RANDOM_SEED)
    for index in range(10):
        first_value = rng.getrandbits(32)
        last_value = first_value + rng.randint(0, 65535)
        if last_value > 0xFFFFFFFF:
            last_value = 0xFFFFFFFF
        first = _fmt4(first_value)
        last = _fmt4(last_value)
        builder.add(
            group,
            "summarize",
            {"version": 4, "first": first, "last": last},
            f"random summarize[{index}] {first}..{last}",
        )
    for index in range(8):
        first_value = rng.getrandbits(128)
        last_value = first_value + rng.randint(0, 65535)
        if last_value > (1 << 128) - 1:
            last_value = (1 << 128) - 1
        first = _fmt6(first_value)
        last = _fmt6(last_value)
        builder.add(
            group,
            "summarize",
            {"version": 6, "first": first, "last": last},
            f"random summarize[{index}] {first}..{last}",
        )


def _add_collapse(builder: _Builder) -> None:
    group = "collapse"
    v4_lists = [
        [],
        ["192.168.1.0/24"],
        ["192.0.2.128/25", "192.0.2.0/25"],
        ["192.0.2.128/25", "192.0.2.0/25", "10.0.0.0/8"],
        ["10.0.0.0/8", "10.1.0.0/16", "10.0.0.0/8", "192.168.0.0/24", "192.168.1.0/24"],
        ["192.168.0.0/24", "192.168.1.0/24", "192.168.2.0/24", "192.168.3.0/24"],
        ["192.168.0.0/24", "192.168.2.0/24"],
        ["10.0.0.0/8", "11.0.0.0/8"],
        ["0.0.0.0/1", "128.0.0.0/1"],
        ["10.0.0.0/24", "10.0.0.0/25", "10.0.0.128/25"],
        ["10.0.0.0/8", "10.1.0.0/16"],
        ["255.255.255.255/32"],
        ["192.168.1.10/24"],
        ["not-a-network"],
        ["10.0.0.0/8", "10.0.0.0/8", "10.0.0.0/8"],
        ["192.0.2.0/25", "192.0.2.128/25", "192.0.3.0/24"],
    ]
    for networks in v4_lists:
        builder.add(
            group,
            "collapse",
            {"version": 4, "networks": networks},
            f"collapse IPv4 {networks!r}",
        )
    v6_lists = [
        [],
        ["2001:db8::/32"],
        ["2001:db8::/33", "2001:db8:8000::/33"],
        ["2001:db8::/33", "2001:db8:8000::/33", "2001:db9::/32"],
        ["2001:db8::/32", "2001:db8::/48"],
        ["::/1", "8000::/1"],
        ["2001:db8::/126", "2001:db8::4/126", "2001:db8::8/126", "2001:db8::c/126"],
        ["2001:db8::/126", "2001:db8::8/126"],
        ["fe80::1/64"],
        ["not-a-network"],
        ["2001:db8::/32", "2001:db8::/32"],
    ]
    for networks in v6_lists:
        builder.add(
            group,
            "collapse",
            {"version": 6, "networks": networks},
            f"collapse IPv6 {networks!r}",
        )
    rng = random.Random(UTILITY_RANDOM_SEED + 1)
    for index in range(8):
        base = rng.getrandbits(32) & 0xFFFF0000
        networks = [_net4_text(base + offset, 24) for offset in (0, 256, 512, 1024)]
        rng.shuffle(networks)
        builder.add(
            group,
            "collapse",
            {"version": 4, "networks": networks},
            f"random collapse IPv4[{index}]",
        )
    for index in range(6):
        base = rng.getrandbits(128) & ~0xFFFF
        networks = [_net6_text(base + offset, 112) for offset in (0, 0x100, 0x200, 0x400)]
        rng.shuffle(networks)
        builder.add(
            group,
            "collapse",
            {"version": 6, "networks": networks},
            f"random collapse IPv6[{index}]",
        )


def _add_factories(builder: _Builder) -> None:
    group = "factories"
    address_texts = [
        "192.168.1.10",
        "0.0.0.0",
        "255.255.255.255",
        "::1",
        "2001:db8::1",
        "fe80::1%eth0",
        "::ffff:192.0.2.1",
        "not-an-address",
        "",
        "fe80::1%",
        "2001:db8::1%eth0%1",
        "1.2.3.4/24",
    ]
    for text in address_texts:
        builder.add(
            group,
            "factory_address",
            {"text": text},
            f"ip_address({text!r})",
        )
    network_texts: list[tuple[str, bool]] = [
        ("192.168.1.0/24", True),
        ("192.168.1.10/24", True),
        ("192.168.1.10/24", False),
        ("2001:db8::/32", True),
        ("2001:db8::1/64", True),
        ("2001:db8::1/64", False),
        ("192.168.1.0/33", True),
        ("192.168.1.0/33", False),
        ("2001:db8::/129", True),
        ("2001:db8::/ffff:ffff::", True),
        ("10.0.0.10/255.255.255.0", False),
        ("", True),
        ("not-a-network", True),
        ("fe80::1%eth0/64", True),
        ("12345::/64", True),
    ]
    for text, strict in network_texts:
        builder.add(
            group,
            "factory_network",
            {"text": text, "strict": strict},
            f"ip_network({text!r}, strict={strict})",
        )
    interface_texts = [
        "192.168.1.10/24",
        "192.168.1.10",
        "0.0.0.0",
        "0.0.0.0/32",
        "127.0.0.1/24",
        "192.168.1.10/255.255.255.0",
        "2001:db8::1/64",
        "2001:db8::1",
        "fe80::1%eth0/64",
        "fe80::1%eth0",
        "::ffff:192.0.2.1/96",
        "192.168.1.10/33",
        "2001:db8::/ffff:ffff::",
        "",
        "not-an-interface",
        "fe80::1%/64",
        "192.168.1.10/24/24",
    ]
    for text in interface_texts:
        builder.add(
            group,
            "factory_interface",
            {"text": text},
            f"ip_interface({text!r})",
        )
    rng = random.Random(UTILITY_RANDOM_SEED + 2)
    for index in range(8):
        text = _fmt4(rng.getrandbits(32))
        builder.add(
            group,
            "factory_address",
            {"text": text},
            f"random ip_address[{index}]={text}",
        )
    for index in range(6):
        text = _net6_text(rng.getrandbits(128), rng.randint(0, 128))
        builder.add(
            group,
            "factory_network",
            {"text": text, "strict": True},
            f"random ip_network[{index}]={text}",
        )
        interface_text = f"{_fmt6(rng.getrandbits(128))}/{rng.randint(0, 128)}"
        builder.add(
            group,
            "factory_interface",
            {"text": interface_text},
            f"random ip_interface[{index}]={interface_text}",
        )


def _add_tagged(builder: _Builder) -> None:
    group = "tagged"
    address_pairs = [
        ("1.2.3.4", "1.2.3.4"),
        ("1.2.3.4", "5.6.7.8"),
        ("5.6.7.8", "1.2.3.4"),
        ("1.2.3.4", "::1"),
        ("::1", "1.2.3.4"),
        ("::1", "2001:db8::1"),
        ("2001:db8::1", "::1"),
        ("10.0.0.1", "192.168.1.1"),
        ("fe80::1", "fe80::1%eth0"),
        ("fe80::1%eth0", "fe80::1"),
        ("fe80::1%eth0", "fe80::1%2"),
        ("fe80::1%2", "fe80::1%eth0"),
    ]
    for a, b in address_pairs:
        builder.add(
            group,
            "tagged_cmp",
            {"subject": "address", "a": a, "b": b},
            f"IPAddress cmp {a} vs {b}",
        )
    network_pairs = [
        ("10.0.0.0/8", "10.0.0.0/8"),
        ("10.0.0.0/8", "10.0.0.0/16"),
        ("10.0.0.0/8", "192.168.0.0/16"),
        ("1.2.3.4/32", "10.0.0.0/8"),
        ("2001:db8::/32", "2001:db8::/64"),
        ("2001:db8::/64", "2001:db8::/32"),
        ("10.0.0.0/8", "2001:db8::/32"),
        ("2001:db8::/32", "10.0.0.0/8"),
    ]
    for a, b in network_pairs:
        builder.add(
            group,
            "tagged_cmp",
            {"subject": "network", "a": a, "b": b},
            f"IPNetwork cmp {a} vs {b}",
        )
    interface_pairs = [
        ("192.168.1.10/24", "192.168.1.10/24"),
        ("192.168.1.10/24", "192.168.1.10/25"),
        ("192.168.1.10/24", "192.168.1.11/24"),
        ("1.2.3.4/32", "10.0.0.1/8"),
        ("2001:db8::1/64", "2001:db8::1/65"),
        ("2001:db8::1/64", "2001:db8::2/64"),
        ("10.0.0.1/8", "2001:db8::1/64"),
        ("2001:db8::1/64", "10.0.0.1/8"),
    ]
    for a, b in interface_pairs:
        builder.add(
            group,
            "tagged_cmp",
            {"subject": "interface", "a": a, "b": b},
            f"IPInterface cmp {a} vs {b}",
        )
    as_cases = [
        ("address", "1.2.3.4"),
        ("address", "2001:db8::1"),
        ("address", "fe80::1%eth0"),
        ("address", "not-an-address"),
        ("network", "192.168.1.0/24"),
        ("network", "2001:db8::/32"),
        ("network", "not-a-network"),
        ("interface", "192.168.1.10/24"),
        ("interface", "2001:db8::1/64"),
        ("interface", "fe80::1%eth0/64"),
        ("interface", "not-an-interface"),
    ]
    for subject, text in as_cases:
        builder.add(
            group,
            "tagged_as",
            {"subject": subject, "text": text},
            f"tagged {subject} {text!r} as_ipv4/as_ipv6",
        )


def _add_scoped_address(builder: _Builder) -> None:
    group = "scoped_address"
    addresses = [
        "fe80::1%eth0",
        "fe80::1%2",
        "fe80::1%eth 0",
        "fe80::%eth0",
        "::1%lo",
        "::%eth0",
        "2001:db8::1%eth0",
        "FE80::1%ETH0",
        "::ffff:192.0.2.1%zone1",
        "fe80:0:0:0:0:0:0:1%eth0",
        "fe80::1%eth0-1",
        "fe80::1%eth0.1",
    ]
    for text in addresses:
        builder.add(
            group,
            "address_parse",
            {"version": 6, "text": text},
            f"scoped IPv6Address({text!r}) parse",
        )
    for text in (
        "fe80::1%eth0",
        "fe80::1%2",
        "::1%lo",
        "2001:db8::1%eth0",
        "::%eth0",
    ):
        stripped = _strip_scope(text)
        builder.add(
            group,
            "address_exploded",
            {"version": 6, "text": text},
            f"scoped IPv6Address({text!r}).exploded()",
            reference_args={"version": 6, "text": stripped},
        )
        builder.add(
            group,
            "address_reverse",
            {"version": 6, "text": text},
            f"scoped IPv6Address({text!r}).reverse_pointer()",
            reference_args={"version": 6, "text": stripped},
        )
    for text in (
        "::ffff:192.0.2.1%eth0",
        "2002:c000:0201::%eth0",
        "fe80::1%eth0",
    ):
        builder.add(
            group,
            "address_embedded",
            {"text": text},
            f"scoped IPv6Address({text!r}) embedded accessors",
        )
    pairs = [
        ("fe80::1%eth0", "fe80::1%eth0"),
        ("fe80::1%eth0", "fe80::1"),
        ("fe80::1", "fe80::1%eth0"),
        ("fe80::1%eth0", "fe80::1%2"),
        ("fe80::1%2", "fe80::1%eth0"),
        ("fe80::1%eth0", "fe80::1%eth0.1"),
        ("2001:db8::1%eth0", "2001:db8::1%2"),
    ]
    for a, b in pairs:
        builder.add(
            group,
            "address_cmp",
            {"version": 6, "a": a, "b": b},
            f"scoped IPv6Address cmp {a} vs {b}",
        )
    for text in (
        "fe80::1%",
        "fe80::1%%",
        "fe80::1%eth0%1",
        "fe80::1%eth0/64",
    ):
        builder.add(
            group,
            "address_parse",
            {"version": 6, "text": text},
            f"scoped IPv6Address({text!r}) invalid scope",
        )
    builder.add(
        group,
        "repeat",
        {
            "subject": "address",
            "version": 6,
            "text": "fe80::1%eth0",
            "count": 20,
        },
        "repeat scoped IPv6Address('fe80::1%eth0') x20",
    )
    rng = random.Random(SCOPE_RANDOM_SEED)
    scopes = ["eth0", "2", "lo", "eth 0", "eth0.1", "1"]
    for index in range(12):
        value = rng.getrandbits(128)
        scope = scopes[index % len(scopes)]
        unscoped = _fmt6(value)
        scoped = f"{unscoped}%{scope}"
        builder.add(
            group,
            "address_parse",
            {"version": 6, "text": scoped},
            f"random scoped IPv6Address[{index}]={scoped}",
        )
        builder.add(
            group,
            "address_cmp",
            {"version": 6, "a": unscoped, "b": scoped},
            f"random scoped cmp[{index}] {unscoped} vs {scoped}",
        )
        builder.add(
            group,
            "address_cmp",
            {"version": 6, "a": scoped, "b": unscoped},
            f"random scoped cmp[{index}] reversed {scoped} vs {unscoped}",
        )


def _add_exhaustive(builder: _Builder) -> None:
    group = "exhaustive"
    for octet in range(256):
        text = f"192.0.0.{octet}"
        builder.add(
            group,
            "address_parse",
            {"version": 4, "text": text},
            f"exhaustive IPv4 classification 192.0.0.{octet}",
        )


def _add_typed_deviations(builder: _Builder) -> None:
    group = "typed_deviations"
    builder.add(
        group,
        "collapse_mixed",
        {"version": 4, "networks": ["10.0.0.0/8", "2001:db8::/32"]},
        "collapse_addresses mixed IPv4+IPv6 (typed deviation)",
        unsupported={
            "cpython_error_type": "TypeError",
            "reason": (
                "collapse_addresses overloads require homogeneous "
                "List[IPv4Network] or List[IPv6Network]; mixed families are a "
                "compile-time rejection in typed Mojo"
            ),
            "doc": "docs/ERROR_MODEL.md §4.6",
        },
    )
    builder.add(
        group,
        "summarize_mixed",
        {"version": 4, "first": "0.0.0.0", "last": "::1"},
        "summarize_address_range mixed IPv4/IPv6 (typed deviation)",
        unsupported={
            "cpython_error_type": "TypeError",
            "reason": (
                "summarize_address_range requires both bounds to share a "
                "concrete family at compile time"
            ),
            "doc": "docs/ERROR_MODEL.md §4.6",
        },
    )
    for subject, a, b in (
        ("address", "1.2.3.4", "::1"),
        ("address", "::1", "1.2.3.4"),
        ("network", "192.168.1.0/24", "2001:db8::/32"),
        ("network", "2001:db8::/32", "192.168.1.0/24"),
        ("interface", "192.168.1.10/24", "2001:db8::1/64"),
        ("interface", "2001:db8::1/64", "192.168.1.10/24"),
    ):
        builder.add(
            group,
            "cross_family_cmp",
            {"subject": subject, "a": a, "b": b},
            f"cross-family {subject} ordering {a} vs {b} (typed deviation)",
            unsupported={
                "cpython_error_type": "TypeError",
                "reason": (
                    "cross-family concrete ordering raises TypeError in "
                    "CPython; typed Mojo cannot express the comparison and "
                    "tagged wrappers order family-first"
                ),
                "doc": "docs/API_SCOPE.md §5 row 7, docs/ERROR_MODEL.md §4.6",
            },
        )


def _add_errors(builder: _Builder) -> None:
    group = "errors"
    cases: list[tuple[str, dict[str, Any], str]] = [
        ("address_parse", {"version": 4, "text": "01.2.3.4"}, "IPv4 leading zero"),
        ("address_parse", {"version": 4, "text": "1.2.3"}, "IPv4 few octets"),
        ("address_parse", {"version": 4, "text": "1.2.3.4.5"}, "IPv4 extra octet"),
        ("address_parse", {"version": 4, "text": "256.1.1.1"}, "IPv4 octet range"),
        ("address_parse", {"version": 4, "text": "1.2.3.4/24"}, "IPv4 slash"),
        ("address_parse", {"version": 6, "text": "1::2::3"}, "IPv6 double ::"),
        ("address_parse", {"version": 6, "text": "1:2:3:4:5:6:7"}, "IPv6 too few"),
        ("address_parse", {"version": 6, "text": "1:2:3:4:5:6:7:8:9"}, "IPv6 too many"),
        ("address_parse", {"version": 6, "text": "2001:db8::g"}, "IPv6 hex"),
        ("address_parse", {"version": 6, "text": "fe80::1%"}, "IPv6 empty scope"),
        ("address_parse", {"version": 6, "text": "fe80::1%eth0%1"}, "IPv6 double scope"),
        ("address_parse", {"version": 6, "text": "2001:db8::/64"}, "IPv6 slash"),
        ("address_packed", {"version": 4, "packed_hex": "010203"}, "IPv4 packed length 3"),
        ("address_packed", {"version": 4, "packed_hex": "0102030405"}, "IPv4 packed length 5"),
        ("address_packed", {"version": 6, "packed_hex": "00" * 15}, "IPv6 packed length 15"),
        ("address_packed", {"version": 6, "packed_hex": "00" * 17}, "IPv6 packed length 17"),
        ("network_parse", {"version": 4, "text": "192.168.1.10/24", "strict": True}, "host bits"),
        (
            "network_parse",
            {"version": 4, "text": "10.0.0.0/33", "strict": True},
            "IPv4 prefix range",
        ),
        (
            "network_parse",
            {"version": 4, "text": "10.0.0.0/255.0.255.0", "strict": True},
            "non-contiguous mask",
        ),
        ("network_parse", {"version": 4, "text": "10.0.0.0//24", "strict": True}, "double slash"),
        (
            "network_parse",
            {"version": 6, "text": "2001:db8::1/64", "strict": True},
            "IPv6 host bits",
        ),
        (
            "network_parse",
            {"version": 6, "text": "2001:db8::/129", "strict": True},
            "IPv6 prefix range",
        ),
        (
            "network_parse",
            {"version": 6, "text": "2001:db8::/ffff:ffff::", "strict": True},
            "IPv6 mask string",
        ),
        (
            "network_typed",
            {"version": 4, "address": "10.0.0.0", "prefix": 33, "strict": True},
            "typed prefix range",
        ),
        (
            "network_typed",
            {"version": 4, "address": "10.0.0.1", "prefix": 24, "strict": True},
            "typed host bits",
        ),
        (
            "network_typed",
            {"version": 6, "address": "2001:db8::", "prefix": -1, "strict": True},
            "typed negative prefix",
        ),
        ("interface_parse", {"version": 4, "text": "192.168.1.10/33"}, "interface prefix range"),
        ("interface_parse", {"version": 4, "text": "192.168.1.10/255.255.0.255"}, "interface mask"),
        ("interface_parse", {"version": 4, "text": ""}, "interface empty"),
        ("interface_parse", {"version": 6, "text": "2001:db8::1/ffff:ffff::"}, "interface v6 mask"),
        ("interface_parse", {"version": 6, "text": "fe80::1%eth0/129"}, "interface scope prefix"),
        ("interface_parse", {"version": 6, "text": "fe80::1%eth0%1/64"}, "interface scope"),
        (
            "network_subnets",
            {"version": 4, "text": "192.168.1.0/24", "new_prefix": 16, "limit": 4},
            "subnets shorter",
        ),
        (
            "network_subnets",
            {"version": 4, "text": "192.168.1.0/24", "new_prefix": 33, "limit": 4},
            "subnets too long",
        ),
        (
            "network_subnets",
            {"version": 6, "text": "2001:db8::/64", "new_prefix": 129, "limit": 4},
            "v6 subnets too long",
        ),
        (
            "network_supernet",
            {"version": 4, "text": "192.168.1.0/24", "new_prefix": 32},
            "supernet longer",
        ),
        (
            "network_supernet",
            {"version": 4, "text": "192.168.1.0/24", "new_prefix": -1},
            "supernet negative",
        ),
        (
            "network_supernet",
            {"version": 6, "text": "2001:db8::/64", "new_prefix": 128},
            "v6 supernet longer",
        ),
        (
            "network_exclude",
            {"version": 4, "text": "192.168.1.0/24", "other": "10.0.0.0/8"},
            "exclude not contained",
        ),
        (
            "network_exclude",
            {"version": 6, "text": "2001:db8::/32", "other": "2001:db9::/32"},
            "v6 exclude not contained",
        ),
        (
            "network_exclude",
            {"version": 4, "text": "192.168.1.0/24", "other": "not-a-network"},
            "exclude bad target",
        ),
        (
            "summarize",
            {"version": 4, "first": "192.168.1.10", "last": "192.168.1.5"},
            "summarize reversed",
        ),
        (
            "summarize",
            {"version": 6, "first": "2001:db8::10", "last": "2001:db8::1"},
            "v6 summarize reversed",
        ),
        (
            "summarize",
            {"version": 4, "first": "not-an-address", "last": "10.0.0.1"},
            "summarize bad bound",
        ),
        ("collapse", {"version": 4, "networks": ["192.168.1.10/24"]}, "collapse host bits"),
        ("collapse", {"version": 6, "networks": ["2001:db8::/129"]}, "collapse bad prefix"),
        ("factory_address", {"text": "not-an-address"}, "factory address"),
        ("factory_address", {"text": "fe80::1%"}, "factory scoped address"),
        ("factory_network", {"text": "192.168.1.0/33", "strict": True}, "factory network prefix"),
        (
            "factory_network",
            {"text": "192.168.1.10/24", "strict": True},
            "factory network host bits",
        ),
        ("factory_network", {"text": "not-a-network", "strict": False}, "factory network nonsense"),
        ("factory_interface", {"text": "192.168.1.10/33"}, "factory interface prefix"),
        ("factory_interface", {"text": "fe80::1%", "strict": False}, "factory interface scope"),
        (
            "repeat",
            {"subject": "address", "version": 4, "text": "not-an-address", "count": 2},
            "repeat invalid",
        ),
    ]
    for kind, args, label in cases:
        # ``factory_interface`` does not take a ``strict`` key; drop it.
        if kind == "factory_interface":
            args = {key: value for key, value in args.items() if key != "strict"}
        builder.add(group, kind, args, f"error case: {label}")


def build_cases() -> list[Case]:
    builder = _Builder()
    _add_ipv4_parse(builder)
    _add_ipv4_convert(builder)
    _add_ipv4_classification(builder)
    _add_ipv4_cmp(builder)
    _add_ipv6_parse(builder)
    _add_ipv6_convert(builder)
    _add_ipv6_classification(builder)
    _add_ipv6_cmp(builder)
    _add_ipv4_network(builder)
    _add_ipv4_network_classification(builder)
    _add_ipv6_network(builder)
    _add_ipv6_network_classification(builder)
    _add_ipv4_interface(builder)
    _add_ipv6_interface(builder)
    _add_scoped_address(builder)
    _add_scoped_interface(builder)
    _add_scoped_network(builder)
    _add_exhaustive(builder)
    _add_summarize(builder)
    _add_collapse(builder)
    _add_factories(builder)
    _add_tagged(builder)
    _add_typed_deviations(builder)
    _add_errors(builder)
    return builder.cases
