# Security and resource analysis — `binascii` v0.1.0 (Phase 1)

This document analyzes memory/CPU risks for the proposed native Mojo
`binascii` port and proposes resource limits. It is preserved as the Phase 1
design analysis.

> **Phase 4 status note:** the limits and guards described here were implemented
> in Phase 2 and re-reviewed in Phase 4 (see [`CODE_REVIEW.md`](CODE_REVIEW.md)
> and [`PHASE_4_REPORT.md`](PHASE_4_REPORT.md)). Implemented values match
> `common.mojo`: `MAX_OUTPUT_BYTES = 1073741824`, `MAX_UU_BYTES = 45`, and
> `bytes_per_sep` in `[-2147483648, 2147483647]`. The 1 GiB limit remains a
> logical output guard, not a process RSS ceiling; no DoS/ReDoS immunity is
> claimed.

## 1. Threat model and scope

Untrusted or malformed inputs may be passed to any decode/encode/checksum
function:

- Large encoded/decoded payloads (memory amplification).
- Malformed Base64/hex/UU/QP data (unexpected error paths or lenient expansion).
- Inputs causing unchecked size arithmetic or integer overflow.
- Inputs causing unbounded loops or quadratic scans (QP line handling, UU
  trailing scans).
- Extreme option values (`bytes_per_sep`, long inputs for `b2a_uu`/`b2a_qp`).

The implementation will not use Python runtime/FFI, unsafe pointers, global
caches, or dynamic allocation based on unvalidated values. `binascii` has no
backtracking/ReDoS mechanism; all planned algorithms are deterministic linear
scans.

## 2. Output amplification and algorithmic complexity

| Operation | Time | Output upper bound (bytes) | Auxiliary memory | Notes |
|---|---|---|---|---|
| `b2a_hex` / `hexlify` | O(n) | `2n` without sep; max `3n - 1` with single-byte sep | O(1) | Checked multiply before allocation; `bytes_per_sep` only affects grouping. |
| `a2b_hex` / `unhexlify` | O(n) | `n / 2` | O(1) | Odd-length check before digit validation; output ≤ input. |
| `b2a_base64` | O(n) | `4 * ceil(n/3) + 1` | O(1) | Trailing newline adds 1; checked arithmetic. |
| `a2b_base64` | O(n) | `3 * ceil(n/4)` | O(1) | Permissive skips non-alphabet bytes; output still ≤ bound. |
| `b2a_uu` | O(n), n ≤ 45 | ≤ 62 bytes | O(1) | Rejects input >45 with `length:`. |
| `a2b_uu` | O(n) | ≤ 63 bytes (or 32 for empty quirk) | O(1) | Length byte capped by `& 0x3F`; trailing scan is linear. |
| `b2a_qp` | O(n) | Conservative `4n + 8` bound; actual ≤ ~3.1n | O(1) | Each input byte ≤3 encoded chars plus soft-break overhead; `istext`/header only reduce; first-newline style pre-scan is linear. |
| `a2b_qp` | O(n) | ≤ `n` | O(1) | Escapes/soft breaks shrink; invalid bytes copied; `=\r` skip advances monotonically. |
| `crc32` | O(n) | O(1) output (UInt32) | O(1) / 1 KiB table | No output allocation; table constant/local. |
| `crc_hqx` | O(n) | O(1) output (UInt16) | O(1) | No output allocation. |

No planned operation has superlinear time complexity. The only nested loop in
the CRC-HQX bitwise variant is 8 fixed iterations per input byte; CRC-32 is
table-driven. QP encoding lookahead/state checks are bounded per byte; a
single first-newline pass is O(n).

## 3. Proposed resource limits (v0.1.0)

| Limit | Proposed value | Scope | Justification |
|---|---:|---|---|
| `MAX_OUTPUT_BYTES` | `1,073,741,824` (1 GiB) | Per allocating API call (hex/base64/uu/qp codecs) | Matches PyroMojo's established logical output guard (`base64`/`re`); checked upper-bound arithmetic rejects oversized outputs before allocating. |
| `MAX_UU_BYTES` | `45` | `b2a_uu` input | CPython contract (`At most 45 bytes at once`); no separate security tuning. |
| `bytes_per_sep` range | `[-2147483648, 2147483647]` | `b2a_hex`/`hexlify` | Matches CPython 3.12.3 C-int conversion boundary; rejects out-of-range values with `overflow:` before grouping arithmetic. |
| Output bound for `a2b_base64` | `3 * ceil(n/4)` | `a2b_base64` | Tight safe bound; checked against `MAX_OUTPUT_BYTES` before allocation. |
| Output bound for `b2a_qp` | conservative `4n + 8` | `b2a_qp` | Safe over-approximation; checked guard may reject some large inputs slightly below 1 GiB output, which is documented and safe. |

Evaluation of limit style:

- **Per-output, fixed, per call** is appropriate for v0.1.0: the input span is
  already caller-allocated, and the main risk in `binascii` is output allocation
  from encode operations. Limits are fixed and documented (not configurable) to
  keep the API deterministic and simple; configurability is deferred.
- No separate `MAX_INPUT_BYTES` is proposed: `Span[UInt8,_]` is borrowed and not
  copied; every algorithm is linear and any allocated output is bounded by the
  output guard. Callers remain responsible for the memory of their input span.
- CRC functions allocate no input-sized output and are not subject to the
  output guard.

## 4. Checked arithmetic and overflow

- Every output-size calculation uses checked `Int` operations:
  - reject negative multiplicands/addends (`size: negative ...`);
  - check `a > MAX_OUTPUT_BYTES / b` before multiplication;
  - check `a > MAX_OUTPUT_BYTES - b` before addition;
  - use ceiling division with positive denominators (`size: invalid size
    division`).
- The 1 GiB guard is checked **before** `List[UInt8](capacity=size)`; no test
  should allocate a real 1 GiB buffer to prove the guard. Phase 2/3 tests use
  arithmetic-boundary values and negative/overflow inputs.
- Fixed-width CRC arithmetic (`UInt16`/`UInt32`) must use explicit masks/casts
  where shifts can exceed width; Phase 2 verifies edge patterns (e.g. high bit
  set in CRC-HQX) and keeps results in range.
- `bytes_per_sep` validation prevents C-int-boundary divergence and avoids
  invalid grouping arithmetic; `|bytes_per_sep|` large does not allocate extra
  beyond `3n-1`.
- Mojo list indexing aborts on out-of-bounds (verified live). Production loops
  must derive indices from validated lengths; defensive range checks are kept
  in `common.mojo` and tested.

## 5. Malformed input behavior

- **Hex/Base64/UU:** malformed inputs are either decoded according to observed
  CPython boundaries or rejected with deterministic `alphabet:`, `padding:`,
  `length:`, or `size:` errors. Error paths must not allocate output based on
  unvalidated values; local lists are discarded on error.
- **QP decode:** CPython is lenient; malformed escapes/soft breaks produce
  deterministic bytes and never error in observed cases. The decoder must not
  loop indefinitely on `=`/`\r` sequences; skip loops strictly advance input
  position. Output is bounded by input length and the size guard.
- **UU trailing handling:** trailing validation scans remaining bytes once and
  rejects unexpected bytes with `length: trailing garbage`; no unbounded scan.
- **No panics:** no reachable out-of-bounds index, division by zero, unsafe
  cast, or unchecked huge allocation in intended paths. Fuzz/adversarial tests
  in Phase 3 target malformed inputs and limit boundaries.

## 6. Logical accounting vs actual process memory

- `MAX_OUTPUT_BYTES` is a **logical output-length guard** checked from
  calculated bounds. It is **not** a process RSS limit and does not account for:
  - the caller-owned input span's memory;
  - list capacity/allocator overhead or temporary/allocation metadata;
  - Mojo runtime/library/binary memory;
  - concurrent allocations or other process activity.
- Actual peak process RSS must be measured separately in Phase 5 for Mojo and
  CPython using comparable fresh-process methodology; logical output accounting
  must not be presented as a fixed total memory ceiling.
- CRC functions have no output allocation; their memory cost is the input span
  plus small O(1) table/state storage.

## 7. Security claims and non-claims

- **No ReDoS claim:** this library has no regex engine; it does not claim
  immunity to general denial-of-service. Linear scans of very large inputs can
  still consume CPU proportional to input size.
- **No fixed RSS ceiling claim:** the 1 GiB guard is logical output accounting,
  not a memory cap; a caller can still hold arbitrarily large input spans.
- **No cryptographic claim:** CRC-32/CRC-HQX are checksums for data integrity,
  not cryptographic hashes and not suitable for authentication.
- **No Python security sandbox claim:** no Python runtime/FFI is used; all
  memory operations are checked Mojo spans/lists with no unsafe pointers in
  the planned design.

## 8. Phase 3/5 verification hooks

- Phase 3 adversarial tests must cover: output-bound arithmetic overflows and
  negative bounds without large allocation; `MAX_OUTPUT_BYTES` boundary;
  `bytes_per_sep` C-int boundaries; all-byte malformed inputs; long `=`/`\r`
  QP sequences; UU long trailing garbage; Base64 strict/permissive extremes;
  base64 256-byte injection map; QP 8×256 option map; bounded failure
  reporting; deterministic reruns.
- Phase 5 memory measurements must separate process RSS, incremental memory,
  logical output size, and input size, and must not claim the 1 GiB guard is an
  RSS ceiling.
