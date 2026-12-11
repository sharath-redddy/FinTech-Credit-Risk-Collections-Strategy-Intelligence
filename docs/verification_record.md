# Verified reference execution (Windows, December 11, 2026)

Evidence supplied by the project owner: checkpoint 2 raw validation 91 PASS, 6 WARN, 0 FAIL; 8 tests passed; checkpoint 3A 12 tests passed, model comparison and manifest printed; checkpoint 3B 17 tests passed, executive/mart output printed; checkpoint 4 22 tests passed, all business outputs printed; checkpoint 5 26 tests passed in 15.64 seconds, 19 input contracts validated. The dashboard screenshot reconciled all eight headline KPIs. See README for exact reference financial values and model metrics.

Random Forest grouped AUC 0.7900135836187339; temporal AUC 0.7865285419369947, AP 0.23623524489515263, recall 0.5564516129032258, Brier 0.052832419737126275. Threshold 0.10. Temporal training 2,180; testing 6,065; repeated temporal customers 467. Grouped validation checks disjoint customers. 10,927 mature labels and 10,766 immature records under the historical implementation; corrected censoring counts require the new validation manifest. Results may vary with dependency versions.

Final consolidation compilation passed; the original assistant-environment clean-build attempt timed out.

## Subsequent verification

- Commit `17c9101`: [GitHub Actions run #3](https://github.com/sharath-redddy/FinTech-Credit-Risk-Collections-Strategy-Intelligence/actions/runs/48800807216) passed dependency installation, compilation, full clean-checkout pipeline, acceptance tests and report publication.
- Streamlit: the owner supplied a rendered overview with matching headline KPIs and reported all tabs and filters working after local regeneration. Full local terminal acceptance output was not supplied.
- Power BI: updated PBIX published in commit `27837cb`; five screenshots show updated reporting labels. Independent DAX/relationship and refresh verification is not established by static screenshots.
- BigQuery: the owner supplied final live execution logs on December 11, 2026: 19/19 regenerated tables loaded with verified row counts; 5/5 SQL scripts completed, including assertions for unique strategy loans, ECL reconciliation, recovery bounds, Python/SQL KPI parity and roll-rate row sums. This is owner-supplied execution evidence, not independent cloud access.
- Historical reference model metrics above are not a fresh measurement after the correction.

- Commit `7e5628d`: [CI run #8](https://github.com/sharath-redddy/FinTech-Credit-Risk-Collections-Strategy-Intelligence/actions/runs/48810703867) passed after screenshot and README publication.
