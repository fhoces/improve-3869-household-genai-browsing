"""MADE-UP FILES, FOR EXECUTION ONLY. Nothing here describes real households.

Writes a small panel with a known answer. The effect of ChatGPT on each kind of browsing is planted. A confounder moves both
adoption and browsing, and is built to be unrelated to the instrument in the final sample, so the IV must return the planted
effect exactly and OLS must not. One group of households is made for each reason to leave the sample.
Exposure, controls and weights are computed here a second time, with plain loops, not with the code under test."""
import csv, json, math, os, sys
from collections import Counter, defaultdict
import numpy as np

EFFECT = {"leisure": 0.9, "productive": -0.2, "mixed": 0.35}
SITES = {  # domain: label, exposed activities, content category
    "playone.test": ("leisure", 0, "games"), "playtwo.test": ("leisure", 1, "games"), "watch.test": ("leisure", 1, "video"),
    "poems.test": ("leisure", 4, "video"), "learn.test": ("productive", 5, "education"), "school.test": ("productive", 2, "education"),
    "find.test": ("productive", 3, "search"), "answers.test": ("productive", 4, "search"), "jobs.test": ("productive", 4, "jobs"),
    "mail.test": ("mixed", 3, "mail"), "forum.test": ("mixed", 4, "mail"), "adnet.test": ("ad", 0, "other"),
    "openai.com": ("mixed", 5, "other")}
NOLABEL = ("unknown.test", "other")
HEAD = "# MADE UP, FOR EXECUTION ONLY\n"


def main(folder, seed=3):
    r = np.random.default_rng(seed)
    kinds = (["keep"] * 2000 + ["work"] * 7 + ["no_income"] * 6 + ["five_months"] * 9 + ["gone_before_release"] * 8 + ["gone_before_2024"] * 10
             + ["no_leisure_2022"] * 11 + ["no_exposure"] * 12 + ["alone"] * 5)
    ids = list(range(1000, 1000 + len(kinds)))
    income = {i: int(r.choice([1, 4, 8], p=[.5, .2, .3])) for i in ids}
    age = {i: int(r.choice([1, 4, 6])) for i in ids}
    metro = {i: "metro" + str(r.integers(1, 6)) for i in ids}
    for n, i in enumerate(i for i, k in zip(ids, kinds) if k == "alone"):
        metro[i] = f"lonely{n}"
    visits, pre = [], defaultdict(float)
    names = list(SITES)[:-1]

    def see(i, when, domain, seconds, cat=None):
        cat = cat or (SITES[domain][2] if domain in SITES else NOLABEL[1])
        visits.append([i, when, f"https://www.sub.{domain}/page?q=1", repr(float(seconds)), cat])

    for i, k in zip(ids, kinds):                                       # 2021
        taste = r.dirichlet(np.full(len(names) + 1, 0.5))
        for m in range(1, 6 if k == "five_months" else 13):
            for d, t in zip(names + [NOLABEL[0]], taste):
                if k == "no_exposure" and d in SITES and SITES[d][1] >= 4:
                    continue
                s = 20000 * t * r.uniform(.5, 1.5)
                if s > 3:
                    see(i, f"2021-{m:02d}-{r.integers(1, 28):02d} 10:00:00", d, s); pre[i, d] += s

    total, high, lab, bycat = Counter(), Counter(), Counter(), defaultdict(Counter)   # exposure, second calculation
    ctot, chigh = Counter(), Counter()
    for (i, d), s in pre.items():
        total[i] += s
        c = SITES[d][2] if d in SITES else NOLABEL[1]
        bycat[i][c] += s
        if d in SITES:
            lab[i] += s; ctot[c] += s
            if SITES[d][1] in (4, 5):
                high[i] += s; chigh[c] += s
    expo = {i: high[i] / total[i] for i in ids}
    labelled = {i: lab[i] / total[i] for i in ids}
    catexp = {i: sum(s / total[i] * chigh[c] / ctot[c] for c, s in bycat[i].items()) for i in ids}

    acs = {(a, b): float(x) for (a, b), x in zip(((a, b) for a in range(1, 9) for b in range(1, 7)), r.dirichlet(np.full(48, 5.)))}
    base = [i for i, k in zip(ids, kinds) if k not in ("work", "no_income", "five_months", "gone_before_release")]
    cells = Counter((income[i], age[i]) for i in base)
    weight = {i: acs[income[i], age[i]] / (cells[income[i], age[i]] / len(base)) for i in base}

    keep = [i for i, k in zip(ids, kinds) if k == "keep"]
    u = {i: r.normal() for i in ids}
    use = {i: int(0.8 * (math.log(expo[i]) if expo[i] else -3) + u[i] + 0.5 * r.normal() > -0.6) for i in ids}
    cell = [f"{income[i]}_{age[i]}_{metro[i]}" for i in keep]
    names_c = sorted(set(cell))
    D = np.array([[math.log(expo[i]), catexp[i], labelled[i]] + [float(c == n) for n in names_c] for i, c in zip(keep, cell)])
    w = np.sqrt([weight[i] for i in keep])
    U = np.array([u[i] for i in keep])
    part = dict(zip(keep, U - D @ np.linalg.lstsq(D * w[:, None], U * w, rcond=None)[0]))   # unrelated to instrument, controls, cells
    shift = {n: r.normal() for n in names_c}

    for i, k in zip(ids, kinds):                                       # 2022 to 2024, quarter by quarter
        level = {x: r.normal(9, .5) for x in EFFECT}
        for y in (2022, 2023, 2024):
            if (k == "gone_before_release" and y > 2022) or (k == "gone_before_2024" and y == 2024):
                continue
            for q in range(1, 5):
                if k == "gone_before_release" and q == 4:
                    continue
                when = f"{y}-{3 * q - 1:02d}-15 12:00:00"
                gaps = k == "keep" and i % 11 == 0                     # these miss a quarter, and leisure in another one
                if gaps and y == 2024 and q == 3:
                    continue
                wob = np.zeros(3) if gaps else np.random.default_rng([i, q]).normal(0, .3, 3)
                for (x, g), e in zip(EFFECT.items(), wob):
                    if x == "leisure" and y == 2022 and (k == "no_leisure_2022" or (gaps and q == 1)):
                        continue
                    ln = level[x] + e
                    if y == 2024:
                        ln += (g * use[i] + shift.get(f"{income[i]}_{age[i]}_{metro[i]}", 0) + .7 * catexp[i] - .4 * labelled[i] + .5 * part.get(i, u[i]))
                    s = math.exp(ln)
                    if x == "productive" and use[i] and y == 2024 and q > 1:
                        see(i, when, "openai.com" if q == 2 else "chatgpt.com", .05 * s, "other"); s *= .95
                    if x == "productive" and not use[i] and i % 7 == 0 and y == 2022 and q == 2:
                        see(i, when, "openai.com", .05 * s, "other"); s *= .95       # before the release: must not count as use
                    d = [n for n in names if SITES[n][0] == x]
                    for n, t in zip(d, r.dirichlet(np.ones(len(d)))):
                        if t * s > 0:
                            see(i, when, n, t * s)
                see(i, when, "adnet.test", 300 * r.uniform()); see(i, when, NOLABEL[0], 300 * r.uniform())

    os.makedirs(os.path.join(folder, "visits"), exist_ok=True)

    def put(name, head, rows):
        with open(os.path.join(folder, name), "w", newline="") as f:
            f.write(HEAD); w = csv.writer(f); w.writerow(head); w.writerows(rows)
    half = len(visits) // 2
    for n, part_ in enumerate((visits[:half], visits[half:])):         # two files, so that totals must add across files
        put(f"visits/part{n}.csv", ["machine_id", "time", "url", "seconds", "category"], part_)
    with open(os.path.join(folder, "site_labels.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["domain", "label", "exposed_activities"]); w.writerows([d, a, b] for d, (a, b, _) in SITES.items())
    put("machines.csv", ["machine_id", "work"], [[i, int(k == "work")] for i, k in zip(ids, kinds)])
    low = {1: 21, 4: 50, 6: 65}
    demo = []
    for i, k in zip(ids, kinds):
        demo.append([i, "2021-01-05", "" if k == "no_income" else income[i], low[age[i]], metro[i]])
        if i % 40 == 0:
            demo.append([i, "2023-05-01", 5, 30, "elsewhere"])          # a later update: must be ignored
    put("demographics.csv", ["machine_id", "date", "income", "age_low", "metro"], demo)
    put("acs_cells.csv", ["income", "age", "share"], [[a, b, repr(s)] for (a, b), s in acs.items()])
    n = Counter(kinds)
    left, steps = len(ids), [len(ids)]
    for drop in (("work",), ("no_income",), ("five_months",), ("gone_before_release",), ("gone_before_2024", "no_leisure_2022"), ("no_exposure",)):
        left -= sum(n[d] for d in drop); steps.append(left)
    json.dump({"effect": EFFECT, "steps": steps, "keep": keep, "exposure": {i: expo[i] for i in keep}, "category": {i: catexp[i] for i in keep},
               "labelled": {i: labelled[i] for i in keep}, "weight": {i: weight[i] for i in keep}, "use": {i: use[i] for i in keep}},
              open(os.path.join(folder, "truth.json"), "w"))


if __name__ == "__main__":
    main(sys.argv[1])
