"""Run published known-answer vectors against the native Mojo hashlib CLI.

This suite is independent of CPython at runtime. It builds the private Mojo CLI
with the pinned compiler, sends binary requests, and compares the raw and
hexadecimal digest output against the expected vector values.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MOJO = ROOT / ".pixi/envs/default/bin/mojo"
MODULAR_HOME = ROOT / ".pixi/envs/default/share/max"
CLI_SOURCE = ROOT / "libraries/hashlib/tests/python/cli/hashlib_cli.mojo"
PACKAGE_INCLUDE = ROOT / "libraries/hashlib/mojo"
VECTORS_PATH = ROOT / "libraries/hashlib/tests/python/vectors/official_vectors.json"
RESULTS_PATH = ROOT / "libraries/hashlib/tests/python/vectors/results.json"
DIFFERENTIAL_DIR = ROOT / "libraries/hashlib/tests/python/differential"

sys.path.insert(0, str(DIFFERENTIAL_DIR))
import protocol  # noqa: E402


def environment() -> dict[str, str]:
    env = os.environ.copy()
    env["MODULAR_HOME"] = str(MODULAR_HOME)
    return env


def check_mojo(env: dict[str, str]) -> str:
    if not MOJO.is_file():
        raise SystemExit(f"pinned Mojo missing: {MOJO}")
    result = subprocess.run(
        [str(MOJO), "--version"],
        capture_output=True,
        text=True,
        env=env,
        timeout=30,
    )
    version = (result.stdout + result.stderr).strip()
    if result.returncode != 0 or version != "Mojo 1.2.0 (2016d0cd)":
        raise SystemExit(f"need Mojo 1.2.0 (2016d0cd), got {version!r}")
    return version


def build_cli(output: Path, env: dict[str, str]) -> Path:
    result = subprocess.run(
        [
            str(MOJO),
            "build",
            str(CLI_SOURCE),
            "-I",
            str(PACKAGE_INCLUDE),
            "-o",
            str(output),
        ],
        cwd=ROOT,
        env=env,
        text=True,
        capture_output=True,
        timeout=600,
    )
    if result.returncode != 0:
        raise SystemExit(f"failed to build hashlib CLI:\n{result.stdout}\n{result.stderr}")
    return output


def message_bytes(vector: dict[str, object]) -> bytes:
    if "message_ascii" in vector:
        return str(vector["message_ascii"]).encode("ascii")
    if "message_hex" in vector:
        return bytes.fromhex(str(vector["message_hex"]))
    repeat = vector.get("message_repeat")
    if isinstance(repeat, dict):
        return bytes([int(repeat["byte"])]) * int(repeat["count"])
    raise ValueError(f"vector {vector.get('id')} has no message descriptor")


def vector_spec(vector: dict[str, object]) -> bytes:
    algorithm = str(vector["algorithm"])
    options = vector.get("blake2_options")
    if not isinstance(options, dict):
        return protocol.encode_spec(kind=protocol.SPEC_NAME, name=algorithm)
    kind = protocol.SPEC_BLAKE2B if algorithm == "blake2b" else protocol.SPEC_BLAKE2S
    defaults: dict[str, object] = {
        "digest_size": 64 if kind == protocol.SPEC_BLAKE2B else 32,
        "fanout": 1,
        "depth": 1,
        "leaf_size": 0,
        "node_offset": 0,
        "node_depth": 0,
        "inner_size": 0,
        "last_node": False,
        "key": b"",
        "salt": b"",
        "person": b"",
    }
    for key, value in options.items():
        if key.endswith("_hex"):
            defaults[key[:-4]] = bytes.fromhex(str(value))
        else:
            defaults[key] = value
    return protocol.encode_spec(kind=kind, options=defaults)


def build_request(vector: dict[str, object]) -> bytes:
    algorithm = str(vector["algorithm"])
    mode = 1 if algorithm.startswith("shake") else 0
    length = int(vector.get("shake_length", 0))
    return protocol.encode_generic_hash_request(
        protocol.OP_GENERIC_ONESHOT,
        vector_spec(vector),
        [message_bytes(vector)],
        mode=mode,
        length=length,
    )


def main() -> int:
    env = environment()
    mojo_version = check_mojo(env)
    vectors = json.loads(VECTORS_PATH.read_text())["vectors"]
    requests = [build_request(vector) for vector in vectors]

    with tempfile.TemporaryDirectory(prefix="pyromojo-hashlib-vectors-") as temp:
        cli = build_cli(Path(temp) / "hashlib_cli", env)
        result = subprocess.run(
            [str(cli)],
            input=b"".join(requests),
            capture_output=True,
            cwd=ROOT,
            env=env,
            timeout=600,
        )
    if result.returncode != 0:
        raise SystemExit(
            f"hashlib CLI failed with exit {result.returncode}: "
            f"{result.stderr.decode('utf-8', 'replace')}"
        )
    responses = protocol.parse_responses(result.stdout)
    if len(responses) != len(vectors):
        raise SystemExit(f"expected {len(vectors)} responses, got {len(responses)}")

    records: list[dict[str, object]] = []
    failures: list[dict[str, object]] = []
    for vector, (status, payload) in zip(vectors, responses, strict=True):
        expected = str(vector["expected_hex"])
        record: dict[str, object] = {
            "id": vector["id"],
            "source": vector.get("source", "unknown"),
            "algorithm": vector["algorithm"],
            "expected_hex": expected,
            "status": status,
        }
        if status != protocol.STATUS_OK:
            message = protocol.decode_mojo_error(payload)
            record["actual_error"] = message
            record["outcome"] = "failed"
            failures.append(record)
        else:
            raw, hex_text = protocol.decode_digest_pair(payload)
            record["actual_hex"] = hex_text
            record["digest_len"] = len(raw)
            passed = raw.hex() == expected and hex_text == expected
            record["outcome"] = "passed" if passed else "failed"
            if not passed:
                failures.append(record)
        records.append(record)

    summary = {
        "total_vectors": len(records),
        "passed": sum(1 for item in records if item["outcome"] == "passed"),
        "failed": len(failures),
    }
    document = {
        "schema_version": 1,
        "tool": "pyromojo-hashlib-official-vectors",
        "environment": {
            "mojo_version": mojo_version,
            "mojo_path": str(MOJO.relative_to(ROOT)),
            "pixi_validation": "unavailable; pixi CLI not found",
        },
        "source_file": str(VECTORS_PATH.relative_to(ROOT)),
        "summary": summary,
        "vectors": records,
        "failures": failures,
    }
    RESULTS_PATH.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n")
    print(json.dumps(summary, indent=2, sort_keys=True))
    print(f"results written: {RESULTS_PATH}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
