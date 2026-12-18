# Limitations

*Plain-language header: an honest list of what this project cannot tell you. Read it before quoting any number. You should be able to explain each point.*

1. **Canceled and deferred projects are hidden.** The official guide says projects marked Not Started, Canceled or Deferred are masked from the public (`data/raw/official_documentation/BY_2026_Masking_Logic_One_Pager.pdf`). The worst outcome, a project that was stopped, is therefore missing. These rates describe observed completions only.
2. **The plan on file may not be the original plan.** Agencies may change a project's planned cost and dates through a "Baseline Change Event". The public feeds show only the current plan. They do not say whether, when or how often it was changed. **This project therefore cannot count rebaselines.** It offers two partial signals instead: rating comments that mention a rebaseline, and projects matching the recorded plan within tolerance.
3. **The numbers are self-reported.** Agencies enter their own costs and dates. No one audits them in this data.
4. **"Never" is not "no risk".** A project that reports exactly on plan may have been perfectly run, or may have had its plan updated to match.
5. **Most rating history starts in 2021.** A rating made before the start exists for fewer than half of finished projects. Older ratings were on earlier Dashboard sites that are now offline.
6. **Ratings belong to investments, not projects.** One investment can hold many projects. They share one rating.
7. **Agencies rate differently.** A 4 at one agency may not mean the same as a 4 at another. Compare within an agency where you can.
8. **686 older records have no plan on file.** They use the status "Complete" instead of "Completed". Their published variances contradict each other in sign, so the plan cannot be rebuilt. They are in the table but not in the base rates.
9. **Contracts link to investments, not to projects.** A contract total cannot be read as a project's cost.
10. **A few agencies dominate.** Agriculture alone supplies 30% of the cost records and almost never reports an overrun. Tables without it are provided.
11. **This is not a causal study.** A rating could also change how a project is managed, which would change its result.
12. **The main test is not the first of its kind.** See related work in the README. The test was chosen after that work was public, so it is a check and an extension, not a new discovery.
13. **Some typing mistakes remain.** Seven records with impossible cost ratios are flagged and left out. Others cannot be detected. For example, one small GSA project (ROCIS/RegInfo, Agile5) shows a plan of almost $2 billion. Do not quote dollar totals from this data.
