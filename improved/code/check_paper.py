"""Checks that use the paper's printed numbers (no browsing data needed).   python3 check_paper.py <acs_cells.csv> <checks.txt>"""
import sys
import pandas as pd
INCOME = [13.94, 10.45, 14.33, 9.89, 13.38, 17.50, 9.19, 11.33]      # Table I, ACS column
AGE = [4.09, 16.14, 18.50, 17.69, 18.64, 24.93]
lines, bad = [], 0
c = pd.read_csv(sys.argv[1])
lines.append("A. ACS 2022, internet-using households, percent: ours against Table I (rule: within 0.5 point)")
lines.append("   FITTED, not an independent check: three definitions the paper does not state (paid internet access; income as reported; an income of")
lines.append("   exactly 200,000 below the top group) were chosen with this column of Table I, after two versions that missed it")
for name, col, printed in (("income", "income", INCOME), ("age", "age", AGE)):
    for g, p in enumerate(printed, 1):
        o = 100 * c.loc[c[col] == g, "share"].sum(); ok = abs(o - p) <= 0.5; bad += not ok
        lines.append(f"  {name} group {g}: {o:.2f} against {p:.2f}  {'passed' if ok else 'FAILED'}")
lines.append("B. Printed effect (Table VI) inside the range of Table V column / Table V column 1, given rounding")
d = 0.0005
for name, r, iv in (("all", 0.024, 1.243), ("leisure", 0.029, 1.512), ("productive", 0.000, 0.011), ("mixed", -0.006, -0.285)):
    q = [(r + a) / (0.019 + b) for a in (-d, d) for b in (-d, d)]
    ok = min(q) <= iv <= max(q); bad += not ok
    lines.append(f"  {name}: {iv} in [{min(q):.3f}, {max(q):.3f}]  {'passed' if ok else 'FAILED'}")
f = 10.180 ** 2; ok = round(f) == 104; bad += not ok
lines.append(f"C. First-stage F: square of the printed t of Table V column 1 = {f:.1f} against 104  {'passed' if ok else 'FAILED'}")
for t, v in (("VI", (0.307, -0.215, -0.092)), ("IA.2", (-0.009, 0.011, -0.002))):
    ok = abs(sum(v)) < 0.0015; bad += not ok
    lines.append(f"D. Table {t}: the three share effects add to {sum(v):+.3f} (0 expected when the total is the three uses)  {'passed' if ok else 'FAILED'}")
n = 6924 + 20260 + 15702; ok = n == 42886; bad += not ok
lines.append(f"E. Table IA.3: the three age samples add to {n} against 42886  {'passed' if ok else 'FAILED'}")
lines.append(f"{bad} failed")
open(sys.argv[2], "w").write("\n".join(lines) + "\n"); print("\n".join(lines))
