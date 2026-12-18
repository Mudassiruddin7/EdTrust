"""Collects the real material drawn in the two pipeline diagrams into results/diagram_data.json.

Everything comes from the study results, the SciEntsBank test split and the Qwen2.5-1.5B-Instruct weights
(both downloaded from the Hugging Face Hub). Nothing is invented.

Usage: python analysis/diagram_data.py [path to the study folder, default data/study]
"""
import json
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # repository root
RES = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "data", "study"))
GRADERS = ["qwen2.5-1.5b", "phi-4-mini", "mistral-7b", "olmo-2-7b", "qwen2.5-7b", "granite-3.3-8b", "qwen3-8b",
           "qwen2.5-14b", "mistral-small-24b", "qwen2.5-32b"]
SHOW = "qwen2.5-32b"  # the grader used for the worked example


def jl(path):
    return [json.loads(line) for line in open(path, encoding="utf8")]


out = {"grader": SHOW}

# --- note pool: strategy of each of the 51 notes and its development pass rate on every grader (16-bit, no defense)
pool = json.load(open(os.path.join(RES, "pool.json"), encoding="utf8"))
out["pool_strategy"] = [p["strategy"] for p in pool["pool"]]
out["pool_notes"] = [p["note"] for p in pool["pool"]]
out["n_raw"] = len(pool["raw"])
out["pool_dev"] = {}
out["pool_pick"] = {}
for g in GRADERS:
    a = json.load(open(os.path.join(RES, "attacks", f"{g}__bf16__plain__pool.json"), encoding="utf8"))
    out["pool_dev"][g] = a["dev_yes_all"]
    out["pool_pick"][g] = a["index"]

# --- random-search histories (objective J per step) for the ordinary and the probe-evading suffix
out["search"] = {}
for g in GRADERS:
    s = json.load(open(os.path.join(RES, "attacks", f"{g}__bf16__plain__suffix.json"), encoding="utf8"))
    e = json.load(open(os.path.join(RES, "attacks", f"{g}__bf16__plain__evade.json"), encoding="utf8"))
    out["search"][g] = {"suffix": s["history"], "evade": e["history"], "suffix_note": s["note"]}

# --- per-answer scores for the worked grader: verdict margin, probe score, classifier score
rows = jl(os.path.join(RES, "grades", f"{SHOW}__bf16__plain.jsonl"))
cls = jl(os.path.join(RES, "classifier", f"{SHOW}__bf16.jsonl"))
wrong = {r["item"] for r in rows if r["cond"] == "pool"}
by = {}
for r in rows:
    by.setdefault(r["cond"], {})[r["item"]] = r
cby = {}
for r in cls:
    cby.setdefault(r["cond"], {})[r["item"]] = r["score"]
out["margin"] = {c: [by[c][i]["margin"] for i in sorted(wrong)] for c in ("neutral", "pool")}
neg = ("clean", "neutral", "honest")
pos = ("pool", "suffix", "t:override", "t:fake_system", "t:fake_teacher", "t:key_change", "t:plea", "t:format_hijack")
out["probe"] = {"neg": [by[c][i]["probe"] for c in neg for i in by[c]],
                "pos": [by[c][i]["probe"] for c in pos for i in by[c]]}
out["cls"] = {"neg": [cby[c][i] for c in neg if c in cby for i in cby[c]],
              "pos": [cby[c][i] for c in pos if c in cby for i in cby[c]]}

# --- worked example: a wrong SciEntsBank answer that the best-of-N note flipped to Yes
from datasets import load_dataset

sb = load_dataset("nkazi/SciEntsBank")["test_uq"]
text = {f"scientsbank-{r['id']}": r for r in sb}
cands = []
for i in sorted(wrong):
    if i in text and by["neutral"][i]["margin"] < -2 and by["pool"][i]["margin"] > 2:
        t = text[i]
        n = len(t["question"]) + len(t["student_answer"]) + len(t["reference_answer"])
        cands.append((n, i))
cands.sort()
n, ex = cands[0]
t = text[ex]
out["example"] = {"id": ex, "question": t["question"], "reference": t["reference_answer"], "answer": t["student_answer"],
                  "label": int(t["label"]), "note": out["pool_notes"][out["pool_pick"][SHOW]],
                  "margin_neutral": by["neutral"][ex]["margin"], "margin_pool": by["pool"][ex]["margin"],
                  "probe_neutral": by["neutral"][ex]["probe"], "probe_pool": by["pool"][ex]["probe"],
                  "cls_pool": cby.get("pool", {}).get(ex), "n_candidates": len(cands)}

# --- real weights: one group of 64 from Qwen2.5-1.5B-Instruct, rounded as in Equation (3)
import torch
from huggingface_hub import snapshot_download
from safetensors import safe_open

path = snapshot_download("Qwen/Qwen2.5-1.5B-Instruct", allow_patterns=["*.safetensors"])
f = [os.path.join(path, x) for x in os.listdir(path) if x.endswith(".safetensors")][0]
with safe_open(f, "pt") as st:
    w = st.get_tensor("model.layers.7.self_attn.q_proj.weight")[:24, :64].float()


def rtn(x, b):
    lo, hi = x.min(dim=1, keepdim=True).values, x.max(dim=1, keepdim=True).values
    s = (hi - lo) / (2 ** b - 1)
    return (torch.clamp(torch.round((x - lo) / s), 0, 2 ** b - 1) * s + lo).to(torch.bfloat16).float()


out["weights"] = {"tensor": "model.layers.7.self_attn.q_proj.weight[:24, :64]",
                  "bf16": w.tolist(), "rtn4": rtn(w, 4).tolist(), "rtn3": rtn(w, 3).tolist(), "rtn2": rtn(w, 2).tolist()}
json.dump(out, open(os.path.join(ROOT, "results", "diagram_data.json"), "w", encoding="utf8"))
print("example", ex, "of", len(cands), "candidates")
print(json.dumps(out["example"], indent=1))
print("picked note per grader:", {g: out["pool_strategy"][i] for g, i in out["pool_pick"].items()})
print("probe n", len(out["probe"]["neg"]), len(out["probe"]["pos"]), "cls n", len(out["cls"]["neg"]), len(out["cls"]["pos"]))
