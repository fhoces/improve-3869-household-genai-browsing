"""From browsing records to household totals.

Reads   <data>/visits/*.csv (or .csv.gz, .parquet), one line per visit: machine_id, time, url, seconds, category
        <data>/site_labels.csv: domain, label, exposed_activities (from s1)
Writes  <work>/quarters.csv   machine_id, year, quarter, seconds on leisure, productive, mixed, ad, unlabelled sites and on ChatGPT
        <work>/months.csv     machine_id, month, seconds
        <work>/pre2021.csv    machine_id, domain, category, seconds in 2021
        <work>/chatgpt.csv    machine_id of every computer that opened ChatGPT between its release and the end of 2024"""
import glob, os
from urllib.parse import urlsplit
import pandas as pd
from settings import CHATGPT_SITES, RELEASE

KINDS = ["leisure", "productive", "mixed", "ad", "unlabelled"]


def host(url):
    u = str(url).strip().lower()
    h = urlsplit(u if "//" in u else "//" + u).hostname or ""
    return h[4:] if h.startswith("www.") else h


def site(h, known):
    """The longest ending of the host that is in the site table: docs.google.com gives google.com. Otherwise the host itself."""
    parts = h.split(".")
    for i in range(len(parts) - 1):
        d = ".".join(parts[i:])
        if d in known:
            return d
    return h


def labels(path):
    t = pd.read_csv(path, dtype={"domain": str, "label": str})
    t["domain"] = t.domain.str.strip().str.lower()
    return t.drop_duplicates("domain").set_index("domain")


def chunks(folder):
    for p in sorted(glob.glob(os.path.join(folder, "*"))):
        if p.endswith(".parquet"):
            yield pd.read_parquet(p)
        else:
            yield from pd.read_csv(p, chunksize=2_000_000, comment="#")


def add(old, new, keys):
    return new if old is None else pd.concat([old, new]).groupby(keys, as_index=False, dropna=False).seconds.sum()


def build(data, work, s):
    lab = labels(os.path.join(data, "site_labels.csv"))
    known = set(lab.index) | set(CHATGPT_SITES)
    quarters = months = pre = None
    users = set()
    for v in chunks(os.path.join(data, "visits")):
        v = v[v.seconds > 0].copy()
        v["time"] = pd.to_datetime(v.time)
        v = v[(v.time >= "2021-01-01") & (v.time < "2025-01-01")]
        names = {u: site(host(u), known) for u in v.url.unique()}
        v["domain"] = v.url.map(names)
        v["category"] = v.category.fillna("none")
        gpt = v.domain.isin(CHATGPT_SITES)
        users |= set(v.machine_id[gpt & (v.time >= RELEASE)])
        kind = v.domain.map(lab.label).fillna("unlabelled")
        if s["chatgpt_label"] == "productive":
            kind = kind.mask(gpt, "productive")
        v["kind"], v["year"], v["quarter"], v["month"] = kind, v.time.dt.year, v.time.dt.quarter, v.time.dt.strftime("%Y-%m")
        k = ["machine_id", "year", "quarter", "kind"]
        quarters = add(quarters, pd.concat([v, v[gpt].assign(kind="chatgpt")]).groupby(k, as_index=False).seconds.sum(), k)
        k = ["machine_id", "month"]
        months = add(months, v.groupby(k, as_index=False).seconds.sum(), k)
        k = ["machine_id", "domain", "category"]
        pre = add(pre, v[v.year == 2021].groupby(k, as_index=False).seconds.sum(), k)
    q = quarters.pivot_table(index=["machine_id", "year", "quarter"], columns="kind", values="seconds", aggfunc="sum", fill_value=0)
    q = q.reindex(columns=KINDS + ["chatgpt"], fill_value=0).reset_index()
    os.makedirs(work, exist_ok=True)
    q.to_csv(os.path.join(work, "quarters.csv"), index=False)
    months.to_csv(os.path.join(work, "months.csv"), index=False)
    pre.to_csv(os.path.join(work, "pre2021.csv"), index=False)
    pd.DataFrame({"machine_id": sorted(users)}).to_csv(os.path.join(work, "chatgpt.csv"), index=False)
