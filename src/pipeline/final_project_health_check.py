"""Local acceptance gate; no network calls or arbitrary model-score targets."""
import compileall
import json
import subprocess
import sys
from pathlib import Path
import pandas as pd
from src.warehouse.load_processed_data_to_bigquery import preflight
from src.data_validation.validate_raw_data import validate_lifecycle
ROOT = Path(__file__).resolve().parents[2]

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

def main():
    reports = ROOT/'outputs/reports'
    (reports/'final_acceptance.json').unlink(missing_ok=True)
    for directory in ('src', 'tests', 'streamlit_app'):
        require(compileall.compile_dir(str(ROOT/directory), quiet=1), f'Compilation failed: {directory}')
    counts = preflight(ROOT)
    quality = pd.read_csv(reports/'raw_data_quality_summary.csv')
    require(len(quality)>0 and quality.status.isin(['PASS','WARN']).all(), 'Raw validation failed')
    cleaning = pd.read_csv(reports/'data_cleaning_summary_corrected.csv')
    require(len(cleaning)==8 and cleaning.status.eq('PASS').all() and cleaning.problem_null_values.eq(0).all(), 'Cleaning validation failed')
    tables = {n: pd.read_csv(ROOT/'data/processed'/f'{n}_clean.csv') for n in ('loans','repayment_transactions','delinquency_snapshots','collections_actions')}
    checks=[]
    validate_lifecycle(tables, checks)
    require(bool(checks) and all(c['status']=='PASS' for c in checks), 'Clean lifecycle reconciliation failed')
    metrics = pd.read_csv(reports/'default_risk_model_comparison.csv')
    require(len(metrics)==6 and metrics.roc_auc.between(0,1).all() and metrics.brier_score.between(0,1).all(), 'Invalid model comparison')
    require((ROOT/'models/default_risk_model.pkl').stat().st_size>0,'Missing model artifact')
    subprocess.run([sys.executable,'-m','pytest','-q'], cwd=ROOT, check=True)
    result={'warehouse_inputs':counts,'raw_quality':quality.status.value_counts().to_dict(),'clean_lifecycle_checks':len(checks),'pytest':'passed','cloud_execution':'not checked','power_bi_refresh':'not checked'}
    (reports/'final_acceptance.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result,indent=2))
    print('LOCAL ACCEPTANCE PASSED')

if __name__=='__main__': main()
