"""LIBERO render + sim-speed check (client venv, Python 3.8). MUJOCO_GL comes from the env.

Builds libero_spatial task 0 at 256x256 like upstream's client, sets init state 0, takes
N dummy steps, and reports per-step wall time. Prints one JSON object on stdout.
"""

import json
import os
import sys
import time

import numpy as np
from libero.libero import benchmark, get_libero_path
from libero.libero.envs import OffScreenRenderEnv

N_STEPS = int(sys.argv[1]) if len(sys.argv) > 1 else 60


def main():
    t0 = time.perf_counter()
    suite = benchmark.get_benchmark_dict()["libero_spatial"]()
    task = suite.get_task(0)
    bddl = os.path.join(get_libero_path("bddl_files"), task.problem_folder, task.bddl_file)
    env = OffScreenRenderEnv(bddl_file_name=bddl, camera_heights=256, camera_widths=256)
    env.seed(7)
    env.reset()
    obs = env.set_init_state(suite.get_task_init_states(0)[0])
    t_setup = time.perf_counter() - t0
    dts = []
    for _ in range(N_STEPS):
        s = time.perf_counter()
        obs, _, _, _ = env.step([0.0] * 6 + [-1.0])
        dts.append(time.perf_counter() - s)
    img = obs["agentview_image"]
    env.close()
    dts_ms = np.asarray(dts) * 1000.0
    print(json.dumps({
        "mujoco_gl": os.environ.get("MUJOCO_GL"),
        "task": str(task.language),
        "setup_s": round(t_setup, 3),
        "n_steps": N_STEPS,
        "step_ms_mean": round(float(dts_ms.mean()), 3),
        "step_ms_p50": round(float(np.percentile(dts_ms, 50)), 3),
        "step_ms_p90": round(float(np.percentile(dts_ms, 90)), 3),
        "image_shape": list(img.shape),
        "image_mean": round(float(img.mean()), 3),
        "image_std": round(float(img.std()), 3),
    }))


if __name__ == "__main__":
    main()
