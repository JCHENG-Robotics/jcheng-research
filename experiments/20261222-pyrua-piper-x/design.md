# Retrospective review protocol · 2026-12-22

Question: Does the submitted recording show a completed green-on-red placement after release? This review was written after the trial. There was no pre-registered baseline or controlled comparison.

- Setup reported by the operator: PiPER X right arm and gripper, dual D435i views, red, green and blue 30 mm cubes. The submitted video is an external view.
- Baseline for visual comparison: separate cubes before approach. Compare target identity, visible lift, support color and persistence after withdrawal. No metric pose is inferred from this view.
- Accept a visible demonstration if green leaves the table, is released on red and stays there through the end after withdrawal. A drop or wrong order fails. Obscured release or missing final state is inconclusive.
- Keep timestamped grasp and stack verifier JSON records once each. Exclude mutable last-file aliases. Preserve their original labels. No trial ID links the clip to an individual record.
- Logging: SHA-256 for original video and individual JSON files, selected fields only. Rollback consists of reverting this documentation entry. No hardware state changes.
