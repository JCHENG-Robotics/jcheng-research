# OCM Generation-1 experiment results

[Final report](../../reports/20261208-ocm-generation-1.md) ·
[Scenario, pose, response and Benchmark v2 summary](data/summary.json).

Evidence is L2 simulation, with a separate historical still-image audit.
The frozen Simulation revision is ae5419b4ac4657786054787684b45338c1a3d9cc.
The digests in the dataset refer to raw local runs and are retained to
support reproduction. The committed data file contains compact measured
values and covers all confirmatory and held-out trials. Simulation snapshot
arrays and full physics trajectories are retained with the local runs.

Review identified a missing contact guard during unused hold intervals.
Revision `868e196b880e63da6da47f06964e48f9b1383316` closes that path and
rejects alignment success after a contact stop. The patched runner preserved
every measured trial result and all 12 Benchmark v2 decisions. The
[verification record](data/review-verification.json) keeps both sets of
manifest fingerprints. Wall-clock timing is excluded from the comparison.
