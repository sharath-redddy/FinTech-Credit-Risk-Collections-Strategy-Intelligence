import pandas as pd
from src.data_generation import generate_loans as gl, generate_repayment_transactions as gr, generate_delinquency_snapshots as gs, generate_collections_actions as gc, generate_daily_portfolio_metrics as gd
from src.data_validation.validate_raw_data import validate_lifecycle

def test_generated_tables_reconcile(tmp_path, monkeypatch):
    # Exercise the real generators against a deterministic subset of the existing source fixtures.
    from src.config import CUSTOMERS_FILE, LOAN_APPLICATIONS_FILE
    apps = pd.read_csv(LOAN_APPLICATIONS_FILE)
    apps = apps[(apps.approval_status=='Approved') & (apps.approval_date <= '2026-06-30')].head(80)
    customers = pd.read_csv(CUSTOMERS_FILE)
    files = {name:tmp_path/(name+'.csv') for name in ['LOANS_FILE','REPAYMENT_TRANSACTIONS_FILE','DELINQUENCY_SNAPSHOTS_FILE','COLLECTIONS_ACTIONS_FILE','LOAN_APPLICATIONS_FILE','CUSTOMERS_FILE']}
    apps.to_csv(files['LOAN_APPLICATIONS_FILE'],index=False)
    customers[customers.customer_id.isin(apps.customer_id)].to_csv(files['CUSTOMERS_FILE'],index=False)
    for module in [gl,gr,gs,gc,gd]:
        for key,path in files.items():
            if hasattr(module,key): monkeypatch.setattr(module,key,path)
    import src.config as config
    monkeypatch.setattr(config,'REPAYMENT_TRANSACTIONS_FILE',files['REPAYMENT_TRANSACTIONS_FILE'])
    loans=gl.generate_loans(); loans.to_csv(files['LOANS_FILE'],index=False)
    rep=gr.generate_repayment_transactions(); rep.to_csv(files['REPAYMENT_TRANSACTIONS_FILE'],index=False)
    snaps=gs.generate_snapshots(); snaps.to_csv(files['DELINQUENCY_SNAPSHOTS_FILE'],index=False)
    coll=gc.generate_collections_actions(); coll.to_csv(files['COLLECTIONS_ACTIONS_FILE'],index=False)
    daily=gd.generate_daily_portfolio_metrics()
    checks=[]
    validate_lifecycle(dict(loans=loans,repayment_transactions=rep,delinquency_snapshots=snaps,collections_actions=coll),checks)
    assert all(c['status']=='PASS' for c in checks), checks
    assert daily.iloc[-1].defaults == loans.default_flag.sum()
    assert daily.iloc[-1].write_offs == loans.write_off_flag.sum()
    assert daily.iloc[-1].active_loans == loans.loan_status.isin(['Active','Defaulted']).sum()
    assert abs(daily.portfolio_revenue.sum()-rep.drop_duplicates('repayment_id').interest_paid.sum()) < .02
    assert abs(daily.collection_amount.sum()-coll.recovered_amount.sum()) < .02
