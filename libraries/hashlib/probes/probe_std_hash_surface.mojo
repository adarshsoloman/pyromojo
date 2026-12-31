"""Probe the pinned stdlib's hash surface (non-cryptographic hash only)."""

from std.hash import hash as std_hash


def main():
    var number_hash = std_hash(123)
    var string_hash = std_hash(String("abc"))
    print(
        "std_hash_callable:",
        True,
        "number_hash_nonzero:",
        number_hash != 0,
        "string_hash_nonzero:",
        string_hash != 0,
    )
