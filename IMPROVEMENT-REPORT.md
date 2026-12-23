# Improvement report: The Household Impact of Generative AI

**No estimate of the paper is computed here: not the effect of 1.512 log points, nor any other result.** The browsing records are commercial, so the code has run only on made-up files. The one part that ran on real data gives the 14 Census shares that Table I prints for comparison, and that match was fitted (section 4).

| | |
|---|---|
| Study | The Household Impact of Generative AI: Evidence from Internet Browsing Behavior |
| Authors | Michael Blank, Gregor Schubert, Miao Ben Zhang, 2026 |
| Version used | arXiv 2603.03144, version 1, March 2026, https://arxiv.org/abs/2603.03144 |
| Census score before | 3 of 7: code and data not published; the data are a commercial panel of home computers (Comscore) |
| Census score after | 4 of 7: code now exists for the whole calculation and cannot be run without the Comscore records; mark "our code, not run on the authors' data" |
| Date | 23 December 2026 |
| Done by | Claude Opus 5.6, under the census project's improvement protocol |
| Cost | 5.94 dollars at API list prices: 2.93 for the searches, the code and its checks and 3.01 for the second check and this repository |

## 1. Summary
The study published neither code nor data. This improvement adds code, written from the paper, for the whole way from browsing records to the effect of ChatGPT on leisure browsing (Table VI). The new score means that the calculation is written down and tested on made-up files. It has not run on the real records, so no effect is recomputed.

## 2. What the authors published
The paper, with its four prompts for a language model, and the paper's source on arXiv (text and printed tables, no program). Searched on 23 December 2026: DataCite, which covers Harvard Dataverse, openICPSR, Zenodo and Dryad (nothing); Zenodo (nothing); GitHub, by title and in the accounts of Michael Blank and Gregor Schubert (nothing for this paper); Hugging Face (nothing); the web pages of the three authors and the data site of two of them (the paper only). OSF was not asked, because it now refuses scripts; an earlier search, on 22 December 2026, gave no result. The copy on SSRN was not opened.

## 3. What was improved
- Labelling of websites (`code/s1_label_sites.py`): it writes the requests for a language model and turns the answers into labels. It calls no model and needs no key. The prompts are the authors' text and must be pasted from the paper.
- The target of the survey weights, from the public file of the American Community Survey (`code/s2_acs_cells.py`). This is the one step that ran on real data.
- Browsing records to household quarters (`code/s3_household_quarters.py`).
- Sample, weights, outcomes, exposure to ChatGPT and controls (`code/s4_sample_and_variables.py`).
- Tables V, VI and IA.2, with a comparison to the printed values (`code/s5_tables.py`).

## 4. How it was checked
**On made-up files only:**
- 37 tests, all passed (`test/RESULT.txt`). The planted effects come back exactly, and a plain regression misses them, as built. Every group of households made to be dropped leaves at its step. The estimates and errors equal those of the R package fixest.
- A second implementation of the whole chain, written by a second checker without reusing the code, on two other made-up panels (`test/second_chain.py`). The households kept, the estimates, the errors and the counts agree for the default and for each of the 12 other settings.

**On the paper's printed numbers:**
- The 14 survey shares of Table I are equal to two decimals (`out/checks.txt`). **This is a fitted match, not an independent check.** The first two versions missed the limit of 0.5 percentage point: 12.37 percent against 11.33 for the top income group, then 14.47 against 13.94 for the lowest. Three definitions that the paper does not state were then chosen because they give the printed column: (1) internet use means paid internet access; (2) income is taken as reported, without the inflation factor of the file; (3) an income of exactly 200,000 is counted below the top group. With the first two alone the largest gap is 0.34 point, so the third only makes the last two shares equal.
- The printed tables agree with each other: the reduced form over the first stage gives the printed effects within rounding (1.512 for leisure, in a range of 1.462 to 1.595), and the square of the printed t (103.6) gives the first-stage F of 104. This tests the reading of the tables, not our code.

None of these checks tests the main result.

## 5. What it does not do
It does not reproduce the effect of 1.512 log points or the 42,886 observations. It does not label any website: that needs a paid model, which was not called. It does not cover the model of time use behind the efficiency gain of 76 to 176 percent, nor the figures by quarter.

## 6. Choices the paper does not state
The largest is **how 199,783 computers become 42,886**. The paper gives no rule for this step. **The rule in the code is our assumption**, and it is marked so in the code, in the count of computers it writes and in `out/choices.tsv`. It says that a household stays when it has leisure, productive and mixed browsing in both 2022 and 2024, a positive exposure in 2021, and at least one other household in its income, age and metro cell. The printed tables are compatible with it: all columns have the same count, and 988 more households remain in the table that does not use exposure. The count itself could not be checked, and another rule could give another effect.

Four more are on the way to the main result: which of two filters printed in the paper applies (the default is the one in the text; the 199,783 belongs to the other, in Table IA.1), how the quarters of a year are joined, whether the regressions are weighted, and how the exposure of a content category is averaged. All defaults, reasons and switches are in `out/choices.tsv`.

## 7. How to get the data
The records are Comscore's, sold commercially. The paper states no terms of access. The version offered to universities through WRDS has fewer households and only the main site of each session, so by the paper's description it is not enough. The survey file is a public download of the US Census Bureau (address and terms in `inputs/SOURCES.tsv`). The labels of the 160,000 websites are held by the authors. Nothing was requested. The repository holds no data.

## 8. How to run it
From the folder `improved/`. Python 3.11 with pandas, numpy and beautifulsoup4; R with fixest for the tests.

    python3 test/run_tests.py <empty scratch folder>
    python3 test/second_chain.py <empty scratch folder>
    python3 code/s2_acs_cells.py inputs/pums/csv_hus.zip out/acs_cells.csv
    python3 code/check_paper.py out/acs_cells.csv out/checks.txt
    python3 code/run_all.py <data> <work> <out>

The last line needs the Comscore records; `README.md` describes the files.

## 9. Files
There is no `original/` folder: the authors published no files. `code/`: the programs, the printed values, and three files where the paper's prompts are to be pasted. `test/`: the made-up panels, the tests and their result. `out/`: choices, checks and the survey shares. `inputs/`: where the public file and the prompts come from. No input data and no text of the authors.
