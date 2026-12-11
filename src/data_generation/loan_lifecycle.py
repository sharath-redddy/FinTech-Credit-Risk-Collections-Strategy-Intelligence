"""Synthetic installment ledger; amounts in INR, principal rounded to paise.
No late fees, partial payments or post-write-off recoveries in this version.
Written-off principal remains gross unpaid principal, not active exposure.
"""
import random
import pandas as pd
from src.config import RANDOM_SEED

def schedule(loan, cutoff):
    cutoff = pd.Timestamp(cutoff)
    start = pd.Timestamp(loan["disbursement_date"])
    rng = random.Random(RANDOM_SEED + int(loan["loan_id"][4:]))
    n = int(loan["tenure_months"])
    balance = float(loan["principal_amount"])
    rate = float(loan["interest_rate"]) / 1200
    emi = float(loan["emi_amount"])
    stop = int(loan["simulated_stop_installment"])
    rows = []
    for i in range(1, n+1):
        due = start + pd.DateOffset(months=i)
        interest = round(balance * rate, 2)
        principal = balance if i == n else min(balance, max(0, round(emi-interest, 2)))
        balance = round(balance-principal, 2)
        amount = round(principal+interest, 2)
        delay = rng.choices([0, 7, 20, 45, 75], [70, 12, 9, 6, 3])[0]
        # Regional stress is introduced through actual late payments, not fake snapshot balances.
        if loan.get("simulated_regional_stress", 0) and pd.Timestamp("2025-10-01") <= due <= pd.Timestamp("2025-12-31"):
            delay = max(delay, rng.choice([20,45,75]))
        payment = due + pd.Timedelta(days=delay)
        if (stop and i >= stop) or payment > cutoff:
            payment = None
        status = "Pending" if due >= cutoff else "Missed"
        if payment is not None:
            status = "Paid" if delay == 0 else "Late"
        rows.append(dict(loan_id=loan["loan_id"], due_date=due, payment_date=payment,
                         due_amount=amount, paid_amount=amount if payment is not None else 0.,
                         scheduled_principal=principal, principal_paid=principal if payment is not None else 0.,
                         interest_paid=interest if payment is not None else 0., payment_status=status,
                         days_late=delay if payment is not None else max(0,(cutoff-due).days),
                         payment_method=rng.choice(["UPI","Auto Debit","Net Banking","Debit Card"]) if payment is not None else None))
    return rows

def event_dates(loan, rows, cutoff):
    cutoff = pd.Timestamp(cutoff)
    stop = int(loan["simulated_stop_installment"])
    default = rows[stop-1]["due_date"] + pd.Timedelta(days=90) if stop else None
    if default is not None and default > cutoff: default = None
    writeoff = default + pd.Timedelta(days=180) if default is not None and int(loan["simulated_writeoff"]) else None
    if writeoff is not None and writeoff > cutoff: writeoff = None
    closure = max(r["payment_date"] for r in rows) if all(r["payment_date"] is not None for r in rows) else None
    return default, writeoff, closure

def state_at(loan, rows, date):
    date = pd.Timestamp(date)
    paid = [r for r in rows if r["payment_date"] is not None and r["payment_date"] <= date]
    unpaid = [r["due_date"] for r in rows if r["due_date"] < date and (r["payment_date"] is None or r["payment_date"] > date)]
    outstanding = round(max(0, float(loan["principal_amount"])-sum(r["principal_paid"] for r in paid)),2)
    dpd = min(720,max(0,(date-min(unpaid)).days)) if unpaid else 0
    default = int(pd.notna(loan.get("default_date")) and pd.Timestamp(loan["default_date"]) <= date)
    writeoff = int(pd.notna(loan.get("write_off_date")) and pd.Timestamp(loan["write_off_date"]) <= date)
    return outstanding, dpd, default, writeoff
