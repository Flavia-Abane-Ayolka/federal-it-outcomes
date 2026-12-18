# Codebook

*Plain-language header: what every column means. Keep it open while you check the data.*

## projects_benchmark.csv (one row per finished project)

| Column | Meaning | Source |
|---|---|---|
| record_id | Unique project key (`agencyProjectId`) | Projects feed |
| project_id | The agency's own project number; not unique | Projects feed |
| uii | Unique Investment Identifier, the key that links all tables | Projects feed |
| investment_name, agency, project_name | Names as published | Projects feed |
| investment_type | Major, Standard or Non-major | Projects feed, shortened |
| software_project | Whether the agency calls it a software project | Projects feed |
| status_as_published | "Completed" or "Complete" | Projects feed |
| record_style | "current", or "legacy (no plan on file)" for status "Complete" | Computed |
| planned_start, planned_end | The plan now on file; may have been changed | Projects feed |
| actual_start, actual_end | Reported dates | Projects feed |
| planned_days | planned_end minus planned_start | Computed |
| slip_days | actual_end minus planned_end; positive is late | Computed |
| schedule_slip_pct | slip_days / planned_days x 100 | Computed |
| planned_cost_musd, actual_cost_musd | Millions of dollars | Projects feed |
| cost_overrun_pct | (actual / planned - 1) x 100; positive is over budget | Computed |
| size_band | Planned cost group | Computed |
| cost_overrun_10, cost_overrun_30 | 1 if over budget by at least 10% or 30%; blank if not in the cost benchmark | Computed |
| schedule_slip_10, schedule_slip_30 | 1 if late by at least 10% or 30% of planned length; blank if not in the schedule benchmark | Computed |
| rating_at_start, rating_at_start_date | Last CIO rating on or before actual_start (1 high risk, 5 low risk) | Rating feed, linked |
| rating_before_delivery, rating_before_delivery_date | Last CIO rating at least 90 days before actual_end | Rating feed, linked |
| ratings_during_project | Ratings dated between actual start and end | Computed |
| rating_comments_mentioning_rebaseline_during_project | Of those, comments with the word "rebaseline" in any spelling. A keyword match, not a confirmed event | Computed |
| investment_contracts_listed | Contracts the investment lists | Contracts feed |
| investment_awards_matched, investment_award_total_musd, investment_suppliers | Matched USAspending contracts, their total and number of suppliers, for the whole investment. Vehicles are excluded from totals | USAspending |
| published_* | The Dashboard's own variance values, with its own sign (negative is bad) | Projects feed |
| record_updated | When the agency last changed the record | Projects feed |
| in_cost_benchmark, in_schedule_benchmark | Whether the row counts in each base rate | Computed |
| flag_actual_equals_plan | Finish date matches and absolute cost difference in millions is at most 0.000001 + 0.00001 × absolute planned cost | Computed |
| flag_suspected_unit_error | Actual is 100 times the plan or more, 1/100 or less, or the plan is over $10 billion | Computed |
| flag_end_after_last_update | The "actual" finish date is later than the last record update | Computed |
| flag_no_usable_cost | Planned or actual cost is missing or zero | Computed |
| flag_possible_duplicate | Same investment, name, costs and dates as an earlier row | Computed |

## reference_classes_*.csv

`projects`, `investments`: how many are in the class. `share_cost_overrun_10`: share over budget by 10% or more, with `cost_ci_low` and `cost_ci_high` (95% range). `cost_overrun_p50` to `p95`: the overrun, in percent, that 50% to 95% of projects stayed at or below. `schedule_*`: the same for lateness. `share_actual_exactly_equals_plan`: how often the result matches the plan exactly. `usable`: "thin" means too few projects to rely on.

## rating_history.csv

One row per investment per rating. `mentions_rebaseline` and `mentions_replan` are keyword matches in the CIO comment.

## rebaseline_mentions.csv

The full comments behind those matches. Some say that no rebaseline was needed, so read them before counting.

## investment_awards.csv

One row per investment and contract number. `match_status` says how it was matched. Amounts are total obligations from USAspending on the fetch date.
