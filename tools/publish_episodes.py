#!/usr/bin/env python3
"""Move a run's per-episode traces (client */episodes/*/*.jsonl under remote/) to a Hub dataset.

Git keeps only the manifests; the files stay on local disk unchanged (never deleted).

    uv run tools/publish_episodes.py logs/<run>            # build archive + manifests
    uv run tools/publish_episodes.py logs/<run> --upload   # ... and upload to the dataset

Writes into logs/<run>/:
  EPISODE_TRACES.sha256   one line per file, `sha256sum -c` format, paths relative to the run dir
  EPISODE_TRACES.json     dataset repo, path in repo, archive sha256/bytes, file count
  _publish/episode_traces.tar.gz   deterministic archive (gitignored)
To verify after download: tar -xzf episode_traces.tar.gz && sha256sum -c EPISODE_TRACES.sha256
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tarfile

DATASET = "causalerror/vla-flash-repro-runs"
PATTERN = "remote/**/client/*/episodes/*/*.jsonl"  # shard runs and smoke runs alike


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def build(run: Path) -> dict:
    files = sorted(run.glob(PATTERN))
    if not files:
        raise SystemExit(f"no episode traces under {run}")
    lines = [f"{sha256(f)}  {f.relative_to(run).as_posix()}" for f in files]
    (run / "EPISODE_TRACES.sha256").write_text("\n".join(lines) + "\n")
    out = run / "_publish" / "episode_traces.tar.gz"
    out.parent.mkdir(exist_ok=True)
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.PAX_FORMAT) as tar:  # deterministic
        for f in files:
            info = tar.gettarinfo(str(f), arcname=f.relative_to(run).as_posix())
            info.mtime, info.uid, info.gid, info.uname, info.gname = 0, 0, 0, "", ""
            with f.open("rb") as fh:
                tar.addfile(info, fh)
    with out.open("wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0, compresslevel=6) as gz:
        gz.write(buf.getvalue())
    meta = {
        "dataset": DATASET, "repo_type": "dataset",
        "path_in_repo": f"runs/{run.name}/episode_traces.tar.gz",
        "archive_sha256": sha256(out), "archive_bytes": out.stat().st_size,
        "n_files": len(files), "uncompressed_bytes": sum(f.stat().st_size for f in files),
        "pattern": PATTERN,
        "verify": "tar -xzf episode_traces.tar.gz && sha256sum -c EPISODE_TRACES.sha256",
    }
    (run / "EPISODE_TRACES.json").write_text(json.dumps(meta, indent=2) + "\n")
    return meta


def upload(run: Path, meta: dict) -> None:
    base = f"runs/{run.name}"
    for local, remote in ((run / "_publish" / "episode_traces.tar.gz", f"{base}/episode_traces.tar.gz"),
                          (run / "EPISODE_TRACES.sha256", f"{base}/EPISODE_TRACES.sha256"),
                          (run / "EPISODE_TRACES.json", f"{base}/EPISODE_TRACES.json")):
        subprocess.run(["hf", "upload", DATASET, str(local), remote, "--repo-type", "dataset",
                        "--commit-message", f"Add {remote}"], check=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run", type=Path)
    ap.add_argument("--upload", action="store_true")
    a = ap.parse_args()
    meta = build(a.run)
    print(json.dumps(meta, indent=2))
    if a.upload:
        upload(a.run, meta)


if __name__ == "__main__":
    main()
