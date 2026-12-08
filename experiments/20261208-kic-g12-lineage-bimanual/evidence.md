# KIC G1.2 evidence and reproduction

The [engineering report][engineering] records the offline integration and
readiness scope. The artifacts below identify the exact revisions and bytes
used for the image, bimanual and synthetic solver conclusions.

| Artifact | Revision | SHA-256 |
|---|---|---|
| [Image deduplication audit][image] | `7b5d4d9e92cfcc5fe66a56b605dae35755b865cf` | `89a91558647d5f50c069c4b24ca7060c94afb3949249125d84c9d68df7ca9080` |
| [Bimanual audit][bimanual] | `73611ac6e40d4fa9591425face897392a33bae6e` | `504d9cab4081d45543f9b7a3f4217c3e933eb93fca2d65c66d9633ffe0b11392` |
| [Solver validation][validation] | `73611ac6e40d4fa9591425face897392a33bae6e` | `9ff5fe02f1171c697512d2efc8e26e1745fc109b668a8226f5d61f8edf6c065c` |
| [Synthetic solver and gauge cases][synthetic] | `73611ac6e40d4fa9591425face897392a33bae6e` | `b44f565a7e203c353c30d228d6a72bd488fdf8c5ce2e5569818ceb6ef110434c` |

The simulation revisions also pin the [K2 admissibility audit][k2],
[Gazebo probe][gazebo], [diagnostics tests for missing FK and model
fingerprint mismatches][studio] and [mixed-DOF portability tests][portability].

## Reproduce the reference checks

Use simulation revision `73611ac6e40d4fa9591425face897392a33bae6e`. Run the
following commands from the simulation checkout with authorized local datasets
and the pinned `agx_arm_urdf-680fa925` model. Set `KIC_RAW` and `KIC_NATIVE`
to the roots of `piper_20261129_085556_train` and
`own-real-piper_x-20261129-000004`. Set `KIC_BIMANUAL` to the parent of
`1119`, `1123-50` and `1124-100`, and `JCHENG_ASSET_ROOT` to the local
asset directory. The commands read the inputs and write to a new directory.

```bash
kic_reproduction_dir="$(mktemp -d)"
export OPENBLAS_NUM_THREADS=1
python3 scripts/kic_image_dedup_audit.py \
  --raw "$KIC_RAW" --native "$KIC_NATIVE" \
  --out "$kic_reproduction_dir/image_dedup_audit.json"
python3 scripts/kic_bimanual_audit.py --stride 10 \
  --dataset "$KIC_BIMANUAL/1119" --dataset "$KIC_BIMANUAL/1123-50" \
  --dataset "$KIC_BIMANUAL/1124-100" \
  --out "$kic_reproduction_dir/bimanual_audit.json"
python3 scripts/kic_calibration_validation.py \
  --out "$kic_reproduction_dir/calibration_validation.json"
python3 scripts/kic_calibration_synthetic.py \
  --out "$kic_reproduction_dir/calibration_synthetic.json"
sha256sum "$kic_reproduction_dir"/*.json
```

The image audit compares the first kept top-camera PNG in each episode
with its decoded raw frame and uses both cameras for drop attribution.
A deliberate mutation of one sampled pixel made the audit fail with the
state and count checks still passing. The bimanual calculation uses
model-default base frames and tests a defined perturbation of the right base.
Solver reruns reproduced both pinned JSON digests. The original videos,
native PNGs and bimanual datasets are local inputs; the linked artifacts
contain derived evidence. There were no physical robot measurements in these
runs.

[engineering]: https://github.com/JCHENG-Robotics/jcheng-simulation/blob/73611ac6e40d4fa9591425face897392a33bae6e/KIC-G1.2-REPORT.md
[image]: https://github.com/JCHENG-Robotics/jcheng-learning/blob/7b5d4d9e92cfcc5fe66a56b605dae35755b865cf/evidence/20261208_kic_g12/image_dedup_audit.json
[bimanual]: https://github.com/JCHENG-Robotics/jcheng-simulation/blob/73611ac6e40d4fa9591425face897392a33bae6e/evidence/20261208_kic_g12/bimanual_audit.json
[validation]: https://github.com/JCHENG-Robotics/jcheng-simulation/blob/73611ac6e40d4fa9591425face897392a33bae6e/evidence/20261208_kic_g12/calibration_validation.json
[synthetic]: https://github.com/JCHENG-Robotics/jcheng-simulation/blob/73611ac6e40d4fa9591425face897392a33bae6e/evidence/20261208_kic_g12/calibration_synthetic.json
[k2]: https://github.com/JCHENG-Robotics/jcheng-simulation/blob/73611ac6e40d4fa9591425face897392a33bae6e/docs/KIC-INDEPENDENT-EVIDENCE-RECOVERY.md
[gazebo]: https://github.com/JCHENG-Robotics/jcheng-simulation/blob/73611ac6e40d4fa9591425face897392a33bae6e/evidence/20261208_kic_g12/gazebo_runtime_blocker.json
[studio]: https://github.com/JCHENG-Robotics/jcheng-simulation/blob/33b18b54912f982fffe8271870f420458f47b6fe/tests/test_kic_diagnostics.py
[portability]: https://github.com/JCHENG-Robotics/jcheng-simulation/blob/73611ac6e40d4fa9591425face897392a33bae6e/tests/test_kic_portability.py
