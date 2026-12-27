"""Shared utilities for the mojo_re benchmark runners."""

from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

RUNNER_VERSION = "1.0"

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
RE_DIR = BENCH.parent
ROOT = RE_DIR.parents[1]

MOJO = ROOT / ".pixi/envs/default/bin/mojo"
MODULAR_HOME = ROOT / ".pixi/envs/default/share/max"
ORACLE_PYTHON = Path("/usr/bin/python3.12")
VENV_PYTHON = ROOT / ".venv/bin/python"
RUFF = ROOT / ".venv/bin/ruff"
MOJO_INCLUDE = RE_DIR / "mojo"
MOJO_DRIVER = BENCH / "mojo/regex_benchmark.mojo"
PYTHON_DRIVER = BENCH / "python/benchmark_cpython.py"
GENERATOR = BENCH / "generators/generate_datasets.py"

EXPECTED_MOJO_VERSION = "Mojo 1.2.0 (2016d0cd)"
EXPECTED_ORACLE_VERSION = "3.12.3"


def _version_text(command: list[str], env: dict[str, str] | None = None) -> str:
    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        timeout=60,
        env=env,
    )
    if result.returncode != 0:
        raise SystemExit(
            f"command failed ({result.returncode}): {' '.join(command)}\n"
            f"{result.stdout}\n{result.stderr}"
        )
    return (result.stdout + result.stderr).strip()


def find_mojo() -> Path:
    if not MOJO.is_file():
        raise SystemExit(f"pinned Mojo compiler missing: {MOJO}")
    version = _version_text([str(MOJO), "--version"], mojo_environment())
    if version != EXPECTED_MOJO_VERSION:
        raise SystemExit(f"need {EXPECTED_MOJO_VERSION}, got {version!r} from {MOJO}")
    return MOJO


def check_oracle() -> str:
    if not ORACLE_PYTHON.is_file():
        raise SystemExit(f"CPython oracle missing: {ORACLE_PYTHON}")
    script = "import sys; print('.'.join(map(str, sys.version_info[:3])))"
    version = _version_text([str(ORACLE_PYTHON), "-c", script])
    if version != EXPECTED_ORACLE_VERSION:
        raise SystemExit(f"need CPython {EXPECTED_ORACLE_VERSION}, got {version!r}")
    return version


def mojo_environment() -> dict[str, str]:
    if not MODULAR_HOME.is_dir():
        raise SystemExit(f"pinned MODULAR_HOME missing: {MODULAR_HOME}")
    env = os.environ.copy()
    env["MODULAR_HOME"] = str(MODULAR_HOME)
    return env


def build_mojo_driver(output: Path) -> Path:
    mojo = find_mojo()
    env = mojo_environment()
    result = subprocess.run(
        [
            str(mojo),
            "build",
            str(MOJO_DRIVER),
            "-I",
            str(MOJO_INCLUDE),
            "-o",
            str(output),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        env=env,
        timeout=1200,
    )
    if result.returncode != 0:
        raise SystemExit(
            "failed to build Mojo benchmark driver:\n"
            f"{result.stdout[-4000:]}\n{result.stderr[-4000:]}"
        )
    if result.stderr.strip():
        raise SystemExit(f"Mojo benchmark driver build produced stderr:\n{result.stderr[-4000:]}")
    if not output.is_file():
        raise SystemExit(f"Mojo benchmark driver missing after build: {output}")
    return output


def run_generator(set_name: str, output: Path, manifest: Path) -> dict[str, Any]:
    check_oracle()
    result = subprocess.run(
        [
            str(ORACLE_PYTHON),
            "-B",
            str(GENERATOR),
            "--set",
            set_name,
            "--output",
            str(output),
            "--manifest",
            str(manifest),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=600,
    )
    if result.returncode != 0:
        raise SystemExit(
            f"dataset generator failed ({result.returncode}):\n"
            f"{result.stdout[-4000:]}\n{result.stderr[-4000:]}"
        )
    return json.loads(manifest.read_text(encoding="utf-8"))


def _os_release() -> dict[str, str]:
    values: dict[str, str] = {}
    path = Path("/etc/os-release")
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.startswith("#"):
                key, value = line.split("=", 1)
                values[key] = value.strip().strip('"')
    return values


def _lscpu() -> dict[str, str]:
    command = shutil.which("lscpu")
    if not command:
        return {}
    result = subprocess.run([command], capture_output=True, text=True, timeout=30)
    if result.returncode != 0:
        return {}
    values: dict[str, str] = {}
    for line in result.stdout.splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            values[key.strip()] = value.strip()
    return values


def _proc_cpu_model() -> str:
    path = Path("/proc/cpuinfo")
    if not path.is_file():
        return ""
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.lower().startswith("model name"):
            return line.split(":", 1)[1].strip()
    return ""


def _memory_info() -> tuple[int, int]:
    path = Path("/proc/meminfo")
    total = 0
    available = 0
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.startswith("MemTotal:"):
                total = int(line.split()[1]) * 1024
            elif line.startswith("MemAvailable:"):
                available = int(line.split()[1]) * 1024
    if total == 0:
        page = os.sysconf("SC_PAGE_SIZE")
        total = page * os.sysconf("SC_PHYS_PAGES")
    return total, available


def environment_info() -> dict[str, Any]:
    os_release = _os_release()
    lscpu = _lscpu()
    total_ram, available_ram = _memory_info()
    try:
        oracle_version = check_oracle()
    except SystemExit:
        oracle_version = ""
    mojo_path: str
    try:
        mojo = find_mojo()
        mojo_path = str(mojo.relative_to(ROOT)) if mojo.is_relative_to(ROOT) else str(mojo)
        mojo_version = _version_text([str(mojo), "--version"], mojo_environment())
    except SystemExit:
        mojo_path = ""
        mojo_version = ""
    ruff_version = ""
    if RUFF.is_file():
        try:
            ruff_version = _version_text([str(RUFF), "--version"])
        except SystemExit:
            ruff_version = ""
    physical_cores = None
    for key in ("Core(s) per socket", "Cores per socket"):
        if key in lscpu:
            try:
                sockets = int(lscpu.get("Socket(s)", "1"))
                physical_cores = int(lscpu[key]) * sockets
            except ValueError:
                physical_cores = None
            break
    return {
        "os": os_release.get("PRETTY_NAME", platform.platform()),
        "os_version": os_release.get("VERSION_ID", ""),
        "kernel": platform.release(),
        "architecture": platform.machine(),
        "platform": platform.platform(),
        "cpu_model": lscpu.get("Model name", "") or _proc_cpu_model(),
        "physical_cores": physical_cores,
        "logical_cores": os.cpu_count(),
        "sockets": lscpu.get("Socket(s)"),
        "threads_per_core": lscpu.get("Thread(s) per core"),
        "total_ram_bytes": total_ram,
        "available_ram_bytes_at_start": available_ram,
        "mojo_version": mojo_version,
        "mojo_executable": mojo_path,
        "modular_home": "$PWD/.pixi/envs/default/share/max",
        "cpython_version": oracle_version,
        "cpython_executable": str(ORACLE_PYTHON),
        "driver_python_version": ".".join(map(str, sys.version_info[:3])),
        "ruff_version": ruff_version,
        "benchmark_runner_version": RUNNER_VERSION,
    }


def parse_timing_text(text: str, expected_impl: str) -> tuple[str, dict[str, Any]]:
    implementation = ""
    version = ""
    ended = False
    results: dict[str, Any] = {}
    for line in text.splitlines():
        parts = line.split()
        if not parts:
            continue
        if parts[0] == "IMPL" and len(parts) == 2:
            implementation = parts[1]
        elif parts[0] == "VERSION" and len(parts) == 2:
            version = parts[1]
        elif parts[0] == "END":
            ended = True
        elif parts[0] == "WORKLOAD" and len(parts) >= 4:
            identifier = parts[1]
            checksum = int(parts[2])
            count = int(parts[3])
            samples = [int(value) for value in parts[4 : 4 + count]]
            if len(samples) != count:
                raise SystemExit(f"truncated timing samples for {identifier}")
            if identifier in results:
                raise SystemExit(f"duplicate timing result {identifier}")
            results[identifier] = {"checksum": checksum, "samples": samples}
    if not ended:
        raise SystemExit("timing output missing END marker")
    if implementation != expected_impl:
        raise SystemExit(f"expected {expected_impl} driver output, got {implementation!r}")
    return version, results
