"""Agents (MA) against the rule baseline B1 in round 3 and round 4: paired differences with 95 % CIs.

    uv run --with matplotlib python docs/assets/draw_round_comparison.py     # -> docs/assets/round_comparison.png

One panel per metric (the units differ, so they never share an axis). Every panel is oriented so that
right of 0 means better than B1; a filled dot means p < 0.05 (Wilcoxon signed-rank, paired by scenario and seed).
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from ers.eval.stats import paired  # noqa: E402

# reference palette (dataviz skill), validated for the light surface: slot 1 blue, slot 2 orange
SURFACE, TEXT, TEXT_2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"
ROUNDS = [("Round 3  (30 pairs, seeds 0–9)", "#2a78d6",
           [ROOT / "runs/mvp_v3/summary.csv", ROOT / "runs/mvp_v3_new_seeds/summary.csv"]),
          ("Round 4  (57 pairs, seeds 10–29)", "#eb6834", [ROOT / "runs/round4/summary.csv"])]
# metric, panel title, scale, sign (+1: higher is better, -1: lower is better), unit after the number
METRICS = [("red_in_window_rate", "Red patients served in window", 100, 1, "pts"),
           ("unserved_critical_incidents", "Critical incidents left unserved", 1, -1, "fewer"),
           ("time_critical_response_mean", "Cardiac arrest / stroke response", 1, -1, "min sooner"),
           ("response_time_mean", "Mean response, all calls", 1, -1, "min sooner"),
           ("served_rate", "All patients served in window", 100, 1, "pts"),
           ("capability_match_rate", "Sent to a specialty-matched hospital", 100, 1, "pts")]


def rows() -> pd.DataFrame:
    out = []
    for name, color, files in ROUNDS:
        p = paired(pd.concat([pd.read_csv(f) for f in files]), "MA", "B1").set_index("metric")
        for m, title, scale, sign, unit in METRICS:
            lo, hi = sorted((sign * scale * p.at[m, "ci95_low"], sign * scale * p.at[m, "ci95_high"]))
            out.append({"round": name, "color": color, "metric": m, "title": title, "unit": unit,
                        "diff": sign * scale * p.at[m, "diff_mean"], "lo": lo, "hi": hi, "p": p.at[m, "wilcoxon_p"]})
    return pd.DataFrame(out)


def main():
    d = rows()
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": GRID,
                         "axes.labelcolor": TEXT_2, "xtick.color": TEXT_2, "ytick.color": TEXT_2})
    fig, axes = plt.subplots(2, 3, figsize=(12, 6.2), facecolor=SURFACE)
    for ax, (m, title, *_ ) in zip(axes.flat, METRICS):
        g = d[d.metric == m].reset_index(drop=True)
        ax.set_facecolor(SURFACE)
        ax.axvline(0, color=TEXT_2, lw=1, zorder=1)
        span = max(abs(g.lo.min()), abs(g.hi.max())) * 1.45
        for i, r in g.iterrows():
            y = 1 - i                                       # round 3 on top
            ax.plot([r.lo, r.hi], [y, y], color=r.color, lw=2, solid_capstyle="round", zorder=2)
            sig = r.p < 0.05
            ax.plot(r["diff"], y, "o", ms=9, mew=2, color=r.color, mfc=r.color if sig else SURFACE, zorder=3)
            label = f"{r['diff']:+.1f} {r.unit}" + ("" if sig else "  (n.s.)")
            ax.annotate(label, (r["diff"], y), xytext=(0, 10), textcoords="offset points", ha="center",
                        fontsize=9, color=TEXT if sig else TEXT_2)
        ax.set_xlim(-span, span)
        ax.set_ylim(-0.7, 1.8)
        ax.set_yticks([])
        ax.set_title(title, color=TEXT, fontsize=10.5, loc="left", pad=6)
        ax.grid(axis="x", color=GRID, lw=0.8, zorder=0)
        for s in ("top", "right", "left"):
            ax.spines[s].set_visible(False)
        ax.text(span * 0.98, -0.62, "better than B1 →", ha="right", va="bottom", fontsize=8, color=TEXT_2)
        ax.text(-span * 0.98, -0.62, "← worse", ha="left", va="bottom", fontsize=8, color=TEXT_2)
    handles = [plt.Line2D([], [], color=c, marker="o", ms=8, lw=2, label=n) for n, c, _ in ROUNDS]
    handles += [plt.Line2D([], [], color=TEXT_2, marker="o", ms=8, lw=0, mfc=TEXT_2, label="filled: p < 0.05"),
                plt.Line2D([], [], color=TEXT_2, marker="o", ms=8, lw=0, mfc=SURFACE, label="hollow: not significant")]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.01, 0.935), ncol=4, frameon=False, fontsize=9,
               labelcolor=TEXT_2)
    fig.suptitle("Agents (MA) compared with the rule baseline B1 on the same instances", x=0.01, y=0.99, ha="left",
                 fontsize=13, color=TEXT)
    fig.text(0.01, 0.025, "Paired difference MA − B1 with 95 % bootstrap CI. Each round is compared with its own B1 "
             "(round 4 changed the environment and B1), so read each round against 0, not against the other round.",
             fontsize=8.5, color=TEXT_2)
    fig.tight_layout(rect=(0, 0.05, 1, 0.88))
    out = ROOT / "docs/assets/round_comparison.png"
    fig.savefig(out, dpi=160, facecolor=SURFACE)
    print(f"wrote {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
