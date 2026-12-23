# Improvement of "The Household Impact of Generative AI: Evidence from Internet Browsing Behavior" (Blank, Schubert and Zhang)

arXiv 2603.03144, version 1, March 2026.

**No estimate of the paper is computed here.** The browsing records are commercial, so the code has run only on made-up files. The one part that
ran on real data gives the 14 Census shares printed in Table I, and that match was fitted: it is not an independent check.

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written from the paper
by the census project, from browsing records and website labels to the effect of ChatGPT on leisure browsing (Table VI). Everything is in
`improved/`. It holds none of the authors' materials and no input data.

## Where to get the original materials

- **The paper**: https://arxiv.org/abs/2603.03144. The authors published no code and no data for it. Section 2 of the report lists the places searched.
- **The prompts for the language model**: Internet Appendix of the paper (PDF pages 57 to 61). `improved/code/prompts/` says where to paste them.
- **Browsing records, 2021 to 2024**: Comscore, commercial. The paper states no terms of access.
- **Labels of the 160,000 websites**: held by the authors, not published.
- **American Community Survey 2022, housing records** (US Census Bureau, public):
  https://www2.census.gov/programs-surveys/acs/data/pums/2022/1-Year/csv_hus.zip, 248 MB, to be put in `improved/inputs/pums/`.

## Running

Python 3.11 with pandas, numpy and beautifulsoup4; R with fixest for the first test. From `improved/`:

    python3 test/run_tests.py <empty scratch folder>        # made-up files, under a minute
    python3 test/second_chain.py <empty scratch folder>     # made-up files, a second implementation, a few minutes
    python3 code/s2_acs_cells.py inputs/pums/csv_hus.zip out/acs_cells.csv
    python3 code/check_paper.py out/acs_cells.csv out/checks.txt

The steps that need the Comscore records are in `improved/README.md`. No program calls a paid model or needs a key.
