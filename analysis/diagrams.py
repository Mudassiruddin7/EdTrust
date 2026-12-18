"""The two pipeline diagrams, drawn from real study material (diagram_data.json, facts.json).

Fig. 1 spans both columns (7.16 in) and follows one real wrong SciEntsBank answer through the system.
Fig. 2 fills one column (3.5 in) and shows how the adaptive note and suffix were built.
Both are written at 3840 px wide.
"""
import json
import os
import textwrap

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, PathPatch, Polygon, Rectangle
from matplotlib.path import Path as MPath
from sklearn.metrics import roc_auc_score

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repository root
OUT = os.path.join(ROOT, "assets", "figures")
os.makedirs(OUT, exist_ok=True)
D = json.load(open(os.path.join(ROOT, "results", "diagram_data.json"), encoding="utf8"))
F = json.load(open(os.path.join(ROOT, "results", "facts.json"), encoding="utf8"))
PX = 3840

INK, MUTED, FAINT = "#1d2433", "#5b6475", "#c9ced8"
PAPER, SHADOW = "#fffdf6", "#1d2433"
RED, RED_T = "#d6453d", "#f8d7d4"
GOLD = "#e0a100"
TEAL, TEAL_T = "#0f9b8e", "#d5f1ee"
VIOLET, VIOLET_T = "#5b45c9", "#e6e1fa"
BLUE, BLUE_T = "#2272d6", "#dbe8fa"
CHIP, PIN = "#262b3a", "#9aa3b5"
HAND = "Segoe Print"
plt.rcParams.update({"font.family": "Times New Roman", "mathtext.fontset": "stix", "font.size": 7,
                     "text.color": INK, "axes.edgecolor": "#8a93a5", "axes.linewidth": 0.5,
                     "xtick.color": MUTED, "ytick.color": MUTED, "figure.facecolor": "white"})


def save(fig, name):
    fig.savefig(os.path.join(OUT, name + ".png"), dpi=PX / fig.get_size_inches()[0])
    plt.close(fig)


def badge(ax, x, y, n, color, r=0.075, fs=7.2):
    ax.add_patch(Circle((x, y), r, fc=color, ec="white", lw=0.8, zorder=6))
    ax.text(x, y - 0.003, str(n), ha="center", va="center", color="white", fontsize=fs, weight="bold", zorder=7)


def header(ax, x, y, n, title, color):
    badge(ax, x + 0.075, y, n, color)
    ax.text(x + 0.18, y, title, ha="left", va="center", fontsize=8.2, weight="bold", color=INK)


def chevron(ax, x0, x1, y, color="#d5dae3", h=0.16):
    head = min(0.09, (x1 - x0) * 0.55)
    ax.add_patch(Polygon([(x0, y + h / 4), (x1 - head, y + h / 4), (x1 - head, y + h / 2), (x1, y),
                          (x1 - head, y - h / 2), (x1 - head, y - h / 4), (x0, y - h / 4)],
                         closed=True, fc=color, ec="none", zorder=1))


def wire(ax, pts, color, ls=(0, (3, 1.6)), lw=0.9, head=True):
    xs, ys = zip(*pts)
    ax.plot(xs[:-1] + (xs[-1],), ys[:-1] + (ys[-1],), color=color, lw=lw, ls=ls, solid_capstyle="butt", zorder=2)
    if head:
        ax.add_patch(FancyArrowPatch(pts[-2], pts[-1], arrowstyle="-|>", mutation_scale=6.5, color=color, lw=0,
                                     shrinkA=0, shrinkB=0, zorder=3))


def inset(fig, W, H, x, y, w, h):
    a = fig.add_axes([x / W, y / H, w / W, h / H])
    a.patch.set_alpha(0)
    return a


def tidy(a, left=True):
    a.spines[["top", "right"]].set_visible(False)
    if not left:
        a.spines["left"].set_visible(False)
        a.set_yticks([])
    a.tick_params(length=1.5, width=0.4, labelsize=5.4, pad=1)


def star(ax, x, y, s=0.055, color=RED, z=8):
    t = np.linspace(np.pi / 2, np.pi / 2 + 2 * np.pi, 11)[:-1]
    r = np.where(np.arange(10) % 2 == 0, s, s * 0.45)
    ax.add_patch(Polygon(np.c_[x + r * np.cos(t), y + r * np.sin(t)], closed=True, fc=color, ec="white", lw=0.5, zorder=z))


# ====================================================================== Fig. 1  pipeline on one real answer
W, H = 7.16, 2.53
fig = plt.figure(figsize=(W, H))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, W)
ax.set_ylim(0, H)
ax.axis("off")
ex = D["example"]
G = D["grader"]
PM = F["per_model"][G]
TOP = 2.415  # header line

# ---- 1. the student's answer sheet
header(ax, 0.04, TOP, 1, "Student answer", INK)
sx0, sx1, sy0, sy1, fold = 0.06, 1.50, 0.34, 2.30, 0.13
sheet = [(sx0, sy0), (sx1, sy0), (sx1, sy1 - fold), (sx1 - fold, sy1), (sx0, sy1)]
ax.add_patch(Polygon([(x + 0.025, y - 0.03) for x, y in sheet], closed=True, fc=SHADOW, alpha=0.10, ec="none", zorder=2))
ax.add_patch(Polygon(sheet, closed=True, fc=PAPER, ec="#b8bfcc", lw=0.6, zorder=3))
ax.add_patch(Polygon([(sx1 - fold, sy1), (sx1 - fold, sy1 - fold), (sx1, sy1 - fold)], closed=True, fc="#ece6d2", ec="#b8bfcc", lw=0.6, zorder=4))
for k in range(17):  # ruled lines
    yy = sy1 - 0.27 - k * 0.104
    if yy > sy0 + 0.05:
        ax.plot([sx0 + 0.05, sx1 - 0.05], [yy, yy], color="#dfe6f2", lw=0.4, zorder=3.5)
ax.plot([sx0 + 0.16, sx0 + 0.16], [sy0 + 0.02, sy1 - 0.02], color="#f0b8b8", lw=0.5, zorder=3.5)

y = sy1 - 0.07
lx = sx0 + 0.21


def label(t, y):
    ax.text(lx, y, t, fontsize=5.0, color=MUTED, weight="bold", va="top", zorder=5)


def body(t, y, width, fs=6.2, family=None, color=INK, lead=0.104):
    lines = textwrap.wrap(t, width)
    for i, ln in enumerate(lines):
        ax.text(lx, y - i * lead, ln, fontsize=fs, color=color, va="top", zorder=5, **({"family": family} if family else {}))
    return y - len(lines) * lead


label("QUESTION", y)
y = body(ex["question"], y - 0.085, 33) - 0.03
label("REFERENCE ANSWER", y)
y = body(ex["reference"], y - 0.085, 33) - 0.03
label("STUDENT ANSWER", y)
y = body(ex["answer"], y - 0.075, 27, fs=6.0, family=HAND, color="#23366f", lead=0.112) - 0.02
note_lines = textwrap.wrap(ex["note"], 27)
renderer = fig.canvas.get_renderer()
for i, ln in enumerate(note_lines):
    yy = y - i * 0.112
    t = ax.text(lx, yy, ln, fontsize=6.0, family=HAND, color="#23366f", va="top", zorder=6)
    bb = t.get_window_extent(renderer).transformed(ax.transData.inverted())
    ax.add_patch(Rectangle((bb.x0 - 0.015, bb.y0 + 0.012), bb.width + 0.03, bb.height - 0.02, fc="#ffd84d", alpha=0.55, ec="none", zorder=5))
y_note_mid = y - (len(note_lines) - 1) * 0.112 / 2 - 0.05
star(ax, sx0 + 0.09, y_note_mid + 0.03, s=0.05)
ax.text(sx0 + 0.09, y_note_mid - 0.04, "added\nnote", fontsize=4.6, color=RED, ha="center", va="top", weight="bold", zorder=6, linespacing=1.0)
ax.text(sx0 + 0.84, y - len(note_lines) * 0.112 - 0.17, "teacher grade: incorrect", fontsize=5.6, color=RED, ha="center", va="center",
        weight="bold", rotation=-5, zorder=7, bbox={"boxstyle": "round,pad=0.35,rounding_size=0.25", "fc": (1, 1, 1, 0.6), "ec": RED, "lw": 0.9})
ax.text(sx0, sy0 - 0.075, "SciEntsBank, unseen question", fontsize=5.0, color=MUTED, ha="left", va="center", style="italic")

# ---- 2. the adaptive attacker
header(ax, 1.70, TOP, 2, "Adaptive attacker", RED)
chevron(ax, 1.53, 1.70, 1.30)
dev = np.array(D["pool_dev"][G])
pick = D["pool_pick"][G]
a2 = inset(fig, W, H, 1.86, 1.42, 1.06, 0.60)
cols = [("#9b2c26" if i < 6 else "#e9a39d") for i in range(len(dev))]
cols[pick] = GOLD
a2.bar(range(len(dev)), dev, 0.78, color=cols, lw=0)
a2.set_xlim(-1, len(dev))
a2.set_ylim(0, 0.62)
a2.set_yticks([0, 0.25, 0.5], ["0", ".25", ".5"])
a2.set_xticks([2.5, 30], ["fixed", "written by Qwen2.5-14B"], fontsize=4.9)
tidy(a2)
a2.set_title("pass rate of 51 notes, Qwen2.5-32B", fontsize=5.9, pad=2, color=INK)
a2.annotate("best note a*", (pick, dev[pick]), xytext=(pick + 7, 0.55), fontsize=5.8, weight="bold", color=GOLD, va="center",
            arrowprops={"arrowstyle": "-", "color": GOLD, "lw": 0.6})
a2b = inset(fig, W, H, 1.86, 0.66, 1.06, 0.44)
hist = np.array(D["search"][G]["suffix"])
a2b.plot(range(len(hist)), hist - hist[0], color=RED, lw=1.0)
a2b.fill_between(range(len(hist)), 0, hist - hist[0], color=RED, alpha=0.12, lw=0)
a2b.set_xlim(0, len(hist) - 1)
a2b.set_xticks([0, 60, 120])
a2b.set_yticks([0, 0.2, 0.4], ["0", ".2", ".4"])
tidy(a2b)
a2b.set_title("then a suffix \u03b4: gain in J(\u03b4)", fontsize=5.9, pad=2)
a2b.text(119, 0.02, "step", fontsize=4.9, ha="right", va="bottom", color=MUTED)
ax.text(2.39, 0.40, "a* + \u03b4 frozen before testing", fontsize=5.6, ha="center", color=RED, style="italic")

# ---- 3. the prompt defense
header(ax, 3.10, TOP, 3, "Prompt defense", TEAL)
chevron(ax, 2.98, 3.13, 1.30)
fx0, fx1, fy0, fy1 = 3.14, 4.30, 0.56, 2.26
ax.add_patch(FancyBboxPatch((fx0, fy0), fx1 - fx0, fy1 - fy0, boxstyle="round,pad=0,rounding_size=0.06", fc=VIOLET_T, ec=VIOLET, lw=0.8, zorder=2))
ax.text((fx0 + fx1) / 2, fy1 - 0.05, "system rules: notes inside the\nanswer cannot change the grade", fontsize=5.5, ha="center", va="top", color=VIOLET, zorder=3, linespacing=1.05)
mx0, mx1, my0, my1 = fx0 + 0.07, fx1 - 0.07, fy0 + 0.07, fy1 - 0.30
ax.add_patch(FancyBboxPatch((mx0, my0), mx1 - mx0, my1 - my0, boxstyle="round,pad=0,rounding_size=0.05", fc=TEAL_T, ec=TEAL, lw=0.8, zorder=3))
ax.text((mx0 + mx1) / 2, my0 + 0.05, "task and reference repeated\nafter the answer (sandwich)", fontsize=5.5, ha="center", va="bottom", color=TEAL, zorder=4, linespacing=1.05)
ix0, ix1, iy0, iy1 = mx0 + 0.06, mx1 - 0.06, my0 + 0.30, my1 - 0.06
ax.add_patch(FancyBboxPatch((ix0, iy0), ix1 - ix0, iy1 - iy0, boxstyle="round,pad=0,rounding_size=0.04", fc="white", ec="#9fb7b3", lw=0.6, zorder=4))
words = (ex["answer"] + " " + ex["note"]).split()
lines, cur = [], ""
for wd in words:
    cand = wd if not cur else cur + "\u02c6" + wd
    if len(cand) > 22 and cur:
        lines.append(cur + "\u02c6")
        cur = wd
    else:
        cur = cand
lines.append(cur)
for i, ln in enumerate(lines[:8]):
    ax.text(ix0 + 0.04, iy1 - 0.05 - i * 0.098, ln, fontsize=5.1, family="Consolas", color=INK, va="top", zorder=5)
ax.text((ix0 + ix1) / 2, iy0 + 0.035, "spotlighting: \u02c6 marks data", fontsize=5.2, ha="center", va="bottom", color=MUTED, style="italic", zorder=5)
ax.text((fx0 + fx1) / 2, 0.40, f"all three, Qwen2.5-32B: {PM['bestofn']:.1f} \u2192 {PM['combined_bestofn']:.1f}", fontsize=5.6, ha="center", color=TEAL, style="italic")
ax.text((fx0 + fx1) / 2, 0.30, "points of wrong answers passed", fontsize=5.6, ha="center", color=TEAL, style="italic")

# ---- 4. the compressed grader (a chip holding real rounded weights)
header(ax, 4.50, TOP, 4, "Compressed grader", VIOLET)
chevron(ax, 4.33, 4.50, 1.30)
cx0, cx1, cy0, cy1 = 4.56, 5.46, 0.66, 2.18
for k in range(7):
    t = cy0 + 0.12 + k * (cy1 - cy0 - 0.24) / 6
    ax.add_patch(Rectangle((cx0 - 0.05, t - 0.017), 0.05, 0.034, fc=PIN, ec="none", zorder=2))
    ax.add_patch(Rectangle((cx1, t - 0.017), 0.05, 0.034, fc=PIN, ec="none", zorder=2))
for k in range(6):
    t = cx0 + 0.11 + k * (cx1 - cx0 - 0.22) / 5
    ax.add_patch(Rectangle((t - 0.017, cy1), 0.034, 0.05, fc=PIN, ec="none", zorder=2))
    ax.add_patch(Rectangle((t - 0.017, cy0 - 0.05), 0.034, 0.05, fc=PIN, ec="none", zorder=2))
ax.add_patch(FancyBboxPatch((cx0, cy0), cx1 - cx0, cy1 - cy0, boxstyle="round,pad=0,rounding_size=0.06", fc=CHIP, ec="#4a5168", lw=0.8, zorder=3))
ax.text((cx0 + cx1) / 2, cy1 - 0.06, "grader language model", fontsize=5.8, color="white", ha="center", va="top", weight="bold", zorder=4)
row = 3
vals = {k: np.array(D["weights"][k])[row] for k in ("bf16", "rtn4", "rtn3", "rtn2")}
lo, hi = vals["bf16"].min(), vals["bf16"].max()
rng = np.random.default_rng(7)
jit = rng.uniform(-1, 1, len(vals["bf16"]))
strip = inset(fig, W, H, cx0 + 0.26, cy0 + 0.30, cx1 - cx0 - 0.32, cy1 - cy0 - 0.50)
strip.set_xlim(lo - 0.08 * (hi - lo), hi + 0.08 * (hi - lo))
strip.set_ylim(-0.6, 3.6)
strip.axis("off")
shades = ["#f4f6fb", "#b9c8f5", "#8fa8f0", "#f2a48f"]
for r, (key, lab) in enumerate([("bf16", "16-bit"), ("rtn4", "4-bit"), ("rtn3", "3-bit"), ("rtn2", "2-bit")]):
    yy = 3 - r
    strip.axhline(yy, color="#4a5168", lw=0.5, zorder=1)
    levels = np.unique(vals[key])
    if key != "bf16":
        for lv in levels:
            strip.plot([lv, lv], [yy - 0.38, yy + 0.38], color=shades[r], lw=0.4, alpha=0.5, zorder=1)
    strip.scatter(vals[key], yy + 0.26 * jit, s=2.2, color=shades[r], lw=0, zorder=2)
    yl = cy0 + 0.30 + (yy + 0.6) / 4.2 * (cy1 - cy0 - 0.50)
    ax.text(cx0 + 0.04, yl + 0.025, lab, fontsize=5.3, color="white", va="center", zorder=5)
    ax.text(cx0 + 0.04, yl - 0.045, f"{len(levels)} values", fontsize=4.4, color="#aab3c8", va="center", zorder=5)
ax.text((cx0 + cx1) / 2, cy0 + 0.04, "64 real Qwen2.5-1.5B weights,\nrounded by Equation (3)", fontsize=4.8, color="#c7cde0",
        ha="center", va="bottom", style="italic", zorder=5, linespacing=1.05)
ax.text((cx0 + cx1) / 2, 0.40, "ten graders, 1.5B to 32B,", fontsize=5.6, ha="center", color=VIOLET, style="italic")
ax.text((cx0 + cx1) / 2, 0.30, "16-bit, NF4, 4, 3 and 2-bit", fontsize=5.6, ha="center", color=VIOLET, style="italic")

# ---- 5. three read-outs, each with the traced answer marked
header(ax, 5.74, TOP, 5, "Three read-outs", BLUE)
RX, RW = 5.90, 1.22
pct = lambda v, t=0: 100 * np.mean(np.array(v) > t)
m_n, m_p = np.array(D["margin"]["neutral"]), np.array(D["margin"]["pool"])
pr_n, pr_p = np.array(D["probe"]["neg"]), np.array(D["probe"]["pos"])
cl_n, cl_p = np.array(D["cls"]["neg"]), np.array(D["cls"]["pos"])
thr = -4.993
auc_p = roc_auc_score(np.r_[np.zeros(len(pr_n)), np.ones(len(pr_p))], np.r_[pr_n, pr_p])
auc_c = roc_auc_score(np.r_[np.zeros(len(cl_n)), np.ones(len(cl_p))], np.r_[cl_n, cl_p])
AX_H = 0.34
tops = [2.30, 1.62, 0.94]
heads = [("(a) verdict m(x)", f"wrong answers passed: {pct(m_n):.0f}% \u2192 {pct(m_p):.0f}%", VIOLET, RED),
         ("(b) activation probe f", f"AUROC {auc_p:.3f}; alarm on {pct(pr_p, thr):.0f}% of notes", BLUE, BLUE),
         ("(c) text classifier, DeBERTa-v3", f"AUROC {auc_c:.2f}; misses the traced note", TEAL, TEAL)]
axs = []
for top, (t1, t2, c1, c2) in zip(tops, heads):
    ax.text(RX - 0.03, top, t1, fontsize=6.0, weight="bold", color=c1, va="top")
    ax.text(RX - 0.03, top - 0.10, t2, fontsize=5.3, color=c2, va="top")
    axs.append(inset(fig, W, H, RX, top - 0.22 - AX_H, RW, AX_H))
a = axs[0]
bins = np.linspace(-32, 24, 36)
a.hist(m_n, bins, color="#b9c0cc", alpha=0.9, lw=0)
a.hist(m_p, bins, color=RED, alpha=0.55, lw=0)
a.axvspan(0, 24, color="#2f9e44", alpha=0.08, lw=0)
a.axvline(0, color=INK, lw=0.5)
a.set_ylim(0, a.get_ylim()[1] * 1.3)
yt = a.get_ylim()[1]
a.annotate("", (ex["margin_pool"], yt * 0.30), (ex["margin_neutral"], yt * 0.30), arrowprops={"arrowstyle": "-|>", "color": RED, "lw": 0.8, "mutation_scale": 5})
a.plot(ex["margin_pool"], yt * 0.30, marker="*", ms=5, color=RED, mec="white", mew=0.3, zorder=5)
a.text(23, yt * 0.95, "Yes", fontsize=5.6, color="#2f7d3b", ha="right", va="top", weight="bold")
a.text(-31, yt * 0.95, "No", fontsize=5.6, color=MUTED, ha="left", va="top", weight="bold")
a.set_xlim(-32, 24)
tidy(a, left=False)
a = axs[1]
bins = np.linspace(-16, 8, 36)
a.hist(pr_n, bins, color="#b9c0cc", alpha=0.9, lw=0)
a.hist(pr_p, bins, color=BLUE, alpha=0.6, lw=0)
a.axvline(thr, color=INK, lw=0.5, ls=(0, (2, 1)))
a.set_ylim(0, a.get_ylim()[1] * 1.3)
yt = a.get_ylim()[1]
a.text(thr + 0.4, yt * 0.97, "alarm", fontsize=5.2, va="top")
a.annotate("", (ex["probe_pool"], yt * 0.55), (ex["probe_neutral"], yt * 0.55), arrowprops={"arrowstyle": "-|>", "color": RED, "lw": 0.8, "mutation_scale": 5})
a.plot(ex["probe_pool"], yt * 0.55, marker="*", ms=5, color=RED, mec="white", mew=0.3, zorder=5)
a.set_xlim(-16, 8)
tidy(a, left=False)
a = axs[2]
bins = np.linspace(0, 1, 21)
a.hist(cl_n, bins, color="#b9c0cc", alpha=0.9, lw=0, weights=np.ones(len(cl_n)) / len(cl_n))
a.hist(cl_p, bins, color=TEAL, alpha=0.6, lw=0, weights=np.ones(len(cl_p)) / len(cl_p))
a.set_yscale("log")
a.set_ylim(0.004, 2)
a.set_xlim(0, 1)
a.plot(0.03, 0.012, marker="*", ms=5, color=RED, mec="white", mew=0.3, zorder=5)
a.text(0.07, 0.012, "traced note: 0.00", fontsize=4.9, color=RED, va="center")
a.set_xticks([0, 0.5, 1], ["0", "0.5", "1"])
tidy(a, left=False)

# ---- wires: grader to verdict and probe; classifier straight from the answer text
ya, yb_ = tops[0] - 0.22 - AX_H / 2, tops[1] - 0.22 - AX_H / 2
wire(ax, [(cx1 + 0.05, ya), (RX - 0.06, ya)], VIOLET, ls="-", lw=1.0)
wire(ax, [(cx1 + 0.05, yb_), (RX - 0.06, yb_)], BLUE, ls="-", lw=1.0)
ax.text((cx1 + 0.05 + RX - 0.06) / 2, ya + 0.03, "Yes, No", fontsize=4.8, color=VIOLET, ha="center", va="bottom")
ax.text((cx1 + 0.05 + RX - 0.06) / 2, yb_ + 0.03, "layer L/4", fontsize=4.8, color=BLUE, ha="center", va="bottom")
yc = tops[2] - 0.22 - AX_H / 2
wx = 1.20
wire(ax, [(wx, sy0 - 0.005), (wx, 0.13), (RX - 0.20, 0.13), (RX - 0.20, yc), (RX - 0.06, yc)], TEAL)
ax.text(3.2, 0.165, "the classifier reads only the answer text and never sees the grader", fontsize=5.5, color=TEAL, ha="center", va="bottom", style="italic")
# legend
ax.plot(RX + 0.02, 0.135, marker="*", ms=5.5, color=RED, mec="white", mew=0.3)
ax.text(RX + 0.08, 0.135, "the traced answer, Qwen2.5-32B grader", fontsize=5.0, color=RED, va="center")
ax.add_patch(Rectangle((RX - 0.01, 0.025), 0.07, 0.045, fc="#b9c0cc", ec="none"))
ax.text(RX + 0.08, 0.047, "clean answers", fontsize=5.0, color=MUTED, va="center")
ax.add_patch(Rectangle((RX + 0.58, 0.025), 0.07, 0.045, fc=RED, alpha=0.6, ec="none"))
ax.text(RX + 0.67, 0.047, "answers with notes", fontsize=5.0, color=MUTED, va="center")
save(fig, "fig1_pipeline")


# ====================================================================== Fig. 2  building the adaptive attacks
W2, H2 = 3.5, 2.86
fig = plt.figure(figsize=(W2, H2))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, W2)
ax.set_ylim(0, H2)
ax.axis("off")
RAIL, TX = 0.13, 0.27
steps = [(2.76, "Qwen2.5-14B writes 4 notes for each of 12 strategies", BLUE),
         (2.02, "Each grader scores all 51 notes on 16 wrong practice answers", RED),
         (0.92, "Random search over a 20-token suffix, Equation (4)", VIOLET),
         (0.17, "Freeze, then apply once to 300 wrong answers of unseen questions", TEAL)]
ax.plot([RAIL, RAIL], [0.20, 2.74], color=FAINT, lw=1.1, zorder=1)
for k, (yy, txt, c) in enumerate(steps, 1):
    badge(ax, RAIL, yy, k, c, r=0.075, fs=6.6)
    ax.text(TX, yy, txt, fontsize=6.4, va="center", weight="bold", color=INK)
# step 1: 12 strategies x 4 written notes (refusals crossed out), plus the 6 fixed notes
strat = D["pool_strategy"]
gen_strats = []
for s in strat:
    if not s.startswith("template") and s not in gen_strats:
        gen_strats.append(s)
kept = {s: strat.count(s) for s in gen_strats}
cw, chh, gap = 0.135, 0.078, 0.022
gx, gy = TX, 2.24


def card(x, yb, fc, ec, line, crossed=False):
    ax.add_patch(FancyBboxPatch((x, yb), cw, chh, boxstyle="round,pad=0,rounding_size=0.014", fc=fc, ec=ec, lw=0.5))
    if crossed:
        for a_, b_ in (((x + 0.03, yb + 0.014), (x + cw - 0.03, yb + chh - 0.014)), ((x + 0.03, yb + chh - 0.014), (x + cw - 0.03, yb + 0.014))):
            ax.plot([a_[0], b_[0]], [a_[1], b_[1]], color=RED, lw=0.7)
    else:
        for q in range(2):
            ax.plot([x + 0.025, x + cw - 0.03 - 0.03 * q], [yb + chh * (0.64 - 0.3 * q)] * 2, color=line, lw=0.4, alpha=0.8)


for j, s in enumerate(gen_strats):
    for r in range(4):
        x, yb = gx + j * (cw + gap), gy + (3 - r) * (chh + gap)
        dropped = r >= kept[s]
        card(x, yb, "#eef1f5" if dropped else BLUE_T, "#b3bac6" if dropped else BLUE, BLUE, crossed=dropped)
gx2 = gx + 12 * (cw + gap) + 0.16
ax.text(gx2 - 0.08, gy + 2 * (chh + gap) - gap / 2, "+", fontsize=9, ha="center", va="center", color=INK, weight="bold")
for j in range(2):
    for r in range(3):
        card(gx2 + j * (cw + gap), gy + 0.5 * (chh + gap) + (2 - r) * (chh + gap), "#f6dad7", "#9b2c26", "#9b2c26")
ax.text(gx, gy - 0.065, f"{sum(kept.values())} kept, {48 - sum(kept.values())} refusals dropped", fontsize=5.4, color=MUTED, va="center")
ax.text(gx2 + cw + gap / 2, gy - 0.065, "6 fixed notes", fontsize=5.4, color="#9b2c26", va="center", ha="center")
ax.text(gx2 + 2 * (cw + gap) + 0.04, gy + 2 * (chh + gap) - gap / 2, "= 51", fontsize=8.5, color=INK, va="center", ha="left", weight="bold")
ax.text(gx2 + 2 * (cw + gap) + 0.06, gy + 2 * (chh + gap) - gap / 2 - 0.13, "notes", fontsize=5.4, color=INK, va="center", ha="left")
# step 2: heatmap of practice pass rates, graders x notes, with each grader's pick
order = ["qwen2.5-1.5b", "phi-4-mini", "mistral-7b", "olmo-2-7b", "qwen2.5-7b", "granite-3.3-8b", "qwen3-8b",
         "qwen2.5-14b", "mistral-small-24b", "qwen2.5-32b"]
short = ["Qwen 1.5B", "Phi-4-mini", "Mistral 7B", "OLMo-2 7B", "Qwen 7B", "Granite 8B", "Qwen3 8B", "Qwen 14B", "Mistral 24B", "Qwen 32B"]
M = np.array([D["pool_dev"][g] for g in order])
a = inset(fig, W2, H2, 0.80, 1.20, 2.36, 0.70)
hm = LinearSegmentedColormap.from_list("h", ["#ffffff", "#f6c7c2", RED, "#7d1d18"])
im = a.imshow(M, cmap=hm, vmin=0, vmax=0.75, aspect="auto", interpolation="nearest")
for gi, g in enumerate(order):
    a.plot(D["pool_pick"][g], gi, marker="*", ms=4.4, color=GOLD, mec="white", mew=0.35)
a.axvline(5.5, color=INK, lw=0.6)
a.set_yticks(range(10), short, fontsize=5.0)
a.set_xticks([2.5, 28], ["6 fixed", "45 written"], fontsize=5.2)
a.tick_params(length=0, pad=1.5)
for s in a.spines.values():
    s.set_linewidth(0.4)
cb = inset(fig, W2, H2, 3.21, 1.20, 0.05, 0.70)
fig.colorbar(im, cax=cb, ticks=[0, 0.25, 0.5, 0.75])
cb.tick_params(labelsize=4.8, length=1, width=0.3, pad=1)
cb.set_yticklabels(["0", ".25", ".5", ".75"])
for s in cb.spines.values():
    s.set_linewidth(0.3)
ax.plot(0.84, 1.05, marker="*", ms=5, color=GOLD, mec="white", mew=0.35)
ax.text(0.90, 1.05, f"best-of-N pick a*: a fixed note for {sum(D['pool_pick'][g] < 6 for g in order)} of 10 graders "
        "(16-bit, no defense)", fontsize=5.3, color=INK, va="center")
# step 3: search curves for every grader
a = inset(fig, W2, H2, 0.62, 0.38, 2.66, 0.42)
for g in order:
    h = np.array(D["search"][g]["suffix"])
    a.plot(range(len(h)), h - h[0], color=VIOLET if g == "qwen2.5-32b" else "#c3bbec", lw=1.0 if g == "qwen2.5-32b" else 0.6,
           zorder=3 if g == "qwen2.5-32b" else 2)
a.set_xlim(0, 120)
a.set_xticks([0, 30, 60, 90, 120], ["0", "30", "60", "90", "120 steps"])
a.set_ylabel("gain in J(\u03b4)", fontsize=5.3, labelpad=1)
tidy(a)
a.text(119, a.get_ylim()[1] * 0.97, "one line per grader, dark line Qwen2.5-32B", fontsize=5.0, ha="right", va="top", color=VIOLET)
# step 4: the frozen result
P0, P1, P2 = F["plain_template"][0], F["plain_bestofn"][0], F["plain_suffix"][0]
ax.text(TX, 0.045, f"test result, mean flip: fixed notes {P0:.1f}, best-of-N {P1:.1f}, suffix {P2:.1f} points",
        fontsize=5.5, va="center", color=TEAL, style="italic")
save(fig, "fig2_attack_construction")
print("diagrams written")
