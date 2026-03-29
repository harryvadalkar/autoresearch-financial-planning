"""
strategy.py — BASELINE (Experiment 0)
======================================
Starting point for the autonomous ratchet loop.
Fixed 4% rule with 50/50 allocation, SS at FRA (67).
"""
import numpy as np

def strategy(year, portfolio_value, spending_target, cumulative_inflation,
             stock_return_last_year, bond_return_last_year, ss_income, state):
    """Baseline: Fixed 4% rule with 50/50 allocation."""
    if year == 0:
        state['initial_withdrawal'] = portfolio_value * 0.04
        state['ss_claiming_age'] = 67
    withdrawal = state['initial_withdrawal'] * cumulative_inflation
    equity_alloc = 0.50
    return withdrawal, equity_alloc
