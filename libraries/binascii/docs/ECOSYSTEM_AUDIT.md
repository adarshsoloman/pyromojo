# Ecosystem and duplication audit — `binascii` Phase 1

This audit records the search for existing Mojo/PyroMojo implementations that
overlap the planned `binascii` port, so the project does not duplicate or
accidentally depend on third-party code. Searches were performed on 2026-12-29
from this checkout. No third-party code was copied, imported, or added as a
dependency.

## 1. Search scope and method

1. **Local PyroMojo inspection**
   - Listed `libraries/*/mojo` and grepped `.mojo` sources for `a2b_`, `b2a_`,
     `crc32`, `crc_hqx`, `hexlify`, `unhexlify`, `uuencode`, `qprint`,
     `quoted`, `base64`, `hex`.
   - Inspected `libraries/base64/` (the closest existing library) and
     `libraries/re/`, `libraries/struct/` conventions.
   - Inspected root `THIRD_PARTY_NOTICES.md` and root license policy.
2. **Pinned Mojo stdlib capability probes**
   - Live compile/run probes for `std.base64`, `std.bit`, `std.memory`,
     `std.sys.info`.
   - Live compile diagnostics for `std.hash` names and `std.hex`:
     - `from std.hash import crc32` → error: `package 'hash' does not contain
       'crc32'`.
     - `from std.hash import crc_hqx` → error: `package 'hash' does not contain
       'crc_hqx'`.
     - `from std.hex import hexlify` → error: `unable to locate module 'hex'`.
     - `import std.hash` alone compiles, so a `std.hash` package exists, but no
       CRC-32/CRC-HQX API was found under these names.
3. **GitHub public repository/code search** via the authenticated `gh` CLI:
   - Repository searches: `mojo binascii language:Mojo`,
     `mojo crc32 language:Mojo`, `mojo crc language:Mojo`,
     `mojo hex encode language:Mojo`, `mojo base64 language:Mojo`,
     `mojo uuencode language:Mojo`, `mojo quoted-printable language:Mojo`.
   - Code searches: `mojo crc32 language:Mojo`,
     `mojo crc_hqx`, `mojo hexlify`, `mojo binascii`,
     `mojo quoted printable`, `mojo uuencode`,
     `mojo crc-ccitt language:Mojo`.
   - Results were inspected at metadata/README level; no source was copied.
4. **Limitations**
   - These searches establish what was visible to public GitHub search on
     2026-12-29, not universal absence.
   - GitHub code/repository search coverage is not exhaustive; rate limits and
     index coverage can hide projects.
   - Community compatibility with the pinned Mojo 1.2.0 build was not compiled
     or verified for every external project; they are not dependencies anyway.

## 2. Findings

| Project / module | Functionality | Overlap with `binascii` port | License / maintenance snapshot | Decision |
|---|---|---|---|---|
| [magmalake/hashes.mojo](https://github.com/magmalake/hashes.mojo) | Pure Mojo CRC-32 (IEEE/zlib-compatible), MurmurHash3 x86-32, XXH64; `crc32(data, seed)` and `Crc32` incremental form | CRC-32 only; no `crc_hqx`, hex, Base64, UU, or QP | Apache-2.0; repo created 2026-08-29, updated 2026-11-08, 0 stars at search; `pixi.toml` v0.2.5 uses `pixi-build-mojo`; pinned Mojo 1.2.0 compatibility not verified | Do not copy/depend; independent CRC implementation from polynomial and oracle vectors. |
| [mzaks/mojo-fast-base64](https://github.com/mzaks/mojo-fast-base64) | Fast Base64 encode adaptation of fastbase64/chromium algorithm | Base64 encode overlap only; no binascii low-level strict/permissive decode, no other codecs | BSD-2-Clause; created 2024-01-14, updated 2025-05-31, 10 stars | Do not copy/depend; API/algorithm/era differ; independent implementation. |
| [atsentia/mojo-base64](https://github.com/atsentia/mojo-base64) | Pure Mojo standard/URL-safe Base64 encode/decode with streaming API | Base64 overlap; different packaging/API and no low-level binascii quirks | Apache-2.0; created 2026-01-02, updated 2026-01-02, 0 stars | Do not copy/depend; independent implementation. |
| [ghassenTn/Mojito](https://github.com/ghassenTn/Mojito) | Zero-dependency pure-Mojo numerical library (NDArray/FFT/random/linalg); code search found `src/mojito/io/_crc32.mojo` | Incidental CRC-32 implementation inside a numerical library; no binascii surface | MIT; updated 2026-12-10, 0 stars | Not a dependency; no code copied. |
| [drobertson-dev/mojo-http](https://github.com/drobertson-dev/mojo-http) | HTTP server/runtime; code search found a CRC-32 fixture | Incidental CRC-32 test fixture; no codec API | Apache-2.0; updated 2026-12-21, 4 stars | Not a dependency; no code copied. |
| [Mojo-Numerics-and-Algorithms-group/NuMojo](https://github.com/Mojo-Numerics-and-Algorithms-group/NuMojo) | Numerical computing library; code search found a CRC reference/torch routine | Incidental; no binascii API | Apache-2.0; updated 2026-12-19, 251 stars | Not a dependency; no code copied. |
| Mojo standard library `std.base64` | `b64encode`, `b64decode`, `b16encode`, `b16decode` live-verified; String/StringSlice-oriented | Base64/Base16 encode/decode overlap; behavior differs (decode ignores only whitespace, length must be divisible by 4, no missing-padding tolerance; different API/types) | Part of pinned Mojo 1.2.0 toolchain | Not used; no source copied; `probe_stdlib_base64.mojo` records live behavior for the audit. |
| Mojo standard library `std.hash` | Exists (`import std.hash` compiles); no `crc32`/`crc_hqx` symbols found under those names | None for required CRC APIs | Pinned toolchain | Not suitable; independent CRC planned. |
| Mojo standard library `std.hex` | Module not located (`unable to locate module 'hex'`) | None | Pinned toolchain | N/A. |
| PyroMojo `libraries/base64` | Native Mojo Base16/Base32/Base64/Base85/Ascii85/multiline; `b16encode`/`b16decode` uppercase Base16 semantics; no `binascii` names, CRC, UU, QP, hex separators | Conceptual hex overlap only; API/semantics differ (lowercase vs uppercase, separator/`bytes_per_sep`, error categories/conditions) | Repository policy Apache-2.0; maintained in this repo | No cross-import or shared code; independent `mojo_binascii` module. |
| Other local libraries (`re`, `struct`, `csv`, `audioop`, `bitarray`, `msgpack`, etc.) | Uncoded binary/text/numeric utilities; grep found no `a2b_*`/`b2a_*`/CRC/hexlify/UU/QP APIs | None for binascii | Repository policy | No overlap. |

Repository searches for `mojo binascii`, `mojo uuencode`, and
`mojo quoted-printable` returned no repositories; code searches for
`crc_hqx`, `hexlify`, `binascii`, `quoted printable`, `uuencode`, and
`crc-ccitt` returned no results. The only direct functional overlaps found are
CRC-32 implementations and Base64 packages; none provides `crc_hqx`, low-level
strict/permissive `a2b_base64`, UU, QP, or the CPython `binascii` error/quirk
surface.

## 3. Duplication and dependency decision

1. **No dependency and no cross-library import.** `mojo_binascii` will be
   self-contained and import only the Mojo standard library primitives
   (`List`, spans, integers, etc.).
2. **No code or tables copied from third-party or CPython sources.** CRC
   tables will be generated from the published polynomial constants; Base64
   alphabet and hex characters are standard constants; behavior is derived from
   the live CPython 3.12.3 oracle probes.
3. **Overlap is intentional and documented.** Base64/CRC-32 overlap exists in
   the Mojo ecosystem and PyroMojo `base64`, but the `binascii` contract is
   distinct and requires independent implementation for exact CPython
   behavior. If a future maintainer decides to reuse any external code, an
   explicit license/attribution review must be added before doing so.
4. **Reference status.** CPython 3.12.3 `binascii` (PSF-2.0) is a behavioral
   reference and test oracle only; it is not vendored or imported by the Mojo
   implementation. Release-phase documentation must add the appropriate
   `THIRD_PARTY_NOTICES.md` entry (root files were not modified in Phase 1).
