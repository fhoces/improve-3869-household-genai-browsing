"""Every choice the paper leaves open, with its default. Change one on the command line: run_all.py --set key=value.
Pages in the comments are those of the PDF of arXiv 2603.03144v1; the reasons are in out/choices.tsv."""
DEFAULTS = {
    "sample_rule": "text",        # text: 6 months with browsing in 2021 and 1 month after release | table: 1 hour from 7/2021 to 6/2022 (Table IA.1) | both
    "log_time": "quarter_mean",   # quarter_mean: mean over the year's quarters of ln(seconds) | year_total: ln(seconds in the year) | q4: fourth quarters only
    "zeros": "drop",              # OUR ASSUMPTION, part of the step from 199,783 to 42,886. drop: ln of zero is missing, the household leaves the sample | ln1p: ln(1 + seconds)
    "weights": "acs",             # acs: ACS weights in every regression | none
    "category_mean": "time",      # exposure of a content category: time-weighted mean over its sites | simple: each site counts once
    "category_form": "level",     # level | log: form of the predicted-exposure control
    "share_total": "three",       # three: leisure + productive + mixed | all: every site, also ad platforms and unlabelled sites
    "all_sites": "all",           # total of column 1: all | three
    "chatgpt_label": "productive",  # productive: time on ChatGPT counts as productive (introduction) | model: use the label in the site table
    "singletons": "drop",         # OUR ASSUMPTION, same step. Households alone in their income x age x metro cell: drop | keep
}
OPTIONS = {
    "sample_rule": ("text", "table", "both"), "log_time": ("quarter_mean", "year_total", "q4"), "zeros": ("drop", "ln1p"),
    "weights": ("acs", "none"), "category_mean": ("time", "simple"), "category_form": ("level", "log"),
    "share_total": ("three", "all"), "all_sites": ("all", "three"), "chatgpt_label": ("productive", "model"),
    "singletons": ("drop", "keep"),
}
RELEASE = "2022-11-30"                       # release of ChatGPT
CHATGPT_SITES = ("openai.com", "chatgpt.com")  # PDF p. 34
HIGH_EXPOSURE = 4                            # equation (1): 4 or 5 of the 5 activities exposed
AGE_LOW = (18, 25, 35, 45, 55, 65)           # the 6 age groups of Table I
INCOME_LOW = (0, 25000, 40000, 60000, 75000, 100000, 150000, 200000)  # the 8 income groups of Table I


def read(pairs):
    s = dict(DEFAULTS)
    for p in pairs or []:
        k, _, v = p.partition("=")
        if k not in OPTIONS or v not in OPTIONS[k]:
            raise SystemExit(f"unknown setting {p}; options: {OPTIONS.get(k, sorted(OPTIONS))}")
        s[k] = v
    return s
