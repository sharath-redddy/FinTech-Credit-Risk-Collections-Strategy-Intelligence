"""Synthetic governance metrics, not causal estimates or lending decisions."""
import numpy as np
import pandas as pd
from src.config import END_DATE, PROJECT_ROOT, PROCESSED_DATA_DIR


def priority_score(q, weights=(40,35,25)):
    if len(weights)!=3 or min(weights)<0 or sum(weights)!=100:
        raise ValueError('Weights must be nonnegative and sum to 100')
    return (weights[0]*q.days_past_due.clip(0,180)/180 + weights[1]*q.current_outstanding.clip(0,200000)/200000 + weights[2]*q.behavioral_risk_proxy.clip(0,1)).round(2)


def sensitivity(q):
    base = priority_score(q)
    def top(s):
        return set(q.assign(score=s).sort_values(['score','loan_id'],ascending=[False,True]).head(100).loan_id)
    rows=[]
    for w in [(40,35,25),(50,25,25),(30,45,25),(35,25,40)]:
        score=priority_score(q,w)
        rows.append(dict(dpd_weight=w[0],exposure_weight=w[1],behavior_weight=w[2],rank_correlation=base.rank().corr(score.rank()),top100_overlap=len(top(base)&top(score))))
    return pd.DataFrame(rows)


def channel_performance(actions):
    a=actions.loc[pd.to_datetime(actions.action_date)<=pd.Timestamp(END_DATE)].copy()
    a['positive_recovery']=a.recovered_amount.gt(0).astype(int)
    out=a.groupby('collection_channel').agg(actions=('action_id','count'),unique_loans=('loan_id','nunique'),recovered_amount=('recovered_amount','sum'),positive_recovery_actions=('positive_recovery','sum'),promises=('promise_to_pay_flag','sum')).reset_index()
    out['positive_recovery_action_rate']=out.positive_recovery_actions/out.actions
    return out


def wilson(k,n):
    if not n: return (np.nan,np.nan)
    p=k/n; z=1.96; d=1+z*z/n; c=(p+z*z/(2*n))/d; h=z*np.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return max(0,c-h),min(1,c+h)


def fairness(customers,apps,strategy):
    a=apps.merge(customers[['customer_id','gender']],on='customer_id',validate='many_to_one')
    if len(a)!=len(apps): raise ValueError('Unmatched applications')
    rows=[]
    for group,g in a.groupby('gender',dropna=False):
        approved=g[g.approval_status.eq('Approved')]
        m=strategy[strategy.gender.eq(group)]
        mature=m[pd.to_datetime(m.horizon_end) <= pd.Timestamp(END_DATE)]
        k=int(mature.target_6m.sum()); n=len(mature)
        lo,hi=wilson(len(approved),len(g)); dl,dh=wilson(k,n)
        rows.append(dict(group_attribute='gender',group_value=group,application_count=len(g),approved_count=len(approved),approval_rate=len(approved)/len(g),approval_ci_lower=lo,approval_ci_upper=hi,originated_count=len(m),matured_count=n,default_6m_count=k,default_6m_rate=k/n if n else np.nan,default_ci_lower=dl,default_ci_upper=dh,average_approved_amount=approved.approved_amount.mean(),average_approved_interest_rate=approved.interest_rate_offered.mean(),mean_origination_pd_matured_oof=mature.origination_pd_6m.mean(),high_critical_risk_count=int(m.model_risk_band.isin(['High','Critical']).sum())))
    return pd.DataFrame(rows)


def main():
    marts=PROJECT_ROOT/'data/marts'; reports=PROJECT_ROOT/'outputs/reports'
    read=lambda name: pd.read_csv(PROCESSED_DATA_DIR/f'{name}_clean.csv')
    q=pd.read_csv(marts/'mart_collections_work_queue.csv')
    strategy=pd.read_csv(marts/'mart_credit_risk_strategy.csv')
    outputs={marts/'mart_fairness_monitoring.csv':fairness(read('customers'),read('loan_applications'),strategy),marts/'mart_collections_channel_performance.csv':channel_performance(read('collections_actions')),reports/'collections_priority_sensitivity.csv':sensitivity(q)}
    for path,frame in outputs.items():
        frame.to_csv(path,index=False); print(path.name); print(frame.to_string(index=False))

if __name__=='__main__': main()
