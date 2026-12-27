# Error categories — `mojo_re` v0.1.0

`mojo_re` reports all failures as Mojo `Error` values raised through `raises`.
Every error message begins with a deterministic category prefix and a colon.
CPython exception classes (`re.error`, `ValueError`, `IndexError`,
`OverflowError`) and exact CPython message text are **not** reproduced in
v0.1.0; callers should branch on the category prefix. Messages may include
codepoint positions or descriptive details for usability.

Constructors live in `mojo_re/common.mojo`: `pattern_error`, `parse_error`,
`compile_error`, `match_error`, `limit_error`, `replacement_error`,
`value_error`, and `size_error`. No broad exception swallowing occurs; errors
propagate to the public API caller.

## Category summary

| Category | Meaning | Raised by |
|---|---|---|
| `pattern:` | Reserved pattern-level error category. Defined centrally for completeness and future use; current malformed-pattern paths use `parse:` or `compile:` per the Phase 1 contract. | `common.pattern_error` (no current production call site) |
| `parse:` | Malformed pattern syntax, invalid escapes/classes/group names/references, invalid quantifiers, fixed-width lookbehind violations. | `tokens.mojo`, `parser.mojo`, `unicode.mojo`, `compiler.mojo` |
| `compile:` | Invalid internal AST/program construction detected by compiler validation. Not normally reachable through public `compile` with parser-produced ASTs; exercised by compiler tests with malformed arenas. | `compiler.mojo` |
| `match:` | Runtime VM invariant violation (bad instruction pointer, class/repeat/assertion index, slot, backreference, match span, unknown opcode) or invalid internal match state. Defense in depth for malformed bytecode; parser/compiler outputs are validated. | `engine.mojo` |
| `limit:` | Resource/limit guard exceeded: pattern length, groups, nesting depth, repetition numbers, lookbehind width, match step budget. | `tokens.mojo`, `parser.mojo`, `compiler.mojo`, `engine.mojo` |
| `replacement:` | Malformed replacement template or invalid group reference in `sub`/`subn`/`Match.expand`. | `replacement.mojo` |
| `value:` | Invalid API arguments, unsupported flags/modes, deferred constructs, invalid group index/name, negative checked-arithmetic input. | `common.mojo`, `parser.mojo`, `match_result.mojo`, `pattern.mojo`, `unicode.mojo` |
| `size:` | Checked arithmetic overflow or 1 GiB logical working-memory/output budget exceeded. | `common.mojo`, `engine.mojo` |

## Validation order

1. **Argument/flag validation**: raw flag bits (`validate_raw_flags`), flag
   combinations, deferred flags → `value:`. Pattern decoding and compilation
   happen after flag validation. Top-level functions compile their pattern
   before operating on the input string.
2. **Pattern parsing/compilation**: tokenizer/parser → `parse:`; parser/compiler
   limits → `limit:`; unsupported/deferred syntax → `value:`; compiler
   validation → `compile:`; lookbehind fixed-width check → `parse:`.
3. **Input preparation**: `DecodedText` working/offset guards → `size:`.
4. **VM execution**: instruction/extension limits → `limit: match step budget
   exceeded`; internal invariants → `match:`; invalid match span slicing →
   `match: invalid match span`.
5. **Output construction** (`split`/`sub`/`subn`/`expand`): template parsing →
   `replacement:`; output append guard → `size:`.

## Representative messages

### `parse:`

| Situation | Example message |
|---|---|
| Unclosed group | `parse: missing ), unterminated subpattern at position 0` |
| Unbalanced `)` | `parse: unbalanced parenthesis` |
| Unterminated class | `parse: unterminated character set at position 0` |
| Bad range | `parse: bad character range at position 3` |
| Bad escape letter | `parse: bad escape \q` |
| Trailing backslash | `parse: bad escape (end of pattern) at position 0` |
| Unknown group reference | `parse: invalid group reference 2 at position 3` |
| Reference to open group | `parse: cannot refer to an open group` |
| Reference defined in same lookbehind | `parse: cannot refer to group defined in the same lookbehind subpattern` |
| Bad/duplicate group name | `parse: bad character in group name` / `parse: redefinition of group name x` |
| Unknown named group `(?P=...)` | `parse: unknown group name y` |
| Nothing/multiple repeat | `parse: nothing to repeat at position 0` / `parse: multiple repeat at position 2` |
| Invalid repeat range | `parse: min repeat greater than max repeat` |
| Variable lookbehind | `parse: look-behind requires fixed-width pattern` |
| Invalid inline flags | `parse: bad inline flags: flag turned on and off` |
| Global flags not at start | `parse: global flags not at the start of the expression` |
| Unterminated comment | `parse: missing ), unterminated comment at position 0` |
| Malformed group name syntax | `parse: missing group name` / `parse: missing >, unterminated name` |
| Invalid Unicode scalar in escape | `parse: invalid Unicode code point` |
| Octal > `0o377` | `parse: octal escape value outside of range 0-0o377` |

### `value:`

| Situation | Example message |
|---|---|
| Negative flags | `value: flags must be non-negative` |
| `LOCALE` flag or inline `L` | `value: LOCALE flag is not supported with String patterns` / `value: LOCALE inline flag is not supported with String patterns` |
| `TEMPLATE`/`DEBUG` flag or inline `t` | `value: unsupported TEMPLATE flag` / `value: unsupported DEBUG flag` / `value: unsupported TEMPLATE inline flag` |
| Unknown flag bits | `value: unsupported flag bits` |
| `ASCII` together with `UNICODE` | `value: ASCII and UNICODE flags are incompatible` |
| Inline `a`/`u` conflict/removal | `value: inline flags 'a' and 'u' are incompatible` / `value: inline flags 'a' and 'u' cannot be turned off` |
| Deferred escapes/syntax | `value: unsupported \N escape`, `value: unsupported atomic group`, `value: unsupported possessive quantifier`, `value: unsupported conditional group` |
| Invalid group index/name | `value: no such group` |
| Negative checked arithmetic input | `value: negative integer in checked addition` / `value: negative integer in checked multiplication` |

### `replacement:`

| Situation | Example message |
|---|---|
| Unknown escape letter | `replacement: bad escape \q` |
| Trailing backslash | `replacement: bad escape (end of pattern)` |
| Missing `>` / empty name | `replacement: missing >, unterminated name` / `replacement: missing group name` |
| Bad group reference | `replacement: invalid group reference 2` |
| Unknown named group | `replacement: unknown group name nope` |
| Bad character in group name | `replacement: bad character in group name` |
| Octal out of range | `replacement: octal escape value outside of range 0-0o377` |

Unknown non-ASCII-letter escapes (for example `\&`, `\é`) are preserved
verbatim, matching observed CPython replacement behavior; they are not errors.
Numeric `\12` that is not a valid octal escape is treated as group reference
`12` and errors when that group does not exist (matching CPython 3.12.3).

### `limit:`

| Situation | Message |
|---|---|
| Pattern codepoints > 1,048,576 | `limit: pattern too long` |
| Nesting depth > 256 | `limit: pattern nesting depth exceeds 256` |
| Groups > 65,535 | `limit: too many groups (limit 65535)` |
| Repeat bound >= `MAX_REPEAT` (or overflow) | `limit: repetition number too large` |
| Lookbehind wider than 100,000,000 codepoints | `limit: look-behind too wide` |
| VM step budget exhausted | `limit: match step budget exceeded` |

### `size:`

| Situation | Message |
|---|---|
| Logical output > 1 GiB | `size: output exceeds 1073741824 bytes` |
| Negative output accounting | `size: negative output size` |
| Decoded input working memory > 1 GiB | `size: decoded input working memory exceeds 1073741824 bytes` |
| Negative working-memory accounting | `size: negative decoded input working memory` |
| Checked arithmetic overflow | `size: integer addition overflow` / `size: integer multiplication overflow` |

### `compile:` and `match:`

`compile:` messages cover compiler validation: `compile: unsupported AST node
kind`, `compile: invalid jump target`, `compile: invalid repeat index`,
`compile: invalid repeat stop target`, `compile: invalid assertion index`,
`compile: invalid class index`, `compile: invalid capture slot`,
`compile: invalid backreference index`.

`match:` messages cover VM runtime invariants: `match: invalid bytecode
instruction pointer`, `match: unknown VM opcode`, `match: invalid class
index`, `match: invalid repeat index`, `match: invalid assertion index`,
`match: invalid VM slot index`, `match: invalid backreference index`,
`match: invalid match span`. These are defense-in-depth checks; normal
compiled programs do not trigger them. They are covered by the native
malformed-bytecode tests in `tests/native/test_security.mojo`.

## Deferred-feature failures

Deferred v0.1.0 features fail with deterministic errors rather than silently
behaving differently:

- `\N{...}` → `value: unsupported \N escape`
- `(?>...)` → `value: unsupported atomic group`
- possessive quantifiers (`a++`, `a*+`, `a?+`, `a{m,n}+`) →
  `value: unsupported possessive quantifier`
- `(?(id/name)...)` → `value: unsupported conditional group`
- `LOCALE`/`TEMPLATE`/`DEBUG` flags → `value: ...`
- bytes patterns, callable replacement, `Scanner`, `purge`, `template`, and
  global caches are not exported and therefore are compile-time/API-absent
  rather than runtime errors.

See [`API_SCOPE.md`](API_SCOPE.md) Section 7 for the full deferred matrix.
