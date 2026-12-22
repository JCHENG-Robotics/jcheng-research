# Green on red · evidence review

**One visible completed placement.** The supplied 720 × 1280 video decoded through all 752 frames (about 25.05 s). Times are approximate observations from sampled frames.

| Time | Observation |
|---|---|
| 00–06 s | Three separate cubes. The open gripper approaches green. |
| 07–12 s | The gripper closes around green and lifts it clear of the tabletop. |
| 13–16 s | Green is lowered onto red. The fingers separate. |
| 17–25 s | The arm withdraws. Green remains above red, with blue separate. |

The [original clip digest](logs/video.sha256) identifies the private copy under its archive filename. The recording includes bystanders. No raw media is distributed here.

## Independent review of saved verifier outputs

The [record index](data/verdicts.csv) covers six dated outputs in the frozen grasp and stack directories. File timestamps identify records, not synchronized video times.

- Grasp: red and green were each marked successful once. A later red attempt was marked failed.
- Stack: red on blue and green on red were marked uncertain because the two-view check could not recover both cubes. A later red-on-blue attempt failed with 42.5 mm horizontal offset and 0.0 mm vertical separation against an expected 30 ± 10 mm.
- The green-on-red entry stays uncertain. Matching colors alone cannot tie it to the video. These selected records cannot establish repeatability or automatic verification accuracy.

A future evaluation should record a common trial ID for the instruction, execution, camera observations and external clip, then compare blinded human labels with the verifier.
