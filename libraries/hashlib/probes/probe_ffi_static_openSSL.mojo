"""Probe static linking against libcrypto via -Xlinker -lcrypto.

Build with:
    .pixi/envs/default/bin/mojo build \
        libraries/hashlib/probes/probe_ffi_static_openSSL.mojo \
        -Xlinker -lcrypto -o /tmp/probe_ffi_static_openSSL
"""

from std.ffi import external_call


def main():
    var version_num = external_call["OpenSSL_version_num", UInt64]()
    var sha256_ptr = external_call["EVP_sha256", UInt64]()
    var ctx_new_ptr = external_call["EVP_MD_CTX_new", UInt64]()
    print(
        "linked_crypto:",
        True,
        "version_num_nonzero:",
        version_num != 0,
        "evp_sha256_nonnull:",
        sha256_ptr != 0,
        "evp_md_ctx_new_nonnull:",
        ctx_new_ptr != 0,
    )
