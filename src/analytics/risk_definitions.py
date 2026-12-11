"""Shared illustrative portfolio definitions (not regulatory ECL)."""
import pandas as pd
LGD = 0.60

def eligible_exposure(frame):
    return frame.current_outstanding.clip(lower=0).where(frame.loan_status.isin(['Active','Defaulted']),0.)

def exposure_par(frame, threshold):
    exposure = eligible_exposure(frame)
    denominator = exposure.sum()
    return float(exposure[frame.days_past_due.ge(threshold)].sum()/denominator) if denominator else 0.
