"""Probe dynamic libcrypto loading and symbol resolution through std.ffi.

The path is the host Linux x86-64 OpenSSL 3 runtime library; this is a
feasibility probe, not a portable production loading policy.
"""

from std.ffi import OwnedDLHandle


def main() raises:
    var handle = OwnedDLHandle("/lib/x86_64-linux-gnu/libcrypto.so.3")
    var version_num = handle.get_function[UInt64]("OpenSSL_version_num")()
    var sha256_ptr = handle.get_function[UInt64]("EVP_sha256")()
    var ctx_new_ptr = handle.get_function[UInt64]("EVP_MD_CTX_new")()
    print(
        "dlopen_ok:",
        True,
        "version_num_nonzero:",
        version_num != 0,
        "evp_sha256_nonnull:",
        sha256_ptr != 0,
        "evp_md_ctx_new_nonnull:",
        ctx_new_ptr != 0,
    )
