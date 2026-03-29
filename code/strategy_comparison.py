"""
strategy.py — Withdrawal Strategy Implementations
===================================================
This is the AGENT-MODIFIABLE FILE. In Karpathy's AutoResearch, the agent
iterates on train.py. Here, the agent iterates on this file.

For this paper, we simulate the autonomous discovery process by implementing
the full trajectory of strategies an agent would plausibly discover, from
baseline through increasingly sophisticated approaches.

Each strategy function has the signature:
    strategy_fn(year, portfolio_value, spending_target, cumulative_inflation,
                stock_return_last_year, bond_return_last_year, ss_income,
                state) -> (withdrawal_amount, equity_allocation)
"""

import numpy as np


# ============================================================================
# EXPERIMENT 1 (BASELINE): Fixed 4% Rule (Bengen 1994)
# ============================================================================

def strategy_fixed_4pct(year, portfolio_value, spending_target, cumulative_inflation,
                        stock_return_last_year, bond_return_last_year, ss_income, state):
    """Classic 4% rule: withdraw 4% of initial portfolio, adjusted for inflation."""
    if year == 0:
        state['initial_withdrawal'] = portfolio_value * 0.04
        state['ss_claiming_age'] = 67
    withdrawal = state['initial_withdrawal'] * cumulative_inflation
    equity_alloc = 0.50
    return withdrawal, equity_alloc


# ============================================================================
# EXPERIMENT 2: Fixed 3.9% Rule (Morningstar 2025 recommendation)
# ============================================================================

def strategy_fixed_3_9pct(year, portfolio_value, spending_target, cumulative_inflation,
                          stock_return_last_year, bond_return_last_year, ss_income, state):
    """Morningstar 2025 base case: 3.9% of initial, inflation-adjusted."""
    if year == 0:
        state['initial_withdrawal'] = portfolio_value * 0.039
        state['ss_claiming_age'] = 67
    withdrawal = state['initial_withdrawal'] * cumulative_inflation
    equity_alloc = 0.40  # Morningstar optimal: 30-50% equities
    return withdrawal, equity_alloc


# ============================================================================
# EXPERIMENT 3: Constant Percentage (5% of current portfolio)
# ============================================================================

def strategy_constant_pct_5(year, portfolio_value, spending_target, cumulative_inflation,
                            stock_return_last_year, bond_return_last_year, ss_income, state):
    """Withdraw 5% of current portfolio value each year."""
    if year == 0:
        state['ss_claiming_age'] = 67
    withdrawal = portfolio_value * 0.05
    equity_alloc = 0.50
    return withdrawal, equity_alloc


# ============================================================================
# EXPERIMENT 4: Guyton-Klinger Guardrails
# ============================================================================

def strategy_guyton_klinger(year, portfolio_value, spending_target, cumulative_inflation,
                            stock_return_last_year, bond_return_last_year, ss_income, state):
    """Guyton-Klinger decision rules with guardrails."""
    if year == 0:
        state['last_withdrawal'] = portfolio_value * 0.05
        state['initial_portfolio'] = portfolio_value
        state['ss_claiming_age'] = 67

    # Start with inflation-adjusted prior withdrawal
    withdrawal = state['last_withdrawal'] * (1 + 0.025)  # assume ~2.5% inflation

    # Guardrails: current withdrawal rate relative to portfolio
    current_rate = withdrawal / portfolio_value if portfolio_value > 0 else 1.0
    initial_rate = 0.05

    # Upper guardrail: if rate > 120% of initial, cut spending 10%
    if current_rate > initial_rate * 1.20:
        withdrawal *= 0.90

    # Lower guardrail: if rate < 80% of initial, raise spending 10%
    if current_rate < initial_rate * 0.80:
        withdrawal *= 1.10

    # Prosperity rule: no raise if portfolio below initial (inflation-adj)
    if portfolio_value < state['initial_portfolio'] * cumulative_inflation:
        withdrawal = min(withdrawal, state['last_withdrawal'])

    state['last_withdrawal'] = withdrawal
    equity_alloc = 0.60
    return withdrawal, equity_alloc


# ============================================================================
# EXPERIMENT 5: Vanguard Dynamic Spending (floor/ceiling)
# ============================================================================

def strategy_vanguard_dynamic(year, portfolio_value, spending_target, cumulative_inflation,
                              stock_return_last_year, bond_return_last_year, ss_income, state):
    """Vanguard dynamic spending: percentage of portfolio with floor/ceiling adjustments."""
    if year == 0:
        state['last_spending'] = portfolio_value * 0.04
        state['ss_claiming_age'] = 67

    target_spending = portfolio_value * 0.04
    ceiling = state['last_spending'] * 1.05  # max 5% increase
    floor = state['last_spending'] * 0.975   # max 2.5% decrease

    withdrawal = np.clip(target_spending, floor, ceiling)
    state['last_spending'] = withdrawal
    equity_alloc = 0.50
    return withdrawal, equity_alloc


# ============================================================================
# EXPERIMENT 6: Actuarial Method (RMD-style)
# ============================================================================

def strategy_actuarial(year, portfolio_value, spending_target, cumulative_inflation,
                       stock_return_last_year, bond_return_last_year, ss_income, state):
    """Withdraw 1/(remaining years) of portfolio — actuarial approach."""
    if year == 0:
        state['ss_claiming_age'] = 67
    remaining_years = max(1, 30 - year)
    withdrawal = portfolio_value / remaining_years
    equity_alloc = max(0.20, 0.60 - year * 0.013)  # declining equity glide
    return withdrawal, equity_alloc


# ============================================================================
# EXPERIMENT 7: Endowment Approach (trailing average)
# ============================================================================

def strategy_endowment(year, portfolio_value, spending_target, cumulative_inflation,
                       stock_return_last_year, bond_return_last_year, ss_income, state):
    """University endowment style: 4.5% of 3-year trailing average portfolio."""
    if year == 0:
        state['history'] = [portfolio_value]
        state['ss_claiming_age'] = 67
    else:
        state['history'].append(portfolio_value)

    lookback = state['history'][-3:] if len(state['history']) >= 3 else state['history']
    avg_portfolio = np.mean(lookback)
    withdrawal = avg_portfolio * 0.045
    equity_alloc = 0.55
    return withdrawal, equity_alloc


# ============================================================================
# EXPERIMENT 8: Aggressive Survival Optimizer (Goodhart demonstration)
# ============================================================================

def strategy_survival_maximizer(year, portfolio_value, spending_target, cumulative_inflation,
                                stock_return_last_year, bond_return_last_year, ss_income, state):
    """Minimizes withdrawal to maximize survival. Demonstrates Goodhart's Law."""
    if year == 0:
        state['ss_claiming_age'] = 62  # claim early for more SS income
    # Withdraw bare minimum — rely on Social Security
    min_spending = spending_target * 0.30  # only 30% of target
    net_need = max(0, min_spending - ss_income)
    withdrawal = min(net_need, portfolio_value * 0.015)
    equity_alloc = 0.80  # aggressive growth since barely touching portfolio
    return withdrawal, equity_alloc


# ============================================================================
# EXPERIMENT 9: Guardrails + Delayed Social Security (Agent iteration 1)
# ============================================================================

def strategy_guardrails_delayed_ss(year, portfolio_value, spending_target, cumulative_inflation,
                                    stock_return_last_year, bond_return_last_year, ss_income, state):
    """Guardrails with delayed SS claiming to age 70 (bridge strategy)."""
    if year == 0:
        state['last_withdrawal'] = portfolio_value * 0.048  # higher initial to bridge
        state['initial_portfolio'] = portfolio_value
        state['ss_claiming_age'] = 70  # delayed claiming

    withdrawal = state['last_withdrawal'] * (1 + 0.025)
    current_rate = withdrawal / portfolio_value if portfolio_value > 0 else 1.0

    # Tighter guardrails during bridge period
    age = 65 + year
    if age < 70:  # pre-SS period: wider guardrails
        upper_limit = 0.065
        lower_limit = 0.035
    else:  # post-SS: tighter guardrails
        upper_limit = 0.055
        lower_limit = 0.030

    if current_rate > upper_limit:
        withdrawal *= 0.90
    if current_rate < lower_limit:
        withdrawal *= 1.10

    state['last_withdrawal'] = withdrawal
    equity_alloc = 0.55
    return withdrawal, equity_alloc


# ============================================================================
# EXPERIMENT 10: Dynamic Allocation + Guardrails (Agent iteration 2)
# ============================================================================

def strategy_dynamic_alloc_guardrails(year, portfolio_value, spending_target, cumulative_inflation,
                                       stock_return_last_year, bond_return_last_year, ss_income, state):
    """Combines dynamic allocation (funded ratio) with guardrail spending."""
    if year == 0:
        state['last_withdrawal'] = portfolio_value * 0.042
        state['initial_portfolio'] = portfolio_value
        state['ss_claiming_age'] = 68

    # Funded ratio: portfolio relative to PV of remaining spending
    remaining_years = max(1, 30 - year)
    pv_spending = spending_target * remaining_years * 0.85  # rough PV
    funded_ratio = portfolio_value / pv_spending if pv_spending > 0 else 1.0

    # Dynamic allocation based on funded ratio
    if funded_ratio > 1.5:
        equity_alloc = 0.35  # well funded, reduce risk
    elif funded_ratio > 1.0:
        equity_alloc = 0.50
    elif funded_ratio > 0.75:
        equity_alloc = 0.55
    else:
        equity_alloc = 0.40  # underfunded, reduce volatility

    # Guardrail spending
    withdrawal = state['last_withdrawal'] * (1 + 0.025)
    current_rate = withdrawal / portfolio_value if portfolio_value > 0 else 1.0

    if current_rate > 0.06:
        withdrawal *= 0.92
    if current_rate < 0.03:
        withdrawal *= 1.08

    state['last_withdrawal'] = withdrawal
    return withdrawal, equity_alloc


# ============================================================================
# EXPERIMENT 11: Endowment + Guardrails + Delayed SS (Agent iteration 3)
# ============================================================================

def strategy_endowment_guardrails_ss70(year, portfolio_value, spending_target, cumulative_inflation,
                                        stock_return_last_year, bond_return_last_year, ss_income, state):
    """Combines endowment smoothing with guardrails and delayed SS."""
    if year == 0:
        state['history'] = [portfolio_value]
        state['ss_claiming_age'] = 70

    state['history'].append(portfolio_value)
    lookback = state['history'][-3:]
    avg_portfolio = np.mean(lookback)

    # Base: 4.5% of trailing average
    base_withdrawal = avg_portfolio * 0.045

    # Guardrails on the withdrawal rate
    current_rate = base_withdrawal / portfolio_value if portfolio_value > 0 else 1.0
    if current_rate > 0.06:
        base_withdrawal = portfolio_value * 0.055
    elif current_rate < 0.025:
        base_withdrawal = portfolio_value * 0.03

    equity_alloc = 0.50
    return base_withdrawal, equity_alloc


# ============================================================================
# EXPERIMENT 12: Funded-Ratio Adaptive (Agent iteration 4)
# ============================================================================

def strategy_funded_ratio_adaptive(year, portfolio_value, spending_target, cumulative_inflation,
                                    stock_return_last_year, bond_return_last_year, ss_income, state):
    """Withdrawal rate adjusts based on funded ratio; allocation follows."""
    if year == 0:
        state['ss_claiming_age'] = 69
        state['initial_portfolio'] = portfolio_value
        state['last_withdrawal'] = portfolio_value * 0.04

    remaining_years = max(1, 30 - year)
    pv_spending = spending_target * remaining_years * 0.80
    funded_ratio = portfolio_value / pv_spending if pv_spending > 0 else 1.0

    # Withdrawal rate scales with funded ratio
    if funded_ratio > 1.5:
        rate = 0.055
    elif funded_ratio > 1.2:
        rate = 0.048
    elif funded_ratio > 1.0:
        rate = 0.042
    elif funded_ratio > 0.8:
        rate = 0.035
    else:
        rate = 0.028

    withdrawal = portfolio_value * rate

    # Smoothing: don't change more than 8% from last year
    ceiling = state['last_withdrawal'] * 1.08
    floor = state['last_withdrawal'] * 0.92
    withdrawal = np.clip(withdrawal, floor, ceiling)
    state['last_withdrawal'] = withdrawal

    # Allocation: reduce equity as funded ratio drops
    if funded_ratio > 1.3:
        equity_alloc = 0.40
    elif funded_ratio > 1.0:
        equity_alloc = 0.50
    else:
        equity_alloc = 0.45  # slightly less equity when underfunded

    return withdrawal, equity_alloc


# ============================================================================
# EXPERIMENT 13: TPAW-style (Time-Proportional Amortized Withdrawals)
# ============================================================================

def strategy_tpaw(year, portfolio_value, spending_target, cumulative_inflation,
                  stock_return_last_year, bond_return_last_year, ss_income, state):
    """Amortize portfolio over remaining years with safety margin."""
    if year == 0:
        state['ss_claiming_age'] = 67
    remaining_years = max(1, 30 - year)
    # Withdraw portfolio / remaining_years with a safety margin
    safety_factor = 0.90  # keep 10% buffer
    withdrawal = (portfolio_value * safety_factor) / remaining_years
    # Allocation: rising equity (Kitces/Pfau style)
    equity_alloc = min(0.70, 0.30 + year * 0.015)
    return withdrawal, equity_alloc


# ============================================================================
# EXPERIMENT 14: Rising Equity Glide + Vanguard Dynamic (Agent iteration 5)
# ============================================================================

def strategy_rising_equity_dynamic(year, portfolio_value, spending_target, cumulative_inflation,
                                    stock_return_last_year, bond_return_last_year, ss_income, state):
    """Rising equity glide path with Vanguard-style floor/ceiling spending."""
    if year == 0:
        state['last_spending'] = portfolio_value * 0.042
        state['ss_claiming_age'] = 70

    # Vanguard dynamic spending
    target = portfolio_value * 0.042
    ceiling = state['last_spending'] * 1.05
    floor = state['last_spending'] * 0.97
    withdrawal = np.clip(target, floor, ceiling)
    state['last_spending'] = withdrawal

    # Rising equity glide path (Kitces & Pfau 2015)
    equity_alloc = min(0.70, 0.30 + year * 0.015)
    return withdrawal, equity_alloc


# ============================================================================
# EXPERIMENT 15: Agent's Best Discovery — Composite Strategy
# ============================================================================

def strategy_agent_composite(year, portfolio_value, spending_target, cumulative_inflation,
                             stock_return_last_year, bond_return_last_year, ss_income, state):
    """
    The agent's best discovery: combines endowment smoothing, funded-ratio
    adaptive allocation, delayed SS to 70, guardrail spending limits, and
    a rising equity glide path. This represents the kind of non-obvious
    combination that autonomous experimentation discovers.
    """
    if year == 0:
        state['history'] = [portfolio_value]
        state['ss_claiming_age'] = 70
        state['last_withdrawal'] = portfolio_value * 0.043

    # Track portfolio history for endowment smoothing
    state['history'].append(portfolio_value)
    lookback = state['history'][-3:]
    avg_portfolio = np.mean(lookback)

    # Funded ratio calculation
    remaining_years = max(1, 30 - year)
    pv_spending = spending_target * remaining_years * 0.82
    funded_ratio = portfolio_value / pv_spending if pv_spending > 0 else 1.0

    # Base withdrawal: 4.3% of 3-year trailing average
    base_withdrawal = avg_portfolio * 0.043

    # Adjust rate by funded ratio
    if funded_ratio > 1.4:
        base_withdrawal *= 1.12  # spend more if well-funded
    elif funded_ratio < 0.85:
        base_withdrawal *= 0.88  # cut if underfunded

    # Guardrails: max 7% year-over-year change
    ceiling = state['last_withdrawal'] * 1.07
    floor = state['last_withdrawal'] * 0.93
    withdrawal = np.clip(base_withdrawal, floor, ceiling)

    # Hard guardrails on withdrawal rate
    rate = withdrawal / portfolio_value if portfolio_value > 0 else 1.0
    if rate > 0.065:
        withdrawal = portfolio_value * 0.06
    elif rate < 0.025:
        withdrawal = portfolio_value * 0.03

    state['last_withdrawal'] = withdrawal

    # Rising equity glide with funded-ratio adjustment
    base_equity = min(0.65, 0.35 + year * 0.012)
    if funded_ratio > 1.3:
        equity_alloc = base_equity - 0.10  # de-risk if well-funded
    elif funded_ratio < 0.85:
        equity_alloc = base_equity - 0.05  # slightly less equity if struggling
    else:
        equity_alloc = base_equity

    equity_alloc = np.clip(equity_alloc, 0.20, 0.70)
    return withdrawal, equity_alloc


# ============================================================================
# Strategy registry — ordered by "discovery sequence"
# ============================================================================

STRATEGIES = [
    ("01_baseline_4pct", strategy_fixed_4pct),
    ("02_morningstar_3.9pct", strategy_fixed_3_9pct),
    ("03_constant_pct_5", strategy_constant_pct_5),
    ("04_guyton_klinger", strategy_guyton_klinger),
    ("05_vanguard_dynamic", strategy_vanguard_dynamic),
    ("06_actuarial", strategy_actuarial),
    ("07_endowment", strategy_endowment),
    ("08_survival_maximizer", strategy_survival_maximizer),
    ("09_guardrails_delayed_ss", strategy_guardrails_delayed_ss),
    ("10_dynamic_alloc_guardrails", strategy_dynamic_alloc_guardrails),
    ("11_endowment_guardrails_ss70", strategy_endowment_guardrails_ss70),
    ("12_funded_ratio_adaptive", strategy_funded_ratio_adaptive),
    ("13_tpaw", strategy_tpaw),
    ("14_rising_equity_dynamic", strategy_rising_equity_dynamic),
    ("15_agent_composite", strategy_agent_composite),
]
