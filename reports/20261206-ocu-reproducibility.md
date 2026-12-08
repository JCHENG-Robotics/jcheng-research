# OCU Generation-1 — reproducibility guide

> Offline only. These commands reproduce the OCU evidence; none contacts a robot,
> DDS domain or device.

## Environment

| Item | Value |
|---|---|
| OS | Ubuntu 24.04, Linux 7.0.0 |
| Python | 3.12.3 |
| ROS | Jazzy (`/opt/ros/jazzy`) |
| CPU / RAM | 16 cores / 27 GB |
| GPU | RTX 3060 6 GB (unused by OCU) |
| Network | used only for GitHub reads/pushes; no paid service |

Learning tests need `pyarrow==17.0.0` in this environment even though the
project declares `24.0.0`; install the declared version in a clean venv for a
release reproduction.

## Branches and SHAs

| Repository | Branch | Commit |
|---|---|---|
| jcheng-simulation | `feat/ocu-g1-offline-execution-20261206` | `b113e90` |
| jcheng-learning | `feat/ocu-g1-historical-experience-20261206` | `997320d` |
| jcheng-benchmark | `feat/ocu-g1-unified-benchmark-20261206` | `7d14a74` |
| jcheng-applications | `feat/ocu-g1-task-recovery-20261206` | `2dc62c6` |
| jcheng-system | `feat/ocu-g1-fault-injection-20261206` | `8a59171` |
| jcheng-research | `docs/ocu-g1-evidence-20261206` | (this commit) |

All branches are based on the default-branch SHAs recorded in
`experiments/20261206-ocu-g1-audit/baseline.json`.

## Commands

### Simulation

```bash
cd jcheng-simulation
python3 -m pytest -q tests
bash scripts/check_repo_gate.sh
bash scripts/ocu_offline_smoke.sh
source /opt/ros/jazzy/setup.bash
gz sdf -p ros2_ws/src/jcheng_simulation_robots/robots/armpi_ultra/worlds/ocu_lab_cell.sdf
```

### Learning

```bash
cd jcheng-learning
PYTHONPATH=src python3 -m pytest -q tests
bash scripts/check_repo_gate.sh
PYTHONPATH=src python3 scripts/ocu_b01_retrieval.py \
  --dataset /home/jerichocheng/datasets/jcheng-native/own-real-piper_x-20261129-000004 \
  --out evidence/20261206_ocu_b01
```

The experiment is deterministic for the recorded dataset fingerprint and split
seed. A different dataset root SHA invalidates the comparison.

### Benchmark

```bash
cd jcheng-benchmark
python3 -m pytest
bash scripts/check_repo_gate.sh
# adapters and runs: see docs/UNIFIED_PROTOCOL.md §7
```

### Applications

```bash
cd jcheng-applications
PYTHONPATH=src python3 -m pytest -q
bash scripts/check_repo_gate.sh
PYTHONPATH=src python3 scripts/ocu_offline_task.py
```

### System

```bash
cd jcheng-system
python3 -m pytest -q
bash scripts/check_repo_gate.sh
python3 scripts/ocu_fault_matrix.py --cycles 500
```

## Seeds and identifiers

| Artifact | Seed / identity |
|---|---|
| Simulation sweeps | seeds 0–9; scene hash in each record |
| OCU-B01 split | 20261206 |
| OCU-B01 run subsamples | 0, 1, 2 |
| OCU-B01 bootstrap | 10,000 draws, seed 0 |
| Benchmark v2 | seed 0; `run_id` over suite/dataset/SHA/config |
| Application batch | run ids `ocu-task-batch-000`…`009` |
| Fault soak | 500 cycles + 20 warm-up |

## Artifacts

| Artifact | Path |
|---|---|
| Simulation records | `jcheng-simulation/evidence/20261206_ocu_offline/` |
| Learning inventory/splits/results | `jcheng-learning/evidence/20261206_ocu_b01/` |
| Benchmark reports | `jcheng-benchmark/evidence/20261206_ocu_unified/` |
| Application runs | `jcheng-applications/evidence/20261206_ocu_task/` |
| System faults/soak | `jcheng-system/evidence/20261206_ocu_faults/` |
| Research matrix/protocol | `jcheng-research/experiments/20261206-ocu-*` |

## Known non-reproducibility

- Gazebo headless rendering and physics are not bit-reproducible across hosts,
  drivers or versions; no L2 run is claimed.
- The concurrent Skills/benchmark actor changed another checkout during the
  audit; OCU's worktree was isolated and is unaffected.
- Learning’s formal M2 checkpoint was not re-trained; OCU did not use it.
- The HXE/HXM image caches live outside the repositories and were not re-run.
- Any result whose dataset fingerprint or split manifest hash differs is a new
  result, not a reproduction.
