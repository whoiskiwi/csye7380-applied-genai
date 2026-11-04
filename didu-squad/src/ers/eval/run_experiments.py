"""Run a grid of (scenario x seed x policy) and save logs, snapshots, decisions and metrics.

Usage:
    uv run python -m ers.eval.run_experiments --config configs/exp_baselines.yaml
    # several processes sharing one model server: each takes every n-th seed and writes summary_<k>.csv
    uv run python -m ers.eval.run_experiments --config configs/exp_round4.yaml --part 0 --parts 4 --resume
    uv run python -m ers.eval.run_experiments --config configs/exp_round4.yaml --merge
Runs go seed by seed (every scenario and policy of a seed before the next seed), so a run that is stopped early
still leaves complete seeds; --merge keeps only seeds that have every scenario, policy and ambulance count.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import time
from pathlib import Path

import pandas as pd
import yaml

from ers.config import ROOT
from ers.data.generate import build_scenario
from ers.env.simulator import Simulation
from ers.eval.metrics import compute_metrics


def make_policy(name: str, options: dict | None = None):
    options = options or {}
    if name == "B0":
        from ers.policies.b0_nearest import NearestPolicy
        return NearestPolicy()
    if name == "B1":
        from ers.policies.b1_rules import RulePolicy
        return RulePolicy()
    if name in ("MA", "MA-NoNeg"):
        from ers.policies.ma import MultiAgentPolicy
        return MultiAgentPolicy(negotiate=(name == "MA"), **options)
    raise ValueError(f"unknown policy {name}")


def _git_rev() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True,
                                       stderr=subprocess.DEVNULL).strip()
    except Exception:
        return "unknown"


def _config_hash() -> str:
    h = hashlib.sha256()
    for p in sorted((ROOT / "configs").rglob("*.yaml")):
        if p.name.startswith("."):          # skip macOS "._" metadata files
            continue
        h.update(p.read_bytes())
    return h.hexdigest()[:12]


def run_one(scenario: str, seed: int, policy: str, out_root: Path, options: dict | None = None,
            n_ambulances: int | None = None) -> dict:
    pol = make_policy(policy, options)
    sim = Simulation(build_scenario(scenario, seed, n_ambulances=n_ambulances), pol)
    t0 = time.time()
    sim.run()
    m = compute_metrics(sim)
    m["wall_seconds"] = round(time.time() - t0, 1)
    if hasattr(pol, "stats"):
        m.update(pol.stats())
    run_id = f"{scenario}_seed{seed}_{policy}" + (f"_amb{n_ambulances}" if n_ambulances else "")
    d = out_root / run_id
    d.mkdir(parents=True, exist_ok=True)
    sim.save_log(d / "events.jsonl")
    with open(d / "snapshots.jsonl", "w", encoding="utf-8") as f:
        for s in sim.snapshots:
            f.write(json.dumps(s, ensure_ascii=False) + "\n")
    with open(d / "decisions.jsonl", "w", encoding="utf-8") as f:
        for r in getattr(pol, "decisions", []):
            f.write(json.dumps(r, ensure_ascii=False, default=str) + "\n")
    (d / "metrics.json").write_text(json.dumps(m, indent=1))
    manifest = {"run_id": run_id, "scenario": scenario, "seed": seed, "policy": policy, "options": options or {},
                "n_ambulances": n_ambulances, "git": _git_rev(), "config_hash": _config_hash(),
                "model": getattr(pol, "model_info", lambda: {})()}
    (d / "manifest.json").write_text(json.dumps(manifest, indent=1))
    return m


def merge(cfg: dict, out_root: Path) -> pd.DataFrame:
    """Combine the per-process summaries and keep only complete seeds."""
    parts = sorted(out_root.glob("summary_*.csv"))
    if not parts:
        raise SystemExit(f"no summary_*.csv in {out_root}")
    df = pd.concat([pd.read_csv(p) for p in parts], ignore_index=True)
    df["n_ambulances"] = df["n_ambulances"].astype("float")
    keys = ["scenario", "seed", "policy", "n_ambulances"]
    df = df.drop_duplicates(keys, keep="last")
    want = len(cfg["scenarios"]) * len(cfg["policies"]) * len(cfg.get("ambulances", [None]))
    counts = df.groupby("seed").size()
    complete = sorted(counts[counts == want].index)
    dropped = sorted(set(df.seed) - set(complete))
    df = df[df.seed.isin(complete)].sort_values(keys)
    df.to_csv(out_root / "summary.csv", index=False)
    print(f"merged {len(parts)} parts: {len(complete)} complete seeds {complete}"
          + (f"; incomplete seeds left out: {dropped}" if dropped else ""))
    return df


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--part", type=int, help="this process runs seeds[part::parts]")
    ap.add_argument("--parts", type=int, default=1)
    ap.add_argument("--resume", action="store_true", help="skip runs that already have metrics.json")
    ap.add_argument("--merge", action="store_true", help="only combine summary_*.csv into summary.csv")
    args = ap.parse_args()
    cfg = yaml.safe_load(open(ROOT / args.config if not Path(args.config).is_absolute() else args.config))
    out_root = ROOT / "runs" / cfg.get("name", "exp")
    if args.merge:
        merge(cfg, out_root)
        return
    seeds = cfg["seeds"] if args.part is None else cfg["seeds"][args.part::args.parts]
    summary = out_root / ("summary.csv" if args.part is None else f"summary_{args.part}.csv")
    rows = []
    for seed in seeds:
        for sc in cfg["scenarios"]:
            for pol in cfg["policies"]:
                for n_amb in cfg.get("ambulances", [None]):
                    run_id = f"{sc}_seed{seed}_{pol}" + (f"_amb{n_amb}" if n_amb else "")
                    done = out_root / run_id / "metrics.json"
                    if args.resume and done.exists():
                        m = json.loads(done.read_text())
                    else:
                        m = run_one(sc, seed, pol, out_root, cfg.get("options", {}).get(pol), n_amb)
                        print(f"{sc} seed={seed} {pol:8s} served={m['served_rate']:.2f} "
                              f"red_win={m['red_in_window_rate']:.2f} resp={m['response_time_mean']} "
                              f"({m['wall_seconds']}s)", flush=True)
                    m["n_ambulances"] = n_amb
                    rows.append(m)
                    out_root.mkdir(parents=True, exist_ok=True)
                    pd.DataFrame(rows).to_csv(summary, index=False)      # after every run: a stopped job keeps it
    print(f"\nsaved {len(rows)} runs to {summary.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
