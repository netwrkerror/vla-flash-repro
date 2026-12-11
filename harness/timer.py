"""Wall-clock timing that is correct on CPU and on CUDA.

On CUDA, kernel launches are asynchronous: without a sync, a timer measures only the
launch. `measure` and `Stopwatch` call torch.cuda.synchronize() before reading the clock
at both start and stop. That is the same boundary upstream FLASH uses for
`sample_actions_ms` (realtime-vla-flash @ da6cecc, scripts/spec/spec_serve_policy.py).

Raw samples are always returned. Summaries are derived from them, never stored instead
of them.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any

from harness.stats import summarize

_VALID_DEVICES = ("cpu", "cuda")


def _sync(device: str) -> None:
    if device == "cuda":
        import torch  # lazy: harness must import without torch

        torch.cuda.synchronize()


def _check_device(device: str) -> None:
    if device not in _VALID_DEVICES:
        raise ValueError(f"device must be one of {_VALID_DEVICES}, got {device!r}")


class Stopwatch:
    """Context manager: `with Stopwatch("cuda") as sw: ...`, then read `sw.ms`."""

    def __init__(self, device: str = "cpu") -> None:
        _check_device(device)
        self.device = device
        self.ms: float | None = None
        self._t0 = 0

    def __enter__(self) -> "Stopwatch":
        _sync(self.device)
        self._t0 = time.perf_counter_ns()
        return self

    def __exit__(self, *exc: object) -> None:
        _sync(self.device)
        self.ms = (time.perf_counter_ns() - self._t0) / 1e6


def measure(
    fn: Callable[[], Any],
    *,
    warmup: int,
    iters: int,
    device: str = "cpu",
) -> dict[str, Any]:
    """Call fn() `warmup` times untimed, then `iters` times timed.

    Returns {"device", "warmup", "iters", "samples_ms", "summary"}.
    """
    _check_device(device)
    if warmup < 0 or iters < 1:
        raise ValueError(f"need warmup >= 0 and iters >= 1, got {warmup}, {iters}")
    for _ in range(warmup):
        fn()
    samples: list[float] = []
    for _ in range(iters):
        _sync(device)
        t0 = time.perf_counter_ns()
        fn()
        _sync(device)
        samples.append((time.perf_counter_ns() - t0) / 1e6)
    return {
        "device": device,
        "warmup": warmup,
        "iters": iters,
        "samples_ms": samples,
        "summary": summarize(samples),
    }
