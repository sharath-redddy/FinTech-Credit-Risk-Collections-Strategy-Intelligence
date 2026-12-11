import numpy as np
import pandas as pd
from src.modeling.train_default_risk_model import (make_target,load_data,grouped_splits,temporal_split,FEATURES,TIME_SPLIT,assign_model_risk_band,LGD)

def test_target_horizon():
    d=make_target(pd.DataFrame({'disbursement_date':['2025-01-01','2025-01-01','2026-04-01'],'default_date':['2025-07-01','2025-07-02',None]}))
    assert d.target_6m.iloc[:2].tolist()==[1,0]
    assert pd.isna(d.target_6m.iloc[2])

def test_grouped_and_temporal():
    d=load_data();m=d[d.matured].reset_index(drop=True)
    seen=[]
    for a,b in grouped_splits(m):
        assert not set(m.iloc[a].customer_id)&set(m.iloc[b].customer_id)
        seen.extend(b)
    assert sorted(seen)==list(range(len(m)))
    a,b=temporal_split(m)
    assert (m.iloc[a].horizon_end<TIME_SPLIT).all()
    assert (m.iloc[b].disbursement_date>=TIME_SPLIT).all()
    assert m.iloc[a].target_6m.nunique()==m.iloc[b].target_6m.nunique()==2

def test_feature_allowlist():
    assert not set(FEATURES)&{'gender','state','default_flag','write_off_flag','default_date','days_past_due','current_outstanding','customer_id','target_6m','simulated_stop_installment'}

def test_policy_bands():
    assert assign_model_risk_band(np.array([0,.05,.10,.20,1])).tolist()==['Low','Medium','High','Critical','Critical']
    assert 0<LGD<1


def test_recent_known_default_retained():
    d = make_target(pd.DataFrame({'disbursement_date':['2026-04-01']*2,'default_date':['2026-05-01',None]}))
    assert not d.matured.any()
    assert d.target_observed.tolist() == [True, False]
    assert d.target_6m.iloc[0] == 1
    assert pd.isna(d.target_6m.iloc[1])


def test_label_partition():
    d = load_data()
    assert d.target_observed.eq(d.target_6m.notna()).all()
    assert d.loc[d.matured, 'target_6m'].notna().all()
    assert d.loc[~d.matured, 'target_6m'].dropna().eq(1).all()
