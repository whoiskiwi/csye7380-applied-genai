"""Draw the system workflow figure.

Usage:
    python3 docs/assets/draw_workflow.py docs/assets/workflow.png
"""
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, PathPatch
from matplotlib.path import Path

try:
    fm.fontManager.addfont("/Library/Fonts/Arial Unicode.ttf")     # circled step numbers
except Exception:
    pass

OUT = sys.argv[1] if len(sys.argv) > 1 else "workflow.png"
LBL = ["Arial Unicode MS"]
TTL = ["Arial", "Arial Unicode MS"]

T = dict(
    call=("911 call + call-taker", "Human, simulated by code; noisy record"),
    ia=("Incident Assessment Agent", "(duty supervisor)\nRanks incidents, reviews unit plans"),
    dsp=("Dispatch Agent", "(dispatcher + transport)\nUnits, teams, redirects, destinations"),
    tri=("On-scene triage", "(START rules, code)\nReal severity per patient"),
    ho=("Handover", "ER team; unit back in service"),
    ra=("Resource Allocation Agent", "(incident commander)\nCalled on escalation or conflict"),
    hc=("Hospital Coordination Agent", "(regional hospital coordination)\nAccept / reject admissions, share staff"),
    ha=("Hospital agent ×3", "(ED charge nurse)\nReport limits, divert, request staff"),
    cad_title="CAD + hospital\nstatus board",
    cad_body="(Python code, no model)\n\nRecords all facts:\nambulances, rescue teams,\nincidents, ER beds,\ndoctors & nurses\n(skills, workload),\nregional staff pool\n\nChecks every PROPOSE /\nCOMMIT, then executes\n(no double booking,\nno over-capacity,\nno refusal after departure)",
    e1="① incident record: location, type,\n    reported victims, dispatch code",
    e2="② INFORM incident\n+ priority",
    e3="③ INFORM pre-alert:\nexpected patients, priority",
    e4="④ PROPOSE units + teams\n⑫ COMMIT transport",
    e5="⑤ units on scene",
    e6a="⑥ scene report",
    e6b="⑥ scene report →\nre-assess priority",
    e7="⑦ patients to\ntransport",
    e8="⑧ PROPOSE\nadmission",
    e11="⑪ ACCEPT /\nREJECT /\nCOUNTER\n(≤ 3 rounds)",
    e9="⑨ REQUEST\ncapacity",
    e10="⑩ R/Y/G limits,\nstaff needs,\ndiversion\n(before departure)",
    e13="⑬ COMMIT pool staff",
    e14="⑭ arrives at hospital",
    e15="⑮ unit free; beds,\nstaff updated",
    ea="Ⓐ PROPOSE unit plan ↑\nACCEPT / COUNTER ↓\n(≤ 3 rounds)",
    eb="Ⓑ INFORM escalation;\nREQUEST no deal on units",
    ec="Ⓒ REQUEST\nno deal after\n3 rounds\n(admission or\nstaff pool)",
    ed="Ⓓ COMMIT ruling",
    ee="Ⓔ result",
    lg=("Strong model (costly)", "Small model (cheap)", "Python code, no model",
        "main flow, every incident", "escalation or conflict only"),
)

RED, GREEN, GREY, EDGE, INK, MUTED = "#b3132b", "#2f7f6d", "#f2f0f1", "#5c6370", "#1f2328", "#5c6370"
FS_T, FS_S, FS_L = 14, 10.5, 10.5

fig, ax = plt.subplots(figsize=(17.4, 12.4))
ax.set_xlim(0, 17.4)
ax.set_ylim(3.6, 15.0)
ax.axis("off")


def box(cx, cy, w, h, title, sub, kind):
    fc, ec, tc, sc = {"strong": (RED, RED, "white", "white"),
                      "fast": (GREEN, GREEN, "white", "white"),
                      "code": (GREY, EDGE, INK, MUTED)}[kind]
    ax.add_patch(FancyBboxPatch((cx - w / 2, cy - h / 2), w, h, boxstyle="round,pad=0,rounding_size=0.15",
                                fc=fc, ec=ec, lw=1.6, zorder=2))
    ax.text(cx, cy + 0.2, title, ha="center", va="center", fontsize=FS_T, fontweight="bold",
            color=tc, family=TTL, zorder=3)
    ax.text(cx, cy - 0.2, sub, ha="center", va="center", fontsize=FS_S, color=sc, family=LBL,
            zorder=3, linespacing=1.3)


def arrow(pts, label=None, lpos=None, dashed=False, ha="center", va="bottom"):
    c = RED if dashed else EDGE
    ls = (0, (4, 3)) if dashed else "-"
    if len(pts) > 2:
        ax.add_patch(PathPatch(Path(pts[:-1]), fill=False, ec=c, lw=1.6, ls=ls, zorder=1))
    ax.add_patch(FancyArrowPatch(pts[-2], pts[-1], arrowstyle="-|>", mutation_scale=16, color=c,
                                 lw=1.6, ls=ls, zorder=1, shrinkA=0, shrinkB=0))
    if label:
        ax.text(*lpos, label, ha=ha, va=va, fontsize=FS_L, color=(RED if dashed else INK), family=LBL,
                zorder=4, linespacing=1.25, bbox=dict(fc="white", ec="none", pad=1.2))


# ---------------- layout ----------------
H = 1.0
CADX, CADW = 1.75, 2.7
MX, MW = 7.6, 4.4
RX, RW = 13.6, 4.4
CL, CR = CADX - CADW / 2, CADX + CADW / 2
ML, MR = MX - MW / 2, MX + MW / 2
RL, RR = RX - RW / 2, RX + RW / 2
gx = (CR + ML) / 2          # label x between CAD and main column

r0, r1, r2, r3, r4 = 14.2, 12.4, 10.4, 8.2, 5.8   # 911, IA, DSP, TRI, Handover
yRA, yHC, yHA = 11.4, r3, r4

# CAD column
cad_top, cad_bot = r1 + H / 2, r4 - H / 2
ax.add_patch(FancyBboxPatch((CL, cad_bot), CADW, cad_top - cad_bot, boxstyle="round,pad=0,rounding_size=0.15",
                            fc=GREY, ec=EDGE, lw=1.6, zorder=2))
ax.text(CADX, cad_top - 1.25, T["cad_title"], ha="center", va="center", fontsize=15, fontweight="bold",
        color=INK, family=TTL, linespacing=1.2)
ax.text(CADX, (cad_top + cad_bot) / 2 - 0.55, T["cad_body"], ha="center", va="center", fontsize=10,
        color=MUTED, family=LBL, linespacing=1.35)

box(MX, r0, MW, H * 0.85, *T["call"], "code")
box(MX, r1, MW, H, *T["ia"], "strong")
box(MX, r2, MW, H, *T["dsp"], "strong")
box(MX, r3, MW, H, *T["tri"], "code")
box(MX, r4, MW, H, *T["ho"], "code")
box(RX, yRA, RW, H, *T["ra"], "strong")
box(RX, yHC, RW, H, *T["hc"], "strong")
box(RX, yHA, RW, H, *T["ha"], "fast")

o = 0.22
# ---------------- main flow (solid) ----------------
arrow([(MX, r0 - H * 0.425), (MX, r1 + H / 2)], T["e1"], (MX + 0.12, (r0 + r1) / 2 + 0.05), ha="left", va="center")
arrow([(MX - 0.9, r1 - H / 2), (MX - 0.9, r2 + H / 2)], T["e2"], (MX - 0.78, (r1 + r2) / 2 + 0.25), ha="left", va="center")
# ③ pre-alert: IA -> HC via the right-hand channel
chx = RR + 0.45
arrow([(MR, r1 + 0.25), (chx, r1 + 0.25), (chx, yHC + 0.2), (RR, yHC + 0.2)],
      T["e3"], ((MR + RR) / 2 + 0.6, r1 + 0.31))
# ④ / ⑫ dispatch -> CAD, Ⓔ CAD -> dispatch
arrow([(ML, r2 + o), (CR, r2 + o)], T["e4"], (gx, r2 + o + 0.06))
arrow([(CR, r2 - o), (ML, r2 - o)], T["ee"], (gx, r2 - o - 0.06), dashed=True, va="top")
# ⑤ / ⑥ with triage, ⑥ back to IA
arrow([(CR, r3 + o), (ML, r3 + o)], T["e5"], (gx, r3 + o + 0.06))
arrow([(ML, r3 - o), (CR, r3 - o)], T["e6a"], (gx, r3 - o - 0.06), va="top")
arrow([(CR, r1), (ML, r1)], T["e6b"], (gx, r1 + 0.06))
# ⑦ triage -> dispatch
arrow([(MX - 0.9, r3 + H / 2), (MX - 0.9, r2 - H / 2)], T["e7"], (MX - 0.78, (r2 + r3) / 2), ha="left", va="center")
# ⑧ / ⑪ dispatch <-> hospital coordination (orthogonal pair)
xa, xb = MR + 0.35, MR + 0.85
arrow([(MR, r2 - 0.05), (xb, r2 - 0.05), (xb, yHC + 0.3), (RL, yHC + 0.3)], T["e8"],
      (xb + 0.12, (r2 + yHC) / 2 + 0.25), ha="left", va="center")
arrow([(RL, yHC - 0.05), (xa, yHC - 0.05), (xa, r2 - 0.35), (MR, r2 - 0.35)], T["e11"],
      (xa - 0.12, (r2 + yHC) / 2 - 0.35), ha="right", va="center")
# ⑨ / ⑩ hospital coordination <-> hospitals
arrow([(RX + 0.2, yHC - H / 2), (RX + 0.2, yHA + H / 2)], T["e9"], (RX + 0.08, (yHC + yHA) / 2), ha="right", va="center")
arrow([(RX + 1.2, yHA + H / 2), (RX + 1.2, yHC - H / 2)], T["e10"], (RX + 1.32, (yHC + yHA) / 2), ha="left", va="center")
# ⑬ hospital coordination -> CAD (staff pool) through the gap between triage and handover
yg = (r3 + r4) / 2 + 0.25
arrow([(RL + 0.35, yHC - H / 2), (RL + 0.35, yg), (CR, yg)], T["e13"], (MX, yg + 0.06))
# Ⓔ CAD -> hospital coordination
yg2 = yg - 0.45
arrow([(CR, yg2), (RL + 0.75, yg2), (RL + 0.75, yHC - H / 2)], T["ee"], (MX, yg2 - 0.06), dashed=True, va="top")
# ⑭ / ⑮ with handover
arrow([(CR, r4 + o), (ML, r4 + o)], T["e14"], (gx, r4 + o + 0.06))
arrow([(ML, r4 - o), (CR, r4 - o)], T["e15"], (gx, r4 - o - 0.06), va="top")

# ---------------- escalation / conflicts (dashed) ----------------
# Ⓐ unit plan negotiation: Dispatch proposes up, Incident Assessment accepts or counters down
xu, xd = MX + 1.0, MX + 1.35
arrow([(xu, r2 + H / 2), (xu, r1 - H / 2)], dashed=True)
arrow([(xd, r1 - H / 2), (xd, r2 + H / 2)], T["ea"], (xd + 0.1, (r1 + r2) / 2 - 0.05), dashed=True, ha="left",
      va="center")
arrow([(MR, r1 - 0.2), (RL, yRA + 0.3)], T["eb"], (RL + 0.12, yRA + H / 2 + 0.32), dashed=True, ha="left",
      va="center")
arrow([(RX, yHC + H / 2), (RX, yRA - H / 2)], T["ec"], (RX + 0.12, (yHC + yRA) / 2), dashed=True, ha="left", va="center")
# Ⓓ ruling -> CAD: through the gap between IA and dispatch
yd = (r1 + r2) / 2 - 0.15
arrow([(RL, yd), (CR, yd)], T["ed"],
      (gx, yd + 0.06), dashed=True)

# ---------------- legend ----------------
ly = 4.25
x = 0.4
for (fc, ec), t in zip([(RED, RED), (GREEN, GREEN), (GREY, EDGE)], T["lg"][:3]):
    ax.add_patch(FancyBboxPatch((x, ly - 0.15), 0.32, 0.3, boxstyle="round,pad=0,rounding_size=0.05",
                                fc=fc, ec=ec, lw=1.4))
    ax.text(x + 0.45, ly, t, va="center", fontsize=12, color=INK, family=LBL)
    x += 3.5
ax.plot([x, x + 0.7], [ly + 0.18, ly + 0.18], color=EDGE, lw=1.6)
ax.text(x + 0.85, ly + 0.18, T["lg"][3], va="center", fontsize=12, color=INK, family=LBL)
ax.plot([x, x + 0.7], [ly - 0.22, ly - 0.22], color=RED, lw=1.6, ls=(0, (4, 3)))
ax.text(x + 0.85, ly - 0.22, T["lg"][4], va="center", fontsize=12, color=RED, family=LBL)

fig.savefig(OUT, dpi=150, bbox_inches="tight", facecolor="white")
