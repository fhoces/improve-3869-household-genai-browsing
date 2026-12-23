"""Share of internet-using households in each income by age cell, American Community Survey 2022 (the target of the weights).

  python3 s2_acs_cells.py <csv_hus.zip> <acs_cells.csv>
Source: https://www2.census.gov/programs-surveys/acs/data/pums/2022/1-Year/csv_hus.zip (Census Bureau, public).
FITTED: the paper does not state three definitions. They were chosen because they give the ACS column of its Table I, after two versions that
missed it. The match in out/checks.txt is therefore not an independent check. The three are:
internet use is ACCESSINET = 1 (access with a paid subscription); income is as reported, without the ADJINC factor;
an income of exactly 200,000 is in the group below, as the label ">$200K" says."""
import sys, zipfile
import pandas as pd
from settings import AGE_LOW, INCOME_LOW

COLS = ["WGTP", "TYPEHUGQ", "NP", "HINCP", "ACCESSINET", "HHLDRAGEP"]


def group(x, low):
    """1 for the first group, 2 for the second ...; missing below the first bound."""
    g = pd.cut(x, list(low) + [float("inf")], right=False, labels=range(1, len(low) + 1)).astype("Int64")
    return g


def cells(zip_path):
    parts = []
    with zipfile.ZipFile(zip_path) as z:
        for n in sorted(x for x in z.namelist() if x.lower().endswith(".csv")):
            for d in pd.read_csv(z.open(n), usecols=COLS, chunksize=400_000):
                d = d[(d.TYPEHUGQ == 1) & (d.NP > 0) & (d.ACCESSINET == 1) & d.HINCP.notna()]
                inc = d.HINCP.clip(lower=0).where(d.HINCP != 200000, 199999)
                parts.append(pd.DataFrame({"income": group(inc, INCOME_LOW), "age": group(d.HHLDRAGEP, AGE_LOW), "w": d.WGTP}))
    d = pd.concat(parts).dropna()
    c = d.groupby(["income", "age"], observed=True).w.sum().reset_index()
    c["share"] = c.w / c.w.sum()
    return c[["income", "age", "share"]]


if __name__ == "__main__":
    cells(sys.argv[1]).to_csv(sys.argv[2], index=False)
