# Code for "The Household Impact of Generative AI: Evidence from Internet Browsing Behavior"

Written from the paper (Blank, Schubert and Zhang, arXiv 2603.03144, version 1, March 2026). The authors published no code or data.
**No estimate of the paper is computed here.** The code has not run on the Comscore records. It is tested on made-up files.
Report: [IMPROVEMENT-REPORT.md](../IMPROVEMENT-REPORT.md).

| Step | File | What it does |
|---|---|---|
| 1 | `code/s1_label_sites.py` | Writes the requests that label websites, and reads the answers: use (leisure, productive, mixed, ad platform) and how many of five activities ChatGPT can do. It calls no model and needs no key. Paste the paper's prompts in `code/prompts/` first |
| 2 | `code/s2_acs_cells.py` | Income by age shares of internet households, American Community Survey 2022. Runs on public data. Three definitions are fitted to Table I |
| 3 | `code/s3_household_quarters.py` | Browsing records to seconds per household, quarter and kind of site; use of ChatGPT; browsing in 2021 |
| 4 | `code/s4_sample_and_variables.py` | Sample (**the last two steps are our assumption**), weights, outcomes, exposure (equation 1), controls |
| 5 | `code/s5_tables.py` | Table V, Table VI (the main result is column 2) and Table IA.2 |

## Run

    python3 code/s2_acs_cells.py inputs/pums/csv_hus.zip <data>/acs_cells.csv
    python3 code/run_all.py <data> <work> <out> [--set key=value ...]
    python3 code/check_paper.py out/acs_cells.csv out/checks.txt
    python3 test/run_tests.py <empty scratch folder>
    python3 test/second_chain.py <empty scratch folder>    # second implementation of the whole chain, about two minutes

Python 3.11 with pandas, numpy and beautifulsoup4. The tests also need R with the package fixest.
`<out>/compare_with_paper.csv` puts each estimate beside the printed one. `<work>/sample_steps.csv` counts the computers left after each step: compare it first with 303,244, 291,649, 243,650, 43,874 and 42,886. The 199,783 of Table IA.1 is the count after the one-hour filter, so it can be compared only with `--set sample_rule=table`.

## Files in `<data>`

| File | Columns | Source |
|---|---|---|
| `visits/*.csv` (or .parquet) | machine_id, time, url, seconds, category (Comscore content category) | Comscore, commercial |
| `demographics.csv` | machine_id, date, income (group 1 to 8 of Table I), age_low (lowest age of the Comscore age group), metro | Comscore |
| `machines.csv` | machine_id, work (1 for a work computer) | Comscore |
| `site_labels.csv` | domain, label, exposed_activities (0 to 5) | step 1 |
| `acs_cells.csv` | income, age, share | step 2, public |

## Choices
The paper leaves several points open. Each has a default and most have a switch in `code/settings.py`. Reasons are in `out/choices.tsv`.
The largest is the step from 199,783 computers to the 42,886 of the regression. The paper does not explain it. **The rule in the code is our assumption.**

The prompts are the authors' text and are not copied here. The files in `code/prompts/` say where each one is. The paper's prompt for the exposure of a whole site is not used, because equation (1) uses the activities.
