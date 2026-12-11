import numpy as np
import pandas as pd
from src.config import PROJECT_ROOT, PROCESSED_DATA_DIR, END_DATE
from src.analytics.collections_policy_fairness import priority_score, sensitivity, wilson, channel_performance
from src.data_generation.generate_credit_policy_simulations import simulate_policies

def test_priority_monotonic_and_bounded():
    q=pd.DataFrame(dict(days_past_due=[0,90,180,360],current_outstanding=[0,100000,200000,500000],behavioral_risk_proxy=[0,.5,1,1]))
    assert priority_score(q).tolist()==[0,50,100,100]
    q['total_contact_attempts']=100
    assert priority_score(q).tolist()==[0,50,100,100]

def test_policy_populations():
    a=pd.DataFrame(dict(credit_score=[800,300],debt_to_income_ratio=[.1,.99],monthly_income=[100000,10000],requested_amount=[10000,100000],underwriting_score=[90,10],loan_product=['Personal Loan']*2,interest_rate_offered=[12,12],requested_tenure_months=[12,12],approval_status=['Rejected','Approved']))
    p=simulate_policies(a)
    assert p.simulated_approved_count.eq(1).all()
    assert p.predicted_approval_rate.eq(.5).all()
    assert p.simulated_approved_exposure.eq(10000).all()
    assert np.allclose(p.expected_credit_loss,10000*.6*p.predicted_default_rate,atol=.31)
    assert p.projected_revenue.between(600,700).all()
    a['approval_status']='Approved'
    pd.testing.assert_frame_equal(p,simulate_policies(a))

def test_channel_cutoff():
    a=pd.DataFrame(dict(action_date=['2026-06-30','2026-07-01'],collection_channel=['Phone','Phone'],action_id=['a','b'],loan_id=['x','x'],recovered_amount=[10,20],promise_to_pay_flag=[0,1]))
    assert channel_performance(a).recovered_amount.sum()==10

def test_wilson():
    lo,hi=wilson(5,10)
    assert 0<lo<.5<hi<1
    assert np.isnan(wilson(0,0)[0])

def test_business_exports():
    m=PROJECT_ROOT/'data/marts'; q=pd.read_csv(m/'mart_collections_work_queue.csv'); f=pd.read_csv(m/'mart_fairness_monitoring.csv'); c=pd.read_csv(m/'mart_collections_channel_performance.csv'); p=pd.read_csv(PROCESSED_DATA_DIR/'credit_policy_simulations_clean.csv'); s=pd.read_csv(m/'mart_credit_risk_strategy.csv')
    assert q.collections_priority_score.between(0,100).all()
    assert q.expected_recoverable_value.between(0,q.current_outstanding).all()
    assert np.allclose(q.collections_priority_score,priority_score(q))
    assert f.application_count.sum()==len(pd.read_csv(PROCESSED_DATA_DIR/'loan_applications_clean.csv'))
    mature = pd.to_datetime(s.horizon_end) <= pd.Timestamp(END_DATE)
    assert f.matured_count.sum()==mature.sum()
    assert f.default_6m_count.sum()==s.loc[mature, 'target_6m'].sum()
    assert f.originated_count.sum()==len(s)
    assert np.isclose(c.recovered_amount.sum(),pd.read_csv(PROCESSED_DATA_DIR/'collections_actions_clean.csv').recovered_amount.sum())
    assert np.allclose(p.predicted_approval_rate,p.simulated_approved_count/p.total_applications,atol=.00005)
    assert np.allclose(p.risk_adjusted_contribution,p.projected_revenue-p.expected_credit_loss,atol=.011)
    assert len(p)==8
    assert sensitivity(q).top100_overlap.iloc[0]==100
