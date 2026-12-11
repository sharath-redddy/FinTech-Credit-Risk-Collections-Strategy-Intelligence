import numpy as np
import pandas as pd
from src.analytics.risk_definitions import eligible_exposure, exposure_par
from src.analytics.create_analytics_marts import create_roll_rate_mart, create_vintage_mart, dpd_bucket
from src.config import PROJECT_ROOT, END_DATE

def test_exposure_weighted_par():
    f=pd.DataFrame({'current_outstanding':[100,900,500,0], 'loan_status':['Active','Defaulted','Written Off','Closed'],'days_past_due':[0,90,200,0]})
    assert eligible_exposure(f).sum()==1000
    assert exposure_par(f,30)==.9
    assert exposure_par(f.iloc[:0],30)==0

def test_bucket_boundaries():
    assert dpd_bucket(30,0,0)=='1-30 DPD'
    assert dpd_bucket(60,0,0)=='31-60 DPD'
    assert dpd_bucket(90,1,0)=='Default'
    assert dpd_bucket(100,1,1)=='Write-off'

def test_monthly_transition_intervals():
    s=pd.DataFrame({'loan_id':['a','a','a','b','b'],'snapshot_date':['2025-01-31','2025-02-28','2025-04-30','2025-01-31','2025-02-15'],'delinquency_bucket':['Current','1-30 DPD','Current','Current','Current'],'outstanding_balance':[100]*5})
    r=create_roll_rate_mart(s)
    assert r.transition_count.sum()==1
    assert r.roll_rate.iloc[0]==1
    assert r.transition_type.iloc[0]=='Forward'

def test_fixed_cohort_denominator():
    l=pd.DataFrame({'loan_id':['a','b'],'disbursement_date':['2026-01-01','2026-01-02'],'default_date':[None,'2026-04-01']})
    s=pd.DataFrame({'loan_id':['a','b','b'],'snapshot_date':['2026-01-31','2026-01-31','2026-04-30'],'days_past_due':[0,0,90],'write_off_flag':[0,0,0],'outstanding_balance':[100,100,100]})
    v=create_vintage_mart(l,s)
    assert v.cohort_size.eq(2).all()
    assert v.loc[v.months_on_book.eq(3),'cumulative_default_rate'].iloc[0]==.5
    assert v.loc[v.months_on_book.eq(3),'dpd90_rate'].iloc[0]==.5

def test_exported_risk_marts():
    p=PROJECT_ROOT/'data/marts'
    m=pd.read_csv(p/'mart_credit_risk_strategy.csv'); k=pd.read_csv(p/'mart_executive_kpis.csv').iloc[0]
    assert m.loan_id.is_unique and len(m)==k.total_loans
    assert m.lgd.eq(.6).all() and m.loss_given_default.eq(.6).all()
    assert m.behavioral_risk_proxy.between(0,1).all()
    assert np.allclose(m.final_expected_credit_loss,(m.behavioral_risk_proxy*.6*m.ead).round(2),atol=.01,rtol=0)
    assert np.allclose(m.model_expected_credit_loss,(m.origination_pd_6m*.6*m.ead).round(2),atol=.01,rtol=0)
    assert m.loc[m.loan_status.isin(['Closed','Written Off']),'ead'].eq(0).all()
    assert np.isclose(m.ead.sum(),k.total_portfolio_outstanding,atol=.01,rtol=0)
    assert np.isclose(m.final_expected_credit_loss.sum(),k.expected_credit_loss,atol=.01,rtol=0)
    assert np.isclose(m.realized_principal_write_off.sum(),k.realized_principal_write_off,atol=.01,rtol=0)
    for t in (30,60,90): assert abs(exposure_par(m,t)-k[f'par{t}_rate'])<=.00005+1e-10
    assert k.par30_rate>=k.par60_rate>=k.par90_rate
    mature = pd.to_datetime(m.horizon_end) <= pd.Timestamp(END_DATE)
    assert mature.eq(m.prediction_source.eq('retrospective_customer_grouped_oof')).all()
    assert (~mature).eq(m.prediction_source.eq('retrospective_full_mature_cohort_model')).all()
    assert m.loc[mature, 'target_6m'].notna().all()
    assert m.loc[~mature, 'target_6m'].dropna().eq(1).all()
    r=pd.read_csv(p/'mart_roll_rate_monthly.csv')
    assert np.allclose(r.groupby(['snapshot_month','previous_bucket']).roll_rate.sum(),1)
    v=pd.read_csv(p/'mart_vintage_analysis.csv')
    assert v.groupby('origination_month').cohort_size.nunique().eq(1).all()
    assert v.groupby('origination_month').cumulative_default_rate.apply(lambda x:x.is_monotonic_increasing).all()
    q=pd.read_csv(p/'mart_collections_work_queue.csv')
    assert q.expected_recoverable_value.between(0,q.current_outstanding).all()

    pred=pd.read_csv(p/'mart_default_risk_predictions.csv').set_index('loan_id').loc[m.loan_id]
    assert np.allclose(pred.exposure_at_default,m.ead,atol=.01,rtol=0)
    assert np.allclose(pred.model_expected_credit_loss,m.model_expected_credit_loss,atol=.01,rtol=0)
    assert abs(k.flat_daily_ecl_benchmark - k.total_portfolio_outstanding*.06)<.02
