import numpy as np
import pandas as pd
from src.config import PROCESSED_DATA_DIR, PROJECT_ROOT, END_DATE
from src.analytics.risk_definitions import LGD, exposure_par, eligible_exposure
from src.data_generation.generate_delinquency_snapshots import get_bucket
MARTS_DIR = PROJECT_ROOT / "data" / "marts"
MART_SUMMARY_FILE = PROJECT_ROOT / "outputs" / "reports" / "analytics_mart_summary.csv"
def bucket_income(income: float) -> str:
    if income < 25000:
        return "Low Income"
    if income < 50000:
        return "Mass Market"
    if income < 100000:
        return "Upper Mass"
    if income < 200000:
        return "Affluent"
    return "High Income"
def dpd_bucket(days_past_due: int, default_flag: int, write_off_flag: int) -> str:
    return get_bucket(days_past_due, default_flag, write_off_flag)
def pd_proxy(row: pd.Series) -> float:
    risk_band_pd = {
        "Low": 0.035,
        "Medium": 0.085,
        "High": 0.180,
        "Critical": 0.330,
    }
    product_multiplier = {
        "Consumer Durable Loan": 0.82,
        "Salary Advance": 0.95,
        "Personal Loan": 1.05,
        "Business Micro-loan": 1.25,
    }
    employment_multiplier = {
        "Salaried": 0.82,
        "Self-employed": 1.05,
        "Small Business Owner": 1.15,
        "Contract Worker": 1.22,
        "Gig Worker": 1.32,
    }
    base = risk_band_pd.get(row["risk_band"], 0.12)
    base *= product_multiplier.get(row["loan_product"], 1.0)
    base *= employment_multiplier.get(row["employment_type"], 1.0)
    if row["debt_to_income_ratio"] >= 0.60:
        base *= 1.25
    elif row["debt_to_income_ratio"] <= 0.25:
        base *= 0.82
    if row["credit_score"] >= 760:
        base *= 0.72
    elif row["credit_score"] < 600:
        base *= 1.28
    if row["days_past_due"] >= 90:
        base = max(base, 0.55)
    elif row["days_past_due"] >= 60:
        base = max(base, 0.38)
    elif row["days_past_due"] >= 30:
        base = max(base, 0.24)
    if row["default_flag"] == 1:
        return 1.0
    return round(float(max(0.01, min(base, 0.85))), 4)
def risk_priority_band(score: float) -> str:
    if score >= 80:
        return "Critical Priority"
    if score >= 60:
        return "High Priority"
    if score >= 35:
        return "Medium Priority"
    return "Low Priority"
def create_loan_risk_mart(customers, apps, loans, repayments, snapshots):
    snapshots = snapshots.copy()
    snapshots["snapshot_date"] = pd.to_datetime(snapshots["snapshot_date"])
    snapshots = snapshots[snapshots.snapshot_date <= pd.Timestamp(END_DATE)]
    if snapshots.duplicated(["loan_id", "snapshot_date"]).any():
        raise ValueError("Duplicate loan snapshots")
    latest_snapshots = (
        snapshots.sort_values(["loan_id", "snapshot_date"])
        .groupby("loan_id", as_index=False)
        .tail(1)
    )
    repayments = repayments[pd.to_datetime(repayments.due_date) <= pd.Timestamp(END_DATE)].copy()
    repayment_features = repayments.groupby("loan_id").agg(
        total_due_amount=("due_amount", "sum"),
        total_paid_amount=("paid_amount", "sum"),
        repayment_count=("repayment_id", "count"),
        missed_payment_count=("payment_status", lambda x: int((x == "Missed").sum())),
        partial_payment_count=("payment_status", lambda x: int((x == "Partial").sum())),
        late_payment_count=("payment_status", lambda x: int((x == "Late").sum())),
        avg_days_late=("days_late", "mean"),
        max_days_late=("days_late", "max"),
    ).reset_index()
    mart = loans.merge(
        apps,
        on=["application_id", "customer_id"],
        how="left",
        suffixes=("", "_application"),
        validate="one_to_one",
    ).merge(
        customers,
        on="customer_id",
        how="left",
        validate="many_to_one",
    ).merge(
        latest_snapshots[
            [
                "loan_id",
                "snapshot_date",
                "outstanding_balance",
                "delinquency_bucket",
                "roll_rate_stage",
                "collection_status",
                "days_past_due", "default_flag", "write_off_flag",
            ]
        ],
        on="loan_id",
        how="left",
        validate="one_to_one",
        suffixes=("", "_snapshot"),
    ).merge(
        repayment_features,
        on="loan_id",
        how="left",
        validate="one_to_one",
    )
    if mart.snapshot_date.isna().any() or mart.monthly_income.isna().any() or mart.risk_band.isna().any():
        raise ValueError("Missing snapshot, customer or application")
    if not mart.loc[mart.loan_status.ne("Closed"),"snapshot_date"].eq(pd.Timestamp(END_DATE)).all():
        raise ValueError("Missing cutoff snapshot for nonclosed loan")
    for col in ["days_past_due", "default_flag", "write_off_flag"]:
        if not mart[col].eq(mart[col+"_snapshot"]).all():
            raise ValueError(f"Loan/snapshot mismatch: {col}")
        mart[col] = mart[col+"_snapshot"]
    if not np.allclose(mart.current_outstanding, mart.outstanding_balance, atol=.01, rtol=0):
        raise ValueError("Loan/snapshot balance mismatch")
    mart["current_outstanding"] = mart.outstanding_balance
    if not mart.delinquency_bucket.eq(mart.apply(lambda r: dpd_bucket(r.days_past_due,r.default_flag,r.write_off_flag),axis=1)).all():
        raise ValueError("Invalid snapshot bucket")
    mart["as_of_date"] = END_DATE
    mart["income_band"] = mart["monthly_income"].apply(bucket_income)
    mart["loan_to_income_ratio"] = mart["principal_amount"] / mart["monthly_income"].clip(lower=1)
    for col in ["total_due_amount","total_paid_amount","missed_payment_count","partial_payment_count","late_payment_count","avg_days_late","max_days_late"]:
        mart[col] = mart[col].fillna(0)
    mart["repayment_completion_rate"] = mart["total_paid_amount"] / mart["total_due_amount"].replace(0, np.nan)
    mart["repayment_completion_rate"] = mart["repayment_completion_rate"].fillna(0).clip(0, 1.5).round(4)
    mart["pd_score"] = mart.apply(pd_proxy, axis=1)
    mart["behavioral_risk_proxy"] = mart["pd_score"]
    mart["lgd"] = LGD
    mart["ead"] = eligible_exposure(mart)
    mart["realized_principal_write_off"] = mart.current_outstanding.where(mart.write_off_flag.eq(1),0)
    mart["ecl_definition"] = "illustrative_behavioral_proxy_not_calibrated_pd"
    mart["expected_credit_loss"] = (mart["pd_score"] * mart["lgd"] * mart["ead"]).round(2)
    mart["par30_flag"] = (mart["days_past_due"] >= 30).astype(int)
    mart["par60_flag"] = (mart["days_past_due"] >= 60).astype(int)
    mart["par90_flag"] = (mart["days_past_due"] >= 90).astype(int)
    mart["risk_priority_score"] = (
        mart["pd_score"] * 45
        + mart["par30_flag"] * 12
        + mart["par60_flag"] * 12
        + mart["par90_flag"] * 16
        + (mart["current_outstanding"] / max(mart["current_outstanding"].max(), 1)) * 15
    ).round(2)
    mart["risk_priority_band"] = mart["risk_priority_score"].apply(risk_priority_band)
    final_cols = [
        "loan_id", "application_id", "customer_id", "state", "city",
        "gender", "employment_type", "occupation_category", "income_band",
        "monthly_income", "credit_score", "debt_to_income_ratio",
        "acquisition_channel", "loan_product", "purpose_category", "risk_band",
        "underwriting_score", "disbursement_date", "principal_amount",
        "interest_rate", "tenure_months", "emi_amount", "loan_status",
        "current_outstanding", "days_past_due", "delinquency_bucket",
        "default_flag", "write_off_flag", "total_due_amount",
        "total_paid_amount", "repayment_completion_rate",
        "missed_payment_count", "partial_payment_count", "late_payment_count",
        "avg_days_late", "max_days_late", "pd_score", "lgd", "ead",
        "expected_credit_loss", "par30_flag", "par60_flag", "par90_flag",
        "risk_priority_score", "risk_priority_band", "snapshot_date", "as_of_date", "behavioral_risk_proxy", "realized_principal_write_off", "ecl_definition"
    ]
    return mart[final_cols].copy()
def create_collections_work_queue(loan_risk_mart, collections):
    collections = collections[pd.to_datetime(collections.action_date) <= pd.Timestamp(END_DATE)]
    collection_features = collections.groupby("loan_id").agg(
        total_contact_attempts=("action_id", "count"),
        total_recovered_amount=("recovered_amount", "sum"),
        promise_to_pay_count=("promise_to_pay_flag", "sum"),
        last_action_date=("action_date", "max"),
        last_contact_attempt_number=("contact_attempt_number", "max"),
    ).reset_index()
    queue = loan_risk_mart.merge(collection_features, on="loan_id", how="left")
    fill_cols = ["total_contact_attempts", "total_recovered_amount", "promise_to_pay_count", "last_contact_attempt_number"]
    for col in fill_cols:
        queue[col] = queue[col].fillna(0)
    queue["last_action_date"] = queue["last_action_date"].fillna("No Prior Contact")
    queue = queue[
        (queue["loan_status"].isin(["Active", "Defaulted"]))
        & (queue["days_past_due"] > 0)
        & (queue["write_off_flag"] == 0)
    ].copy()
    from src.analytics.collections_policy_fairness import priority_score
    queue["expected_recoverable_value"] = (queue.current_outstanding * (1 - queue.lgd)).clip(lower=0, upper=queue.current_outstanding).round(2)
    queue["collections_priority_score"] = priority_score(queue)
    def next_action(row):
        if row["default_flag"] == 1:
            return "Settlement / hardship review"
        if row["days_past_due"] <= 30:
            return "Digital reminder + payment link"
        if row["days_past_due"] <= 60:
            return "Priority phone call"
        if row["days_past_due"] <= 90:
            return "Escalated call + field follow-up"
        if row["default_flag"] == 1:
            return "Settlement offer / legal review"
        return "Senior collections review"
    queue["recommended_next_action"] = queue.apply(next_action, axis=1)
    queue = queue.sort_values(["collections_priority_score", "loan_id"], ascending=[False, True])
    return queue
def create_roll_rate_mart(snapshots):
    s = snapshots.copy()
    s["snapshot_date"] = pd.to_datetime(s["snapshot_date"])
    s = s.sort_values(["loan_id", "snapshot_date"])
    s["previous_bucket"] = s.groupby("loan_id")["delinquency_bucket"].shift(1)
    s["previous_snapshot_date"] = s.groupby("loan_id")["snapshot_date"].shift(1)
    transitions = s.dropna(subset=["previous_bucket"]).copy()
    transitions = transitions[transitions.snapshot_date.dt.is_month_end & transitions.previous_snapshot_date.dt.is_month_end & ((transitions.snapshot_date.dt.year*12+transitions.snapshot_date.dt.month)-(transitions.previous_snapshot_date.dt.year*12+transitions.previous_snapshot_date.dt.month)).eq(1)].copy()
    transitions["snapshot_month"] = transitions["snapshot_date"].dt.to_period("M").astype(str)
    roll = transitions.groupby(
        ["snapshot_month", "previous_bucket", "delinquency_bucket"]
    ).agg(
        transition_count=("loan_id", "nunique"),
        outstanding_balance=("outstanding_balance", "sum"),
    ).reset_index()
    previous_totals = roll.groupby(["snapshot_month", "previous_bucket"])["transition_count"].transform("sum")
    roll["transition_eligible_count"] = previous_totals
    roll["roll_rate"] = roll["transition_count"] / previous_totals
    order = {"Current":0,"1-30 DPD":1,"31-60 DPD":2,"61-90 DPD":3,"90+ DPD":4,"Default":5,"Write-off":6}
    delta = roll.delinquency_bucket.map(order)-roll.previous_bucket.map(order)
    roll["transition_type"] = np.select([delta.gt(0),delta.lt(0)], ["Forward", "Cure or improvement"],default="Unchanged")
    return roll
def create_vintage_mart(loans, snapshots):
    # Fixed original cohort, evaluated at calendar month ends (MOB 0 = origination month).
    l = loans.copy()
    l["origination_month"] = pd.to_datetime(l.disbursement_date).dt.to_period("M")
    l["default_date"] = pd.to_datetime(l.default_date, errors="coerce")
    ss = snapshots.copy()
    ss["snapshot_date"] = pd.to_datetime(ss.snapshot_date)
    ss = ss[ss.snapshot_date.dt.is_month_end].merge(l[["loan_id","origination_month"]],on="loan_id",validate="many_to_one")
    ss["report_month"] = ss.snapshot_date.dt.to_period("M")
    rows = []
    for cohort, group in l.groupby("origination_month"):
        for month in pd.period_range(cohort, pd.Period(END_DATE, freq="M"), freq="M"):
            end = month.end_time.normalize()
            if end > pd.Timestamp(END_DATE): continue
            observed = ss[(ss.origination_month==cohort)&(ss.report_month==month)]
            n = len(group)
            count = int(group.default_date.le(end).sum())
            row = dict(origination_month=str(cohort), months_on_book=month.ordinal-cohort.ordinal, loans_observed=len(observed), cohort_size=n, report_month=str(month), outstanding_balance=observed.loc[observed.write_off_flag.eq(0),"outstanding_balance"].sum(), cumulative_defaults=count, cumulative_default_rate=count/n)
            for t in (30,60,90):
                hits = int(((observed.days_past_due>=t)&observed.write_off_flag.eq(0)).sum())
                row[f"dpd{t}_loans"] = hits
                row[f"dpd{t}_rate"] = hits/n
            rows.append(row)
    return pd.DataFrame(rows)
def create_segment_performance_mart(loan_risk_mart):
    dimensions = [
        "loan_product",
        "state",
        "employment_type",
        "risk_band",
        "income_band",
        "acquisition_channel",
    ]
    rows = []
    loan_risk_mart = loan_risk_mart.copy()
    for t in (30,60,90):
        loan_risk_mart[f"par{t}_exposure"] = loan_risk_mart.ead * loan_risk_mart[f"par{t}_flag"]
    for dim in dimensions:
        grouped = loan_risk_mart.groupby(dim).agg(
            loans=("loan_id", "nunique"),
            total_principal=("principal_amount", "sum"),
            outstanding_balance=("ead", "sum"),
            avg_interest_rate=("interest_rate", "mean"),
            default_rate=("default_flag", "mean"),
            write_off_rate=("write_off_flag", "mean"),
            par30_rate=("par30_exposure", "sum"),
            par60_rate=("par60_exposure", "sum"),
            par90_rate=("par90_exposure", "sum"),
            expected_credit_loss=("expected_credit_loss", "sum"),
            avg_pd_score=("pd_score", "mean"),
        ).reset_index()
        for t in (30,60,90):
            grouped[f"par{t}_rate"] = grouped[f"par{t}_rate"].div(grouped.outstanding_balance.replace(0,np.nan)).fillna(0)
        grouped = grouped.rename(columns={dim: "segment_value"})
        grouped["segment_type"] = dim
        rows.append(grouped)
    segment = pd.concat(rows, ignore_index=True)
    segment["avg_interest_rate"] = segment["avg_interest_rate"].round(2)
    rate_cols = ["default_rate", "write_off_rate", "par30_rate", "par60_rate", "par90_rate", "avg_pd_score"]
    for col in rate_cols:
        segment[col] = segment[col].round(4)
    amount_cols = ["total_principal", "outstanding_balance", "expected_credit_loss"]
    for col in amount_cols:
        segment[col] = segment[col].round(2)
    return segment[
        [
            "segment_type", "segment_value", "loans", "total_principal",
            "outstanding_balance", "avg_interest_rate", "default_rate",
            "write_off_rate", "par30_rate", "par60_rate", "par90_rate",
            "expected_credit_loss", "avg_pd_score",
        ]
    ]
def main():
    MARTS_DIR.mkdir(parents=True, exist_ok=True)
    customers = pd.read_csv(PROCESSED_DATA_DIR / "customers_clean.csv")
    apps = pd.read_csv(PROCESSED_DATA_DIR / "loan_applications_clean.csv")
    loans = pd.read_csv(PROCESSED_DATA_DIR / "loans_clean.csv")
    repayments = pd.read_csv(PROCESSED_DATA_DIR / "repayment_transactions_clean.csv")
    snapshots = pd.read_csv(PROCESSED_DATA_DIR / "delinquency_snapshots_clean.csv")
    collections = pd.read_csv(PROCESSED_DATA_DIR / "collections_actions_clean.csv")
    loan_risk_mart = create_loan_risk_mart(customers, apps, loans, repayments, snapshots)
    collections_work_queue = create_collections_work_queue(loan_risk_mart, collections)
    roll_rate_mart = create_roll_rate_mart(snapshots)
    vintage_mart = create_vintage_mart(loans, snapshots)
    segment_performance_mart = create_segment_performance_mart(loan_risk_mart)
    outputs = {
        "mart_loan_risk_base.csv": loan_risk_mart,
        "mart_collections_work_queue.csv": collections_work_queue,
        "mart_roll_rate_monthly.csv": roll_rate_mart,
        "mart_vintage_analysis.csv": vintage_mart,
        "mart_segment_performance.csv": segment_performance_mart,
    }
    summary_rows = []
    for file_name, df in outputs.items():
        df.to_csv(MARTS_DIR / file_name, index=False)
        summary_rows.append(
            {
                "mart_file": file_name,
                "rows": len(df),
                "columns": df.shape[1],
                "missing_values": int(df.isna().sum().sum()),
            }
        )
    summary = pd.DataFrame(summary_rows)
    summary.to_csv(MART_SUMMARY_FILE, index=False)
    print("Analytics marts created successfully")
    print(f"Marts folder: {MARTS_DIR}")
    print("")
    print(summary.to_string(index=False))
if __name__ == "__main__":
    main()
