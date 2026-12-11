from pathlib import Path
import pandas as pd
import pytest
from streamlit_app.input_validation import load_inputs, par
from src.warehouse.load_processed_data_to_bigquery import preflight
ROOT=Path(__file__).resolve().parents[1]
def test_warehouse_contracts():
    assert preflight(ROOT)["mart_credit_risk_strategy"]==21693

def test_dashboard_par():
    assert par(pd.DataFrame({"ead":[100.,900.],"days_past_due":[30,0]}),30)==.1

def test_missing_dashboard_input(tmp_path):
    with pytest.raises(ValueError,match="Missing input"): load_inputs({"strategy":tmp_path/"missing.csv"})

def test_dashboard_contracts():
    names={"strategy":"mart_credit_risk_strategy","kpis":"mart_executive_kpis","alerts":"mart_risk_alerts","collections":"mart_collections_work_queue","fairness":"mart_fairness_monitoring","channels":"mart_collections_channel_performance"}
    paths={k:ROOT/"data/marts"/(v+".csv") for k,v in names.items()};paths["policy"]=ROOT/"data/processed/credit_policy_simulations_clean.csv"
    d=load_inputs(paths);assert abs(par(d["strategy"],30)-d["kpis"].par30_rate.iloc[0])<.000051
