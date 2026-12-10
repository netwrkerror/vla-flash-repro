"""Modal app for the Realtime-VLA FLASH reproduction (arXiv 2605.13778).

Smoke stage only for now:
  prepare_checkpoints (CPU)  download pi0_libero + 4 drafts, convert for Triton and PyTorch
  tokenizer_check     (CPU)  --tokenizer-source local vs official PaliGemma token IDs
  smoke_gpu           (L40S) render check, bf16-norm check, and per backend
                             (triton, compiled): start server, 1 LIBERO episode, stop.

Local entrypoint:  tools/logrun.sh smoke -- uv run modal run modal_app.py::smoke
Remote outputs land on the `vla-flash-runs` volume under <run_id>/ and are pulled into
$LOGRUN_DIR/remote/.
"""

from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import time

import modal

UPSTREAM_REPO = "https://github.com/dexmal/realtime-vla-flash.git"
UPSTREAM_SHA = "da6ceccad603695a8a3d6fa14dd410c3aadb536f"
DRAFT_REPO = "Dexmal/RealtimeVLA-Flash"
DRAFT_REV = "77b9a6f88fb100230bc78cb4cb361bd2e586f9fb"
PI0_GS = "gs://openpi-assets/checkpoints/pi0_libero"
SUITES = ("libero_spatial", "libero_object", "libero_goal", "libero_10")

FLASH = "/opt/flash"
VS = "/opt/venv-server"  # Python 3.11, upstream uv.lock
VC = "/opt/venv-client"  # Python 3.8, LIBERO client
CK = "/ckpts"
RUNS = "/runs"
PI0_JAX = f"{CK}/openpi-cache/openpi-assets/checkpoints/pi0_libero"
PI0_TORCH = f"{CK}/pi0_libero_pytorch"
HF_TOK_DIR = f"{CK}/hf-tokenizer/paligemma-3b-pt-224"

LIBERO_CONFIG = f"""benchmark_root: {FLASH}/third_party/libero/libero/libero
bddl_files: {FLASH}/third_party/libero/libero/libero/bddl_files
init_states: {FLASH}/third_party/libero/libero/libero/init_files
datasets: {FLASH}/third_party/libero/libero/datasets
assets: {FLASH}/third_party/libero/libero/libero/assets
"""
EGL_VENDOR = '{"file_format_version" : "1.0.0", "ICD" : { "library_path" : "libEGL_nvidia.so.0" }}'

image = (
    # Ubuntu 22.04 like upstream examples/libero/Dockerfile. Debian trixie (glibc 2.41) refuses
    # to load the client's torch 1.11 libtorch_cpu.so (executable stack); smoke 20261209-0107.
    modal.Image.from_registry("ubuntu:22.04", add_python="3.11")
    .env({"DEBIAN_FRONTEND": "noninteractive"})
    # System deps follow upstream examples/libero/Dockerfile.
    .apt_install(
        "git", "git-lfs", "ffmpeg", "make", "g++", "clang", "curl",
        "libosmesa6-dev", "libgl1", "libegl1", "libglew-dev", "libglfw3-dev",
        "libgles2-mesa-dev", "libglib2.0-0", "libsm6", "libxrender1", "libxext6",
    )
    .pip_install("uv==0.12.0")
    .env({"UV_LINK_MODE": "copy", "GIT_LFS_SKIP_SMUDGE": "1"})
    .run_commands(
        f"git clone {UPSTREAM_REPO} {FLASH}",
        f"cd {FLASH} && git checkout {UPSTREAM_SHA} && git submodule update --init --recursive",
    )
    # Server venv: exactly upstream's uv.lock.
    .run_commands(
        f"cd {FLASH} && UV_PROJECT_ENVIRONMENT={VS} uv sync --frozen --python 3.11",
        # openpi's documented requirement for its PyTorch models.
        f"cp -r {FLASH}/src/openpi/models_pytorch/transformers_replace/* {VS}/lib/python3.11/site-packages/transformers/",
    )
    # Client venv: upstream examples/libero/README.md (non-Docker path).
    .run_commands(
        f"uv venv --python 3.8 {VC}",
        f"cd {FLASH} && uv pip sync --python {VC}/bin/python examples/libero/requirements.txt "
        "third_party/libero/requirements.txt --extra-index-url https://download.pytorch.org/whl/cu113 "
        "--index-strategy=unsafe-best-match",
        f"cd {FLASH} && uv pip install --python {VC}/bin/python -e packages/openpi-client -e third_party/libero",
    )
    .run_commands(
        "mkdir -p /opt/libero-config /usr/share/glvnd/egl_vendor.d",
        # One line: a literal newline inside RUN breaks Modal's Dockerfile parser.
        f"printf {shlex.quote(LIBERO_CONFIG.replace(chr(10), chr(92) + 'n'))} > /opt/libero-config/config.yaml",
        "cat /opt/libero-config/config.yaml",
        f"printf %s {shlex.quote(EGL_VENDOR)} > /usr/share/glvnd/egl_vendor.d/10_nvidia.json",
    )
    .env({
        "LIBERO_CONFIG_PATH": "/opt/libero-config",
        "OPENPI_DATA_HOME": f"{CK}/openpi-cache",
        "HF_HOME": f"{CK}/hf",
        "PYTHONUNBUFFERED": "1",
        "TOKENIZERS_PARALLELISM": "false",
    })
    # Patches last, so changing one doesn't rebuild the venvs.
    .add_local_dir("patches", "/opt/patches", copy=True)
    .run_commands(
        f"cd {FLASH} && for p in /opt/patches/*.patch; do git apply \"$p\" || exit 1; done",
        f"cd {FLASH} && git status --short > /opt/patches/applied_status.txt",
    )
    .add_local_dir("remote", "/opt/remote")
)

app = modal.App("vla-flash-repro", image=image)
ck_vol = modal.Volume.from_name("vla-flash-ckpts", create_if_missing=True)
runs_vol = modal.Volume.from_name("vla-flash-runs", create_if_missing=True)
VOLUMES = {CK: ck_vol, RUNS: runs_vol}


# ---------------------------------------------------------------------------------------
# helpers (run inside containers)
# ---------------------------------------------------------------------------------------

def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()


def _attempt_dir(base: Path) -> Path:
    """New attempt-N folder per function attempt, so a preemption restart never overwrites logs."""
    n = 1
    while (base / f"attempt-{n}").exists():
        n += 1
    d = base / f"attempt-{n}"
    d.mkdir(parents=True)
    return d


def _run(name: str, cmd: list[str] | str, logdir: Path, *, cwd: str = FLASH, env: dict | None = None,
         timeout: float | None = None) -> dict:
    """Run a command; keep stdout/stderr/command/exit code under logdir/name.*. Never raises."""
    logdir.mkdir(parents=True, exist_ok=True)
    shell = isinstance(cmd, str)
    (logdir / f"{name}.cmd").write_text(cmd if shell else shlex.join(cmd))
    full_env = {**os.environ, **(env or {})}
    t0 = time.perf_counter()
    rec = {"name": name, "start": _now()}
    with open(logdir / f"{name}.out", "w") as out, open(logdir / f"{name}.err", "w") as err:
        try:
            p = subprocess.run(cmd, shell=shell, cwd=cwd, env=full_env, stdout=out, stderr=err, timeout=timeout)
            rec["exit"] = p.returncode
        except subprocess.TimeoutExpired:
            rec["exit"] = "timeout"
    rec["seconds"] = round(time.perf_counter() - t0, 2)
    rec["end"] = _now()
    (logdir / f"{name}.exit").write_text(str(rec["exit"]))
    print(f"[{rec['end']}] {name}: exit={rec['exit']} {rec['seconds']}s", flush=True)
    return rec


def _json_from(path: Path):
    try:
        txt = path.read_text().strip()
        return json.loads(txt[txt.index("{"):]) if txt else None
    except Exception as exc:  # keep going; the raw file is preserved
        return {"parse_error": f"{type(exc).__name__}: {exc}"}


def _env_capture(logdir: Path) -> None:
    _run("nvidia-smi", "nvidia-smi -q -d PRODUCT,CLOCK,MEMORY,TEMPERATURE,POWER,PERFORMANCE || true", logdir)
    _run("nvidia-smi-L", "nvidia-smi -L || true", logdir)
    _run("freeze-server", f"uv pip freeze --python {VS}/bin/python", logdir)
    _run("freeze-client", f"uv pip freeze --python {VC}/bin/python", logdir)
    _run("upstream-git", f"git rev-parse HEAD && git submodule status && cat /opt/patches/applied_status.txt", logdir)
    _run("os", "cat /etc/os-release; uname -a; nproc; free -g", logdir)


# ---------------------------------------------------------------------------------------
# checkpoints (CPU)
# ---------------------------------------------------------------------------------------

@app.function(cpu=8, memory=65536, timeout=3 * 3600, volumes=VOLUMES)
def prepare_checkpoints(run_id: str) -> dict:
    logdir = _attempt_dir(Path(RUNS) / run_id / "prepare")
    env = {"JAX_PLATFORMS": "cpu"}
    py = f"{VS}/bin/python"
    steps = []

    def step(name, cmd, done: str, **kw):
        if Path(done).exists():
            steps.append({"name": name, "skipped": f"exists: {done}"})
            return True
        rec = _run(name, cmd, logdir, env=env, **kw)
        steps.append(rec)
        ck_vol.commit()
        return rec["exit"] == 0

    _env_capture(logdir)
    ok = step("download-pi0", [py, "-c", f"from openpi.shared import download; print(download.maybe_download({PI0_GS!r}))"],
              f"{PI0_JAX}/params")
    ok &= step("download-drafts", [py, "-c", (
        "from huggingface_hub import hf_hub_download\n"
        f"for s in {list(SUITES)!r}:\n"
        f"    print(hf_hub_download({DRAFT_REPO!r}, f'draft_{{s}}.pt', revision={DRAFT_REV!r}, local_dir='{CK}/drafts'))"
    )], f"{CK}/drafts/draft_libero_10.pt")
    if ok:
        step("convert-base-triton", [py, "scripts/spec/triton/convert_for_triton.py", "--mode", "base",
                                     "--jax-path", PI0_JAX, "--output", f"{CK}/converted/base"],
             f"{CK}/converted/base/base_weights.pkl")
        for s in SUITES:
            step(f"convert-draft-triton-{s}", [py, "scripts/spec/triton/convert_for_triton.py", "--mode", "draft",
                                               "--draft-ckpt", f"{CK}/drafts/draft_{s}.pt",
                                               "--output", f"{CK}/converted/draft_{s}"],
                 f"{CK}/converted/draft_{s}/draft_triton.pkl")
        if step("convert-pytorch", [py, "examples/convert_jax_model_to_pytorch.py", "--checkpoint-dir", PI0_JAX,
                                    "--config-name", "pi0_libero", "--output-path", PI0_TORCH,
                                    "--precision", "bfloat16"], f"{PI0_TORCH}/model.safetensors"):
            # The converter copies <checkpoint_dir>/../assets, which is the wrong level for this layout.
            if not Path(f"{PI0_TORCH}/assets").exists():
                shutil.copytree(f"{PI0_JAX}/assets", f"{PI0_TORCH}/assets")
                steps.append({"name": "copy-assets-pytorch", "exit": 0})
            # The converter loads with strict=False; check keys ourselves.
            step("verify-pytorch-keys", [py, "-c", (
                "import json, safetensors.torch as st\n"
                "from openpi.training import config as c\n"
                "from openpi.models_pytorch.pi0_pytorch import PI0Pytorch\n"
                "m = PI0Pytorch(c.get_config('pi0_libero').model)\n"
                f"sd = st.load_file('{PI0_TORCH}/model.safetensors')\n"
                "mk, fk = set(m.state_dict()), set(sd)\n"
                "print(json.dumps({'model_keys': len(mk), 'file_keys': len(fk), 'missing': sorted(mk - fk), "
                "'unexpected': sorted(fk - mk), 'file_dtypes': sorted({str(v.dtype) for v in sd.values()})}))"
            )], f"{logdir}/verify-pytorch-keys.exit")
        step("sha256", f"cd {CK} && find drafts converted pi0_libero_pytorch -type f ! -name '*.lock' | sort | "
                       f"xargs sha256sum > {CK}/MANIFEST.sha256 && cp {CK}/MANIFEST.sha256 {logdir}/",
             f"{CK}/MANIFEST.sha256")
    _run("du", f"du -sh {CK}/* || true", logdir)
    summary = {"run_id": run_id, "steps": steps, "finished": _now()}
    (logdir / "summary.json").write_text(json.dumps(summary, indent=2))
    ck_vol.commit()
    runs_vol.commit()
    return summary


@app.function(cpu=2, memory=8192, timeout=1800, volumes=VOLUMES)
def tokenizer_check(run_id: str) -> dict:
    logdir = _attempt_dir(Path(RUNS) / run_id / "tokenizer")
    rec = _run("tokenizer_check", [f"{VS}/bin/python", "/opt/remote/tokenizer_check.py", "--hf-dir", HF_TOK_DIR],
               logdir, env={"JAX_PLATFORMS": "cpu"})
    result = {"run": rec, "result": _json_from(logdir / "tokenizer_check.out")}
    (logdir / "summary.json").write_text(json.dumps(result, indent=2))
    ck_vol.commit()
    runs_vol.commit()
    return result


# ---------------------------------------------------------------------------------------
# GPU smoke
# ---------------------------------------------------------------------------------------

SMOKE_SETTINGS = {  # libero_spatial row of main_exp.json
    "tau_radius": 0.15, "t_list": [0.1, 0.05], "periodic_full_every_n_draft_rounds": 0,
    "enable_gripper_verify": True, "enable_gripper_post_verify": True,
}


def _server_cmd(backend: str, suite: str, draft_dir: str, port: int, *, force_full: bool = False,
                settings: dict | None = None) -> list[str]:
    # Every flag explicit (server defaults differ from the paper: tau 0.3, hf-mirror tokenizer).
    st = settings or SMOKE_SETTINGS
    return [
        f"{VS}/bin/python", "scripts/spec/spec_serve_policy.py",
        "--config", "pi0_libero", "--host", "127.0.0.1", "--port", str(port),
        "--checkpoint-dir", PI0_TORCH, "--jax-checkpoint-dir", PI0_JAX,
        "--base-triton-path", f"{CK}/converted/base", "--draft-triton-path", draft_dir,
        "--draft-checkpoint", f"{CK}/drafts/draft_{suite}.pt",
        "--task-suite-name", suite, "--backend", backend,
        "--tau-radius", str(st["tau_radius"]), "--t-list", *[str(t) for t in st["t_list"]],
        "--max-exec-steps", "12",
        "--periodic-full-every-n-draft-rounds", str(st["periodic_full_every_n_draft_rounds"]),
        "--enable-gripper-verify" if st["enable_gripper_verify"] else "--no-enable-gripper-verify",
        "--enable-gripper-post-verify" if st["enable_gripper_post_verify"] else "--no-enable-gripper-post-verify",
        "--force-full-each-round" if force_full else "--no-force-full-each-round",
        "--tokenizer-source", "local", "--hf-endpoint", "https://huggingface.co",
    ]


def _wait_healthy(proc: subprocess.Popen, port: int, timeout_s: float) -> tuple[bool, float]:
    import urllib.request

    t0 = time.perf_counter()
    while time.perf_counter() - t0 < timeout_s:
        if proc.poll() is not None:
            return False, time.perf_counter() - t0
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/healthz", timeout=3) as r:
                if r.status == 200:
                    return True, time.perf_counter() - t0
        except Exception:
            pass
        time.sleep(2)
    return False, time.perf_counter() - t0


def _stop(proc: subprocess.Popen) -> None:
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(30)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()


def _gpu_mem_mib() -> str:
    r = subprocess.run("nvidia-smi --query-gpu=memory.used,clocks.sm,clocks.mem,temperature.gpu,power.draw "
                       "--format=csv,noheader", shell=True, capture_output=True, text=True)
    return r.stdout.strip()


def _summarize_episode(client_dir: Path) -> dict:
    infer_files = sorted(client_dir.rglob("infer.jsonl"))
    if not infer_files:
        return {"error": "no infer.jsonl written"}
    recs = [json.loads(line) for line in infer_files[0].read_text().splitlines() if line.strip()]
    keys = ("infer_id", "frame_idx", "env_step", "route_type", "accepted_prefix_len", "chunk_exec_len",
            "sample_actions_ms", "client_roundtrip_ms", "encoder_ms", "vlm_prefill_ms", "draft_ms",
            "action_verify_ms", "full_fallback_ms", "total_ms", "policy_time_ms")
    first = {k: recs[0].get(k) for k in keys}
    warm = [r for r in recs[1:] if r.get("sample_actions_ms") is not None]
    by_route: dict = {}
    for r in warm:
        by_route.setdefault(r["route_type"], []).append(r["sample_actions_ms"])
    episodes = _json_from(next(iter(sorted(client_dir.rglob("episode_log.json"))), Path("/nonexistent")))
    return {
        "n_requests": len(recs),
        "first_request": first,
        "warm_by_route_ms": {k: {"n": len(v), "mean": round(sum(v) / len(v), 3), "min": round(min(v), 3),
                                 "max": round(max(v), 3)} for k, v in by_route.items()},
        "episode": (episodes[0] if isinstance(episodes, list) and episodes else episodes),
    }


# VLA_SKIP_GPU=1 (local only) leaves the L40S function out of the app, so the CPU stages can
# run on a workspace where GPU functions are not enabled yet.
GPU_ENABLED = not (modal.is_local() and os.environ.get("VLA_SKIP_GPU") == "1")


def _gpu_function(fn=None, *, timeout: int = 2 * 3600, memory: int = 32768):
    def wrap(f):
        return app.function(gpu="L40S", cpu=4, memory=memory, timeout=timeout, volumes=VOLUMES)(f) if GPU_ENABLED else f
    return wrap(fn) if fn is not None else wrap


@_gpu_function
def smoke_gpu(run_id: str, backends: list[str] = ("triton", "compiled")) -> dict:
    logdir = _attempt_dir(Path(RUNS) / run_id / "smoke")
    logdir.mkdir(parents=True, exist_ok=True)
    t_container = time.perf_counter()
    out: dict = {"run_id": run_id, "started": _now()}
    _env_capture(logdir)
    out["gpu"] = _gpu_mem_mib()

    # 1. Rendering: EGL first, osmesa fallback.
    client_env = {"PYTHONPATH": f"{FLASH}/third_party/libero:{FLASH}/packages/openpi-client/src"}
    out["render"] = {}
    mujoco_gl = None
    for gl in ("egl", "osmesa"):
        rec = _run(f"render-{gl}", [f"{VC}/bin/python", "/opt/remote/render_check.py", "60"], logdir,
                   env={**client_env, "MUJOCO_GL": gl, "PYOPENGL_PLATFORM": gl}, timeout=600)
        res = _json_from(logdir / f"render-{gl}.out")
        out["render"][gl] = {"run": rec, "result": res}
        if rec["exit"] == 0 and isinstance(res, dict) and res.get("image_std", 0) > 0 and mujoco_gl is None:
            mujoco_gl = gl
            break
    out["mujoco_gl"] = mujoco_gl
    runs_vol.commit()

    # 2. bf16 RMSNorm check.
    rec = _run("bf16_check", [f"{VS}/bin/python", "/opt/remote/bf16_check.py", "--ckpt-root", CK], logdir, timeout=1800)
    out["bf16"] = {"run": rec, "result": _json_from(logdir / "bf16_check.out")}
    runs_vol.commit()

    # 3. Per backend: server up, one LIBERO episode (libero_spatial task 0, trial 0, seed 7), down.
    suite, port = "libero_spatial", 8000
    out["backends"] = {}
    for backend in backends:
        bdir = logdir / backend
        bdir.mkdir(parents=True, exist_ok=True)
        draft_dir = f"/tmp/art/{backend}/draft_{suite}"  # local copy: server writes its prompt cache here
        shutil.copytree(f"{CK}/converted/draft_{suite}", draft_dir, dirs_exist_ok=True)
        cache_env = {"TORCHINDUCTOR_CACHE_DIR": f"/tmp/inductor/{backend}", "TRITON_CACHE_DIR": f"/tmp/triton/{backend}"}
        cmd = _server_cmd(backend, suite, draft_dir, port)
        (bdir / "server.cmd").write_text(shlex.join(cmd))
        res: dict = {"server_cmd": shlex.join(cmd)}
        t0 = time.perf_counter()
        with open(bdir / "server.out", "w") as so, open(bdir / "server.err", "w") as se:
            proc = subprocess.Popen(cmd, cwd=FLASH, env={**os.environ, **cache_env}, stdout=so, stderr=se)
            healthy, t_ready = _wait_healthy(proc, port, timeout_s=3600)
            res["server_startup_s"] = round(t_ready, 2)
            res["server_healthy"] = healthy
            if healthy:
                res["gpu_after_startup"] = _gpu_mem_mib()
                crec = _run("client", [f"{VC}/bin/python", "scripts/spec/spec_client_libero.py",
                                       "--host", "127.0.0.1", "--port", str(port),
                                       "--task-suite-name", suite, "--task", "0", "--num-trials-per-task", "1",
                                       "--seed", "7", "--video-out-path", str(bdir / "client"),
                                       "--run-name", backend],
                            bdir, env={**client_env, "MUJOCO_GL": mujoco_gl or "osmesa",
                                       "PYOPENGL_PLATFORM": mujoco_gl or "osmesa"}, timeout=1800)
                res["client"] = crec
                res["gpu_after_episode"] = _gpu_mem_mib()
                res["episode"] = _summarize_episode(bdir / "client")
            res["server_returncode_before_stop"] = proc.poll()
            _stop(proc)
        res["server_total_s"] = round(time.perf_counter() - t0, 2)
        (bdir / "summary.json").write_text(json.dumps(res, indent=2))
        out["backends"][backend] = res
        runs_vol.commit()
        # Keep the compile caches for later warm-start measurements.
        for k, v in cache_env.items():
            if Path(v).exists():
                subprocess.run(f"tar -C {v} -czf {CK}/{k.lower()}-{backend}.tgz .", shell=True)
        ck_vol.commit()

    out["container_s"] = round(time.perf_counter() - t_container, 2)
    out["finished"] = _now()
    (logdir / "summary.json").write_text(json.dumps(out, indent=2))
    runs_vol.commit()
    return out


# ---------------------------------------------------------------------------------------
# experiment shards (run.py)
# ---------------------------------------------------------------------------------------

CACHE_ARCHIVES = {  # restored into one shared local dir per kind, from the smoke run
    "/tmp/cache/inductor": ["torchinductor_cache_dir-compiled.tgz", "torchinductor_cache_dir-triton.tgz"],
    "/tmp/cache/triton": ["triton_cache_dir-compiled.tgz", "triton_cache_dir-triton.tgz"],
}


def _cache_archives(restore_set: str = "all") -> dict[str, list[Path]]:
    """"smoke": the 4 smoke archives only (what the reduced-run rows restored).
    "all": smoke + every per-shard archive saved by earlier runs (cache/<run_id>/...)."""
    out = {d: [Path(CK) / n for n in names] for d, names in CACHE_ARCHIVES.items()}
    if restore_set == "all":
        for kind, d in (("inductor", "/tmp/cache/inductor"), ("triton", "/tmp/cache/triton")):
            out[d] += sorted(Path(CK, "cache").glob(f"*/*-{kind}.tgz"))
    return out


def _count_files(d: str) -> int:
    return sum(len(fs) for _, _, fs in os.walk(d)) if Path(d).exists() else 0


@_gpu_function(timeout=int(os.environ.get("VLA_SHARD_TIMEOUT_S", "3480")),  # set by run.py per mode
               memory=int(os.environ.get("VLA_SHARD_MEMORY_MB", "32768")))
def run_shard(spec: dict) -> dict:
    """One container, one suite: run spec["methods"] in order, a fresh server per method.

    spec: run_id, shard_id, suite, settings (main_exp.json row), methods [{name, backend,
    force_full}], tasks, trials, seed, server_timeout_s, client_timeout_s {backend: s},
    restore_cache (bool).
    """
    base = Path(RUNS) / spec["run_id"] / "shards" / spec["shard_id"]
    logdir = _attempt_dir(base)
    (logdir / "spec.json").write_text(json.dumps(spec, indent=2))
    t_container = time.perf_counter()
    out: dict = {"spec": spec, "attempt_dir": logdir.name, "started": _now(), "methods": {}}
    _env_capture(logdir)
    _run("main_exp_sha256", "sha256sum scripts/spec/exp/config/main_exp.json", logdir)
    runs_vol.commit()

    cache = {"restored": {}, "files_after_restore": {}}
    for d, srcs in _cache_archives(spec.get("restore_set", "all")).items():
        Path(d).mkdir(parents=True, exist_ok=True)
        for src in srcs:
            ok = False
            if spec.get("restore_cache", True) and src.exists():
                ok = subprocess.run(["tar", "-xzf", str(src), "-C", d]).returncode == 0
            cache["restored"][str(src.relative_to(CK))] = ok
        cache["files_after_restore"][d] = _count_files(d)
    out["cache"] = cache
    cache_env = {"TORCHINDUCTOR_CACHE_DIR": "/tmp/cache/inductor", "TRITON_CACHE_DIR": "/tmp/cache/triton"}
    client_env = {"PYTHONPATH": f"{FLASH}/third_party/libero:{FLASH}/packages/openpi-client/src",
                  "MUJOCO_GL": "egl", "PYOPENGL_PLATFORM": "egl"}
    suite, port = spec["suite"], 8000

    for m in [*spec["methods"], *spec.get("diagnostics", [])]:
        mdir = logdir / m["name"]
        mdir.mkdir(parents=True, exist_ok=True)
        draft_dir = f"/tmp/art/{m['name']}/draft_{suite}"  # server writes its prompt cache here
        shutil.copytree(f"{CK}/converted/draft_{suite}", draft_dir, dirs_exist_ok=True)
        cmd = _server_cmd(m["backend"], suite, draft_dir, port, force_full=m["force_full"], settings=spec["settings"])
        proc_cache_env = cache_env
        if spec.get("isolate_cache"):  # diagnostic 3: each process gets its own cache copy (or none)
            pc = Path("/tmp/cache-proc") / m["name"]
            shutil.rmtree(pc, ignore_errors=True)
            for kind in ("inductor", "triton"):
                if m.get("cache_mode") == "empty":
                    (pc / kind).mkdir(parents=True)
                else:
                    shutil.copytree(f"/tmp/cache/{kind}", pc / kind)
            proc_cache_env = {"TORCHINDUCTOR_CACHE_DIR": str(pc / "inductor"), "TRITON_CACHE_DIR": str(pc / "triton")}
        server_env = {**os.environ, **proc_cache_env}
        if m.get("launcher"):  # diagnostic: our launcher wraps upstream's unmodified server
            cmd[1] = m["launcher"]
            server_env.update({**m.get("env", {}), "DIAG_OUT": str(mdir / "diag")})
        (mdir / "server.cmd").write_text(shlex.join(cmd))
        cache_dirs = list(proc_cache_env.values())
        res: dict = {"method": m, "server_cmd": shlex.join(cmd), "start": _now(), "gpu_before": _gpu_mem_mib(),
                     "cache_env": proc_cache_env, "cache": {"files_before": {d: _count_files(d) for d in cache_dirs}}}
        t0 = time.perf_counter()
        with open(mdir / "server.out", "w") as so, open(mdir / "server.err", "w") as se:
            proc = subprocess.Popen(cmd, cwd=FLASH, env=server_env, stdout=so, stderr=se)
            healthy, t_ready = _wait_healthy(proc, port, timeout_s=spec["server_timeout_s"])
            res["server_startup_s"], res["server_healthy"] = round(t_ready, 2), healthy
            if healthy:
                res["client"] = _run("client", [
                    f"{VC}/bin/python", "scripts/spec/spec_client_libero.py", "--host", "127.0.0.1",
                    "--port", str(port), "--task-suite-name", suite, "--task", m.get("tasks", spec["tasks"]),
                    "--num-trials-per-task", str(m.get("trials", spec["trials"])), "--seed", str(spec["seed"]),
                    "--video-out-path", str(mdir / "client"), "--run-name", m["name"],
                ], mdir, env=client_env, timeout=spec["client_timeout_s"][m["backend"]])
                res["gpu_after"] = _gpu_mem_mib()
            res["server_returncode_before_stop"] = proc.poll()
            _stop(proc)
        res["method_total_s"] = round(time.perf_counter() - t0, 2)
        res["cache"]["files_after"] = {d: _count_files(d) for d in cache_dirs}
        res["cache"]["new_files"] = {d: res["cache"]["files_after"][d] - res["cache"]["files_before"][d]
                                     for d in cache_dirs}
        res["end"] = _now()
        (mdir / "summary.json").write_text(json.dumps(res, indent=2))
        out["methods"][m["name"]] = res
        runs_vol.commit()

    # Save this container's compile caches for later runs (the pilot's were not kept).
    save_dir = Path(CK) / "cache" / spec["run_id"]
    out["cache_saved"] = {}
    for kind, d in (("inductor", "/tmp/cache/inductor"), ("triton", "/tmp/cache/triton")) if spec.get("save_cache", True) else ():
        save_dir.mkdir(parents=True, exist_ok=True)
        dst = save_dir / f"{spec['shard_id']}-{kind}.tgz"
        rc = subprocess.run(["tar", "-C", d, "-czf", str(dst), "."]).returncode
        out["cache_saved"][dst.name] = rc == 0
    ck_vol.commit()

    out["container_s"] = round(time.perf_counter() - t_container, 2)
    out["finished"] = _now()
    (logdir / "shard_summary.json").write_text(json.dumps(out, indent=2))
    runs_vol.commit()
    return out


# ---------------------------------------------------------------------------------------
# local entrypoints
# ---------------------------------------------------------------------------------------

def _pull(run_id: str) -> None:
    dest = Path(os.environ.get("LOGRUN_DIR", f"logs/{run_id}")) / "remote"
    dest.mkdir(parents=True, exist_ok=True)
    subprocess.run(["modal", "volume", "get", "--force", "vla-flash-runs", f"/{run_id}", str(dest)], check=False)


@app.local_entrypoint()
def smoke(skip_prepare: bool = False, skip_gpu: bool = False) -> None:
    run_id = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d-%H%M") + "-smoke"
    print(f"run_id={run_id}")
    results: dict = {"run_id": run_id}
    try:
        prep_ok = True
        if not skip_prepare:
            results["prepare"] = prepare_checkpoints.remote(run_id)
            print(json.dumps(results["prepare"], indent=2))
            prep_ok = all(s.get("exit", 0) == 0 for s in results["prepare"]["steps"])
        results["tokenizer"] = tokenizer_check.remote(run_id)
        print(json.dumps(results["tokenizer"], indent=2))
        if not prep_ok:
            print("prepare had failing steps; GPU smoke not started")
        elif not GPU_ENABLED:
            print("VLA_SKIP_GPU=1: GPU smoke not part of this app run")
        elif not skip_gpu:
            results["smoke"] = smoke_gpu.remote(run_id)
            print(json.dumps(results["smoke"], indent=2))
    finally:
        _pull(run_id)
