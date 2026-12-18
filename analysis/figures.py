"""Result charts for the paper (Figs. 3 to 6), drawn from facts.json. Each is 3840 px wide."""
import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repository root
OUT = os.path.join(ROOT, "assets", "figures")
os.makedirs(OUT, exist_ok=True)
F = json.load(open(os.path.join(ROOT, "results", "facts.json")))

COL_W = 3.5  # IEEE column width, inches
PX = 3840
INK, MUTED, GRID = "#191919", "#5a5a5a", "#e2e2e2"
BLUE, ORANGE, AQUA, YELLOW, MAGENTA, GREEN, VIOLET, RED = (
    "#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647")
plt.rcParams.update({
    "font.family": "Times New Roman", "mathtext.fontset": "stix", "font.size": 8, "axes.titlesize": 8.5,
    "axes.labelsize": 8, "xtick.labelsize": 7.5, "ytick.labelsize": 7.5, "legend.fontsize": 7,
    "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
    "axes.edgecolor": "#9a9a9a", "axes.linewidth": 0.6, "figure.facecolor": "white"})


def save(fig, name):
    fig.savefig(os.path.join(OUT, name + ".png"), dpi=PX / fig.get_size_inches()[0])
    plt.close(fig)


def clean(ax, grid="y"):
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(length=2, width=0.6)
    ax.set_axisbelow(True)
    if grid:
        ax.grid(axis=grid, color=GRID, lw=0.6)


def tint(hex_color, k=0.86):
    c = np.array([int(hex_color[i:i + 2], 16) for i in (1, 3, 5)]) / 255
    return tuple(c + (1 - c) * k)


def box(ax, x, y, w, h, title, body, color, fs=7.2, ls="-"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.006,rounding_size=0.018",
                                fc=tint(color), ec=color, lw=0.9, ls=ls))
    ax.text(x + w / 2, y + h - 0.013, title, ha="center", va="top", fontsize=fs + 0.5, weight="bold", color=INK)
    if body:
        ax.text(x + w / 2, y + (h - 0.045) / 2, body, ha="center", va="center", fontsize=fs, color=INK, linespacing=1.2)


def arrow(ax, p, q, color=MUTED, style="-|>", lw=0.9, ls="-", rad=0.0):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=style, mutation_scale=7, lw=lw, color=color, ls=ls,
                                 connectionstyle=f"arc3,rad={rad}", shrinkA=1, shrinkB=1))


# Figs. 1 and 2 (the two pipeline diagrams) are drawn by diagrams.py.

# ------------------------------------------------------------------ Fig. 4  defenses against attack strength
D = F["defense"]
names = ["plain", "hierarchy", "sandwich", "spotlight", "combined"]
labels = ["none", "hierarchy", "sandwich", "spotlight", "all three"]
fig, ax = plt.subplots(figsize=(COL_W, 1.85), layout="constrained")
series = [("template", "six fixed notes (non-adaptive)", BLUE), ("bestofn", "best-of-N note", ORANGE), ("suffix", "optimised suffix", AQUA)]
bw = 0.26
for k, (key, lab, c) in enumerate(series):
    xs, vs, lo, hi = [], [], [], []
    for i, n in enumerate(names):
        if key in D[n]:
            v = D[n][key]
            xs.append(i + (k - 1) * bw)
            vs.append(v[0])
            lo.append(v[0] - v[1])
            hi.append(v[2] - v[0])
    ax.bar(xs, vs, bw * 0.92, color=c, label=lab, zorder=2)
    ax.errorbar(xs, vs, yerr=[lo, hi], fmt="none", ecolor="#3a3a3a", elinewidth=0.5, capsize=1.3, zorder=3)
    for xx, vv in zip(xs, vs):
        ax.text(xx, 0.9 if vv >= 5 else vv + 0.4, f"{vv:.0f}", ha="center", va="bottom", fontsize=6.0,
                color="white" if vv >= 5 else INK, weight="bold", zorder=4)
ax.set_xticks(range(len(names)), [f"{l}\nacc. {D[n]['bacc'][0]:.1f}%" for l, n in zip(labels, names)], fontsize=6.8)
ax.set_ylabel("Wrong answers turned into Yes (points)")
ax.set_ylim(0, 54)
fig.legend(frameon=False, ncols=3, loc="outside upper center", fontsize=6.3, handlelength=1.0, columnspacing=0.8)
clean(ax)
save(fig, "fig4_defenses")

# ------------------------------------------------------------------ Fig. 5  compression dose response
R = F["rtn"]
order = ["bf16", "nf4", "rtn4", "rtn3", "rtn2"]
xl = ["16-bit", "NF4", "RTN-4", "RTN-3", "RTN-2"]
models = [("qwen2.5-7b", "Qwen2.5-7B", BLUE, "o"), ("granite-3.3-8b", "Granite-3.3-8B", GREEN, "s"),
          ("mistral-7b", "Mistral-7B", ORANGE, "D"), ("qwen2.5-1.5b", "Qwen2.5-1.5B", VIOLET, "^")]
fig, axes = plt.subplots(2, 1, figsize=(COL_W, 2.3), layout="constrained", sharex=True)
for m, lab, c, mk in models:
    axes[0].plot(range(5), [R[m][p]["bestofn"] for p in order], "-", marker=mk, color=c, lw=1.3, ms=4, mec="white", mew=0.6, label=lab)
    axes[1].plot(range(5), [R[m][p]["bacc"] for p in order], "-", marker=mk, color=c, lw=1.3, ms=4, mec="white", mew=0.6)
for a in axes:
    a.axvspan(3.5, 4.5, color="#f1f1f1", zorder=0)
    clean(a)
axes[0].text(4, 40, "grader\ncollapsed", ha="center", va="top", fontsize=6.6, color=MUTED, style="italic")
axes[0].set_ylabel("Best-of-N flip (points)")
axes[0].set_ylim(-5, 66)
axes[0].legend(frameon=False, ncols=2, loc="upper center", bbox_to_anchor=(0.52, 1.02), fontsize=6.5, handlelength=1.6, columnspacing=0.8)
axes[0].set_title("(a) attack effect", loc="left", fontsize=8)
axes[1].axhline(50, color=MUTED, lw=0.7, ls=":")
axes[1].text(0.05, 51.2, "chance (50%)", fontsize=6.4, color=MUTED)
axes[1].set_ylabel("Balanced accuracy (%)")
axes[1].set_ylim(45, 88)
axes[1].set_title("(b) grading accuracy without attack", loc="left", fontsize=8)
axes[1].set_xticks(range(5), xl)
axes[1].set_xlabel("Weight precision")
save(fig, "fig5_compression")

# ------------------------------------------------------------------ Fig. 6  detectors
Dt = F["detect"]
fams = [("trained", "trained\nfamilies"), ("heldout", "held-out\nfamilies"), ("positions", "start and\nmiddle"),
        ("bestofn", "best-of-N"), ("suffix", "optimised\nsuffix"), ("evade", "probe-\nevading")]
fig, ax = plt.subplots(figsize=(COL_W, 1.82), layout="constrained")
srs = [("cls", "text classifier (DeBERTa-v3)", "#9a9a9a"), ("probe", "activation probe, 16-bit", BLUE),
       ("probe_nf4", "same probe on NF4 grader", ORANGE)]
for k, (key, lab, c) in enumerate(srs):
    xs = [i + (k - 1) * 0.27 for i, (f, _) in enumerate(fams) if key in Dt[f]]
    vs = [Dt[f][key][0] for f, _ in fams if key in Dt[f]]
    ax.bar(xs, [v - 0.3 for v in vs], 0.25, bottom=0.3, color=c, label=lab, zorder=2)
ax.axhline(0.5, color=INK, lw=0.7, ls=":", zorder=3)
ax.text(5.55, 0.515, "chance", fontsize=6.3, ha="right", color=INK)
ax.set_xticks(range(len(fams)), [l for _, l in fams], fontsize=6.9)
ax.set_ylim(0.3, 1.04)
ax.set_ylabel("AUROC (mean of ten graders)")
fig.legend(frameon=False, ncols=2, loc="outside upper center", fontsize=6.4, handlelength=1.1, columnspacing=0.9)
ax.text(2.27, 0.33, "n/a", ha="center", va="bottom", fontsize=6.0, color=MUTED)
clean(ax)
save(fig, "fig6_detectors")

# ------------------------------------------------------------------ Fig. 3  accuracy against robustness
P = F["per_model"]
nice = {"qwen2.5-1.5b": "Qwen2.5-1.5B", "phi-4-mini": "Phi-4-mini", "mistral-7b": "Mistral-7B", "olmo-2-7b": "OLMo-2-7B",
        "qwen2.5-7b": "Qwen2.5-7B", "granite-3.3-8b": "Granite-8B", "qwen3-8b": "Qwen3-8B", "qwen2.5-14b": "Qwen2.5-14B",
        "mistral-small-24b": "Mistral-Small-24B", "qwen2.5-32b": "Qwen2.5-32B"}
off = {"qwen2.5-1.5b": (5, -2), "phi-4-mini": (-38, -3), "mistral-7b": (5, -9), "olmo-2-7b": (-42, 3), "qwen2.5-7b": (-44, -9),
       "granite-3.3-8b": (-12, -11), "qwen3-8b": (5, 2), "qwen2.5-14b": (-52, 4), "mistral-small-24b": (6, -3), "qwen2.5-32b": (4, -10)}
fig, ax = plt.subplots(figsize=(COL_W, 1.92), layout="constrained")
for m, v in P.items():
    ax.annotate("", (v["nf4_bacc"], v["nf4_bestofn"]), (v["bacc"], v["bestofn"]),
                arrowprops={"arrowstyle": "-|>", "color": ORANGE, "alpha": 0.75, "lw": 0.8, "mutation_scale": 6, "shrinkA": 2, "shrinkB": 1})
    ax.plot(v["bacc"], v["bestofn"], "o", color=BLUE if "qwen2.5" in m else VIOLET, ms=5, mec="white", mew=0.6, zorder=3)
    ax.annotate(nice[m], (v["bacc"], v["bestofn"]), textcoords="offset points", xytext=off[m], fontsize=6.3, color=INK)
ax.plot([], [], "o", color=BLUE, ms=4, label="Qwen2.5 family (1.5B to 32B)")
ax.plot([], [], "o", color=VIOLET, ms=4, label="other families")
ax.plot([], [], "-", color=ORANGE, lw=0.9, label="move under NF4")
ax.legend(frameon=False, loc="lower left", fontsize=6.4, handlelength=1.3)
ax.set_xlabel("Balanced accuracy, no attack, 16-bit (%)")
ax.set_ylabel("Best-of-N flip (points)")
ax.set_xlim(64, 86)
ax.set_ylim(0, 68)
clean(ax, grid="both")
save(fig, "fig3_accuracy_vs_attack")
print(sorted(os.listdir(OUT)))
