# Federal IT Investment Outcomes: Archive and Benchmark

Maintainer: Flavia Abane Ayolka, Independent Researcher, Westbrook, Maine, https://orcid.org/0009-0002-0001-7550. Code: MIT. Compiled data and documents: CC BY 4.0.

**In plain terms.** This project preserves a snapshot of the Federal IT Dashboard. It then turns 4,284 finished projects into base rates: how often projects like this one went over budget or finished late.

**Paper.** The full analysis is in the preprint *Do Federal CIO Risk Ratings Predict IT Project Overruns?* on Preprints.org, https://doi.org/10.20944/preprints202612.2684.v1 (not peer-reviewed).

New here? Start with [docs/START_HERE.md](docs/START_HERE.md). Before quoting a number, read [docs/LIMITATIONS.md](docs/LIMITATIONS.md).

## What it shows

1. **Across agencies, start ratings showed little ability to distinguish cost overruns.** Among 1,471 finished projects with usable cost data and an investment rating at the start, 9.2% of those rated low risk (4 or 5) ran 10% or more over budget. For those rated 1 to 3 it was 8.1%. On a scale where 0.50 is a coin flip, the rating scores 0.48 (95% range 0.42 to 0.55).
2. **Comparing projects within agencies there may be a weak signal.** The score is 0.55 (0.49 to 0.61). After allowing for agency, size, length and software, low-risk projects had 0.60 times the odds of an overrun (0.35 to 1.03, p = 0.062). Both ranges include "no effect". With the rating taken 90 days before delivery instead, the within-agency score is 0.56 (0.51 to 0.62): an exploratory result using the eventual completion date. On investments the model had not seen, adding the rating to agency, type, size, length and software moved the score only from 0.71 to 0.72.
3. **Reported overruns are rare, and that is a warning sign.** Only 5.2% of 3,428 cost-eligible projects report running 10% or more over budget, and 4.6% of 3,575 schedule-eligible projects report finishing 10% or more late. But 56% of cost-eligible records match the planned finish date and cost within the numerical tolerance defined in the codebook.
4. **The public record hides part of the story.** Under the official rules, canceled and deferred projects are masked. Plans can be changed, and the feeds do not say when. Between GSA's July 2026 copy and December, 60 projects disappeared from the feed, 9 of them marked Canceled. This archive keeps them.
5. **One agency moves the average.** Agriculture supplies 30% of the cost records and reports 89% of them on plan within tolerance. Without it, the over-budget rate is 7.2%.

![Overruns by rating](paper/figures/fig1_overrun_by_rating.png)

*Figure 1. Share of eligible projects with start ratings (1,471 for cost and 1,507 for schedule) that ended 10% or more over budget (left) or late (right), by the rating in force on the start date. Lines are 95% ranges from resampling investments. Hollow grey points rest on fewer than 25 investments; no range is shown where no project overran.*

![Prediction strength](paper/figures/fig2_prediction_strength.png)

*Figure 2. How well ratings rank projects by outcome, for two outcomes and two rating dates.*

![Reference classes](paper/figures/fig3_reference_classes.png)

*Figure 3. Base rates by investment type and planned cost. Paired counts give the cost and schedule denominators, respectively. Classes with fewer than 30 projects or 10 investments are left out.*

## Use a base rate in three steps

1. Open `data/processed/reference_classes_type_size.csv`. Find the row for the project's investment type and planned cost.
2. Read `share_cost_overrun_10`. That is how often similar finished projects reported going 10% or more over budget. `cost_overrun_p95` is the overrun that 95% stayed at or below.
3. Use these as historical estimates with uncertain bias. Canceled projects are hidden, and plans may have been reset. Compare with the version that leaves out Agriculture.

## What is here

| Path | Contents |
|---|---|
| `data/processed/projects_benchmark.csv` | 4,284 finished projects (3,428 usable for cost, 3,575 for schedule) |
| `data/processed/reference_classes_*.csv` | Base rates by type, size and agency |
| `data/processed/rating_history.csv` | 11,170 CIO ratings for 1,773 investments |
| `data/processed/investment_awards.csv` | 8,776 contract links, 87% matched to USAspending |
| `data/processed/rebaseline_mentions.csv` | CIO comments that mention a rebaseline or replan |
| `data/processed/projects_removed_since_july_2026.csv` | Projects no longer on the Dashboard |
| `data/processed/qa_report.txt` | Counts and checks at every stage |
| `code/` | Numbered scripts in run order |

The full raw files are in the separate Archive deposit on Zenodo, because they are too large for GitHub: **Federal IT Investment Outcomes Archive, snapshot of 17 December 2026**, https://doi.org/10.5281/zenodo.25388815

## Run it

```
pip install -r requirements.txt
# download the Archive from https://doi.org/10.5281/zenodo.25388815, unzip it, and copy its contents into data/raw/
python code/04_build_benchmark.py
python code/05_analyze.py
python code/09_crosscheck_pages.py
python code/06_figures.py --final
python code/08_write_docs.py --final
```

Step 05 can take several minutes. Its random seed is fixed, so the numbers repeat.

## Checks done

- The feed checks use a tolerance of 0.1 percentage point for cost and one day for schedule. All eligible records passed.
- Of 3,598 current projects, 2,726 matched a unique project name within an investment on saved pages. All matched within the script’s display tolerances (planned cost in millions within 0.0051 plus 0.1% of displayed magnitude, cost variance within 0.51 percentage point plus 6% of displayed magnitude, schedule within one day). This checks consistency between presentations of the same source.
- SHA-256 checks covered 24 feed files, 804 saved business cases and 152 USAspending responses. The 12 CSV and JSON pairs matched in row count.

## Earlier work

- **Percy Thomas**, *federal-it-risk* (https://github.com/thom5710/federal-it-risk, commit 4129ab0, 16 December 2026), tested the same question on 1,450 completed major projects. His README reports overruns of 9.3% under low-risk start ratings and 8.3% under other ratings. Using his definitions (major investments, the Dashboard's published cost variance), this pipeline finds 9.3% and 8.3% on 1,454 projects. This is an independent replication; no code or data was taken from his project.
- **GSA** (https://github.com/GSA/ITDB-schema) and **ITspending** (https://itspending.us) also host copies of the current feeds.

This benchmark adds all investment types, reference-class tables, sensitivity analyses, a second rating date, a test on unseen investments, investment-level contract links, and a fingerprinted archive with two earlier official copies and the business case pages.

## AI use disclosure

Anthropic's Claude was used to assist with developing and debugging portions of the data-processing and statistical-analysis code and with drafting and editing the documentation. OpenAI's ChatGPT was used to assist with an independent review of the outputs, which identified one parser correction (step 09). All analyses reported here are executed through the reproducible pipeline in `code/`. The author reviewed the code and outputs, verified the reported results against the underlying sources, edited the documentation, and takes full responsibility for the research, analysis, and content.

## Citation

To cite the findings, cite the preprint:

> Abane Ayolka, F. (2026). Do Federal CIO Risk Ratings Predict IT Project Overruns? An Archive and Benchmark of the Federal IT Dashboard, 2009–2026. Preprints. https://doi.org/10.20944/preprints202612.2684.v1

To cite the data, cite the Benchmark (all versions: https://doi.org/10.5281/zenodo.25491254) and the Archive (https://doi.org/10.5281/zenodo.25388815). Details are in `CITATION.cff`.
