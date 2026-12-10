"""Diagnostic 2 (latency-only): why is the compiled FLASH verify slow? Never a Table 1 row.

Launches upstream's unmodified scripts/spec/spec_serve_policy.py (same CLI args) after
wrapping two methods of upstream's CompiledSpecVerifyRuntime:
  run_verify_semantics_with_timing  (the compiled verify: spec_model._action_stage)
  run_full_with_timing              (compiled prefill + 10-step denoise, for comparison)
Per kind, calls [0, SKIP) are left alone (warmup), the next N are timed with CUDA syncs,
and the N after that run under torch.profiler. Also enables torch logs for graph breaks,
recompiles, perf hints and cudagraphs (whichever names this torch version accepts) and
dumps torch._dynamo counters (graph breaks, recompiles, cudagraph skips).
Output: $DIAG_OUT/diag_verify.json, rewritten after every recorded call.
"""

from __future__ import annotations

import collections
import functools
import json
import os
from pathlib import Path
import runpy
import sys
import time
import traceback

FLASH = os.environ.get("FLASH_ROOT", "/opt/flash")
OUT = Path(os.environ["DIAG_OUT"])
SKIP = int(os.environ.get("DIAG_SKIP", "8"))
N = int(os.environ.get("DIAG_N", "20"))
WRAP = os.environ.get("DIAG_WRAP", "1") != "0"  # 0 = logs + counters only (diagnostic 3)
LOGS = os.environ.get("DIAG_LOGS", "1") != "0"  # 0 = no torch._logging.set_logs calls (diagnostic 3c)
DUMP = os.environ.get("DIAG_DUMP", "1") != "0"  # 0 = no counter dumps at all (bare launcher)
sys.path.insert(0, FLASH)
os.chdir(FLASH)

import torch  # noqa: E402

STATE: dict = {"calls": {"verify": 0, "full": 0}, "records": {"verify": [], "full": []},
               "logs_enabled": [], "errors": [], "config": {"skip": SKIP, "n": N, "wrap": WRAP, "logs": LOGS, "dump": DUMP}}


def _enable_logs() -> None:
    import inspect

    params = inspect.signature(torch._logging.set_logs).parameters
    for name in ("graph_breaks", "recompiles", "perf_hints", "cudagraphs", "cudagraph_static_inputs"):
        if name in params:
            try:
                torch._logging.set_logs(**{name: True})
                STATE["logs_enabled"].append(name)
            except Exception as exc:  # report, keep going
                STATE["errors"].append(f"set_logs({name}): {exc}")


def _counters() -> dict:
    try:
        from torch._dynamo.utils import counters

        return {k: {str(kk): vv for kk, vv in v.items()} for k, v in counters.items()}
    except Exception as exc:
        return {"error": str(exc)}


def _dump() -> None:
    STATE["dynamo_counters"] = _counters()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "diag_verify.json").write_text(json.dumps(STATE, indent=2, default=str))


def _profile_summary(prof) -> dict:
    from torch.autograd import DeviceType

    ev = prof.events()
    kernels = [e for e in ev if e.device_type == DeviceType.CUDA]
    names = collections.Counter(e.name for e in ev)
    api = {k: v for k, v in names.items() if k in ("cudaLaunchKernel", "cuLaunchKernel", "cudaGraphLaunch",
                                                    "cudaMemcpyAsync", "cudaStreamSynchronize",
                                                    "cudaDeviceSynchronize", "cudaMemsetAsync")}
    regions = {k: v for k, v in names.items() if "Compiled" in k or "CompiledFxGraph" in k or "cudagraph" in k.lower()}
    top = prof.key_averages().table(sort_by="self_cpu_time_total", row_limit=12)
    return {
        "cuda_kernels": len(kernels),
        "cuda_kernel_ms": round(sum(getattr(e, "device_time_total", 0.0) for e in kernels) / 1e3, 4),
        "runtime_api_counts": api,
        "compiled_region_counts": regions,
        "top_by_self_cpu": top,
    }


def _wrap(kind: str, fn):
    @functools.wraps(fn)
    def inner(self, *args, **kwargs):
        i = STATE["calls"][kind]
        STATE["calls"][kind] += 1
        if i < SKIP or i >= SKIP + 2 * N:
            return fn(self, *args, **kwargs)
        phase = "timed" if i < SKIP + N else "profiled"
        rec: dict = {"i": i, "phase": phase}
        try:
            if phase == "timed":
                torch.cuda.synchronize()
                t0 = time.perf_counter()
                out = fn(self, *args, **kwargs)
                torch.cuda.synchronize()
                rec["wall_ms"] = round((time.perf_counter() - t0) * 1e3, 4)
            else:
                from torch.profiler import ProfilerActivity, profile

                torch.cuda.synchronize()
                t0 = time.perf_counter()
                with profile(activities=[ProfilerActivity.CPU, ProfilerActivity.CUDA]) as prof:
                    out = fn(self, *args, **kwargs)
                    torch.cuda.synchronize()
                rec["wall_ms_under_profiler"] = round((time.perf_counter() - t0) * 1e3, 4)
                rec.update(_profile_summary(prof))
            if isinstance(out, tuple) and len(out) == 2 and isinstance(out[1], dict):
                rec["upstream_timing"] = out[1]
        except Exception:
            STATE["errors"].append(traceback.format_exc())
            raise
        finally:
            STATE["records"][kind].append(rec)
            _dump()
        return out

    return inner


def _periodic_dump(every_s: float = 10.0) -> None:
    import threading

    def loop():
        while True:
            time.sleep(every_s)
            try:
                _dump()
            except Exception:
                pass

    threading.Thread(target=loop, daemon=True).start()


def main() -> None:
    if LOGS:
        _enable_logs()
    from scripts.spec.triton import triton_pi0_runtime as rt

    if WRAP:
        cls = rt.CompiledSpecVerifyRuntime
        cls.run_verify_semantics_with_timing = _wrap("verify", cls.run_verify_semantics_with_timing)
        cls.run_full_with_timing = _wrap("full", cls.run_full_with_timing)
    if DUMP:
        _dump()
        _periodic_dump()
    sys.argv = ["scripts/spec/spec_serve_policy.py", *sys.argv[1:]]
    runpy.run_path(f"{FLASH}/scripts/spec/spec_serve_policy.py", run_name="__main__")


if __name__ == "__main__":
    main()
