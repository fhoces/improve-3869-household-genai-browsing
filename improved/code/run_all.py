"""From browsing records to Table VI.   python3 run_all.py <data folder> <work folder> <output folder> [--set key=value ...]"""
import argparse, json, os
import s3_household_quarters, s4_sample_and_variables, s5_tables
from settings import read


def run(data, work, out, pairs=()):
    s = read(pairs)
    s3_household_quarters.build(data, work, s)
    s4_sample_and_variables.build(data, work, s)
    t = s5_tables.build(work, out, s, os.path.join(os.path.dirname(os.path.abspath(__file__)), "targets.csv"))
    json.dump(s, open(os.path.join(out, "settings_used.json"), "w"), indent=1)
    return t


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("data"), a.add_argument("work"), a.add_argument("out")
    a.add_argument("--set", nargs="*", default=[])
    a = a.parse_args()
    run(a.data, a.work, a.out, a.set)
    print("written:", a.out)
