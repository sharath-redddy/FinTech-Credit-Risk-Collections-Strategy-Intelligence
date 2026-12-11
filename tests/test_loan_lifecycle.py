import pandas as pd
from src.data_generation.loan_lifecycle import schedule, event_dates, state_at

def loan(stop=0, writeoff=0):
    return dict(loan_id='LOAN00000001', disbursement_date='2024-01-01', principal_amount=6000, interest_rate=0, tenure_months=6, emi_amount=1000, simulated_stop_installment=stop, simulated_writeoff=writeoff)

def test_closed_principal():
    l=loan(); rows=schedule(l,'2025-01-01'); d,w,c=event_dates(l,rows,'2025-01-01'); l.update(default_date=d,write_off_date=w)
    assert c is not None and d is None and w is None
    assert state_at(l,rows,c)==(0,0,0,0)
    assert sum(r['principal_paid'] for r in rows)==6000

def test_default_timing():
    l=loan(2,1); rows=schedule(l,'2025-01-01'); d,w,c=event_dates(l,rows,'2025-01-01'); l.update(default_date=d,write_off_date=w)
    assert d == rows[1]['due_date']+pd.Timedelta(days=90)
    assert state_at(l,rows,d-pd.Timedelta(days=1))[2]==0
    assert state_at(l,rows,d)[1:3]==(90,1)
    assert state_at(l,rows,w)[3]==1 and c is None

def test_censored_default():
    l=loan(1,1); rows=schedule(l,'2024-03-01'); assert event_dates(l,rows,'2024-03-01')==(None,None,None)
    assert all(r['payment_date'] is None for r in rows)

def test_no_future_payments():
    l=loan(); rows=schedule(l,'2024-02-02'); assert all(r['payment_date'] is None or r['payment_date']<=pd.Timestamp('2024-02-02') for r in rows)
    assert rows==schedule(l,'2024-02-02')
