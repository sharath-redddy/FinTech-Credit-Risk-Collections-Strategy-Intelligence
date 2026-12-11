"""Checkpoint 2B: preserve existing customer data, rebuild dependent tables only."""
from src.pipeline.run_full_pipeline import PIPELINE_STEPS, run_step
from src.config import CUSTOMERS_FILE, PROCESSED_DATA_DIR
from src.data_validation.validate_raw_data import validate_lifecycle
import pandas as pd


def main():
    if not CUSTOMERS_FILE.is_file():
        raise FileNotFoundError('Existing customers.csv required; generate customers first if missing.')
    for name, module in PIPELINE_STEPS[1:11]:
        run_step(name, module)
    tables = ['loans','repayment_transactions','delinquency_snapshots','collections_actions']
    data = {n: pd.read_csv(PROCESSED_DATA_DIR / f'{n}_clean.csv') for n in tables}
    checks = []
    validate_lifecycle(data, checks)
    print(pd.DataFrame(checks).to_string(index=False))
    if any(c['status'] != 'PASS' for c in checks):
        raise RuntimeError('Clean lifecycle reconciliation failed')
    print('DATA ENGINEERING CHECKPOINT PASSED. Analytics, model and dashboard outputs remain stale.')

if __name__ == '__main__':
    main()
