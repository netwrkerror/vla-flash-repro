"""Capture the environment a run happened in.

    python -m harness.env_info [--upstream PATH] > env.json

Package versions are read with importlib.metadata, without importing the packages.
By default, every string has the home directory replaced with "~", so user names in
paths don't end up in committed run folders.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import platform
import shutil
import subprocess
import sys
from importlib import metadata
from typing import Any

PACKAGES = ("torch", "triton", "jax", "jaxlib", "transformers", "numpy", "openpi")


def _run(cmd: list[str], cwd: str | None = None) -> str | None:
    try:
        out = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.SubprocessError):
        return None
    return out.stdout.strip() if out.returncode == 0 else None


def _cpu_model() -> str | None:
    system = platform.system()
    if system == "Darwin":
        return _run(["sysctl", "-n", "machdep.cpu.brand_string"])
    if system == "Linux":
        try:
            with open("/proc/cpuinfo") as f:
                for line in f:
                    if line.startswith("model name"):
                        return line.split(":", 1)[1].strip()
        except OSError:
            return None
    return platform.processor() or None


def _gpus() -> list[dict[str, str]] | None:
    if shutil.which("nvidia-smi") is None:
        return None
    out = _run(
        [
            "nvidia-smi",
            "--query-gpu=name,driver_version,memory.total,compute_cap",
            "--format=csv,noheader",
        ]
    )
    if out is None:
        return None
    gpus = []
    for line in out.splitlines():
        parts = [p.strip() for p in line.split(",")]
        gpus.append(dict(zip(("name", "driver", "memory_total", "compute_cap"), parts)))
    return gpus


def _cuda_driver_version() -> str | None:
    """CUDA version supported by the driver, from the nvidia-smi banner."""
    if shutil.which("nvidia-smi") is None:
        return None
    out = _run(["nvidia-smi"])
    if not out:
        return None
    for line in out.splitlines():
        if "CUDA Version" in line:
            return line.split("CUDA Version:", 1)[1].strip(" |")
    return None


def _versions() -> dict[str, str | None]:
    found: dict[str, str | None] = {}
    for name in PACKAGES:
        try:
            found[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            found[name] = None
    return found


def _git(path: str) -> dict[str, Any] | None:
    sha = _run(["git", "rev-parse", "HEAD"], cwd=path)
    if sha is None:
        return None
    status = _run(["git", "status", "--porcelain"], cwd=path)
    return {
        "sha": sha,
        "branch": _run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=path),
        "dirty": bool(status) if status is not None else None,
    }


def redact_home(obj: Any, home: str | None = None) -> Any:
    """Recursively replace the home directory prefix with '~' in all strings."""
    home = home if home is not None else os.path.expanduser("~")
    if not home or home == "/":
        return obj
    if isinstance(obj, str):
        return obj.replace(home, "~")
    if isinstance(obj, dict):
        return {k: redact_home(v, home) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [redact_home(v, home) for v in obj]
    return obj


def collect(
    *,
    repo: str = ".",
    upstream: str | None = None,
    argv: list[str] | None = None,
    redact: bool = True,
) -> dict[str, Any]:
    """Return a JSON-serialisable dict describing this machine and checkout."""
    info: dict[str, Any] = {
        "timestamp_utc": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "argv": list(sys.argv if argv is None else argv),
        "python": platform.python_version(),
        "python_executable": sys.executable,
        "os": platform.platform(),
        "machine": platform.machine(),
        "cpu": _cpu_model(),
        "gpus": _gpus(),
        "cuda_driver_version": _cuda_driver_version(),
        "packages": _versions(),
        "git": {"repo": _git(repo), "upstream": _git(upstream) if upstream else None},
    }
    return redact_home(info) if redact else info


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--repo", default=".")
    ap.add_argument("--upstream", default=None)
    ap.add_argument("--no-redact", action="store_true")
    args = ap.parse_args()
    json.dump(
        collect(repo=args.repo, upstream=args.upstream, redact=not args.no_redact),
        sys.stdout,
        indent=2,
    )
    print()


if __name__ == "__main__":
    main()
