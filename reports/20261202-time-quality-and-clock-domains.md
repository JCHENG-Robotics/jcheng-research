# Time quality and clock domains for perception inputs

> Report status: **draft** (draft | reviewed | superseded). Date: 2026-12-02.
> Author: JCHENG engineering. Reviewer: pending.
> Decision this informs: whether to carry timestamp quality/uncertainty in
> perception now, and what C3/C4 contract shape to propose without changing
> `jcheng-interfaces` yet.
> Research boundary: internal code and contracts at recorded commits; official
> ROS 2/Linux/IETF/IEEE documents; no hardware clock measurement.

## 01. Executive Summary

**Recommendation:** keep a local clock registry and quality-aware media
reference in `jcheng-perception` now; propose the C3 observation mask and C4
media reference but do **not** promote either into `jcheng-interfaces` until a
second independent consumer exists. Do not claim PTP or sub-millisecond
synchronization.

The recommendation rests on three facts:

1. The perception pipeline already separates capture and receipt stamps and
   matches by capture time, but a driver-stamp fallback to arrival time is not
   carried as a quality value, so downstream code cannot tell an exact capture
   timestamp from a receipt estimate (A; code at `882175b`).
2. The public contract has no observation mask: `RobotState` carries
   `truth`/`verification` but no available/required/authorized chains or
   completeness, and `SkillIntent.observation_stamp` has no quality or
   uncertainty (A; interfaces `v0.8.0` / `a88d261`).
3. The sources agree that time is not automatically monotonic or comparable:
   ROS 2 explicitly supports backwards jumps, `message_filters` matches by
   stamp rather than arrival, and NTP accuracy ranges from tens of microseconds
   to tens of milliseconds depending on the network and polling (A/B; §05).

The main risk is that the 20 ms uncertainty budget is a **design value**, not a
measurement. Cross-host drift, camera clock behavior under load, and PTP
behavior on this network are unmeasured (§12).

## 02. Research Questions

Primary question: how should perception represent *which clock produced a
timestamp, how well that clock is related to robot time, and how uncertain the
relation is*?

Sub-questions:

1. Which clock domains exist in the current ecosystem, and what is the highest
   defensible quality for each?
2. When should a timestamp be rejected rather than downgraded or clamped?
3. What are the C4 media-reference and C3 observation-mask shapes, and what
   compatibility rules keep old consumers working?
4. When does a local perception type deserve promotion to `jcheng-interfaces`?

Constraints: no ROS at the core layer; no contract change in R5; no hardware
session; no cross-host synchronization guarantee.

## 03. Current System Analysis

**Perception (A, `jcheng-perception@882175b`).** `FrameMeta` carries
`capture_ns` and `received_ns` separately
(`ros2_ws/src/jcheng_perception_core/jcheng_perception_core/types.py`).
`TimestampRingBuffer`/`PoseRingBuffer`
(`.../time_buffer.py`) index by integer stamps, handle out-of-order inserts,
and reject a pose gap larger than `max_gap_ns`; the buffer does not know which
clock a stamp came from. `docs/TIMESTAMP_AND_TF.md` states that Pi 5 is the
clock authority, that a zero driver stamp falls back to edge arrival time, and
that frame/depth/TF matches use capture stamps with fixed windows. The
fallback is documented but not represented in a field.

**System (A, `jcheng-system@dc5f63c`).** `RobotState` carries `truth`
(`measured`/`commanded`) and `verification` (`bus`/`timed`/`open_loop`), plus
`fresh`; it carries no chain-availability, required-chain or
authorized-action-chain masks. `SafetyState` reports stop/latch state, not
observation completeness. `SkillIntent` has `observation_stamp` and
`observation_age_max_ms`; liveness uses arrival time, but the stamp has no
quality or uncertainty.

**Interfaces (A, `jcheng-interfaces@v0.8.0` / `a88d261`).** `RobotState.msg` has
no C3 fields; `SkillIntent.msg` has no C4 fields; no `MediaReference` message
exists. The current contract was just bumped for R4, so another immediate bump
would be churn without a consumer.

**Research (A, index at `833e21d`).** No prior time-synchronization report
exists; this report is the first.

## 04. Research Methodology

Internal audit: read the perception core types, time buffers and timestamp
document at `882175b`; system models and `RobotState`/`SkillIntent` at
`dc5f63c`/`v0.8.0`. Search terms: *ROS 2 clock design*, *use_sim_time ROS time
source*, *message_filters ApproximateTime*, *NTPv4 RFC 5905 accuracy*,
*CLOCK_MONOTONIC vs CLOCK_REALTIME jump*, *IEEE 1588 PTP accuracy*.

Inclusion: primary design documents, standards, and source code at a recorded
commit. Exclusion: blog posts and vendor marketing; full IEEE 1588 text
(paywalled); vendor PTP profiles not selected.

Read scope: ROS 2 design article (full), `message_filters` ApproximateTime wiki
(full), RFC 5905 (architecture, protocol, accuracy and limitations sections),
`clock_gettime(2)` man page (full), IEEE 1588-2019 landing page (abstract/scope
only). Sources are recorded in
[`references/perception/time-synchronization.md`](../references/perception/time-synchronization.md).

## 05. Literature Review

### ROS 2 clock and time design

Problem: nodes need one time abstraction across real and simulated execution.
Contribution: `SystemTime`, `ROSTime` and `SteadyTime`; `use_sim_time` and a
`/clock` source. Relevant assumptions: ROS time can speed up, slow down, pause
and jump backwards; the design does not assume time always increases. Limitation
for this project: communication latency and real-time factor bound timestamp
accuracy, so a ROS stamp is not by itself a precision claim. Transfer cost: low
— the ecosystem already uses ROS time in adapters; the core should merely avoid
comparing across clock types.

### `message_filters` ApproximateTime

Problem: matching messages whose stamps differ. Contribution: a queue-based
minimum-span set, independent of arrival order. Assumptions: per-topic order;
queue large enough for the stamp spread. Limitations: messages can be dropped,
output is delayed, and a matched set does not make the stamps exact. Transfer
cost: low; the project uses its own ring buffers, but the lesson transfers —
matching is not synchronization, and quality must travel beside the stamp.

### RFC 5905 (NTPv4)

Problem: distribute UTC over a network. Contribution: offset/delay estimation,
stratum, dispersion and selection/clustering/combining. Accuracy: tens of
microseconds on a fast LAN at best; tens of milliseconds with long polls.
Dispersion grows at about 15 ppm and the peer distance is `delay/2 +
dispersion`. Limitation: NTP aligns logs and coarse time; it is not per-frame
capture truth. Transfer cost: low for log alignment, not acceptable as a
sub-frame quality guarantee.

### `clock_gettime(2)`

Problem: expose clock semantics. Contribution: `CLOCK_REALTIME` can jump and is
NTP-adjusted; `CLOCK_MONOTONIC` is monotonic but frequency-adjusted and stops
during suspend; `CLOCK_MONOTONIC_RAW` is not adjusted; `CLOCK_BOOTTIME` includes
suspend. Limitation: choosing the wrong clock silently changes interval
semantics. Transfer cost: trivial in code, but it forces the contract to name
the domain.

### IEEE 1588-2019 landing page

Problem: precise clock synchronization over packet networks. Claim on the page:
sub-microsecond accuracy, and sub-nanosecond transfer in a properly designed
network. Read scope is the landing page only; the full standard is paywalled,
and no measurement exists on this project's network. Limitation: these are
standards-level claims under proper profiles and hardware; they are not adopted
here as project guarantees.

## 06. Repository Investigation

No external repository is a candidate for adoption; the question is a local
representation gap. The internal investigation is therefore the relevant one:

- **Perception:** `FrameMeta` and `TimestampRingBuffer` are the correct places
  to attach quality because they already own the capture/receipt pair. The
  fallback in `TIMESTAMP_AND_TF.md` is the exact case that needs a quality
  value. The core is ROS-free and unit-tested, so a new module is testable
  without ROS.
- **System:** `RobotState` is the observation surface and `SkillIntent` is the
  policy input. Neither has a mask or quality field. C3 belongs to
  `RobotState`; C4 is a separate media stream.
- **Interfaces:** an additive minor is mechanically easy, but the ecosystem
  rule says a contract field needs a consumer. There is currently one consumer
  (perception → learning), not two.

## 07. Comparative Analysis

| Option | Accuracy representation | Cost | Failure mode | Fit |
|---|---|---|---|---|
| Receipt-only | arrival time | none | silently treats receipt as capture | acceptable only with `RECEIPT_ESTIMATED` |
| Affine mapping | offset + drift + residual | calibration + drift bound | stale calibration; wrong domain | best for a second host without PTP |
| Local qualified | robot clock stamp | clock discipline on the host | clock jump / suspend | best when the sensor is on the robot host |
| PTP guarantee | network hardware | switches, profiles, ops | unmeasured; overclaim risk | rejected for R5 |

The options are not interchangeable. A receipt estimate can be worse than an
affine mapping by the full network and processing delay; an affine mapping
cannot be promoted to local-qualified merely because its residual is small.

## 08. Critical Findings

- **Silent fallback.** `TIMESTAMP_AND_TF.md` documents stamp=0 → arrival time,
  but `FrameMeta` has no field that says so. A consumer that only reads
  `capture_ns` cannot recover the degradation (A).
- **Two clocks in one struct.** `capture_ns` and `received_ns` are both present;
  code that compares them without a domain is making an implicit assumption
  about the sender's clock (C).
- **Matching is not synchronization.** Ring matching by capture stamp is
  correct for pairing, but it does not bound the error of the stamp itself
  (A/B; `message_filters` and the ROS 2 clock design support this reading).
- **Observation mask missing.** `RobotState` cannot say "chain A is available
  but not authorized" or "required chains are incomplete"; `complete` and
  `authorized` would be conflated if added without explicit semantics (A).
- **Policy input lacks quality.** `SkillIntent.observation_stamp` has no
  quality/uncertainty, so a policy cannot distinguish a fresh local capture from
  a receipt estimate (A).
- **No second consumer yet.** Promoting C4 now would create an L1 type with one
  consumer, against the ecosystem contract rule (C).
- **Clock jumps are real.** ROS time explicitly permits backwards jumps; a ring
  buffer's age pruning can behave abnormally after one. The operational answer
  is a disciplined clock plus a restart, not a hidden clamp (A).

What would change the conclusion: a measured cross-host drift above the budget,
a second independent media-reference consumer, or a hardware requirement for
sub-millisecond observation alignment. None is present today.

## 09. Engineering Applicability

The local module is small, pure Python, and has no ROS or device dependency. It
fits `jcheng_perception_core` beside `time_buffer.py`. A consumer can build a
`MediaReference` from a qualified stamp without changing any topic. Migration to
a contract message would be a later, additive step; the rollback is deleting the
module and its tests, with no runtime behavior change elsewhere.

Expected gain: downstream code can reject a receipt-only stamp for action while
still logging it; affine-mapped stamps carry a defensible uncertainty; the
"complete vs authorized" distinction becomes explicit. Maintenance cost: one
small module and a calibration record per external clock. Safety risk: low
because the module does not command motion; the real risk is a false sense of
synchronization, which the docs explicitly reject.

## 10. Recommended Approach

Recommended now:

1. Keep `ClockRegistry`, `TimeQuality`, `AffineClockMapping` and
   `MediaReference` local to `jcheng-perception` (implemented in R5).
2. Carry `quality` and `uncertainty_ns` beside every capture/receipt pair; never
   self-promote.
3. Reject over-budget uncertainty/drift and unknown clocks; do not clamp.
4. Propose C3 (`RobotState` available/required/authorized/complete) and C4
   (`MediaReference`) in `docs/TIME_QUALITY.md`; implement a system-side C3 mock
   before R7, without changing the public contract.
5. Promote C4 to `jcheng-interfaces` only when a second independent consumer
   exists (e.g., learning refill replay).

Rejected:

- Immediate L1 contract change for C3/C4: no second consumer, and R4 just
  bumped the contract.
- Treating NTP/chrony as a per-frame precision guarantee: the source figures
  range from microseconds to tens of milliseconds and depend on the network.
- Clamping an over-budget uncertainty to the maximum: it hides a bad clock.
- Promoting an affine-mapped stamp to local-qualified: the domain is different.

## 11. Experimental Design

**MVE-0 — unit behavior (run, 2026-12-02).** Hypothesis: quality is never
self-promoted, and over-budget/unknown inputs are rejected. Baseline: current
`FrameMeta` behavior (no quality). Variables: clock domain, mapping residual,
drift, uncertainty budget. Environment: pure Python, no ROS, no hardware.
Metrics: 17 tests in `tests/test_clock_quality.py`; acceptance = all pass;
failure = any promotion or clamp. Result: **17 passed** (S).

**MVE-1 — cross-host offset/drift (designed, not run).** Hypothesis: Pi 5 and
laptop clocks stay inside a stated bound over 30 minutes with chrony. Baseline:
same-host capture. Variables: host pair, network path, load, chrony on/off.
Metrics: offset p50/p95/max, drift ppm, step count. Acceptance: p95 offset within
the configured budget; failure: any unrejected step above budget. Not run; needs
two hosts and a supervised session.

**MVE-2 — affine calibration stability (designed, not run).** Hypothesis: the
affine residual and drift bound hold across temperature/load changes over a
representative session. Metrics: residual distribution, bound violations.
Acceptance: zero violations; failure: any sample above budget. Not run.

**MVE-3 — injected offset rejection (designed, not run).** Hypothesis: a
simulated 50 ms step is rejected, not silently consumed. Metrics: rejection
code and count. Acceptance: 100 % rejection; failure: any accepted stamp. The
unit-level analogue is covered by MVE-0; the end-to-end path is not run.

## 12. Limitations & Uncertainties

- No hardware clock measurement; the 20 ms budget and 1000 ppm drift limit are
  design values (D until measured).
- IEEE 1588 full text and vendor PTP profiles were not read; the landing-page
  accuracy claims are not project guarantees (B/C).
- No cross-host capture-vs-receipt experiment; the fallback's real error is
  unknown (D).
- Only one media-reference consumer exists, so the promotion criterion is a
  judgment, not a measured ecosystem fact (C).
- The C3 mask is a proposal; its interaction with leases and multi-chain
  profiles is not implemented or tested (D).
- Clock discipline on the robot (chrony configuration, suspend behavior) was
  not audited in this report (D).

## 13. References

- [Source record: time synchronization and timestamp quality](../references/perception/time-synchronization.md)
- ROS 2 clock and time design: https://design.ros2.org/articles/clock_and_time.html
- `message_filters` ApproximateTime: https://wiki.ros.org/message_filters/ApproximateTime
- RFC 5905 (NTPv4): https://www.rfc-editor.org/rfc/rfc5905
- `clock_gettime(2)`: https://man7.org/linux/man-pages/man2/clock_gettime.2.html
- IEEE 1588-2019 landing page: https://standards.ieee.org/ieee/1588/6825/
- Internal code: `jcheng-perception@882175b`
  (`ros2_ws/src/jcheng_perception_core/jcheng_perception_core/types.py`,
  `time_buffer.py`, `docs/TIMESTAMP_AND_TF.md`);
  `jcheng-system@dc5f63c` (`ros2_ws/src/jcheng_system_core/jcheng_system_core/models.py`);
  `jcheng-interfaces@v0.8.0` / `a88d261` (`RobotState.msg`, `SkillIntent.msg`).

Evidence grades: **S** reproduced on this system · **A** direct primary source
or code · **B** credible indirect evidence · **C** inference from existing
evidence · **D** unverified hypothesis.
