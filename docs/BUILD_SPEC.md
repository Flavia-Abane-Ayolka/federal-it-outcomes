# Build spec

*Plain-language header: the one-page plan the code follows. You do not need to open it unless you want the technical detail.*

- **Archetypes:** open dataset (Archive) plus benchmark (reference-class tables).
- **Question:** Did the agency's own risk rating, made before the result was known, predict whether a federal IT project overran?
- **Unit:** project (benchmark); as-published row (archive).
- **Population:** every project in the public Projects feed with an actual completion date.
- **Cost overrun:** (actual cost / planned cost - 1) x 100. Positive means over budget. The Dashboard publishes the opposite sign.
- **Schedule slip:** days finished after the planned end, divided by planned duration. Positive means late.
- **Thresholds:** 10% and 30%, the Dashboard's own Low, Medium and High limits.
- **Rating:** last CIO rating on or before the actual start date (primary); last rating at least 90 days before actual completion (secondary). 1 is high risk and 5 is low risk.
- **Primary test:** rating at start against cost overrun of 10% or more; AUC, overall and within agency.
- **Uncertainty:** 2,000 resamples of whole investments. Reference-class tables use Wilson intervals widened for clustering.
- **Reference class:** investment type by size band (under $1M, $1M to $5M, $5M to $20M, $20M and over). Thin when fewer than 30 projects or 10 investments.
- **Changed from the brief:** "counts rebaselines" was replaced, because the public data do not contain rebaseline events.
- **Licenses:** code MIT; compiled data and documents CC BY 4.0; the underlying federal records are US government works.
