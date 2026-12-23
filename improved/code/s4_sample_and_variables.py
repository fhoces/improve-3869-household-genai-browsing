"""Sample, weights, outcomes, instrument and controls: one line per household.

Reads   the files of s3, and from <data>:
        machines.csv      machine_id, work (1 for a computer labelled as work-owned)
        demographics.csv  machine_id, date, income (group 1 to 8 of Table I), age_low (lowest age of the Comscore age group), metro
        acs_cells.csv     income, age, share (from s2)
Writes  <work>/households.csv and <work>/sample_steps.csv (how many computers are left after each step)
OUR ASSUMPTION: the paper prints 199,783 computers after its filters and 42,886 in the regressions, and gives no rule for that step. The rule
here (all outcomes defined in 2022 and in 2024, positive exposure in 2021, not alone in the cell) is ours. It is marked where it is applied."""
import os
import numpy as np
import pandas as pd
from s2_acs_cells import group
from settings import AGE_LOW, HIGH_EXPOSURE

THREE = ["leisure", "productive", "mixed"]


def demographics(data):
    """Last known values on or before the end of November 2022 (PDF p. 11). Later updates are ignored."""
    d = pd.read_csv(os.path.join(data, "demographics.csv"), comment="#")
    d["date"] = pd.to_datetime(d.date)
    d = d[d.date < "2022-12-01"].sort_values(["machine_id", "date"], kind="stable")
    d = d.groupby("machine_id").tail(1).set_index("machine_id")
    d["age"] = group(d.age_low, AGE_LOW)
    return d[["income", "age", "metro"]]


def exposure(work, data, s):
    """Equation (1) and the two controls, from browsing in 2021."""
    p = pd.read_csv(os.path.join(work, "pre2021.csv"))
    t = pd.read_csv(os.path.join(data, "site_labels.csv")).drop_duplicates("domain").set_index("domain").exposed_activities
    e = p.domain.map(t)
    p["labelled"] = e.notna()
    p["high"] = (e >= HIGH_EXPOSURE).astype(float)
    total = p.groupby("machine_id").seconds.sum()
    out = pd.DataFrame({"total2021": total})
    out["exposure"] = (p.seconds * p.high).groupby(p.machine_id).sum() / total
    out["labelled_share"] = (p.seconds * p.labelled).groupby(p.machine_id).sum() / total
    known = p[p.labelled]
    if s["category_mean"] == "time":
        c = (known.seconds * known.high).groupby(known.category).sum() / known.groupby("category").seconds.sum()
    else:
        c = known.drop_duplicates(["category", "domain"]).groupby("category").high.mean()
    out["category_exposure"] = (p.seconds * p.category.map(c).fillna(0)).groupby(p.machine_id).sum() / total
    if s["category_form"] == "log":
        out["category_exposure"] = np.log(out.category_exposure.where(out.category_exposure > 0))
    return out


def outcomes(work, s):
    q = pd.read_csv(os.path.join(work, "quarters.csv"))
    q = q[q.year.isin([2022, 2024])].copy()
    q["three"] = q[THREE].sum(axis=1)
    q["everything"] = q[THREE + ["ad", "unlabelled"]].sum(axis=1)
    if s["log_time"] == "q4":
        q = q[q.quarter == 4]
    if s["log_time"] == "year_total":
        q = q.groupby(["machine_id", "year"], as_index=False).sum().assign(quarter=0)
    ln = (lambda x: np.log1p(x)) if s["zeros"] == "ln1p" else (lambda x: np.log(x.where(x > 0)))
    v = pd.DataFrame({"machine_id": q.machine_id, "year": q.year})
    v["ln_all"] = ln(q.everything if s["all_sites"] == "all" else q.three)
    total = (q.three if s["share_total"] == "three" else q.everything)
    for k in THREE:
        v["ln_" + k] = ln(q[k])
        v["share_" + k] = q[k] / total.where(total > 0)
    v["gpt_share"] = 100 * q.chatgpt / q.everything
    m = v.groupby(["machine_id", "year"]).mean().unstack("year")   # mean over the quarters where the value exists
    out = pd.DataFrame({"d_" + k: m[(k, 2024)] - m[(k, 2022)] for k in dict.fromkeys(x for x, _ in m.columns) if k != "gpt_share"})
    out["gpt_share_2024"] = m[("gpt_share", 2024)]
    return out


def build(data, work, s):
    m = pd.read_csv(os.path.join(work, "months.csv"))
    h = pd.DataFrame(index=pd.Index(sorted(m.machine_id.unique()), name="machine_id"))
    steps = [("computers in the records", len(h))]

    def keep(mask, name):
        nonlocal h
        h = h[mask.reindex(h.index, fill_value=False).to_numpy(bool)]
        steps.append((name, len(h)))

    work_flag = pd.read_csv(os.path.join(data, "machines.csv"), comment="#").set_index("machine_id").work
    keep(work_flag.reindex(h.index).fillna(0) != 1, "not labelled as work-owned")
    h = h.join(demographics(data))
    keep(h[["income", "age", "metro"]].notna().all(axis=1), "income, age and metro area known in November 2022")
    if s["sample_rule"] in ("text", "both"):
        keep(m[m.month.str[:4] == "2021"].groupby("machine_id").month.nunique() >= 6, "browsing in at least six months of 2021")
        keep(m[m.month >= "2022-12"].groupby("machine_id").month.nunique() >= 1, "browsing in at least one month after the release")
    if s["sample_rule"] in ("table", "both"):
        keep(m[m.month.between("2021-07", "2022-06")].groupby("machine_id").seconds.sum() >= 3600, "one hour of browsing from 7/2021 to 6/2022")

    # ACS weights: made on this baseline sample, before the comparison of the two years (PDF p. 11)
    acs = pd.read_csv(os.path.join(data, "acs_cells.csv"), comment="#").set_index(["income", "age"]).share
    own = h.groupby(["income", "age"]).size() / len(h)
    h["weight"] = [acs.get(k, np.nan) / own[k] for k in zip(h.income, h.age)] if s["weights"] == "acs" else 1.0

    h = h.join(outcomes(work, s)).join(exposure(work, data, s))
    y = [c for c in h if c.startswith("d_")]
    # OUR ASSUMPTION, part 1 of 3: the paper gives no rule for the step from 199,783 to 42,886 (43,874 in Table IA.2)
    keep(h[y].notna().all(axis=1), "OUR ASSUMPTION: all outcomes defined in 2022 and in 2024 (stands for the sample of Table IA.2)")
    h["used_chatgpt"] = h.index.isin(pd.read_csv(os.path.join(work, "chatgpt.csv")).machine_id).astype(int)
    h["cell"] = h.income.astype(int).astype(str) + "_" + h.age.astype(int).astype(str) + "_" + h.metro.astype(str)
    h["in_ols"] = 1
    with np.errstate(divide="ignore"):
        h["ln_exposure"] = np.log(h.exposure.where(h.exposure > 0))
    # OUR ASSUMPTION, part 2 of 3: positive exposure in 2021. Part 3, not alone in the cell, is drop_alone in s5_tables.py
    ok = h[["ln_exposure", "category_exposure", "labelled_share"]].notna().all(axis=1)
    h["in_iv"] = ok.astype(int)
    steps.append(("OUR ASSUMPTION: positive exposure and controls defined (stands for the sample of Tables V and VI)", int(ok.sum())))
    h.to_csv(os.path.join(work, "households.csv"))
    pd.DataFrame(steps, columns=["step", "computers"]).to_csv(os.path.join(work, "sample_steps.csv"), index=False)
    return h
