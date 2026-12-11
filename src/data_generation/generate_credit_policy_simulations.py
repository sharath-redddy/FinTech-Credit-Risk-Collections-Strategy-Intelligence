import numpy as np
import pandas as pd
from src.config import (
    CUSTOMERS_FILE,
    LOAN_APPLICATIONS_FILE,
    LOANS_FILE,
    CREDIT_POLICY_SIMULATIONS_FILE,
)
POLICY_SCENARIOS = [
    {
        "policy_name": "Very Conservative Policy",
        "minimum_credit_score": 720,
        "maximum_debt_to_income_ratio": 0.38,
        "maximum_loan_to_income_ratio": 3.0,
    },
    {
        "policy_name": "Conservative Policy",
        "minimum_credit_score": 690,
        "maximum_debt_to_income_ratio": 0.42,
        "maximum_loan_to_income_ratio": 3.8,
    },
    {
        "policy_name": "Balanced Risk-Return Policy",
        "minimum_credit_score": 650,
        "maximum_debt_to_income_ratio": 0.50,
        "maximum_loan_to_income_ratio": 5.0,
    },
    {
        "policy_name": "Current-Like Growth Policy",
        "minimum_credit_score": 620,
        "maximum_debt_to_income_ratio": 0.58,
        "maximum_loan_to_income_ratio": 6.5,
    },
    {
        "policy_name": "Growth Expansion Policy",
        "minimum_credit_score": 590,
        "maximum_debt_to_income_ratio": 0.66,
        "maximum_loan_to_income_ratio": 8.0,
    },
    {
        "policy_name": "Aggressive Growth Policy",
        "minimum_credit_score": 560,
        "maximum_debt_to_income_ratio": 0.74,
        "maximum_loan_to_income_ratio": 10.0,
    },
    {
        "policy_name": "Thin-File Inclusion Policy",
        "minimum_credit_score": 540,
        "maximum_debt_to_income_ratio": 0.60,
        "maximum_loan_to_income_ratio": 4.5,
    },
    {
        "policy_name": "High-Income Flexible Policy",
        "minimum_credit_score": 600,
        "maximum_debt_to_income_ratio": 0.70,
        "maximum_loan_to_income_ratio": 7.5,
    },
]
def risk_proxy_default_rate(row: pd.Series) -> float:
    credit_score = row["credit_score"]
    dti = row["debt_to_income_ratio"]
    lti = row["loan_to_income_ratio"]
    underwriting_score = row["underwriting_score"]
    product = row["loan_product"]
    base = 0.08
    if credit_score < 580:
        base += 0.14
    elif credit_score < 640:
        base += 0.08
    elif credit_score < 700:
        base += 0.035
    elif credit_score >= 760:
        base -= 0.025
    if dti > 0.65:
        base += 0.11
    elif dti > 0.55:
        base += 0.07
    elif dti > 0.45:
        base += 0.035
    elif dti < 0.25:
        base -= 0.02
    if lti > 8:
        base += 0.07
    elif lti > 6:
        base += 0.04
    elif lti > 4:
        base += 0.02
    if underwriting_score < 45:
        base += 0.12
    elif underwriting_score < 61:
        base += 0.06
    elif underwriting_score >= 76:
        base -= 0.025
    if product == "Business Micro-loan":
        base += 0.035
    elif product == "Consumer Durable Loan":
        base -= 0.015
    return float(max(0.01, min(base, 0.55)))
def recommend_policy(approval_rate: float, default_rate: float, ecl_ratio: float, profit_after_loss: float) -> str:
    if default_rate <= 0.09 and approval_rate >= 0.35 and profit_after_loss > 0:
        return "Recommended: strong risk-return balance"
    if default_rate <= 0.07 and approval_rate < 0.35:
        return "Safe but restrictive: consider relaxing slightly"
    if default_rate > 0.18:
        return "Not recommended: default risk too high"
    if ecl_ratio > 0.18:
        return "Not recommended: expected loss exposure too high"
    if profit_after_loss <= 0:
        return "Not recommended: weak profitability after expected losses"
    return "Monitor: acceptable but needs segment-level controls"
def simulate_policies(apps):
    apps = apps.copy()
    apps['loan_to_income_ratio'] = apps.requested_amount / apps.monthly_income.clip(lower=1)
    apps['proxy_pd'] = apps.apply(risk_proxy_default_rate, axis=1)
    if apps.empty or apps[['proxy_pd','requested_amount','interest_rate_offered','requested_tenure_months']].isna().any().any():
        raise ValueError('Missing policy inputs')
    rows = []
    for i, scenario in enumerate(POLICY_SCENARIOS, 1):
        e = apps.loc[(apps.credit_score >= scenario['minimum_credit_score']) & (apps.debt_to_income_ratio <= scenario['maximum_debt_to_income_ratio']) & (apps.loan_to_income_ratio <= scenario['maximum_loan_to_income_ratio'])]
        # Policy pass means hypothetical approval at full requested principal.
        principal = e.requested_amount
        r = e.interest_rate_offered / 1200
        n = e.requested_tenure_months
        emi = principal * r / (-np.expm1(-n * np.log1p(r))).replace(0, np.nan)
        emi = emi.where(r.ne(0), principal/n)
        revenue = float((emi*n-principal).sum())
        exposure = float(principal.sum())
        loss = float((principal*e.proxy_pd*0.60).sum())
        approval = len(e)/len(apps)
        pd_rate = float(e.proxy_pd.mean()) if len(e) else 0.
        contribution = revenue-loss
        if not len(e) or contribution <= 0 or pd_rate > .18 or loss/max(exposure,1) > .18:
            status = 'NOT_RECOMMENDED'
        elif pd_rate <= .09 and approval >= .35:
            status = 'RECOMMENDED'
        elif pd_rate <= .07 and approval < .35:
            status = 'RESTRICTIVE'
        else:
            status = 'MONITOR'
        descriptions = {'NOT_RECOMMENDED':'Not recommended: risk or contribution limit', 'RECOMMENDED':'Recommended: illustrative risk-return balance', 'RESTRICTIVE':'Safe but restrictive: low approval coverage', 'MONITOR':'Monitor: segment-level controls needed'}
        rows.append(dict(simulation_id=f'SIM{i:04d}', **scenario, predicted_approval_rate=round(approval,4), predicted_default_rate=round(pd_rate,4), expected_credit_loss=round(loss,2), projected_revenue=round(revenue,2), policy_recommendation=descriptions[status], recommendation_status=status, total_applications=len(apps), simulated_approved_count=len(e), simulated_approved_exposure=round(exposure,2), risk_adjusted_contribution=round(contribution,2), pd_definition='Uncalibrated scenario risk proxy; horizon unspecified'))
    return pd.DataFrame(rows)

def generate_credit_policy_simulations():
    from src.data_processing.clean_raw_data import clean_customers, clean_applications
    customers, _ = clean_customers(pd.read_csv(CUSTOMERS_FILE))
    applications, _ = clean_applications(pd.read_csv(LOAN_APPLICATIONS_FILE))
    apps = applications.merge(customers, on='customer_id', validate='many_to_one')
    if len(apps) != len(applications):
        raise ValueError('Unmatched applicants')
    return simulate_policies(apps)

def main() -> None:
    simulations = generate_credit_policy_simulations()
    CREDIT_POLICY_SIMULATIONS_FILE.parent.mkdir(parents=True, exist_ok=True)
    simulations.to_csv(CREDIT_POLICY_SIMULATIONS_FILE, index=False)
    print("credit_policy_simulations.csv generated successfully")
    print(f"Output file: {CREDIT_POLICY_SIMULATIONS_FILE}")
    print(f"Rows: {len(simulations):,}")
    print(f"Columns: {simulations.shape[1]}")
    print("")
    print(simulations.to_string(index=False))
if __name__ == "__main__":
    main()
