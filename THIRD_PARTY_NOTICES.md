# Third-Party Dependency Policy

PyroMojo ports Python libraries. It does not redistribute them by default.
This document defines how third-party code, specifications, and licenses are
handled.

## Reference implementations

- The original Python package is installed as a **pinned external dependency**
  when a port needs reference behaviour.
- Pins are exact versions recorded in the library's own reference dependency
  file (for example, `libraries/<library>/python_reference/requirements.txt`),
  created when that port begins.
- Upstream source code is **not copied into this repository** by default.
  Vendoring requires an explicit written justification, a license review, and
  retention of the upstream license text.
- Test vectors derived from observed upstream behaviour are stored in
  `libraries/<library>/tests/vectors/` and documented as derived data.

## Per-library documentation

Every library must document, in its README or a linked notice:

- The upstream package and the exact pinned version used as reference.
- The upstream license and its terms.
- Any additional transitive dependency used directly by that port.
- Any known compatibility deviations from the reference implementation.

## License compatibility

- Apache License 2.0 is the license for PyroMojo's own code.
- Permissive dependencies (Apache-2.0, MIT, BSD, ISC, PSF) are generally
  acceptable for reference use.
- **Copyleft dependencies** (GPL, LGPL, AGPL, MPL with copyleft obligations, or
  any license with distribution conditions) require an explicit compatibility
  review **before** they are distributed with, linked into, or incorporated
  into PyroMojo.
- A compatibility review must be recorded in the relevant library's
  documentation and reviewed by a maintainer.
- Where a copyleft reference cannot be used safely, the port may rely on a
  published specification or independently produced test vectors instead.

## Attribution

Retain all required copyright and attribution notices for any third-party
material that is included. When in doubt, keep the upstream notice and add an
entry to this file.

## bisect (native Mojo port)

- Reference: CPython 3.12.3 standard-library `bisect`, licensed under PSF-2.0.
  It is used only for tests and behavioral/differential comparisons; it is not
  a runtime dependency.
- No CPython source code was vendored or copied into the Mojo implementation.
  The implementation is independent and follows the binary-search behavior
  verified against the reference.

## statistics (native Mojo port)

- Reference: CPython 3.12.3 standard-library `statistics`, licensed under
  PSF-2.0. It is used only for testing and behavioral comparison, not as a
  runtime dependency.
- No CPython source code was vendored or copied into the Mojo implementation.

## fractions (native Mojo port)

- Reference: CPython 3.12.3 standard-library `fractions`, under the PSF-2.0
  license. It is used only as a behavioral/differential reference; no CPython
  source is vendored in the Fractions implementation.
- Runtime dependency: Decimo 0.16.0. Its installed conda package metadata and
  the Fractions lockfile identify the package license as Apache-2.0. The
  dependency is resolved by Pixi and is not copied into this repository.

## difflib (native Mojo port)

- Reference: CPython 3.12.3 standard-library `difflib`, under the PSF-2.0
  license. It is used only as a behavioral reference for tests and fixed
  expected values; it is not a runtime dependency.
- No CPython source is vendored or copied into the Mojo implementation. The
  matcher and text formatters are independently implemented from the reference
  behavior and documentation.

## audioop (native Mojo port)

- Reference: CPython 3.12.3 `audioop` (stdlib module, PSF-2.0). The module was
  removed in Python 3.13; the pinned 3.12 interpreter is local tooling only
  (`libraries/audioop/python_reference/.venv`, git-ignored) and no upstream
  source is vendored.
- The u-law/A-law routines and their decode tables in the reference derive
  from SoX 12.17.7 `g777.c`/`g771.c` and carry the following embedded notice,
  which is retained here for the tables transcribed into
  `libraries/audioop/mojo/mojo_audioop/g711.mojo`:

  > This source code is a product of Sun Microsystems, Inc. and is provided
  > for unrestricted use. Users may copy or modify this source code without
  > charge.
  >
  > SUN SOURCE CODE IS PROVIDED AS IS WITH NO WARRANTIES OF ANY KIND
  > INCLUDING THE WARRANTIES OF DESIGN, MERCHANTIBILITY AND FITNESS FOR A
  > PARTICULAR PURPOSE, OR ARISING FROM A COURSE OF DEALING, USAGE OR TRADE
  > PRACTICE.
  >
  > Sun Microsystems, Inc., 2550 Garcia Avenue, Mountain View, California
  > 94043.

- The ADPCM step-size and index tables in
  `libraries/audioop/mojo/mojo_audioop/adpcm.mojo` are standard IMA/DVI
  constants taken from the published specification and cross-checked against
  the reference implementation.
- The Mojo implementation itself is independent; numerical test vectors in
  `libraries/audioop/tests/vectors/` are derived data recorded from observed
  reference behaviour.

## resampy (native Mojo port)

- Reference: `resampy` 0.4.3, commit
  `7c484f8eec54b87e8f566578dc3e48a2be81cc80` (ISC). The package is installed
  as a pinned, test/benchmark-only external reference. Upstream source is not
  vendored.
- The reference's required notice is retained verbatim:

  > ISC License
  >
  > Copyright (c) 2016, Brian McFee
  >
  > Permission to use, copy, modify, and/or distribute this software for any
  > purpose with or without fee is hereby granted, provided that the above
  > copyright notice and this permission notice appear in all copies.
  >
  > THE SOFTWARE IS PROVIDED "AS IS" AND THE AUTHOR DISCLAIMS ALL WARRANTIES
  > WITH REGARD TO THIS SOFTWARE INCLUDING ALL IMPLIED WARRANTIES OF
  > MERCHANTABILITY AND FITNESS. IN NO EVENT SHALL THE AUTHOR BE LIABLE FOR
  > ANY SPECIAL, DIRECT, INDIRECT, OR CONSEQUENTIAL DAMAGES OR ANY DAMAGES
  > WHATSOEVER RESULTING FROM LOSS OF USE, DATA OR PROFITS, WHETHER IN AN
  > ACTION OF CONTRACT, NEGLIGENCE OR OTHER TORTIOUS ACTION, ARISING OUT OF
  > OR IN CONNECTION WITH THE USE OR PERFORMANCE OF THIS SOFTWARE.

- The native Mojo implementation is independent. The repository commits only a
  synthetic 8-coefficient test resource
  (`libraries/resampy/resources/synthetic/`). The production `kaiser_fast` and
  `kaiser_best` coefficient tables are **not** included. Parity tests and
  benchmarks extract the installed upstream `kaiser_fast` table into a
  temporary directory and delete it.
- Whether redistribution of the production coefficient tables requires
  additional permission is unresolved. This notice makes no legal conclusion.
  See `libraries/resampy/docs/licensing-audit.md` §6 and
  `libraries/resampy/RELEASE_READINESS.md` §8.
- Resampy golden vectors are generated from the independent local reference
  with synthetic coefficients, not from upstream output.

## struct (native Mojo port)

- Reference: CPython 3.12.3 standard-library `struct`, licensed under PSF-2.0.
  It is used only for testing and behavioral/differential comparison, not as a
  runtime dependency.
- No CPython source code was vendored or copied into the Mojo implementation.
  The scalar codec, format parser, and binary reader/writer are independently
  implemented from the documented behavior and local reference probes.
- No third-party Mojo implementation (including `amarbaro/mojo-struct` / the
  `pystruct` package) is copied, imported, or used as a dependency.

## base64 (native Mojo port)

- Reference: CPython 3.12.3 standard-library `base64` and its `binascii`
  dependency, licensed under PSF-2.0. They are used only for tests and
  behavioral/differential comparison, not as a runtime dependency.
- No CPython source code was vendored or copied into the Mojo implementation.
  The codecs are independently implemented from RFC 4648, RFC 1924, and the
  Adobe Ascii85 format, and verified against local reference behavior.
- No third-party Mojo implementation (including `std.base64` and community
  packages) is copied, imported, or used as a dependency. Golden vectors in
  `libraries/base64/tests/vectors/` are derived data recorded from observed
  CPython 3.12.3 behavior.

## csv (native Mojo port)

- Reference: CPython 3.12.3 standard-library `csv` and its `_csv` C
  accelerator, licensed under PSF-2.0. They are used only for tests and
  behavioral/differential comparison, not as a runtime dependency.
- No CPython source code was vendored or copied into the Mojo implementation.
  The parser state machine, writer, dialect validation, and UTF-8 field
  handling are independently implemented from observed CPython 3.12.3 behavior
  and the documented standard-library contract.
- No third-party Mojo/CSV implementation is copied, imported, or used as a
  dependency.
- Golden vectors in `libraries/csv/tests/vectors/` and benchmark datasets are
  derived data recorded from observed CPython 3.12.3 behavior; the generated
  benchmark dataset file is gitignored and regenerated deterministically.

## re (native Mojo port)

- Reference: CPython 3.12.3 standard-library `re` and its `_sre` dependency,
  licensed under PSF-2.0. They are used only for tests and behavioral/
  differential comparison, not as a runtime dependency.
- No CPython source code was vendored or copied into the Mojo implementation.
  The tokenizer, parser, flat AST, bytecode compiler, bounded backtracking VM,
  replacement expander, and Unicode lookup layer are independently implemented
  from observed CPython 3.12.3 behavior and the documented standard-library
  contract.
- No third-party Mojo regex implementation is copied, imported, or used as a
  dependency. External Mojo regex projects reviewed during reconnaissance were
  not vendored or linked.
- Generated Unicode tables in
  `libraries/re/mojo/mojo_re/unicode_tables.mojo` are development-time derived
  data produced by `libraries/re/tools/gen_unicode_tables.py` from CPython
  3.12.3 (`unicodedata` Unicode 15.0.0, `_sre.unicode_tolower`,
  `re._casefix._EXTRA_CASES`, and `str.isdecimal`/`isspace`/`isidentifier`).
  The generated file records `UNICODE_VERSION = "15.0.0"`,
  `CPYTHON_ORACLE_VERSION = "3.12.3"`, and `TABLE_SOURCE`. The generator is
  not a runtime dependency.
- Unicode Character Database data is distributed by Unicode, Inc. under the
  Unicode License V3 (https://www.unicode.org/license.txt). Copyright and
  permission notice retained verbatim:

  > UNICODE LICENSE V3
  >
  > COPYRIGHT AND PERMISSION NOTICE
  >
  > Copyright © 1991-2026 Unicode, Inc.
  >
  > NOTICE TO USER: Carefully read the following legal agreement. BY
  > DOWNLOADING, INSTALLING, COPYING OR OTHERWISE USING DATA FILES, AND/OR
  > SOFTWARE, YOU UNEQUIVOCALLY ACCEPT, AND AGREE TO BE BOUND BY, ALL OF THE
  > TERMS AND CONDITIONS OF THIS AGREEMENT. IF YOU DO NOT AGREE, DO NOT
  > DOWNLOAD, INSTALL, COPY, DISTRIBUTE OR USE THE DATA FILES OR SOFTWARE.
  >
  > Permission is hereby granted, free of charge, to any person obtaining a
  > copy of data files and any associated documentation (the "Data Files") or
  > software and any associated documentation (the "Software") to deal in the
  > Data Files or Software without restriction, including without limitation
  > the rights to use, copy, modify, merge, publish, distribute, and/or sell
  > copies of the Data Files or Software, and to permit persons to whom the
  > Data Files or Software are furnished to do so, provided that either (a)
  > this copyright and permission notice appear with all copies of the Data
  > Files or Software, or (b) this copyright and permission notice appear in
  > associated Documentation.
  >
  > THE DATA FILES AND SOFTWARE ARE PROVIDED "AS IS", WITHOUT WARRANTY OF ANY
  > KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF
  > MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT OF
  > THIRD PARTY RIGHTS.
  >
  > IN NO EVENT SHALL THE COPYRIGHT HOLDER OR HOLDERS INCLUDED IN THIS NOTICE
  > BE LIABLE FOR ANY CLAIM, OR ANY SPECIAL INDIRECT OR CONSEQUENTIAL DAMAGES,
  > OR ANY DAMAGES WHATSOEVER RESULTING FROM LOSS OF USE, DATA OR PROFITS,
  > WHETHER IN AN ACTION OF CONTRACT, NEGLIGENCE OR OTHER TORTIOUS ACTION,
  > ARISING OUT OF OR IN CONNECTION WITH THE USE OR PERFORMANCE OF THE DATA
  > FILES OR SOFTWARE.
  >
  > Except as contained in this notice, the name of a copyright holder shall
  > not be used in advertising or otherwise to promote the sale, use or other
  > dealings in these Data Files or Software without prior written
  > authorization of the copyright holder.
- Golden corpus files in `libraries/re/tests/python/golden/`, probe results in
  `libraries/re/probes/`, and benchmark result files in
  `libraries/re/benchmarks/results/` are derived data recorded from observed
  CPython 3.12.3 behavior or from tests against the pinned toolchain; generated
  benchmark datasets are produced deterministically at run time and are not
  committed.

## binascii (native Mojo port)

- Reference: CPython 3.12.3 standard-library `binascii`, licensed under
  PSF-2.0. It is used only for tests and behavioral/differential comparison,
  not as a runtime dependency.
- No CPython source code was vendored or copied into the Mojo implementation.
  The hexadecimal, Base64, UU, quoted-printable, CRC-32, and CRC-HQX routines
  are independently implemented from the relevant public specifications and
  observed CPython 3.12.3 behavior (RFC 4648, RFC 2045, and standard CRC
  definitions), verified against local reference probes.
- No third-party Mojo implementation is copied, imported, or used as a
  dependency. Golden corpus files in `libraries/binascii/tests/python/golden/`,
  probe results in `libraries/binascii/probes/`, and benchmark results in
  `libraries/binascii/benchmarks/results/` are derived data recorded from
  observed CPython 3.12.3 behavior or pinned-toolchain test runs; the generated
  benchmark dataset `libraries/binascii/benchmarks/datasets/workloads.bin` is
  gitignored and regenerated deterministically.

## hashlib (native Mojo port)

- Reference: CPython 3.12.3 standard-library `hashlib`, licensed under
  PSF-2.0. It is used only for tests and behavioral/differential comparison,
  not as a runtime dependency.
- No CPython source code was vendored or copied into the Mojo implementation.
  MD5, SHA-1, SHA-2 (including SHA-512/224 and SHA-512/256), SHA-3/SHAKE, and
  BLAKE2b/BLAKE2s are independently implemented from the relevant public
  specifications (RFC 1321, FIPS 180-4, FIPS 202, and RFC 7693) and observed
  CPython 3.12.3 behavior, verified against local reference probes and
  published known-answer vectors.
- No third-party Mojo cryptographic implementation is copied, imported, or
  used as a dependency. No OpenSSL FFI binding or external runtime
  cryptographic library is used by `mojo_hashlib`.
- Official vector fixtures in `libraries/hashlib/tests/python/vectors/`, probe
  results in `libraries/hashlib/probes/` and
  `libraries/hashlib/python_reference/`, differential/vector test results, and
  benchmark results in `libraries/hashlib/benchmarks/results/` are derived data
  recorded from observed CPython 3.12.3 behavior or pinned-toolchain
  test/benchmark runs. `libraries/hashlib/benchmarks/results/workloads.bin` is
  produced deterministically by `benchmarks/scripts/generate_dataset.py`; the
  generated `benchmarks/results/bin/` executable directory is gitignored.
