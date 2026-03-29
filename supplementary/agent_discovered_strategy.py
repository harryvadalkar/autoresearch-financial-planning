"""
strategy.py — THE AGENT-MODIFIABLE FILE
========================================
"""
import numpy as np

def strategy(year, portfolio_value, spending_target, cumulative_inflation,
             stock_return_last_year, bond_return_last_year, ss_income, state):
    """Strategy"""
    if year == 0:
        state['last_withdrawal'] = portfolio_value * 0.042
        state['last_target'] = spending_target
        state['ss_claiming_age'] = 70
        return state['last_withdrawal'], 0.4
    yr_inflation = (spending_target / state['last_target']) - 1.0 if state['last_target'] > 0 else 0.025
    state['last_target'] = spending_target
    capped = max(-0.01, min(yr_inflation, 0.034))
    withdrawal = state['last_withdrawal'] * (1 + capped)
    state['last_withdrawal'] = withdrawal
    equity_alloc = 0.40
    return withdrawal, equity_alloc
