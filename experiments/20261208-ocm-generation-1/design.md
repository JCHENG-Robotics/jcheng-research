# OCM Generation-1 matched transport experiment

The experiment compares an existing end-effector target with fixed-grasp
prediction, oracle pose and independently estimated rendered RGB-D pose.
The signed response test compares the air, pre-insertion and in-contact
windows. Each starting state is reached by executing the same simulated
pick and carry. Scenario tables, endpoint, correction limits, exclusion
policy, and abort criteria were frozen before the confirmation and holdout
campaigns. The 4 held-out conditions stay separate from the 10-pair campaign.

The [Simulation protocol](https://github.com/JCHENG-Robotics/jcheng-simulation/blob/ae5419b4ac4657786054787684b45338c1a3d9cc/docs/OCM-G1-PROTOCOL.md)
includes the engine, frame convention, fixture assumptions, and commands.
All processes exit independently and preserve their manifests. Reviewable
summary data and digests are in [data/summary.json](data/summary.json).
