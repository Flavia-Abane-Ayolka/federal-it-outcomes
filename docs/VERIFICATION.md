# Verification record • 18 December 2026

Steps 04 and 05 were rerun in a clean output directory using the supplied archive. The processed CSVs, QA report and complete stats.json matched the submitted versions byte for byte. The primary AUC was independently computed with sklearn.metrics.roc_auc_score as 0.483715. None of the 1,471 assigned primary ratings postdated the actual start.

Across 303 investments and 21 agencies, 50 of 545 projects rated 4–5 and 75 of 926 rated 1–3 exceeded or reached a 10% overrun. The difference (1–3 minus 4–5) was −1.08 percentage points with a 95% investment bootstrap interval of −6.02 to +3.42. Ratings 1–2 account for just 35 projects. Their zero observed cost events are inconclusive.

All ten checklist examples match the archived project feed at the stated precision. Eight were located in saved business case tables. The Foundation Services O&M and RPA CY 2025 DME examples were checked in CSV and JSON only. HUD Single Family Housing ratings were 2 on October 31, 2024, 3 on November 29 and 5 on January 3, 2025. The November comment links improvement to FHA Catalyst re-baselining.

Step 09 originally failed to parse eight scientific-notation percentages. The corrected parser restores all eight matches within tolerance. The other 872 current projects lacked a unique page match under this rule. The comparison does not establish source accuracy.

Of 3,428 cost-eligible rows, 1,918 meet the plan-match tolerance and 1,910 match strictly in the exported data. The historical flag and results retain the original tolerance.

All 980 logged SHA-256 values matched (24 feed files, 804 pages and 152 uncompressed spending responses). CSV and JSON row counts matched for all 12 feeds. Other snapshot files have packaging checksums only. These checks do not establish authenticity at download or completeness of award searches.

The July snapshot includes 60 projects absent in December, nine marked canceled. These are kept separately from the December outcomes. The prior-study values under published_by_thomas are constants from the source draft. External confirmation of those figures remains outstanding. The analysis uses archived records and does not certify live pages.

Addendum, 18 December 2026. The prior-study values were checked against the README of github.com/thom5710/federal-it-risk at commit 4129ab0 (16 December 2026): 1,450 completed projects, 9.3% versus 8.3%. They match the constants used here, and the replication statement was restored to the README.
