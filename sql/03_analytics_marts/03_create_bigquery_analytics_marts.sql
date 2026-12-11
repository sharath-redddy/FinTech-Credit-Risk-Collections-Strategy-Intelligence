-- Published Python reference marts (including ML scoring).
CREATE OR REPLACE VIEW `YOUR_GCP_PROJECT_ID.credit_risk_marts.mart_collections_channel_performance` AS SELECT * FROM `YOUR_GCP_PROJECT_ID.credit_risk_raw.mart_collections_channel_performance`;
CREATE OR REPLACE VIEW `YOUR_GCP_PROJECT_ID.credit_risk_marts.mart_collections_work_queue` AS SELECT * FROM `YOUR_GCP_PROJECT_ID.credit_risk_raw.mart_collections_work_queue`;
CREATE OR REPLACE VIEW `YOUR_GCP_PROJECT_ID.credit_risk_marts.mart_credit_risk_strategy` AS SELECT * FROM `YOUR_GCP_PROJECT_ID.credit_risk_raw.mart_credit_risk_strategy`;
CREATE OR REPLACE VIEW `YOUR_GCP_PROJECT_ID.credit_risk_marts.mart_default_risk_predictions` AS SELECT * FROM `YOUR_GCP_PROJECT_ID.credit_risk_raw.mart_default_risk_predictions`;
CREATE OR REPLACE VIEW `YOUR_GCP_PROJECT_ID.credit_risk_marts.mart_executive_kpis` AS SELECT * FROM `YOUR_GCP_PROJECT_ID.credit_risk_raw.mart_executive_kpis`;
CREATE OR REPLACE VIEW `YOUR_GCP_PROJECT_ID.credit_risk_marts.mart_fairness_monitoring` AS SELECT * FROM `YOUR_GCP_PROJECT_ID.credit_risk_raw.mart_fairness_monitoring`;
CREATE OR REPLACE VIEW `YOUR_GCP_PROJECT_ID.credit_risk_marts.mart_loan_risk_base` AS SELECT * FROM `YOUR_GCP_PROJECT_ID.credit_risk_raw.mart_loan_risk_base`;
CREATE OR REPLACE VIEW `YOUR_GCP_PROJECT_ID.credit_risk_marts.mart_risk_alerts` AS SELECT * FROM `YOUR_GCP_PROJECT_ID.credit_risk_raw.mart_risk_alerts`;
CREATE OR REPLACE VIEW `YOUR_GCP_PROJECT_ID.credit_risk_marts.mart_roll_rate_monthly` AS SELECT * FROM `YOUR_GCP_PROJECT_ID.credit_risk_raw.mart_roll_rate_monthly`;
CREATE OR REPLACE VIEW `YOUR_GCP_PROJECT_ID.credit_risk_marts.mart_segment_performance` AS SELECT * FROM `YOUR_GCP_PROJECT_ID.credit_risk_raw.mart_segment_performance`;
CREATE OR REPLACE VIEW `YOUR_GCP_PROJECT_ID.credit_risk_marts.mart_vintage_analysis` AS SELECT * FROM `YOUR_GCP_PROJECT_ID.credit_risk_raw.mart_vintage_analysis`;
-- Independent SQL aggregation from loan-level strategy rows, not the KPI export.
CREATE OR REPLACE VIEW `YOUR_GCP_PROJECT_ID.credit_risk_marts.mart_sql_portfolio_kpis` AS
SELECT COUNT(*) total_loans, COUNTIF(loan_status IN ('Active','Defaulted')) active_loans,
SUM(ead) total_portfolio_outstanding, AVG(default_flag) default_rate, AVG(write_off_flag) write_off_rate,
SAFE_DIVIDE(SUM(IF(days_past_due>=30,ead,0)),SUM(ead)) par30_rate,
SAFE_DIVIDE(SUM(IF(days_past_due>=60,ead,0)),SUM(ead)) par60_rate,
SAFE_DIVIDE(SUM(IF(days_past_due>=90,ead,0)),SUM(ead)) par90_rate,
SUM(final_expected_credit_loss) expected_credit_loss, SUM(model_expected_credit_loss) origination_pd_illustrative_ecl,
SUM(realized_principal_write_off) realized_principal_write_off
FROM `YOUR_GCP_PROJECT_ID.credit_risk_marts.mart_credit_risk_strategy`;
CREATE OR REPLACE VIEW `YOUR_GCP_PROJECT_ID.credit_risk_marts.mart_portfolio_performance_by_segment` AS SELECT * FROM `YOUR_GCP_PROJECT_ID.credit_risk_marts.mart_segment_performance`;
CREATE OR REPLACE VIEW `YOUR_GCP_PROJECT_ID.credit_risk_marts.mart_collections_performance` AS SELECT * FROM `YOUR_GCP_PROJECT_ID.credit_risk_marts.mart_collections_channel_performance`;
CREATE OR REPLACE VIEW `YOUR_GCP_PROJECT_ID.credit_risk_marts.mart_application_funnel` AS SELECT approval_status, COUNT(*) application_count FROM `YOUR_GCP_PROJECT_ID.credit_risk_clean.fact_loan_applications` GROUP BY approval_status;
