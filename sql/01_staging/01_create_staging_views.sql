-- Explicit types enforced by loader.
CREATE OR REPLACE VIEW `YOUR_GCP_PROJECT_ID.credit_risk_staging.stg_customers` AS SELECT * FROM `YOUR_GCP_PROJECT_ID.credit_risk_raw.customers_clean`;
CREATE OR REPLACE VIEW `YOUR_GCP_PROJECT_ID.credit_risk_staging.stg_loan_applications` AS SELECT * FROM `YOUR_GCP_PROJECT_ID.credit_risk_raw.loan_applications_clean`;
CREATE OR REPLACE VIEW `YOUR_GCP_PROJECT_ID.credit_risk_staging.stg_loans` AS SELECT * FROM `YOUR_GCP_PROJECT_ID.credit_risk_raw.loans_clean`;
CREATE OR REPLACE VIEW `YOUR_GCP_PROJECT_ID.credit_risk_staging.stg_repayment_transactions` AS SELECT * FROM `YOUR_GCP_PROJECT_ID.credit_risk_raw.repayment_transactions_clean`;
CREATE OR REPLACE VIEW `YOUR_GCP_PROJECT_ID.credit_risk_staging.stg_delinquency_snapshots` AS SELECT * FROM `YOUR_GCP_PROJECT_ID.credit_risk_raw.delinquency_snapshots_clean`;
CREATE OR REPLACE VIEW `YOUR_GCP_PROJECT_ID.credit_risk_staging.stg_collections_actions` AS SELECT * FROM `YOUR_GCP_PROJECT_ID.credit_risk_raw.collections_actions_clean`;
CREATE OR REPLACE VIEW `YOUR_GCP_PROJECT_ID.credit_risk_staging.stg_credit_policy_simulations` AS SELECT * FROM `YOUR_GCP_PROJECT_ID.credit_risk_raw.credit_policy_simulations_clean`;
CREATE OR REPLACE VIEW `YOUR_GCP_PROJECT_ID.credit_risk_staging.stg_daily_portfolio_metrics` AS SELECT * FROM `YOUR_GCP_PROJECT_ID.credit_risk_raw.daily_portfolio_metrics_clean`;
