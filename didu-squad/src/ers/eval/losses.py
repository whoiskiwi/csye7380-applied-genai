"""Why patients were not served: a per-patient breakdown rebuilt from the run logs.

For every red patient the loss is put in the first phase that made the window impossible:
  lost before free   even with an ambulance waiting when the patient could leave (first unit on scene, freed from
                     entrapment, or turned red), the nearest specialty-matched hospital is out of reach
  waited for ambulance  reachable when free, but no ambulance left in time
  non-matched hospital  left in time, but went to a hospital without the right specialty
  farther matched hospital  left in time to a matched hospital, but a farther one than needed
Only the last two depend on the hospital choice, which bounds what transport negotiation can change.

Usage:
    uv run python -m ers.eval.losses runs/round4 [--out runs/round4_losses.md]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from ers.config import ROOT, assumptions, hospitals_cfg
from ers.data.generate import build_scenario
from ers.env.geo import Geo
from ers.env.triage import start_triage

CAUSES = ["served", "lost before free", "waited for ambulance", "non-matched hospital", "farther matched hospital"]


def patient_table(exp: Path) -> pd.DataFrame:
    a, h = assumptions(), hospitals_cfg()
    ids = list(h["hospitals"])
    win = a["outcomes"]["window_min"]
    scene = a["units"]["scene_time_min"]

    def level(hid, cat):
        return h["capability"][cat][ids.index(hid)]

    # only the runs in summary.csv (a merge keeps complete seeds; stopped runs of other seeds are left out)
    keep = None
    if (exp / "summary.csv").exists():
        keep = {(int(s), p) for s, p in pd.read_csv(exp / "summary.csv")[["seed", "policy"]].itertuples(index=False)}
    rows = []
    for d in sorted(p for p in exp.iterdir() if (p / "manifest.json").exists()):
        m = json.loads((d / "manifest.json").read_text())
        if keep is not None and (m["seed"], m["policy"]) not in keep:
            continue
        sc = build_scenario(m["scenario"], m["seed"], n_ambulances=m.get("n_ambulances"))
        geo = Geo(sc.congestion, sc.bridge_closed)
        det, dep, arr, hosp, freed, first = {}, {}, {}, {}, {}, {}
        for line in open(d / "events.jsonl"):
            r = json.loads(line)
            if r["type"] == "deteriorated":
                det[r["patient"]] = r["t"]
            elif r["type"] == "depart":
                for pid in r["patients"]:
                    dep[pid], hosp[pid] = r["t"], r["hospital_id"]
            elif r["type"] == "arrive_hospital":
                for pid in r["patients"]:
                    arr[pid] = r["t"]
            elif r["type"] == "scene_report":
                first[r["incident_id"]] = r["t"]
            elif r["type"] == "extricated":
                freed[r["patient"]] = r["t"]
        for inc in sc.incidents:
            for p in inc.patients:
                c0 = start_triage(p.vitals).value
                if c0 == "black":
                    continue
                color = "red" if p.id in det else c0
                deadline = (det.get(p.id, inc.t_call) + win["red"]) if color == "red" else \
                    (inc.t_call + win["yellow"]) if color == "yellow" else None
                lv = level(hosp[p.id], p.category) if p.id in hosp else None
                served = lv is not None and arr.get(p.id) is not None and (
                    (color == "green" and lv >= 1) or (color != "green" and lv == 2 and arr[p.id] <= deadline))
                row = {"scenario": m["scenario"], "seed": m["seed"], "policy": m["policy"],
                       "n_ambulances": m.get("n_ambulances"), "patient": p.id, "color0": c0, "color": color,
                       "deteriorated": p.id in det, "major": inc.is_major, "trapped": p.needs_extrication,
                       "served": served, "level": lv, "t_dep": dep.get(p.id), "t_arr": arr.get(p.id)}
                if color == "red":
                    free_at = max(freed.get(p.id, first.get(inc.id, 10**6)), det.get(p.id, inc.t_call))
                    to_match = min(geo.travel_time(inc.location, tuple(h["hospitals"][x]["location"]))
                                   for x in ids if level(x, p.category) == 2)
                    if served:
                        cause = "served"
                    elif free_at + scene + to_match > deadline:
                        cause = "lost before free"
                    elif p.id not in dep or dep[p.id] + to_match > deadline:
                        cause = "waited for ambulance"
                    elif lv < 2:
                        cause = "non-matched hospital"
                    else:
                        cause = "farther matched hospital"
                    row["cause"] = cause
                    row["origin"] = ("deteriorated" if p.id in det else
                                     ("major trapped" if p.needs_extrication else "major free") if inc.is_major
                                     else "background")
                rows.append(row)
    return pd.DataFrame(rows)


def _md(df: pd.DataFrame) -> str:
    cols = [str(c) for c in df.columns]
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        out.append("| " + " | ".join(f"{v:.3f}" if isinstance(v, float) else str(v) for v in r) + " |")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("exp_dir")
    ap.add_argument("--out")
    args = ap.parse_args()
    exp = ROOT / args.exp_dir if not Path(args.exp_dir).is_absolute() else Path(args.exp_dir)
    df = patient_table(exp)
    red = df[df.color == "red"]
    lines = [f"# Loss breakdown ({exp.name})", "",
             "Red patients by the first phase that made their window impossible (counts summed over runs).", ""]
    t = pd.crosstab(red.policy, red.cause).reindex(columns=CAUSES, fill_value=0)
    t["total"] = t.sum(axis=1)
    lines += [_md(t.reset_index()), "", "By origin of the red patient:", ""]
    o = pd.crosstab([red.origin, red.policy], red.cause).reindex(columns=CAUSES, fill_value=0)
    lines += [_md(o.reset_index()), ""]
    # the most transport negotiation could add: every hospital-choice loss turned into a served patient
    rows = []
    for pol, g in df.groupby("policy"):
        r = g[g.color == "red"]
        hosp_red = r.cause.isin(CAUSES[3:]).sum()
        hosp_yel = ((g.color == "yellow") & ~g.served & (g.level < 2)).sum()
        rows.append({"policy": pol, "patients": len(g), "served_rate": g.served.mean(),
                     "lost_to_hospital_choice": int(hosp_red + hosp_yel),
                     "ceiling_served_rate": (g.served.sum() + hosp_red + hosp_yel) / len(g)})
    lines += ["Hospital-choice ceiling: served share if every hospital-choice loss had been avoided.", "",
              _md(pd.DataFrame(rows)), ""]
    trips = df[df.t_dep.notna()].groupby(["policy", "scenario", "seed", "t_dep", "patient"]).first().reset_index()
    trips["minutes"] = trips.t_arr - trips.t_dep
    tr = trips.groupby("policy").minutes.mean().round(2).reset_index().rename(columns={"minutes": "transport_min_mean"})
    lines += ["Mean transport minutes per patient:", "", _md(tr), ""]
    text = "\n".join(lines)
    if args.out:
        out = ROOT / args.out if not Path(args.out).is_absolute() else Path(args.out)
        out.write_text(text, encoding="utf-8")
        print(f"wrote {out}")
    else:
        print(text)


if __name__ == "__main__":
    main()
