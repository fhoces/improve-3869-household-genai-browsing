"""Tables V, VI and IA.2: weighted OLS and IV with income x age x metro fixed effects, errors clustered on the same cells."""
import os
import numpy as np
import pandas as pd

Z, X, CONTROLS = "ln_exposure", "used_chatgpt", ["category_exposure", "labelled_share"]
LOGS = ["d_ln_all", "d_ln_leisure", "d_ln_productive", "d_ln_mixed"]
SHARES = ["d_share_leisure", "d_share_productive", "d_share_mixed"]


def drop_alone(d, s):
    """OUR ASSUMPTION, part 3 of 3 (see s4): households alone in their income x age x metro cell leave."""
    return d[d.groupby("cell").cell.transform("size") > 1] if s["singletons"] == "drop" else d


def within(d, cols):
    """Deviations from the weighted mean of the cell, times the square root of the weight."""
    w = d.weight
    total = w.groupby(d.cell).transform("sum")
    a = {c: (d[c] - (d[c] * w).groupby(d.cell).transform("sum") / total) * np.sqrt(w) for c in cols}
    return pd.DataFrame(a).to_numpy(float)


def fit(d, y, x, instrument=None, controls=()):
    """The first regressor's estimate, error and t. The instrument, when given, stands in for x."""
    controls = list(controls)
    m = within(d, [y, x] + controls + ([instrument] if instrument else []))
    Y, R = m[:, 0], m[:, 1:2 + len(controls)]
    P = np.column_stack([m[:, -1], R[:, 1:]]) if instrument else R     # instruments: z and the controls
    fitted = P @ np.linalg.lstsq(P, R, rcond=None)[0]                  # first stage; equals R without an instrument
    bread = np.linalg.inv(fitted.T @ R)
    b = bread @ (fitted.T @ Y)
    scores = pd.DataFrame(fitted * (Y - R @ b)[:, None]).groupby(d.cell.to_numpy()).sum().to_numpy()
    n, g, k = len(Y), len(scores), R.shape[1] + 1                      # fixed effects are nested in the clusters: they count as one
    v = bread @ (scores.T @ scores) @ bread.T * g / (g - 1) * (n - 1) / (n - k)
    se = float(np.sqrt(v[0, 0]))
    return {"estimate": float(b[0]), "se": se, "t": float(b[0]) / se, "n": n, "clusters": g}


def tables(h, s):
    iv, ols, rows = drop_alone(h[h.in_iv == 1], s), drop_alone(h[h.in_ols == 1], s), []
    first = fit(iv, X, Z, controls=CONTROLS)
    for c, y in enumerate([X, "gpt_share_2024"] + LOGS, 1):
        rows.append({"table": "V", "column": c, "outcome": y, **fit(iv, y, Z, controls=CONTROLS)})
    for c, y in enumerate(LOGS + SHARES, 1):
        rows.append({"table": "VI", "column": c, "outcome": y, **fit(iv, y, X, Z, CONTROLS), "first_stage_F": first["t"] ** 2})
    for c, y in enumerate(LOGS + SHARES, 1):
        rows.append({"table": "IA.2", "column": c, "outcome": y, **fit(ols, y, X)})
    return pd.DataFrame(rows)


def compare(t, h, s, targets):
    """The printed values beside ours. Only meaningful on the Comscore records."""
    iv = drop_alone(h[h.in_iv == 1], s)
    extra = [("IV", 0, "mean_exposure_percent", 100 * np.average(iv.exposure, weights=iv.weight)),
             ("IV", 0, "ever_used_percent", 100 * np.average(iv.used_chatgpt, weights=iv.weight)),
             ("IV", 0, "sd_ln_exposure", iv.ln_exposure.std())]
    ours = {(r.table, r.column, k): getattr(r, k) for r in t.itertuples() for k in ("estimate", "t", "n", "first_stage_F")}
    ours.update({(a, b, c): v for a, b, c, v in extra})
    p = pd.read_csv(targets)
    p["ours"] = [ours.get((r.table, r.column, r.quantity)) for r in p.itertuples()]
    return p


def build(work, out, s, targets):
    h = pd.read_csv(os.path.join(work, "households.csv"))
    t = tables(h, s)
    os.makedirs(out, exist_ok=True)
    t.to_csv(os.path.join(out, "tables.csv"), index=False)
    compare(t, h, s, targets).to_csv(os.path.join(out, "compare_with_paper.csv"), index=False)
    return t
