# Checkpoint 5: Warehouse and dashboards

## BigQuery
The canonical SQL files no longer regenerate from stale embedded SQL. This implementation publishes cleaned CSVs and Python marts with explicit column contracts, then independently aggregates portfolio KPIs in SQL and checks parity. It does not independently rebuild all Python marts in SQL. Existing warehouse consumers should review changed schemas, especially the segment and collections aliases. Use a dedicated sandbox GCP project/datasets. Authenticate via `gcloud auth application-default login` and enable BigQuery API; grant appropriate dataset and job permissions. Run `python -m src.warehouse.load_processed_data_to_bigquery --validate-only` locally. Then `python -m src.warehouse.load_processed_data_to_bigquery --project-id YOUR_PROJECT --location US --execute-sql` for a new empty warehouse. Existing populated tables intentionally fail unless `--replace` is passed; that flag truncates each destination table, not atomically. Do not use against production. Verify location and backup first. No credentials are stored. SQL assertions run only with live access.

## Power BI Desktop
Keep the original PBIX and make a separate working copy. In Transform Data > Data source settings, change each CSV path to the current project folder; inspect Applied Steps for outdated column selections/types. Load strategy, collections, roll-rate, vintage, policy and fairness marts. Strategy grain is one row per loan; collections queue one row per queued loan; roll-rate and vintage are aggregated facts and must not be joined on loan ID. Use separate dimensions and single-direction one-to-many filters; avoid fact-to-fact many-to-many. Preserve visuals and replace measures below (rename table reference to actual model name). Set percentages to percent and monetary values to INR. Use global alert/policy labels. Fairness and channel outputs are global; do not imply filters apply. Review all 5 pages and compare cards to executive KPI CSV. Vintage: use cumulative_defaults/cohort_size at a single month-on-book per cohort, not sum across time. Roll rates: use transition_count divided by denominator once per snapshot_month and previous_bucket; avoid summing repeated denominator. Check slicers and refresh, save as separate corrected PBIX. No Desktop execution performed here.

```dax
Outstanding = SUM('mart_credit_risk_strategy'[ead])
Total Loans = DISTINCTCOUNT('mart_credit_risk_strategy'[loan_id])
Active Loans = CALCULATE([Total Loans], KEEPFILTERS('mart_credit_risk_strategy'[loan_status] IN {"Active", "Defaulted"}))
Default Rate = DIVIDE(SUM('mart_credit_risk_strategy'[default_flag]), [Total Loans])
Write Off Rate = DIVIDE(SUM('mart_credit_risk_strategy'[write_off_flag]), [Total Loans])
PAR30 = DIVIDE(CALCULATE([Outstanding], KEEPFILTERS('mart_credit_risk_strategy'[days_past_due] >= 30)), [Outstanding])
PAR60 = DIVIDE(CALCULATE([Outstanding], KEEPFILTERS('mart_credit_risk_strategy'[days_past_due] >= 60)), [Outstanding])
PAR90 = DIVIDE(CALCULATE([Outstanding], KEEPFILTERS('mart_credit_risk_strategy'[days_past_due] >= 90)), [Outstanding])
Behavioral Illustrative ECL = SUM('mart_credit_risk_strategy'[final_expected_credit_loss])
Origination PD Illustrative ECL = SUM('mart_credit_risk_strategy'[model_expected_credit_loss])
Realized Principal Write Off = SUM('mart_credit_risk_strategy'[realized_principal_write_off])
```

## Streamlit
`python -m streamlit run streamlit_app/app.py`. Confirm all tabs render, filters change exposure KPIs, alerts remain labeled global, policy recommendation is not fabricated and fairness data is shown. Behavioral ECL is uncalibrated; origination PD is six-month and not a current behavioral PD. Current reporting date is historical synthetic data. Input validation catches required columns and selected cross-file mismatches, not every possible stale file.
