from pathlib import Path
import pandas as pd
import numpy as np
CONTRACTS={
 "strategy":("loan_id loan_status loan_product state risk_band model_risk_band delinquency_bucket current_outstanding ead days_past_due default_flag final_expected_credit_loss as_of_date", "current_outstanding ead days_past_due default_flag final_expected_credit_loss"),
 "kpis":("metric_date total_loans total_portfolio_outstanding", "total_loans total_portfolio_outstanding"),
 "alerts":("alert_type severity alert_message recommended_action", ""),
 "collections":("loan_id collections_priority_score expected_recoverable_value", "collections_priority_score expected_recoverable_value"),
 "policy":("policy_name minimum_credit_score maximum_debt_to_income_ratio maximum_loan_to_income_ratio predicted_approval_rate predicted_default_rate expected_credit_loss projected_revenue risk_adjusted_contribution policy_recommendation recommendation_status", "minimum_credit_score maximum_debt_to_income_ratio maximum_loan_to_income_ratio predicted_approval_rate predicted_default_rate expected_credit_loss projected_revenue risk_adjusted_contribution"),
 "fairness":("group_attribute group_value application_count approval_rate matured_count default_6m_rate", "application_count approval_rate matured_count default_6m_rate"),
 "channels":("collection_channel actions recovered_amount", "actions recovered_amount")}
def load_inputs(paths):
    result={}
    for key,path in paths.items():
        if not path.is_file(): raise ValueError(f"Missing input: {path}")
        df=pd.read_csv(path);required,numeric=CONTRACTS[key]
        missing=set(required.split())-set(df.columns)
        if missing: raise ValueError(f"{key}: missing columns {sorted(missing)}")
        if df.empty and key not in ("alerts","collections"): raise ValueError(f"{key}: empty input")
        for c in numeric.split():
            df[c]=pd.to_numeric(df[c],errors="raise")
            if not np.isfinite(df[c]).all(): raise ValueError(f"{key}.{c}: nonfinite values")
        result[key]=df
    s=result["strategy"];k=result["kpis"]
    if s.loan_id.duplicated().any() or len(k)!=1 or int(k.total_loans.iloc[0])!=len(s) or abs(k.total_portfolio_outstanding.iloc[0]-s.ead.sum())>.01: raise ValueError("Strategy and executive KPI inputs do not reconcile; rebuild marts")
    dates=pd.to_datetime(s.as_of_date,errors="raise");kd=pd.to_datetime(k.metric_date,errors="raise").iloc[0]
    if not dates.eq(kd).all(): raise ValueError("Reporting dates do not match")
    return result

def par(frame,threshold):
    denominator=frame.ead.sum()
    return float(frame.loc[frame.days_past_due.ge(threshold),"ead"].sum()/denominator) if denominator else 0.
