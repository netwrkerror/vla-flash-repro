# Superseded rows (D-013, 2026-12-10)

The **compiled-backend rows** of this run, **Torch-π0 (`torch`) and FLASH-π0 (`flash`)**, in both
the same-GPU (`paired__*`) and per-method (`main__*`) shards, are **superseded** by the full run.
They are kept unchanged, and are reported in the README as the "documented launch" result.

Why: these servers were started as upstream documents (`python scripts/spec/spec_serve_policy.py`).
Diagnostics 3/3c (`results/diag3/diag3.md`) showed that, in our environment, this launch runs
FLASH-π0's compiled verification at 16-33 ms, while starting the same unmodified script through
a thin launcher (`remote/diag_verify_server.py`, bare mode) runs it at ~4-5 ms. The compile
cache does not matter (an empty cache was just as slow). From the full run on, all four
methods use the bare launcher (D-013).

**Still valid:** the Triton-backend rows (`triton`, `flash_triton`). The launcher does not change
their latency (diag 3c: within 0.2 ms). Success rates of all rows remain valid as measured
under the documented launch.
