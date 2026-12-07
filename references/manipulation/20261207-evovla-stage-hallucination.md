# EvoVLA — stage hallucination and self-evolving VLA

- **Type:** paper + repository source record (abstract/README read; no code run,
  no weights loaded, no benchmark reproduced)
- **Date:** 2026-12-07
- **Sources:** arXiv:2511.16166, submitted 2025-11-20; `AIGeeksGroup/EvoVLA`
  (GitHub, MIT). Access date: 2026-12-07.
- **Primary consumer:** `jcheng-research` report
  [`20261207-evovla-stage-evidence.md`](../../reports/20261207-evovla-stage-evidence.md)
  and experiment
  [`20261207-evovla-stage-evidence`](../../experiments/20261207-evovla-stage-evidence/design.md).
- **Related local evidence:** G0-R1 ground-truth audit, MVE-0B
  identifiability, `jcheng-skills` `verification.verify_insertion`,
  `servo_session/side_depth.py`.

## 1. What was read

| Source | Read | Not read |
|---|---|---|
| arXiv:2511.16166 | Title, authors, submission date, abstract | Full paper, appendices, training details, statistical tests |
| `AIGeeksGroup/EvoVLA` | README, release notes, license sidebar, directory names | Source code, configs, training/evaluation scripts, weights |
| EvoVLA website | Not fetched | — |

The repository is MIT-licensed and states that training code, evaluation
scripts and pre-trained models were released on 2025-12-05; the weights are
hosted externally on Hugging Face and the paper is described as ECCV 2026 in
the README. None of these artefacts was downloaded, run or verified.

## 2. Claims recorded (author claims, not reproduced)

- **Problem:** long-horizon VLA manipulation suffers **stage hallucination** —
  the agent exploits coarse evaluation signals to report high progress without
  completing the stage. The paper's own gloss: "reporting high progress without
  truly completing them."
- **Components:** Stage-Aligned Reward (SAR) uses triplet contrastive learning
  with Gemini-generated hard negatives; Pose-Based Object Exploration (POE)
  grounds curiosity in relative object–gripper pose rather than raw pixels; a
  long-horizon memory uses selective context and gated fusion.
- **Benchmark:** Discoverse-L, a simulation benchmark of multi-stage
  manipulation tasks on the AIRBOT-Play platform. The abstract reports three
  multi-stage tasks; this record does not rely on the per-task breakdown.
- **Reported results:** 69.2% average simulated success (+10.2 points over
  OpenVLA-OFT); stage hallucination reduced from 38.5% to 14.8%; 54.6% average
  real-robot success across four tasks (+11 points); 1.5× sample efficiency.
- **Repository:** MIT; training/evaluation code and pre-trained models
  released; Gemini 2.5 Pro is the hard-negative teacher; a successor
  (EvoVLA-2) is announced.

These are the authors' claims under their protocol. They were not independently
reproduced here and are not comparable to the PiPER X tray replay: different
benchmark, robot, task definition, evaluation signal and sample unit.

## 3. Relevance to JCHENG

The **failure-mode definition** is directly relevant. The 2026-12-01 PiPER tray
record is the same event in this cell: the place commands returned `COMPLETED`
and the tray was not seated. The 2026-12-06 place records add a second
instance: the insert sequence completed, the depth-only verifier saw a
0.08/0.10 mm height error and returned `seated`, and the side view measured a
−7.0/−6.0 mm lateral offset.

The **mechanism** is not directly transferable. EvoVLA learns a stage-aligned
reward with hard negatives; the JCHENG experiment tests a deterministic,
training-free gate that consumes an existing physical measurement. The two
should not be conflated:

| | EvoVLA | JCHENG MVE-1 |
|---|---|---|
| Stage signal | learned reward (SAR) + pose curiosity + memory | existing geometric measurement + short window + object–target consistency |
| Training | PPO/SSRL with Gemini-generated hard negatives | none |
| Evidence | authors' simulation + real-robot results | historical replay, 0 positives / 5 negatives |
| Claim status | author claim, not reproduced | formal inconclusive; exploratory mechanism check |

The useful transfer is the **question**, not the method: a coarse completion
signal is not a stage outcome, and a stage verdict should consume evidence
aligned to the stage's physical postcondition. The JCHENG result adds a
concrete failure mode to that question — a height-only postcondition is blind
to lateral error.

## 4. Limits of this record

- Abstract/README only; the full paper, appendices, code, configs and weights
  were not read or run.
- No independent replication of the reported success rates, hallucination rate
  or sample efficiency.
- The real-robot protocol (tasks, operator, trials, success definition) was not
  verified.
- The "ECCV 2026" venue label is from the repository README, not the arXiv
  metadata; treat it as unverified.
- No GPU host with the required environment was used; no model was loaded.
- The paper's Discoverse-L and the JCHENG PiPER tray cell are not comparable;
  no cross-paper ranking is made.

## 5. Cross-links

- [EvoVLA stage-evidence report](../../reports/20261207-evovla-stage-evidence.md)
- [MVE-1 design](../../experiments/20261207-evovla-stage-evidence/design.md) and
  [result](../../experiments/20261207-evovla-stage-evidence/result.md)
- G0-R1 ground-truth audit: `research_audit/G0-R1/03_GROUND_TRUTH_AUDIT.md`
- MVE-0B identifiability: `research_audit/MVE-0B/05_IDENTIFIABILITY_ASSESSMENT.md`
