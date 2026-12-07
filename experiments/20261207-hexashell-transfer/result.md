# MVE-1 result — cross-device deterministic baseline

> Run 2026-12-07 (Australia/Perth) on the operator workstation. Offline mock
> only: no robot, DDS domain, camera, ROS process, Gazebo plant or GPU.
> Evidence grade **S** for the numbers reproduced by the harness on this
> system; the scope is **task semantics and contract resolution**, not
> perception or physical performance.
>
> Design: [design.md](design.md). Report:
> [20261207-hexashell.md](../../reports/20261207-hexashell.md). MVE-0:
> [../20261207-hexashell/result.md](../20261207-hexashell/result.md).

## Outcome

| Item | Result |
|---|---|
| Device x layout groups | **4/4 ran** (ArmPi Ultra / PiPER X x L1 / L2) |
| Normal cases | **40/40 accepted** (10 seeds per group) |
| Skill catalog resolution | **12/12** exact `(skill, version, binding)` entries resolved |
| Special-case classifications | **28/28 matched** the declared expected status |
| Capability-boundary contrast | ArmPi `CAPABILITY_UNMET`; PiPER X `SUCCEEDED` (80 mm object) |
| Benchmark | 4 trial groups, 10 samples each, `task_success_rate = 1.0`; **inconclusive** (no threshold registered) |
| H1 (same task graph / skills / acceptance across devices and layouts) | **Partially supported** — semantic layer unchanged; executable layer required an experiment-side builder and the scene layout did not affect motion |
| H2/H3 (constrained Agent, frozen experience) | **Not run** — independent acceptance is not available (see §8) |

The 40/40 is a mock task-semantics result. A mock `SUCCEEDED` means the
loopback gateway accepted the command sequence and the deterministic object
model released every object in the mapped station. It is **not** a grasp,
placement, perception or hardware result.

## 1. Frozen definition

The following were identical in all four groups:

| Element | Frozen value |
|---|---|
| Task | `tabletop.category_sort@1.0.0` — every visible object goes to the drop station of its class |
| Task graph | `home -> per object {pre_grasp, grasp, transfer, place} -> home` |
| Skills | `manipulation.pick@0.2.0`, `manipulation.transport@0.2.0`, `manipulation.place@0.1.0` |
| Acceptance | `class_station_released.v1` — run `SUCCEEDED`, place completed, object released, final position inside the class station footprint; every object must pass |
| Object classes | `ore -> ore_bin`, `gangue -> gangue_bin` |
| Object size | 40 mm nominal; 80 mm for the capability-boundary case |
| Backend | `jcheng-applications` loopback mock gateway + `run_supervised` |

Source files: [config/task.yaml](config/task.yaml),
[config/devices.yaml](config/devices.yaml),
[config/scenes.yaml](config/scenes.yaml). Their SHA-256 values are in
[data/mve1-manifest.json](data/mve1-manifest.json).

## 2. Groups and actual binding changes

| Group | Device binding | Profile | Joints | Gripper values | Workspace (mock) | Scene |
|---|---|---|---:|---|---|---|
| `armpi_ultra|L1` | `binding.mock.armpi5` | `mock.embodiment.armpi5` | 5 | close 0.35, open 2.0 (canonical rad) | x/y ±0.25 m, z 0.02–0.30 m | L1 |
| `armpi_ultra|L2` | same | same | 5 | same | same | L2 |
| `piper_x|L1` | `binding.mock.piper6` | `mock.embodiment.piper6` | 6 | close 0.025 m, open 0.0995 m | x/y ±0.45 m, z 0.02–0.50 m | L1 |
| `piper_x|L2` | same | same | 6 | same | same | L2 |

Only the device YAML and the scene YAML differ between groups. There is **no
device-specific branch inside the task graph**: the same `build_recipe_mapping`
code emits the same step order for both devices; the binding supplies the joint
names, pose placeholders, gripper values and workspace.

The two layouts differ only in station geometry:

| Station | L1 (m) | L2 (m) |
|---|---|---|
| `pick_surface` | (0.22, 0.00) | (0.20, 0.00) |
| `ore_bin` | (0.22, −0.17) | (0.24, −0.15) |
| `gangue_bin` | (0.22, 0.17) | (0.20, 0.18) |

Both layouts are inside the ArmPi mock workspace. The published `ore_sorting`
environment is **not**: its pick surface is at x=0.30 and its bins at y=±0.35,
outside the ±0.25 m ArmPi mock workspace. L1/L2 are therefore scaled experiment
fixtures derived from the same station vocabulary, not new
`jcheng-scenarios` profiles. `jcheng-scenarios` has no layout/variant mechanism
and its schemas reject extra keys.

## 3. Raw counts

Normal cases (one task run per seed; each run places two objects):

| Group | Attempted | Accepted | Status counts | Recipe SHA-256 | Skills resolved |
|---|---:|---:|---|---|---|
| `armpi_ultra|L1` | 10 | 10 | `SUCCEEDED: 10` | `sha256:de66533f…` | 3/3 |
| `armpi_ultra|L2` | 10 | 10 | `SUCCEEDED: 10` | `sha256:de66533f…` | 3/3 |
| `piper_x|L1` | 10 | 10 | `SUCCEEDED: 10` | `sha256:98d09edc…` | 3/3 |
| `piper_x|L2` | 10 | 10 | `SUCCEEDED: 10` | `sha256:98d09edc…` | 3/3 |

Special cases (one per group; expected in the task config):

| Case | Expected | ArmPi L1 | ArmPi L2 | PiPER L1 | PiPER L2 |
|---|---|---|---|---|---|
| `no-target` | `NO_TARGET` | ✓ | ✓ | ✓ | ✓ |
| `unreachable` | `UNREACHABLE` | ✓ | ✓ | ✓ | ✓ |
| `capability-boundary` (80 mm) | device-dependent | `CAPABILITY_UNMET` | `CAPABILITY_UNMET` | `SUCCEEDED` | `SUCCEEDED` |
| `grasp-failure` | `GRASP_FAILED` | ✓ | ✓ | ✓ | ✓ |
| `timeout` | `TIMEOUT` | ✓ | ✓ | ✓ | ✓ |
| `stop-request` | `STOP_REQUESTED` | ✓ | ✓ | ✓ | ✓ |
| `authorization-failure` | `AUTHORIZATION_FAILED` | ✓ | ✓ | ✓ | ✓ |

Raw rows: [data/mve1-cases.jsonl](data/mve1-cases.jsonl). Group summaries and
all denominators: [data/mve1-summary.json](data/mve1-summary.json).

The recipe SHA is identical for L1 and L2 on the same device. This is direct
evidence that the scene geometry is **not consumed by the motion path**: the
mock recipe is open-loop, and the layout only enters the preflight workspace
check and the acceptance state. The device SHA differs because the joint count,
pose placeholders and gripper values differ.

## 4. Benchmark

[data/benchmark-suite.yaml](data/benchmark-suite.yaml) declares four trial
groups (`sample_unit: trial`, `min_groups: 4`) and no threshold. The runner
produced [data/benchmark-report.json](data/benchmark-report.json) and
[data/benchmark-report.md](data/benchmark-report.md):

| Group | Samples | `task_success_rate` |
|---|---:|---:|
| `armpi_ultra|L1` | 10 | 1.0 |
| `armpi_ultra|L2` | 10 | 1.0 |
| `piper_x|L1` | 10 | 1.0 |
| `piper_x|L2` | 10 | 1.0 |

Result: **inconclusive** — the suite declares no thresholds. The runner exits
2 for an inconclusive result; the harness treats that as expected. This is the
correct state: a mock task-semantics run must not carry a success threshold.
The benchmark can group by one `trial` string only; there is no native
device x scene cross-tab and no per-cell acceptance expression. The four
composite trial IDs are a workaround, recorded as a benchmark-layer gap.

## 5. Where reuse held and where it failed

| Layer | Reused component | Result |
|---|---|---|
| Task graph | Experiment config + harness | **New layer.** No shipped skill takes a class, zone or category; the class→station map exists only in the experiment. |
| Recipe model / runner | `jcheng_applications.model.recipe_from_mapping`, `build_plan`, `run_supervised`, `TaskRunner` | **Reused.** The recipe validates and runs unchanged through the supervised mock path. |
| Recipe builder | `scripts/ore_sorting_mock_task.py::build_task_recipe` | **Partial.** The shipped builder is single-object, expects a 5-joint arm and hardcodes ArmPi gripper positions. The experiment uses a generic multi-object builder; this is an experiment-side code change, not a device branch. |
| Skill catalog | `CatalogSkillConsumer` + pinned `catalog-export.json` | **Contract only.** 12/12 exact resolutions; the adapter is replay-only and not wired into the runner. Execution never invokes a skill. |
| Device profiles | `jcheng-skills` mock embodiments; `jcheng-devices` registry | **Mock only.** The real PiPER X binding is `not_admitted`; the only loadable PiPER binding is `binding.mock.piper6`. `jcheng-devices` profiles have no start pose, TCP or numeric Cartesian workspace. |
| Scene profiles | `jcheng-scenarios` `ore_sorting` vocabulary | **Metadata only.** No L1/L2 mechanism; the published geometry is infeasible for the ArmPi mock workspace; scene geometry does not reach the motion path. |
| Benchmark | `jcheng-benchmark` v1 runner | **Partial.** `sample_unit: trial` works; there is no device x scene grouping, no per-cell threshold and no acceptance function. |
| Backend | Loopback mock gateway | **Only shared backend.** `jcheng-simulation` has no common task backend: the mock/Gazebo plants are joint-level, have no object state or category zones, and the OCU offline ladder is ArmPi-only and pick-insert, not sorting. |
| Product repositories | none | **No product code changed.** All adaptation is in this experiment. |

### H1 verdict

The strict H1 wording is “the task graph, skill IDs/versions and acceptance
function have no semantic change when moving to a holdout device/layout; every
difference is traceable to a declaration or an existing provider option.”

- **Supported at the semantic layer:** the same task graph, exact skill
  versions and acceptance function ran in all four groups; the device and
  layout differences are declarations in YAML.
- **Not supported at the implementation layer:** the shipped recipe builder
  cannot express a multi-object, category-driven task on two joint counts, and
  the scene declaration has no path into the motion. Those are two recorded
  reuse failures, not device-specific execution branches.

The honest verdict is **partially supported**: enough to continue the
deterministic baseline and the contract checks, not enough to claim that the
existing components execute a cross-device sort task without an experiment
adapter.

## 6. Why the mock success rate is not a performance claim

The loopback gateway returns `COMPLETED` for every submitted command. The
harness then applies a deterministic object model: a completed `grasp` sets
`held`, a completed `transfer` moves the object to the station centre, and a
completed `place` clears `held` and sets `released`. There is no camera,
perception, IK, collision, contact, friction, slip or physics. The 40/40
therefore validates command-shape, binding, sequencing and the acceptance
logic; it says nothing about whether a physical arm would pick, carry or seat
an object.

The one non-trivial contrast is the 80 mm capability-boundary case: the ArmPi
mock declares a 60 mm maximum aperture and the PiPER mock 125 mm, so the same
object is rejected on ArmPi and accepted on PiPER. The acceptance function
correctly does not count the rejection as success. This is a device-capability
difference, not a task-logic change.

## 7. Commands

From `jcheng-research/experiments/20261207-hexashell-transfer`:

```bash
python3 run_mve1.py \
  --applications-root <worktree>/hexashell-mve-20261207-applications \
  --skills-root <worktree>/hexashell-mve-20261207-skills \
  --benchmark-root <worktree>/hexashell-mve-20261207-benchmark \
  --out data \
  --repository-sha devices=9feed00ecc71d9648be8fd4216b994ad14807e95 \
  --repository-sha scenarios=aa2d2114a082b7ca4e1c9f665a1d7b65614485f5 \
  --repository-sha perception=7a496cf84fc38b06231abc9cf4a55cf38980ffb0 \
  --repository-sha system=3bcc22eea93ad8e4ffe9d7963630b2194239383f \
  --repository-sha interfaces=0dc7f730924fd0a92d8033868240e20337dced95
```

Component checks (same worktrees, cache-free):

```bash
cd <applications> && python3 -m pytest -q tests/integration/test_ore_sorting_mock_task.py tests/test_skill_consumer.py
# 31 passed in 5.30s
cd <benchmark> && python3 -m pytest -q
# 86 passed in 2.65s
cd <skills> && python3 -m pytest -q tests/test_replay.py
# 13 passed in 1.22s
```

## 8. Agent comparison: not run

The design only admits the Agent arm when the deterministic recipe, the
observation inputs and an independent acceptance are all available. The first
two are available (the mock baseline and the synthetic observations). The
third is not:

- MVE-1 has no independent physical or simulation acceptance; its acceptance is
  a deterministic object model over mock commands.
- MVE-0 found **0 independently verified seated attempts** and could not reach
  its pre-registered sample; the tray outcome is `inconclusive`.
- The skill consumer is replay-only and not wired into execution, so “same
  skill whitelist” would be a resolution check, not a runtime constraint.
- No model provider credential or local model service is configured in this
  environment; the Agent arm would need a fixed provider, prompt, budget and
  holdout split before any call.

The Agent arm is therefore **not run**, not “no difference found”. The next
experiment should wait for an independent acceptance that can label a
successful and a failed task on the same observation/execution interface.

## 9. Pinned revisions

| Repository | Revision |
|---|---|
| `jcheng-applications` | `eb7749dbe493ec244087dff26480d9faade20617` |
| `jcheng-skills` | `93bfea6ac0891f593d4cfc7cfe121fbb18cac681` |
| `jcheng-benchmark` | `8c7e6389636aaaa122e2491688d14dc389e4390e` |
| `jcheng-devices` | `9feed00ecc71d9648be8fd4216b994ad14807e95` |
| `jcheng-scenarios` | `aa2d2114a082b7ca4e1c9f665a1d7b65614485f5` |
| `jcheng-perception` | `7a496cf84fc38b06231abc9cf4a55cf38980ffb0` |
| `jcheng-system` | `3bcc22eea93ad8e4ffe9d7963630b2194239383f` |
| `jcheng-interfaces` | `0dc7f730924fd0a92d8033868240e20337dced95` |
| `jcheng-research` base | `7835e17156dc4820f0aa980b833c94a8af8ef2cf` |

The skill catalog fixture in `jcheng-applications` records its producer at
`jcheng-skills` commit `07c4080f…`, older than the `93bfea6` tree used here.
The 38-entry fixture and the current catalog agree on the three skills and both
mock bindings used in this experiment; the fixture is still a pinned sample,
not a regeneration.

## 10. Limitations

- Mock only; no perception, contact, physics or hardware. Vision and physical
  behaviour are **unverified**.
- The real PiPER X binding is not admitted; the PiPER result is a mock-shape
  result, not a measured PiPER X result.
- ArmPi is a mock shape; the published ore-sorting layout is outside its
  declared mock workspace, so L1/L2 are scaled fixtures.
- The recipe is open-loop; object positions do not affect the commands.
- The four cells share one harness, one gateway implementation and one
  acceptance implementation; they are not independent hardware trials.
- The benchmark has no threshold, no device x scene cross-tab and no per-cell
  acceptance; its `inconclusive` result is by design.
- The joint targets and gripper positions are placeholders, not IK or
  calibrated poses. The PiPER gripper is metric while the recipe field is
  named `position_rad`; the mock does not convert units.

## 11. Artifacts

- [config/task.yaml](config/task.yaml), [config/devices.yaml](config/devices.yaml), [config/scenes.yaml](config/scenes.yaml)
- [run_mve1.py](run_mve1.py)
- [data/mve1-cases.jsonl](data/mve1-cases.jsonl) — 68 case rows
- [data/mve1-summary.json](data/mve1-summary.json) — group counts and denominators
- [data/mve1-manifest.json](data/mve1-manifest.json) — config/catalog hashes, repository revisions
- [data/benchmark-suite.yaml](data/benchmark-suite.yaml), [data/benchmark-samples.jsonl](data/benchmark-samples.jsonl)
- [data/benchmark-report.json](data/benchmark-report.json), [data/benchmark-report.md](data/benchmark-report.md)
