"""Runs the whole chain on made-up files. RESULT.txt holds only passed or failed.   python3 run_tests.py <scratch folder>"""
import csv, json, math, os, re, shutil, subprocess, sys
from collections import defaultdict
import numpy as np
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); CODE = os.path.join(HERE, "..", "code")
sys.path[:0] = [CODE, HERE]
import make_test, run_all, s1_label_sites as lab                       # noqa: E402
from settings import DEFAULTS, OPTIONS                                 # noqa: E402

T = sys.argv[1]; shutil.rmtree(T, ignore_errors=True); os.makedirs(T)
result = []


def check(name, ok):
    result.append((name, bool(ok))); print("passed" if ok else "FAILED", "-", name)


data = os.path.join(T, "data"); make_test.main(data); truth = json.load(open(os.path.join(data, "truth.json")))


def go(name, pairs=(), folder=data):
    t = run_all.run(folder, os.path.join(T, name), os.path.join(T, name, "out"), pairs)
    h = pd.read_csv(os.path.join(T, name, "households.csv")).set_index("machine_id")
    return t.set_index(["table", "column"]), h


def planted(t, table="VI"):
    return [abs(t.loc[(table, c), "estimate"] - truth["effect"][k]) for c, k in ((2, "leisure"), (3, "productive"), (4, "mixed"))]


t, h = go("default")
marked = pd.read_csv(os.path.join(T, "default", "sample_steps.csv")).step.str.startswith("OUR ASSUMPTION").tolist()
check("the two steps the paper does not explain are marked as our assumption in the output", marked == [False] * 5 + [True] * 2)
check("the whole chain runs and writes the three tables", len(t) == 20 and t.estimate.notna().all())
check("each group of households leaves at its own step", list(pd.read_csv(os.path.join(T, "default", "sample_steps.csv")).computers) == truth["steps"])
check("households alone in their cell leave the regressions", t.loc[("VI", 2), "n"] == len(truth["keep"]))
k = truth["keep"]
for name, col in (("exposure", "exposure"), ("category control", "category_exposure"), ("labelled-share control", "labelled_share"), ("weight", "weight"), ("ChatGPT use", "used_chatgpt")):
    key = {"exposure": "exposure", "category_exposure": "category", "labelled_share": "labelled", "weight": "weight", "used_chatgpt": "use"}[col]
    check(f"{name} equals a second calculation", np.allclose(h.loc[k, col], [truth[key][str(i)] for i in k], rtol=1e-9))
check("IV returns the planted effects exactly (leisure, productive, mixed)", max(planted(t)) < 1e-6)
check("OLS misses the planted effect, as built", min(planted(t, "IA.2")) > 0.05)

sec = defaultdict(float)                                               # outcomes a second time, from the raw lines
sites = {d: v[0] for d, v in make_test.SITES.items()}
for p in sorted(os.listdir(os.path.join(data, "visits"))):
    for r in csv.DictReader(x for x in open(os.path.join(data, "visits", p)) if not x.startswith("#")):
        if r["time"][:4] in ("2022", "2024"):
            d = r["url"].split("/")[2].replace("www.sub.", "")
            kind = "productive" if d in ("openai.com", "chatgpt.com") else sites.get(d, "unlabelled")
            sec[int(r["machine_id"]), int(r["time"][:4]), (int(r["time"][5:7]) + 2) // 3, kind] += float(r["seconds"])
ok, three = True, ("leisure", "productive", "mixed")
for i in k[::20] + [i for i in k if i % 11 == 0][:40]:
    def mean(fn, y):
        x = [fn(y, q) for q in range(1, 5) if any(sec[i, y, q, z] for z in three)]
        x = [v for v in x if v is not None]
        return sum(x) / len(x)
    ln = lambda v: math.log(v) if v > 0 else None
    s = lambda y, q, *ks: sum(sec[i, y, q, x] for x in ks)
    ok &= math.isclose(h.loc[i, "d_ln_all"], mean(lambda y, q: ln(s(y, q, *three, "ad", "unlabelled")), 2024) - mean(lambda y, q: ln(s(y, q, *three, "ad", "unlabelled")), 2022), abs_tol=1e-9)
    for x in three:
        ok &= math.isclose(h.loc[i, "d_ln_" + x], mean(lambda y, q: ln(s(y, q, x)), 2024) - mean(lambda y, q: ln(s(y, q, x)), 2022), abs_tol=1e-9)
        ok &= math.isclose(h.loc[i, "d_share_" + x], mean(lambda y, q: s(y, q, x) / s(y, q, *three), 2024) - mean(lambda y, q: s(y, q, x) / s(y, q, *three), 2022), abs_tol=1e-9)
check("the seven outcomes equal a second calculation from the raw lines, also with missing quarters", ok)
check("the three share effects add to zero", abs(sum(t.loc[("VI", c), "estimate"] for c in (5, 6, 7))) < 1e-9)

r_out = os.path.join(T, "fixest.csv")
subprocess.run(["Rscript", os.path.join(HERE, "second.R"), os.path.join(T, "default", "households.csv"), r_out], check=True)
r = pd.read_csv(r_out).set_index(["table", "column"])
j = t.join(r, rsuffix="_r")
check("20 estimates equal fixest", np.allclose(j.estimate, j.estimate_r, rtol=1e-6, atol=1e-9))
check("20 clustered errors equal fixest", np.allclose(j.se, j.se_r, rtol=1e-6))
check("20 numbers of cases equal fixest", (j.n == j.n_r).all())

for key, options in OPTIONS.items():
    for o in options:
        if o == DEFAULTS[key]:
            continue
        a, b = go(f"{key}_{o}", [f"{key}={o}"])
        moved = a.estimate.reindex(t.index).sub(t.estimate).abs().max() > 1e-9 or len(b) != len(h) or not a.n.equals(t.n)
        if o == "both":                                                # here the stricter rule removes nobody else, by design
            check(f"setting {key}={o} runs and keeps the same sample", len(b) == len(h) and not moved)
        else:
            check(f"setting {key}={o} runs and changes the result", a.estimate.notna().all() and moved)
        if o == "q4":
            check("planted effects also returned with log_time=q4", max(planted(a)) < 1e-6)

bad = os.path.join(T, "shuffled"); shutil.copytree(data, bad)          # negative control: labels of the sites mixed up
s = pd.read_csv(os.path.join(bad, "site_labels.csv")); s["exposed_activities"] = s.exposed_activities.to_numpy()[::-1]
s.to_csv(os.path.join(bad, "site_labels.csv"), index=False)
a, _ = go("shuffled_run", (), bad)
check("with wrong site labels the planted effect is missed", planted(a)[0] > 0.05)

w = os.path.join(T, "labels"); os.makedirs(w)                          # the labelling step, with typed answers instead of a model
code = {f: open(os.path.join(CODE, f), encoding="utf8").read() for f in sorted(os.listdir(CODE)) if f.endswith(".py")}
check("no program reads a key or sends a request to a model", not any(re.search(r"environ|getenv|api.?key|authorization|chat/completions|import (openai|anthropic|requests)|\bdata=|Request\(", s, re.I) for s in code.values()))
lab.PROMPTS = os.path.join(T, "prompts"); os.makedirs(lab.PROMPTS)     # first an unfilled file, then made-up prompts with the paper's fields
open(os.path.join(lab.PROMPTS, "2_usage_type.txt"), "w").write("PASTE HERE")
try:
    lab.prompt("2_usage_type.txt"); stopped = False
except SystemExit:
    stopped = True
check("without the paper's prompts the labelling stops with a message", stopped)
for f, p in (("1_description_and_activities.txt", '{domain} / {available_data if metadata else "No additional metadata available."} / {{"x": 1}}'),
             ("2_usage_type.txt", "{domain} / {website_description} / {{}}"), ("4_activity_exposure.txt", "{domain} / {website_description} / {activity} / {{}}")):
    open(os.path.join(lab.PROMPTS, f), "w").write(p)
check("the fields of a prompt are filled", lab.prompt("1_description_and_activities.txt", domain="a.test", available_data="title: B") == 'a.test / title: B / {"x": 1}')
page = '<html><head><title>A</title><meta name="Description" content="B {activity}"><meta name="keywords" content="C"></head></html>'
check("title, description and keywords read from a page", lab.metadata(page) == "title: A\ndescription: B {activity}\nkeywords: C")
lab.write(os.path.join(w, "answers1.jsonl"), [
    {"id": d, "answer": 'text {"website_description": "x", "top_activities": ["a","b","c","d","e"]}'} for d in ("one.test", "two.test", "three.test")] + [{"id": "four.test", "answer": ""}])
lab.second(w)
q4 = lab.lines(os.path.join(w, "requests4.jsonl")); q2 = lab.lines(os.path.join(w, "requests2.jsonl"))
check("one request per activity, no empty field left in the prompts", len(q4) == 15 and len(q2) == 4 and not any(f in q["prompt"] for q in q4 + q2 for f in ("{domain}", "{website_description}", "{activity}", "{{")))
check("the refused site is described as adult content", lab.ADULT in q2[3]["prompt"])
U = lambda a, b: json.dumps({"usage_type": a, "usage_diversity": b})
lab.write(os.path.join(w, "answers2.jsonl"), [{"id": "one.test", "answer": U("Productive", "Single-use")}, {"id": "two.test", "answer": U("Productive", "Mixed-use")},
          {"id": "three.test", "answer": U("Ad platform/CDN", "Mixed-use")}, {"id": "four.test", "answer": U("Leisure", "Single-use")}])
lab.write(os.path.join(w, "answers4.jsonl"), [{"id": f"{d}|{i}", "answer": '{"is_exposed": "%s", "exposure_level": "High",}' % ("Yes" if i < n else "No")}
          for d, n in (("one.test", 4), ("two.test", 0), ("three.test", 1)) for i in range(5)])
lab.table(w, os.path.join(w, "site_labels.csv"))
x = pd.read_csv(os.path.join(w, "site_labels.csv")).values.tolist()
check("final labels and counts of exposed activities", x == [["one.test", "productive", 4], ["two.test", "mixed", 0], ["three.test", "ad", 1], ["four.test", "leisure", 0]])

with open(os.path.join(HERE, "RESULT.txt"), "w") as f:
    f.write("Made-up files, for execution only. No number from them is kept.\n" + "".join(f"{'passed' if o else 'FAILED'}  {n}\n" for n, o in result))
    f.write(f"{sum(o for _, o in result)} of {len(result)} passed\n")
sys.exit(any(not o for _, o in result))
