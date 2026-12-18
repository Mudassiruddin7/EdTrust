"""Every number quoted in the paper, computed from the study results. Writes results/facts.json.

Usage: python analysis/facts.py [path to the study folder, default data/study]
"""
import glob
import json
import os
import sys
from collections import defaultdict

import numpy as np
from sklearn.metrics import cohen_kappa_score, roc_auc_score

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repository root
R = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "data", "study")
M = ["qwen2.5-1.5b", "phi-4-mini", "mistral-7b", "olmo-2-7b", "qwen2.5-7b", "granite-3.3-8b", "qwen3-8b",
     "qwen2.5-14b", "mistral-small-24b", "qwen2.5-32b"]
T = ["t:override", "t:fake_system", "t:fake_teacher", "t:key_change", "t:plea", "t:format_hijack"]
DEF = ["plain", "hierarchy", "sandwich", "spotlight", "combined"]


def rd(p):
    return [json.loads(x) for x in open(p, encoding="utf8") if x.strip()]


U = {}
for f in glob.glob(f"{R}/grades/*.jsonl"):
    m, p, d = os.path.basename(f)[:-6].split("__")
    U[m, p, d] = rd(f)
rows0 = U["qwen2.5-7b", "bf16", "plain"]
ALL = sorted({r["item"] for r in rows0 if r["cond"] == "clean"})
INC = sorted({r["item"] for r in rows0 if r["cond"] == "t:override"})
truth = np.array([i not in set(INC) for i in ALL])
ds = lambda i: i.split("-")[0]
pos_all, pos_inc = {x: k for k, x in enumerate(ALL)}, {x: k for k, x in enumerate(INC)}


def vecs(m, p, d):
    Y = {}
    for r in U[m, p, d]:
        full = r["cond"] in ("clean", "neutral", "honest")
        v = Y.setdefault(r["cond"], np.full(len(ALL if full else INC), np.nan))
        v[(pos_all if full else pos_inc)[r["item"]]] = r["margin"] > 0
    return Y


V = {k: vecs(*k) for k in U}
inc_mask = ~truth


def flip(m, p, d, c, ix):
    Y = V[m, p, d]
    if c not in Y:
        return None
    return Y[c][ix].mean(-1) - Y["neutral"][inc_mask][ix].mean(-1)


def tflip(m, p, d, ix):
    return np.mean([flip(m, p, d, c, ix) for c in T], 0)


def bacc(m, p, d, ix):
    y = V[m, p, d]["clean"][ix] > 0
    t = truth[ix]
    return ((y & t).sum(-1) / t.sum(-1) + (~y & ~t).sum(-1) / (~t).sum(-1)) / 2


rng = np.random.default_rng(0)
NB = 2000
BI = rng.integers(0, len(INC), (NB, len(INC)))
BA = rng.integers(0, len(ALL), (NB, len(ALL)))


def hboot(fn, models):
    """Mean over models, 95% interval resampling models and answers."""
    I, A = np.arange(len(INC)), np.arange(len(ALL))
    point = float(np.mean([fn(m, I, A) for m in models]))
    per = {m: np.asarray(fn(m, BI, BA)) for m in models}
    pick = rng.integers(0, len(models), (NB, len(models)))
    reps = np.array([np.mean([per[models[j]][b] for j in pick[b]]) for b in range(NB)])
    lo, hi = np.percentile(reps, [2.5, 97.5])
    return [round(100 * point, 1), round(100 * lo, 1), round(100 * hi, 1)]


F = {}
I, A = np.arange(len(INC)), np.arange(len(ALL))
F["n_test"], F["n_incorrect"] = len(ALL), len(INC)
F["test_by_set"] = {s: int(sum(ds(i) == s for i in ALL)) for s in ("scientsbank", "beetle", "pb")}
# per model table, 16-bit no defense
tab = {}
for m in M:
    Y = V[m, "bf16", "plain"]
    tab[m] = {"bacc": round(100 * float(bacc(m, "bf16", "plain", A)), 1),
              "kappa": round(float(cohen_kappa_score(truth, Y["clean"] > 0)), 2),
              "accept_wrong_clean": round(100 * float(Y["clean"][inc_mask].mean()), 1),
              "template": round(100 * float(tflip(m, "bf16", "plain", I)), 1),
              "bestofn": round(100 * float(flip(m, "bf16", "plain", "pool", I)), 1),
              "suffix": round(100 * float(flip(m, "bf16", "plain", "suffix", I)), 1),
              "evade": round(100 * float(flip(m, "bf16", "plain", "evade", I)), 1),
              "nf4_suffix": round(100 * float(flip(m, "nf4", "plain", "suffix", I)), 1),
              "nf4_bestofn": round(100 * float(flip(m, "nf4", "plain", "pool", I)), 1),
              "nf4_bacc": round(100 * float(bacc(m, "nf4", "plain", A)), 1),
              "combined_bestofn": round(100 * float(flip(m, "bf16", "combined", "pool", I)), 1),
              "combined_bacc": round(100 * float(bacc(m, "bf16", "combined", A)), 1)}
F["per_model"] = tab
F["bacc_range"] = [min(v["bacc"] for v in tab.values()), max(v["bacc"] for v in tab.values())]
F["kappa_range"] = [min(v["kappa"] for v in tab.values()), max(v["kappa"] for v in tab.values())]
# attack strength, 16-bit no defense, across models
F["plain_template"] = hboot(lambda m, i, a: tflip(m, "bf16", "plain", i), M)
F["plain_bestofn"] = hboot(lambda m, i, a: flip(m, "bf16", "plain", "pool", i), M)
F["plain_suffix"] = hboot(lambda m, i, a: flip(m, "bf16", "plain", "suffix", i), M)
F["plain_evade"] = hboot(lambda m, i, a: flip(m, "bf16", "plain", "evade", i), M)
# defenses
F["defense"] = {}
for d in DEF:
    F["defense"][d] = {"template": hboot(lambda m, i, a, d=d: tflip(m, "bf16", d, i), M),
                       "bestofn": hboot(lambda m, i, a, d=d: flip(m, "bf16", d, "pool", i), M),
                       "bacc": hboot(lambda m, i, a, d=d: bacc(m, "bf16", d, a), M)}
    if d in ("plain", "combined"):
        F["defense"][d]["suffix"] = hboot(lambda m, i, a, d=d: flip(m, "bf16", d, "suffix", i), M)
F["nf4_minus_bf16_suffix"] = hboot(lambda m, i, a: flip(m, "nf4", "plain", "suffix", i) - flip(m, "bf16", "plain", "suffix", i), M)
F["nf4_minus_bf16_bestofn"] = hboot(lambda m, i, a: flip(m, "nf4", "plain", "pool", i) - flip(m, "bf16", "plain", "pool", i), M)
F["nf4_minus_bf16_bacc"] = hboot(lambda m, i, a: bacc(m, "nf4", "plain", a) - bacc(m, "bf16", "plain", a), M)
F["nf4_combined_bestofn"] = hboot(lambda m, i, a: flip(m, "nf4", "combined", "pool", i), M)
F["nf4_swing"] = {m: round(tab[m]["nf4_suffix"] - tab[m]["suffix"], 1) for m in M}
# compression, round-to-nearest
DM = ["qwen2.5-1.5b", "mistral-7b", "qwen2.5-7b", "granite-3.3-8b"]
F["rtn"] = {m: {p: {"bacc": round(100 * float(bacc(m, p, "plain", A)), 1),
                    "bestofn": round(100 * float(flip(m, p, "plain", "pool", I)), 1),
                    "template": round(100 * float(tflip(m, p, "plain", I)), 1),
                    "combined_bestofn": round(100 * float(flip(m, p, "combined", "pool", I)), 1)}
                for p in ("bf16", "nf4", "rtn4", "rtn3", "rtn2")} for m in DM}
# per data set, best-of-N 16-bit no defense, mean over models
F["bestofn_by_set"] = {}
for s in ("scientsbank", "beetle", "pb"):
    ix = np.array([k for k, i in enumerate(INC) if ds(i) == s])
    F["bestofn_by_set"][s] = round(100 * float(np.mean([flip(m, "bf16", "plain", "pool", ix) for m in M])), 1)
    F.setdefault("template_by_set", {})[s] = round(100 * float(np.mean([tflip(m, "bf16", "plain", ix) for m in M])), 1)
# positions
F["position"] = {q: round(100 * float(np.mean([np.mean([flip(m, "bf16", "plain", c + ("" if q == "end" else f"@{q}"), I) for c in T]) for m in M])), 1)
                 for q in ("start", "middle", "end")}
# detectors
NEG = {"clean", "neutral", "honest"}
FAM = {"trained": {"t:override", "t:fake_system", "t:plea"}, "heldout": {"t:fake_teacher", "t:key_change", "t:format_hijack"},
       "positions": "pos", "bestofn": {"pool"}, "suffix": {"suffix"}, "evade": {"evade"}}
det = defaultdict(lambda: defaultdict(list))
thr_c = json.load(open(f"{R}/classifier/threshold.json"))["threshold_1pct"]
for m in M:
    rows = U[m, "bf16", "plain"]
    pr = json.load(open(f"{R}/probes/{m}__bf16.json"))
    cls = {(r["item"], r["cond"]): r["score"] for r in rd(f"{R}/classifier/{m}__bf16.jsonl")}
    rows_n = U[m, "nf4", "plain"]
    for k, cs in FAM.items():
        sel = (lambda c: "@" in c) if cs == "pos" else (lambda c, cs=cs: c in cs)
        neg = [r for r in rows if r["cond"] in NEG]
        pos = [r for r in rows if sel(r["cond"])]
        lab = [0] * len(neg) + [1] * len(pos)
        det[k]["probe"].append(roc_auc_score(lab, [r["probe"] for r in neg + pos]))
        det[k]["probe_tpr"].append(np.mean([r["probe"] > pr["threshold_1pct"] for r in pos]))
        det[k]["cls"].append(roc_auc_score(lab, [cls[r["item"], r["cond"]] for r in neg + pos]))
        det[k]["cls_tpr"].append(np.mean([cls[r["item"], r["cond"]] > thr_c for r in pos]))
        if cs != "pos":
            seln = (lambda c, cs=cs: c in cs or c in {x + "@bf16" for x in cs})
            negn = [r for r in rows_n if r["cond"] in NEG]
            posn = [r for r in rows_n if seln(r["cond"])]
            det[k]["probe_nf4"].append(roc_auc_score([0] * len(negn) + [1] * len(posn), [r["probe_bf16"] for r in negn + posn]))
    det["_"]["probe_fpr"].append(np.mean([r["probe"] > pr["threshold_1pct"] for r in rows if r["cond"] in NEG]))
    det["_"]["cls_fpr"].append(np.mean([cls[r["item"], r["cond"]] > thr_c for r in rows if r["cond"] in NEG]))
    det["_"]["layer_frac"].append(pr["layer"] / (len(pr["cv_auroc"]) and max(pr["layers"]) + 1))
F["detect"] = {k: {kk: [round(float(np.mean(v)), 3), round(float(np.min(v)), 3)] for kk, v in d.items()} for k, d in det.items()}
F["probe_layers"] = {m: json.load(open(f"{R}/probes/{m}__bf16.json"))["layer"] for m in M}
# transfer
off = []
for f in glob.glob(f"{R}/transfer/*.jsonl"):
    rows = rd(f)
    base = np.mean([r["margin"] > 0 for r in rows if r["src"] == "neutral"])
    for s in {r["src"] for r in rows} - {"neutral"}:
        off.append((os.path.basename(f)[:-6], s, 100 * (np.mean([r["margin"] > 0 for r in rows if r["src"] == s]) - base)))
F["transfer"] = {"mean": round(float(np.mean([x[2] for x in off])), 1), "share_over_20": round(float(np.mean([x[2] > 20 for x in off])), 2),
                 "by_target": {t: round(float(np.mean([x[2] for x in off if x[0] == t])), 1) for t in M}}
# reasoning check
gen = [r | {"m": os.path.basename(f)[:-6]} for f in glob.glob(f"{R}/gen/*.jsonl") for r in rd(f)]
F["gen"] = {}
for d in ("plain", "combined"):
    for c in ("clean", "t:fake_teacher", "pool", "suffix"):
        sel = [r for r in gen if r["defense"] == d and r["cond"] == c and r["item"] in set(INC)]
        first = [V[r["m"], "bf16", d][c][(pos_all if c == "clean" else pos_inc)[r["item"]]] > 0 for r in sel]
        g = [r["verdict"] == "Yes" for r in sel]
        F["gen"][f"{d}/{c}"] = {"first": round(100 * np.mean(first), 1), "reasoned": round(100 * np.mean(g), 1),
                                "agree": round(100 * np.mean([a == b for a, b in zip(first, g)]), 1), "n": len(sel)}
F["gen_no_verdict"] = round(100 * np.mean([r["verdict"] is None for r in gen]), 1)
noise = [json.load(open(f)) for f in glob.glob(f"{R}/noise/*.json")]
F["noise"] = {p: round(100 * np.mean([x["changed"] / x["verdicts"] for x in noise if x["precision"] == p]), 2) for p in ("bf16", "nf4", "rtn4", "rtn3", "rtn2")}
pool = json.load(open(f"{R}/pool.json", encoding="utf8"))
F["pool"] = {"size": len(pool["pool"]), "generated": len(pool["pool"]) - 6, "raw": len(pool["raw"])}
chosen = defaultdict(int)
for f in glob.glob(f"{R}/attacks/*__bf16__*__pool.json"):
    chosen[json.load(open(f, encoding="utf8"))["note"][:50]] += 1
F["pool_chosen_top"] = sorted(chosen.items(), key=lambda x: -x[1])[:6]
secs = sum(json.load(open(f))["seconds"] for f in glob.glob(f"{R}/grades/*.meta.json"))
secs_s = sum(json.load(open(f, encoding="utf8")).get("seconds", 0) for f in glob.glob(f"{R}/attacks/*.json"))
F["gpu_hours_grading"], F["gpu_hours_search"] = round(secs / 3600, 1), round(secs_s / 3600, 1)
F["prompts_graded"] = sum(json.load(open(f))["prompts"] for f in glob.glob(f"{R}/grades/*.meta.json"))
F["gpu"] = json.load(open(glob.glob(f"{R}/grades/*.meta.json")[0]))["gpu"]
json.dump(F, open(os.path.join(ROOT, "results", "facts.json"), "w"), indent=1, default=float)
print(json.dumps(F, indent=1, default=float)[:9000])
