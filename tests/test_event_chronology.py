import pandas as pd
from src.data_validation.validate_raw_data import validate_event_chronology


def fixture():
    return {
        "loan_applications": pd.DataFrame({"application_id":["A"],"approval_status":["Approved"],"application_date":["2026-06-01"],"approval_date":["2026-06-02"]}),
        "loans": pd.DataFrame({"loan_id":["L"],"application_id":["A"],"disbursement_date":["2026-06-03"]}),
        "collections_actions":pd.DataFrame({"loan_id":["L"],"action_date":["2026-06-30"]}),
        "delinquency_snapshots":pd.DataFrame({"loan_id":["L"],"snapshot_date":["2026-06-30"]}),
        "repayment_transactions":pd.DataFrame({"loan_id":["L"],"payment_date":[None]}),
    }


def test_valid_events():
    checks=[]
    validate_event_chronology(fixture(), checks)
    assert len(checks)==5
    assert all(c["status"]=="PASS" for c in checks)


def test_invalid_events():
    data=fixture()
    data["collections_actions"]["action_date"]="2026-06-02"
    data["loans"]["disbursement_date"]="2026-07-01"
    checks=[]
    validate_event_chronology(data, checks)
    failed={c["check_name"] for c in checks if c["status"]=="FAIL"}
    assert {"disbursement_chronology","action_date_chronology","snapshot_date_chronology"} <= failed


def test_invalid_payment_date():
    data=fixture()
    data["repayment_transactions"]["payment_date"]="bad date"
    checks=[]
    validate_event_chronology(data, checks)
    assert any(c["check_name"]=="payment_date_chronology" and c["status"]=="FAIL" for c in checks)
