"""Rebuild checkpoint 4 outputs without regenerating loans or retraining."""
from src.pipeline.run_full_pipeline import run_step
from src.data_processing.clean_raw_data import clean_policy
from src.config import CREDIT_POLICY_SIMULATIONS_FILE, PROCESSED_DATA_DIR
import pandas as pd

def main():
    run_step('Policy scenarios','src.data_generation.generate_credit_policy_simulations')
    clean,_=clean_policy(pd.read_csv(CREDIT_POLICY_SIMULATIONS_FILE))
    clean.to_csv(PROCESSED_DATA_DIR/'credit_policy_simulations_clean.csv',index=False)
    run_step('Analytics marts','src.analytics.create_analytics_marts')
    run_step('Strategy marts','src.analytics.create_credit_risk_strategy_marts')
    run_step('Collections and fairness','src.analytics.collections_policy_fairness')
    run_step('Cleaning summary','src.data_processing.create_corrected_cleaning_summary')

if __name__=='__main__': main()
