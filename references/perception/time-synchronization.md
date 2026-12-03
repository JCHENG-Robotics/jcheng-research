# Time synchronization and timestamp quality — source record

> Theme: perception. Access date: 2026-12-02.
> Read scope: official design documents, standards pages and one source wiki.
> No vendor PTP profile or full IEEE 1588 text was read; see Exclusions.

## Sources

| Source | Type / version | Read scope | Link |
|---|---|---|---|
| ROS 2 clock and time design | Official design article, rolling docs (accessed 2026-12-02) | Full article | https://design.ros2.org/articles/clock_and_time.html |
| `message_filters` ApproximateTime policy | ROS wiki policy description (accessed 2026-12-02) | Full page | https://wiki.ros.org/message_filters/ApproximateTime |
| RFC 5905 — NTPv4 | IETF standard, June 2010 | Architecture, protocol, accuracy and limitations sections | https://www.rfc-editor.org/rfc/rfc5905 |
| `clock_gettime(2)` | Linux man-pages, accessed 2026-12-02 | Full page | https://man7.org/linux/man-pages/man2/clock_gettime.2.html |
| IEEE 1588-2019 (PTP) | IEEE standards landing page | Landing page only; full standard paywalled | https://standards.ieee.org/ieee/1588/6825/ |

## Key facts read

### ROS 2 clock and time design

- Three abstractions: `SystemTime` (host clock), `ROSTime` (system time unless a
  ROS time source is active), `SteadyTime` (hardware-style timeouts; not
  comparable to the other two).
- `use_sim_time` activates `/clock`; without a received time, ROS time is zero
  and "should be considered an error meaning that time is uninitialized".
- The design explicitly supports speeding up, slowing down, pausing and
  **jumping backwards** for playback; it does "not assume that the time values
  are always increasing".
- No advanced estimating clock by default: interpolation/extrapolation is
  avoided because playback can pause instantly.
- Communication latency and real-time factor limit timestamp accuracy.

### message_filters ApproximateTime

- Matching depends only on timestamps, "not on the arrival time of messages".
- Messages are assumed ordered within each topic; cross-topic order is not
  required.
- Queue size must cover large time differences or messages are dropped.
- Output may be delayed; messages can be dropped; an optional max interval
  excludes overly large sets.
- Matching a set does not make the stamps exact; it only chooses the smallest
  contiguous set.

### RFC 5905 (NTPv4)

- Best-case LAN accuracy is in the tens of microseconds with modern
  workstations; long polling can degrade to tens of milliseconds.
- Accuracy degrades approximately with stratum and round-trip delay.
- Dispersion grows at about 15 ppm; peer synchronization distance is
  `delay/2 + dispersion`.
- The protocol is about offset/delay estimation, not per-frame capture truth.

### clock_gettime(2)

- `CLOCK_REALTIME` is settable and can jump; NTP adjusts its frequency/offset.
- `CLOCK_MONOTONIC` is monotonic but affected by frequency adjustments and stops
  during suspend.
- `CLOCK_MONOTONIC_RAW` is not frequency-adjusted; `CLOCK_BOOTTIME` includes
  suspend time.
- Consequence: a stamp must name its clock domain; a monotonic interval clock is
  not automatically a wall-clock capture time.

### IEEE 1588-2019 page

- PTP is specified for packet-based networks with heterogeneous clock quality.
- The landing page claims sub-microsecond accuracy and possible sub-nanosecond
  transfer "in a properly designed network".
- The full standard text was not read, and no measurement on this project's
  network exists. These claims are **not** adopted as project guarantees.

## Internal sources (code and contracts)

| Source | Commit | What it shows |
|---|---|---|
| `jcheng-perception` `FrameMeta` / `time_buffer.py` | `882175b` | `capture_ns` and `received_ns` exist; ring matching is by stamp; no quality/uncertainty field |
| `jcheng-perception` `docs/TIMESTAMP_AND_TF.md` | `882175b` | Pi 5 is the clock authority; stamp=0 falls back to arrival time; matching windows and TF-at-depth rules |
| `jcheng-system` `RobotState` / `SafetyState` models | `dc5f63c` | `truth`/`verification` exist; no available/required/authorized/complete masks |
| `jcheng-interfaces` `RobotState.msg` / `SkillIntent.msg` | `v0.8.0` / `a88d261` | No observation-mask fields; `SkillIntent` has `observation_stamp` and `observation_age_max_ms` only |
| `jcheng-research` reports index | `833e21d` | No prior time-synchronization report |

## Exclusions

- Full IEEE 1588-2019 text and any vendor PTP profile: not read (paywalled or
  not selected).
- No cross-host clock measurement was performed for this record.
- Vendor camera driver timestamp documentation was not used; the project's own
  `TIMESTAMP_AND_TF.md` is the operative description.
