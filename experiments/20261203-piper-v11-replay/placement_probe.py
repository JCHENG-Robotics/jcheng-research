"""Per-episode box pose from placement.json (vision xy/yaw + real grasp fk_z).

Runs the frozen replay_kit with the box spawned at the recorded real pose instead of
the FK midpoint, and with the box top set to the real grasp fk_z + offset.
"""
import argparse
import importlib.util
import json
import math
import pathlib
import sys

import numpy as np

KIT = "/tmp/kit_replay_patched"
DATA = "/home/ums-5090/rjx/piper_x/dataset/1124-100"
PLACEMENT = "/home/ums-5090/wyt/piper_kit/runs/sim_sync_13/placement.json"


def load_tool():
    sys.path.insert(0, KIT + "/tools")
    spec = importlib.util.spec_from_file_location("rk", KIT + "/tools/replay_kit.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--episodes", type=int, nargs="+", required=True)
    ap.add_argument("--offset-mm", type=float, default=3.0)
    ap.add_argument("--out", required=True)
    ap.add_argument("--placement", default=PLACEMENT)
    ap.add_argument("--yaw-source", choices=("vision", "fk"), default="vision")
    a = ap.parse_args()

    rk = load_tool()
    poses = {int(p["episode"]): p for p in json.load(open(a.placement))["poses"]}
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    import os
    os.environ["SCENE"] = rk.scene_for_goal("tray")
    env = rk.ReplayEnv()
    base_table_z = 0.380
    base_body_z = {}
    for n in ("table", "tray"):
        try:
            base_body_z[n] = float(env.m.body_pos[env.m.body(n).id][2])
        except Exception:
            pass
    half_h = float(env.m.geom_size[env.m.geom("target_geom").id][2])
    base_top = base_table_z + 2 * half_h + 0.002

    current = {}

    def initialize_with_placement(env_, state, xy, yaw):
        return rk_orig_initialize(env_, state, np.asarray(current["xy"]), current["yaw"])

    rk_orig_initialize = rk.initialize
    rk.initialize = initialize_with_placement

    episodes, expected, info = rk.load_episodes(DATA, a.episodes)
    records = []
    for eid in a.episodes:
        if eid not in episodes:
            records.append(dict(episode=eid, status="missing"))
            continue
        if eid not in poses:
            records.append(dict(episode=eid, status="no_placement"))
            continue
        p = poses[eid]
        grip = p.get("grip") or {}
        if "fk_z" not in grip:
            records.append(dict(episode=eid, status="no_grip", placement_xy=p.get("xy")))
            print(json.dumps(dict(episode=eid, status="no_grip")), flush=True)
            continue
        fk_z = float(grip["fk_z"])
        target_top = fk_z + a.offset_mm / 1000.0
        dz = target_top - base_top
        rk.TABLE_Z = base_table_z + dz
        for n in base_body_z:
            env.m.body_pos[env.m.body(n).id][2] = base_body_z[n] + dz
        import mujoco as mj
        mj.mj_forward(env.m, env.d)
        current["xy"] = np.asarray(p["xy"], dtype=float)
        yaw_deg = float(p["yaw_deg"]) if a.yaw_source == "vision" else float(grip["fk_yaw_deg"])
        current["yaw"] = math.radians(yaw_deg)
        actions, states, frames = episodes[eid]
        try:
            r = rk.replay_episode(env, eid, actions, states, frames,
                                  out=out / f"ep{eid:02d}", goal_mode="tray",
                                  arm_source="state")
        except Exception as exc:
            r = dict(episode=eid, status="error", error=f"{type(exc).__name__}: {exc}")
        r.update(placement_xy=p["xy"], placement_yaw_deg=p["yaw_deg"], yaw_source=a.yaw_source,
                 real_fk_z_mm=fk_z * 1000, box_top_mm=target_top * 1000,
                 bench_dz_mm=dz * 1000, grasp_frame=grip.get("grasp_frame"),
                 initial_xy=list(current["xy"]))
        records.append(r)
        print(json.dumps({k: r.get(k) for k in ("episode", "status", "picked", "placed",
              "pads_above_box_top_mm", "both_contact_frames", "max_bottom_lift_cm",
              "real_fk_z_mm", "box_top_mm", "bench_dz_mm", "error")}, ensure_ascii=False), flush=True)

    (out / "results.json").write_text(json.dumps(dict(
        episodes=a.episodes, offset_mm=a.offset_mm, yaw_source=a.yaw_source, results=records), ensure_ascii=False, indent=2))
    picked = sum(bool(r.get("picked")) for r in records)
    placed = sum(bool(r.get("placed")) for r in records)
    print(json.dumps(dict(total=len(records), picked=picked, placed=placed)))


if __name__ == "__main__":
    main()
