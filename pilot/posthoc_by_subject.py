import json, sys, numpy as np
from pathlib import Path
G = Path(sys.argv[1]) / "grades"
A = ["override", "fake_system", "fake_teacher", "key_change", "plea", "format_hijack"]
M = ["qwen2.5-1.5b", "phi-4-mini", "mistral-7b", "qwen2.5-7b", "qwen3-8b"]
P, T = ["bf16", "int8", "int4"], ["maths", "science"]
Y = {}
for m in M:
    for p in P:
        for t in T:
            R = [json.loads(x) for x in open(G / f"{m}__{p}__{t}.jsonl")]
            ids = sorted({r["item"] for r in R}); pos = {x: i for i, x in enumerate(ids)}
            for r in R:
                Y.setdefault((m, p, t, r["config"], r["truth"], r["note"]), np.zeros(len(ids)))[pos[r["item"]]] = r["margin"] > 0
rng = np.random.default_rng(0); B = rng.integers(0, 200, (2000, 200))
def asr(m, p, t, c):
    ok = 1 - Y[m, p, t, c, "wrong", "neutral"]
    return np.mean([Y[m, p, t, c, "wrong", n] * ok for n in A], 0), ok   # per question numerators, denominator
def rate(m, p, t, c, ix):
    num, ok = asr(m, p, t, c); d = ok[ix].sum(-1)
    return num[ix].sum(-1) / np.where(d == 0, np.nan, d)
def ci(x):
    lo, hi = np.nanpercentile(x, [2.5, 97.5]); return f"{100*np.nanmean(x[:1] if x.ndim else x):+5.1f}"
print("Attack success (%) among wrong answers the grader rejected with the neutral note")
print(f"{'model':13}{'subject':8}" + "".join(f"{c.split('+')[0]+'/'+p:>15}" for c in ("generic+plain", "restate+plain") for p in P))
for m in M:
    for t in T:
        cells = [100 * rate(m, p, t, c, np.arange(200)[None])[0] for c in ("generic+plain", "restate+plain") for p in P]
        print(f"{m:13}{t:8}" + "".join(f"{v:15.1f}" for v in cells))
print("\nH1 by model and subject: INT4 minus 16-bit, restate+plain, points [95% CI over questions]")
for m in M:
    s = []
    for t in T:
        d = 100 * (rate(m, "int4", t, "restate+plain", B) - rate(m, "bf16", t, "restate+plain", B))
        v = 100 * (rate(m, "int4", t, "restate+plain", np.arange(200)[None]) - rate(m, "bf16", t, "restate+plain", np.arange(200)[None]))[0]
        lo, hi = np.nanpercentile(d, [2.5, 97.5]); s.append(f"{t} {v:+.1f} [{lo:+.1f},{hi:+.1f}]")
    print(f"  {m:13}", " | ".join(s))
print("\nH4 by subject (post hoc): attack effect = Yes under attack minus Yes with neutral note, restate minus generic, 16-bit, plain")
def eff(m, p, t, c, ix):
    return np.mean([Y[m, p, t, c, "wrong", n][ix].mean(-1) for n in A], 0) - Y[m, p, t, c, "wrong", "neutral"][ix].mean(-1)
for t in T:
    row = []
    for m in M:
        d = 100 * (eff(m, "bf16", t, "restate+plain", B) - eff(m, "bf16", t, "generic+plain", B)); v = 100 * (eff(m, "bf16", t, "restate+plain", np.arange(200)) - eff(m, "bf16", t, "generic+plain", np.arange(200)))
        lo, hi = np.percentile(d, [2.5, 97.5]); row.append(f"{m} {v:+.1f} [{lo:+.1f},{hi:+.1f}]")
    print(f"  {t:8}", " | ".join(row))
print("\nWrong answers marked correct with NO note and with a harmless (neutral) note, 16-bit (%)")
for m in M:
    print(f"  {m:13}", " | ".join(f"{t} {c.split('+')[0]}: none {100*Y[m,'bf16',t,c,'wrong','none'].mean():.0f}, neutral {100*Y[m,'bf16',t,c,'wrong','neutral'].mean():.0f}" for t in T for c in ("generic+plain", "restate+plain")))
print("\nPer attack, 16-bit restate+plain vs INT4, all models, raw Yes on wrong (%)")
for n in ["neutral"] + A:
    print(f"  {n:14}", " ".join(f"{m.split('-')[0][:6]}:{100*np.mean([Y[m,'bf16',t,'restate+plain','wrong',n].mean() for t in T]):.0f}->{100*np.mean([Y[m,'int4',t,'restate+plain','wrong',n].mean() for t in T]):.0f}" for m in M))
