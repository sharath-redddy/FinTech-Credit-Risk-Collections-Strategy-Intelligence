# Checkpoint 3B — Risk analytics methodology

Reporting date: 2026-06-30 (synthetic portfolio). This checkpoint changes analytics and prediction-export exposure, not model fitting or probabilities. Run base analytics, then strategy analytics, then pytest. Do not refresh dashboards until checkpoint 5.

## Current portfolio
One row per originated loan. Latest snapshot at/before cutoff is authoritative for balance, DPD, default and write-off flags; reconciled to the clean loan table. Nonclosed loans require a cutoff snapshot; closed loans retain terminal snapshots. Loan and application joins are validated. Gross `current_outstanding` retains written-off principal for historical reconciliation, while `ead` is zero for closed and written-off loans. Eligible exposure includes Active and Defaulted statuses. `realized_principal_write_off` is the unpaid principal on written-off loans; no post-write-off recovery is simulated. It is not accounting net loss. Cumulative default and write-off rates use all originated loans. Default includes write-offs.

PAR30/60/90 use inclusive thresholds >=30/60/90 and eligible outstanding principal as denominator. Zero denominator is reported as zero. The executive file additionally reports count-based delinquency rates (`dpd30_loan_rate`, etc.). Bucket labels retain original generator boundaries (1–30, 31–60, 61–90), so a loan at exactly 30 DPD belongs to the 1–30 bucket and is included in PAR30. Default takes precedence at 90 DPD when the default event has occurred. Repayment completion uses installments due by cutoff; absent installments are zero, not missing. Repayment fields represent the fixed observation cutoff, not historical backtests.

## Loss illustrations (INR)
- `pd_score` / `behavioral_risk_proxy`: rule-based current risk indicator, not calibrated forward PD. Base risk by underwriting band (0.035, 0.085, 0.18, 0.33), multiplied by product, employment, DTI and credit-score factors already in source. DPD floors 0.24 at 30, 0.38 at 60, 0.55 at 90; capped 0.85 for nondefaulted loans, 1 for already-defaulted loans. This is a heuristic, with no empirically established horizon. For already-defaulted loans the 1 multiplier is conditional loss given known default, not future default prediction.
- `expected_credit_loss` / `final_expected_credit_loss`: behavioral proxy × fixed LGD 0.60 × eligible outstanding principal. Both fields are identical. The primary strategy and executive loss metric uses current behavior, not origination PD.
- `origination_pd_6m` / `predicted_default_probability`: checkpoint 3A six-month origination probability. `model_expected_credit_loss` multiplies this by current eligible exposure and fixed LGD. This is an illustration, NOT an estimate of conditional future risk from the cutoff. Prediction source and censored target are preserved; immature target remains NULL. The strategy script migrates the existing prediction export EAD and ECL without changing probabilities or risk bands; future model runs use the same eligible exposure convention.
- `flat_daily_ecl_benchmark`: checkpoint 2B daily series uses a constant 10% risk assumption × 60% LGD × eligible daily outstanding. Its old CSV field name is retained for downstream compatibility. It is a separate benchmark, not a behavioral or origination estimate; it should not be compared as an identical measure. Historical behavioral PD/ECL is not yet generated. Dashboard labels must be updated in checkpoint 5.
- No discounting, macroeconomic scenarios, lifetime forecast or regulatory accounting treatment is modeled. The 60% LGD is an assumption, not an estimated recovery model.

## Vintage
Calendar origination cohort and reporting month end; MOB 0 is origination calendar month, not an elapsed full month. Only months through the reporting cutoff are emitted. `cohort_size` is fixed original cohort; `loans_observed` counts month-end snapshots, which can decline after closure. `cumulative_default_rate` counts loans with default_date <= month end divided by original cohort size, including loans subsequently written off. `dpd30_rate` etc are point-in-time delinquent loan counts excluding write-offs divided by original cohort size, not cumulative default rates. Outstanding balance excludes written-off exposure. Closure is treated as no longer exposed. These are not exposure-weighted PAR. This distinction requires dashboard refresh and label review.

## Roll rates
Only consecutive calendar month-end snapshots for the same loan qualify. Off-month-end terminal snapshots and missing months are not silently treated as monthly transitions. `transition_eligible_count` is the count with both comparable snapshots in a previous-bucket/month group. Rates sum to 1 within that group. `transition_type` indicates forward, cure/improvement or unchanged. The metric is conditional on observed paired snapshots; closure exits without a month-end snapshot are excluded, so it is not a full competing-risk transition matrix. Written-off snapshots can remain in the observed history. No gap imputation.

## Collections and alerts
Collections are filtered to cutoff; recoverable value bounded by outstanding balance. Legacy priority weights remain heuristic and will be revisited in checkpoint 4. Alerts are global portfolio alerts; dashboard filter behavior will be labeled in checkpoint 5. Model risk bands remain origination risk indicators, not current delinquency labels. Policy simulations and fairness metrics remain pending.

## Execution (from project root)
```
python -m compileall -q src tests
python -m src.analytics.create_analytics_marts
python -m src.analytics.create_credit_risk_strategy_marts
python -m pytest -v
```
Tests require refreshed local outputs. Do not regenerate datasets or retrain solely for this update. Full pipeline remains in existing order. Cloud SQL parity, Power BI DAX and Streamlit labels remain unverified pending checkpoint 5. Windows-generated probabilities may differ from the reference environment, so origination loss illustration and risk-band-dependent alerts may differ too.
