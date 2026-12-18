#!/usr/bin/env python3
"""Step 6. Draw the figures from the processed tables and paper/stats.json.

Usage: python code/06_figures.py [--final]   (--final removes the DRAFT tag)
"""
import json, pathlib, sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, numpy as np, pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]; F = ROOT / "paper/figures"; FINAL = "--final" in sys.argv
S = json.loads((ROOT / "paper/stats.json").read_text()); INK, BLUE, GREY = "#222222", "#1F5FA8", "#6B6B6B"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "axes.titlelocation": "left",
                     "axes.titlesize": 9, "axes.labelsize": 9, "xtick.labelsize": 8, "ytick.labelsize": 8, "savefig.dpi": 300, "savefig.bbox": "tight"})


def save(fig, name):
    if not FINAL: fig.text(.995, .995, "DRAFT", ha="right", va="top", color="#B00020", fontsize=9, weight="bold")
    fig.savefig(F / name); return fig


def by_rating():
    fig, ax = plt.subplots(1, 2, figsize=(7.2, 3.1), sharey=True)
    for a, k, t in zip(ax, ("primary", "schedule_at_start"), ("10% or more over budget", "10% or more late")):
        r = S["tests"][k]; x = np.arange(5)
        for i, b in enumerate(r["by_rating"]):
            thin = b["investments"] < 25
            if b["ci"]: a.plot([i, i], [100 * v for v in b["ci"]], color=GREY if thin else BLUE, lw=1.6)
            a.plot(i, 100 * b["rate"], "o", ms=7, mfc="white" if thin else BLUE, mec=GREY if thin else BLUE, mew=1.5, clip_on=False, zorder=3)
        a.axhline(100 * r["base_rate"], color=GREY, lw=1, ls=(0, (4, 3)), zorder=0)
        a.text(-.4, 29, f"dashed line: rated-sample average {100 * r['base_rate']:.1f}%", color=GREY, fontsize=8, ha="left", va="top")
        a.set_xticks(x, [f"{b['rating']}{' high risk' if b['rating'] == 1 else ' low risk' if b['rating'] == 5 else ''}\nn={b['projects']}".replace(" high", "\nhigh").replace(" low", "\nlow") for b in r["by_rating"]])
        a.set_title(t); a.set_xlabel("Investment rating at project start"); a.set_xlim(-.5, 4.5)
    ax[0].set_ylabel("Share of finished projects (%)"); ax[0].set_ylim(-.8, 30); fig.tight_layout(w_pad=2)
    return save(fig, "fig1_overrun_by_rating.png")


def forest():
    T = S["tests"]; rows = [("primary", "Over budget, rating at start"), ("cost_before_delivery", "Over budget, rating 90 days before delivery"),
                            ("schedule_at_start", "Late, rating at start"), ("schedule_before_delivery", "Late, rating 90 days before delivery")]
    fig, a = plt.subplots(figsize=(7.2, 2.8))
    for i, (k, l) in enumerate(rows):
        for dy, v, c, m in ((-.14, "auc", BLUE, "o"), (.14, "within_agency_auc", "#B35900", "s")):
            a.plot(T[k][v + "_ci"], [i + dy] * 2, color=c, lw=1.6); a.plot(T[k][v], i + dy, m, color=c, ms=6, label=None if i else ("All projects compared" if v == "auc" else "Compared only inside the same agency"))
    a.axvline(.5, color=INK, lw=1); a.text(.502, -.62, "0.50 = coin flip", fontsize=8, color=INK, va="center")
    a.set_yticks(range(4), [l for _, l in rows]); a.set_ylim(3.5, -.85); a.set_xlim(.35, 1.0); a.set_xlabel("How well the rating ranks projects (AUC; 1.00 would be perfect)")
    a.legend(frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(.35,-.26)); fig.tight_layout(); return save(fig, "fig2_prediction_strength.png")


def classes():
    t = pd.read_csv(ROOT / "data/processed/reference_classes_type_size.csv"); t = t[t.usable.eq("yes")]; b = ["under $1M", "$1M to $5M", "$5M to $20M", "$20M and over"]
    y, lab, yy = [], [], 0
    fig, ax = plt.subplots(1, 2, figsize=(7.2, 3.6), sharey=True); pos = []
    for ty in ("Major", "Standard", "Non-major"):
        for s in b:
            r = t[(t.investment_type == ty) & (t.size_band == s)]
            if len(r): pos.append((yy, r.iloc[0])); lab.append(f"{ty}, {s}  ({int(r.projects.iloc[0])}/{int(r.schedule_projects.iloc[0])})".replace("$", r"\$")); y.append(yy); yy += 1
        yy += .5
    for a, v, lo, hi, tt in ((ax[0], "share_cost_overrun_10", "cost_ci_low", "cost_ci_high", "10% or more over budget"), (ax[1], "share_schedule_slip_10", "schedule_ci_low", "schedule_ci_high", "10% or more late")):
        for p, r in pos: a.plot([100 * r[lo], 100 * r[hi]], [p, p], color=BLUE, lw=1.6); a.plot(100 * r[v], p, "o", color=BLUE, ms=6, clip_on=False)
        a.set_title(tt); a.set_xlabel("Share of projects (%)"); a.set_xlim(-.6, 25)
    ax[0].set_yticks(y, lab); ax[0].text(-.02, 1.02, "Projects (cost / schedule)", transform=ax[0].transAxes, ha="right", va="bottom", fontsize=8, color=GREY); ax[0].invert_yaxis(); fig.tight_layout(w_pad=2); return save(fig, "fig3_reference_classes.png")


FIGS = [by_rating(), forest(), classes()]
