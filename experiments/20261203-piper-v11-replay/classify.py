import json, statistics as st
from collections import Counter, defaultdict

p = "/home/jerichocheng/01_Projects/3P1_renew/phase1-piperx-absorb/verify-a1/joint_zero_check/full1124_state/results.json"
d = json.load(open(p))
recs = d["results"]
print("payload arm_source:", d.get("arm_source"), "gap_warn:", d.get("gap_warn_deg"), "bench_dz:", d.get("bench_dz"))
print("summary:", {k: d["summary"].get(k) for k in ("total", "simulated", "counts", "no_grasp", "errors")})

def med(key, rr):
    vals = [r[key] for r in rr if r.get(key) is not None]
    return st.median(vals) if vals else None

picked = [r for r in recs if r.get("picked")]
placed = [r for r in recs if r.get("placed")]
not_picked = [r for r in recs if r.get("status") == "ok" and not r.get("picked")]
not_placed = [r for r in recs if r.get("status") == "ok" and not r.get("placed")]

print(f"\nstatus ok: {len([r for r in recs if r['status']=='ok'])}; picked {len(picked)}; placed {len(placed)}; not_picked {len(not_picked)}; not_placed {len(not_placed)}")
print("gap max deg at t_g: all med %.2f; picked med %.2f; not_picked med %.2f" % (
    med("action_state_gap_max_deg_at_tg", recs), med("action_state_gap_max_deg_at_tg", picked),
    med("action_state_gap_max_deg_at_tg", not_picked)))
print("pad dz at t_g mm: all med %s; picked med %s; not_picked med %s" % (
    med("action_state_pad_mm_at_tg", recs), med("action_state_pad_mm_at_tg", picked),
    med("action_state_pad_mm_at_tg", not_picked)))
print("pads above box top: all med %s; picked med %s; not_picked med %s" % (
    med("pads_above_box_top_mm", recs), med("pads_above_box_top_mm", picked),
    med("pads_above_box_top_mm", not_picked)))
print("min pad-box dist: all med %s; picked med %s; not_picked med %s" % (
    med("min_pad_box_dist_mm", recs), med("min_pad_box_dist_mm", picked),
    med("min_pad_box_dist_mm", not_picked)))

cats = Counter()
detail = defaultdict(list)
for r in recs:
    eid = r["episode"]
    if r["status"] == "no_grasp":
        cats["0_no_grasp_rule"] += 1; detail["0"].append((eid, r.get("reason")))
        continue
    if r["status"] != "ok":
        cats["0_status_" + r["status"]] += 1; detail["0"].append((eid, r.get("reason")))
        continue
    if r.get("placed"):
        cats["placed"] += 1
        continue
    # not placed
    if r.get("picked"):
        cats["C_picked_not_placed"] += 1
        if r.get("on_tray_tilted"): cats["C1_tray_tilted"] += 1
        if r.get("final_any_finger_contact"): cats["C2_finger_still_touch"] += 1
        if not r.get("final_in_inner"): cats["C3_off_tray"] += 1
        if not r.get("final_flat"): cats["C4_not_flat"] += 1
        if r.get("tray_floor_height_ok") is False: cats["C5_floor_height"] += 1
        detail["C"].append((eid, r.get("reason"), round(r.get("final_err_xy") or 0, 3), r.get("final_any_finger_contact")))
        continue
    # not picked
    contact = r.get("both_contact_frames") or 0
    dist = r.get("min_pad_box_dist_mm")
    above = r.get("pads_above_box_top_mm")
    lift = r.get("max_bottom_lift_cm")
    if contact == 0:
        if above is not None and above > 5:
            cats["A1_no_contact_high"] += 1; detail["A1"].append((eid, round(above, 1), round(dist, 1) if dist is not None else None, round(lift, 2)))
        elif dist is not None and dist > 5:
            cats["A2_no_contact_far"] += 1; detail["A2"].append((eid, round(above, 1) if above is not None else None, round(dist, 1), round(lift, 2)))
        else:
            cats["A3_no_contact_close"] += 1; detail["A3"].append((eid, round(above, 1) if above is not None else None, round(dist, 1) if dist is not None else None, round(lift, 2)))
    else:
        cats["B_contact_no_pick"] += 1; detail["B"].append((eid, contact, round(lift, 2), round(dist, 1) if dist is not None else None, round(above, 1) if above is not None else None, round(r.get("hold_pct") or 0, 1)))

print("\ncategory counts:")
for k, v in cats.most_common():
    print(f"  {k}: {v}")
for k in sorted(detail):
    print(f"\n{k} ({len(detail[k])}) first 20:")
    for row in detail[k][:20]:
        print("   ", row)
