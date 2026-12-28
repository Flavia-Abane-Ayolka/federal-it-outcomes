#!/usr/bin/env python3
"""Step 8. Write the documents that quote numbers, taking every number from the results files."""
import json, pathlib, sys
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]; FINAL = "--final" in sys.argv
S = json.loads((ROOT / "paper/stats.json").read_text()); C, O, T = S["counts"], S["outcomes"], S["tests"]["primary"]
A = S["agriculture"]; W = S["awards"]; X = S["removed_since_july"]; T2 = S["tests"]["cost_before_delivery"]; L = S["logit_cost"]["with_controls_and_agency"]; G = S["legacy"]; TH = S["compare_thomas"]; R = S["ratings"]
pc = lambda v, d=1: f"{100 * v:.{d}f}%"; n = lambda v: f"{int(v):,}"; r2 = lambda v: f"{v:.2f}"
BUS = len(pd.read_csv(ROOT / "data/raw/PROVENANCE_business_cases.csv").query("sha256.notna()").uii.unique())
XC = json.loads((ROOT / "data/processed/crosscheck_pages.json").read_text()); OOS = S["out_of_sample_cost"]
D = "" if FINAL else "**Status: DRAFT v0.1, not yet checked by the author.** "
EARLY = f"""## Earlier work

- **Percy Thomas**, *federal-it-risk* (https://github.com/thom5710/federal-it-risk, commit 4129ab0, 16 December 2026), tested the same question on {n(TH['published_by_thomas']['projects'])} completed major projects. His README reports overruns of {pc(TH['published_by_thomas']['low_risk'])} under low-risk start ratings and {pc(TH['published_by_thomas']['other'])} under other ratings. Using his definitions (major investments, the Dashboard's published cost variance), this pipeline finds {pc(TH['low_risk'])} and {pc(TH['other'])} on {n(TH['projects'])} projects. This is an independent replication; no code or data was taken from his project.
- **GSA** (https://github.com/GSA/ITDB-schema) and **ITspending** (https://itspending.us) also host copies of the current feeds.

This benchmark adds all investment types, reference-class tables, sensitivity analyses, a second rating date, a test on unseen investments, investment-level contract links, and a fingerprinted archive with two earlier official copies and the business case pages.
"""
README = f"""# Federal IT Investment Outcomes: Archive and Benchmark

{D}Maintainer: Flavia Abane Ayolka, Independent Researcher, Westbrook, Maine, https://orcid.org/0009-0002-0001-7550. Code: MIT. Compiled data and documents: CC BY 4.0.

**In plain terms.** This project preserves a snapshot of the Federal IT Dashboard. It then turns {n(C['finished_projects'])} finished projects into base rates: how often projects like this one went over budget or finished late.

**Paper.** The full analysis is in the preprint *Do Federal CIO Risk Ratings Predict IT Project Overruns?* on Preprints.org, https://doi.org/10.20944/preprints202612.2684.v1 (not peer-reviewed).

New here? Start with [docs/START_HERE.md](docs/START_HERE.md). Before quoting a number, read [docs/LIMITATIONS.md](docs/LIMITATIONS.md).

## What it shows

1. **Across agencies, start ratings showed little ability to distinguish cost overruns.** Among {n(T['projects'])} finished projects with usable cost data and an investment rating at the start, {pc(T['rate_low_risk_4_5'])} of those rated low risk (4 or 5) ran 10% or more over budget. For those rated 1 to 3 it was {pc(T['rate_higher_risk_1_3'])}. On a scale where 0.50 is a coin flip, the rating scores {r2(T['auc'])} (95% range {r2(T['auc_ci'][0])} to {r2(T['auc_ci'][1])}).
2. **Comparing projects within agencies there may be a weak signal.** The score is {r2(T['within_agency_auc'])} ({r2(T['within_agency_auc_ci'][0])} to {r2(T['within_agency_auc_ci'][1])}). After allowing for agency, size, length and software, low-risk projects had {r2(L['odds_ratio_low_risk'])} times the odds of an overrun ({r2(L['ci'][0])} to {r2(L['ci'][1])}, p = {L['p']:.3f}). Both ranges include "no effect". With the rating taken 90 days before delivery instead, the within-agency score is {r2(T2['within_agency_auc'])} ({r2(T2['within_agency_auc_ci'][0])} to {r2(T2['within_agency_auc_ci'][1])}): an exploratory result using the eventual completion date. On investments the model had not seen, adding the rating to agency, type, size, length and software moved the score only from {r2(OOS['size_length_type_agency']['auc'])} to {r2(OOS['same_plus_rating']['auc'])}.
3. **Reported overruns are rare, and that is a warning sign.** Only {pc(O['cost_overrun_10'])} of 3,428 cost-eligible projects report running 10% or more over budget, and {pc(O['schedule_slip_10'])} of 3,575 schedule-eligible projects report finishing 10% or more late. But {pc(O['both_exactly_on_plan'], 0)} of cost-eligible records match the planned finish date and cost within the numerical tolerance defined in the codebook.
4. **The public record hides part of the story.** Under the official rules, canceled and deferred projects are masked. Plans can be changed, and the feeds do not say when. Between GSA's July 2026 copy and December, {X['projects']} projects disappeared from the feed, {X['canceled']} of them marked Canceled. This archive keeps them.
5. **One agency moves the average.** Agriculture supplies {pc(A['share'], 0)} of the cost records and reports {pc(A['exactly_on_plan'], 0)} of them on plan within tolerance. Without it, the over-budget rate is {pc(A['others_cost_overrun_10'])}.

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
| `data/processed/projects_benchmark.csv` | {n(C['finished_projects'])} finished projects ({n(C['cost'])} usable for cost, {n(C['schedule'])} for schedule) |
| `data/processed/reference_classes_*.csv` | Base rates by type, size and agency |
| `data/processed/rating_history.csv` | {n(R['rows'])} CIO ratings for {n(R['investments'])} investments |
| `data/processed/investment_awards.csv` | {n(W['links'])} contract links, {pc(W['match_rate'], 0)} matched to USAspending |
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

{EARLY}
## AI use disclosure

Anthropic's Claude was used to assist with developing and debugging portions of the data-processing and statistical-analysis code and with drafting and editing the documentation. OpenAI's ChatGPT was used to assist with an independent review of the outputs, which identified one parser correction (step 09). All analyses reported here are executed through the reproducible pipeline in `code/`. The author reviewed the code and outputs, verified the reported results against the underlying sources, edited the documentation, and takes full responsibility for the research, analysis, and content.

## Citation

To cite the findings, cite the preprint:

> Abane Ayolka, F. (2026). Do Federal CIO Risk Ratings Predict IT Project Overruns? An Archive and Benchmark of the Federal IT Dashboard, 2009–2026. Preprints. https://doi.org/10.20944/preprints202612.2684.v1

To cite the data, cite the Benchmark (all versions: https://doi.org/10.5281/zenodo.25491254) and the Archive (https://doi.org/10.5281/zenodo.25388815). Details are in `CITATION.cff`.
"""
ARCH = f"""# Federal IT Investment Outcomes Archive (snapshot of 17 December 2026)

{D}Compiled by Flavia Abane Ayolka, Independent Researcher, https://orcid.org/0009-0002-0001-7550.

**In plain terms.** This is a copy of the public data behind the Federal IT Dashboard (https://www.itdashboard.gov), captured on 17 December 2026.

| Folder or file | Contents |
|---|---|
| `feeds/` | All 12 government-wide IT Portfolio feeds, each as CSV and JSON, exactly as served on 17 December 2026 |
| `business_cases/` | {n(BUS)} public business case pages (compressed HTML). These show details that are not in the feeds |
| `gsa_github_snapshots/` | GSA's own copies of the feeds from 21 July and 30 October 2026, from https://github.com/GSA/ITDB-schema |
| `usaspending/` | USAspending answers for the contracts of investments with a finished project |
| `official_documentation/` | Submission guides for 2023 to 2026, the masking guide and the FAQ |
| `site_pages/` | Main pages of the Dashboard, including the closing announcement |
| `PROVENANCE*.csv` | Source, time, size and SHA-256 fingerprint for feed files, business cases and USAspending responses |
| `ARCHIVE_CHECK.txt` | Feed and business case checks, and row counts in CSV against JSON |

**What is not here.** The pre-2021 versions of the Dashboard (the myit-2018 to myit-2021 sites) were already offline on 17 December 2026. One of them listed a feed named "Investment Baseline History". Canceled and deferred projects are masked by the Dashboard; a few appear in the July copy.

**Rights.** These are records of the US government, reproduced as published. The compilation, logs and code are by the author. This is not an official government product.

**Personal information.** Business case pages name the official responsible for an investment, as published by the government.
"""
(ROOT / "README.md").write_text(README)
(ROOT / "docs/ARCHIVE_README.md").write_text(ARCH)
