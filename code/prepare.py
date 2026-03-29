"""
prepare.py — Fixed Monte Carlo Simulation Engine for Retirement Income Research
================================================================================
This file is the IMMUTABLE EVALUATOR. It is analogous to prepare.py in Karpathy's
AutoResearch: it defines the data, the evaluation function, and the constants.
An autonomous agent CANNOT modify this file.

Author: Harry Vadalkar, Texas Tech University
Date: March 2026
"""

import numpy as np
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Tuple
import json
import time

# ============================================================================
# CONSTANTS
# ============================================================================

RANDOM_SEED = 42
N_SIMULATIONS = 10000
RETIREMENT_HORIZON = 30  # years
INITIAL_PORTFOLIO = 1_000_000
ANNUAL_SPENDING_TARGET = 40_000  # $40,000/year in real terms
INFLATION_MEAN = 0.025
INFLATION_STD = 0.012

# Forward-looking capital market assumptions (aligned with Morningstar 2025)
# Geometric mean real returns and standard deviations
STOCK_REAL_RETURN = 0.067   # 6.7% real (Morningstar 2025 US equity estimate)
STOCK_STD = 0.175           # 17.5% annual volatility
BOND_REAL_RETURN = 0.020    # 2.0% real (Morningstar 2025 US aggregate bond)
BOND_STD = 0.055            # 5.5% annual volatility
STOCK_BOND_CORR = 0.10      # low positive correlation

# Social Security (simplified)
SOCIAL_SECURITY_FRA = 67
SOCIAL_SECURITY_MONTHLY_FRA = 2000  # $2,000/month at full retirement age
SS_EARLY_REDUCTION_PER_MONTH = 0.00556  # ~6.67%/year before FRA
SS_DELAYED_CREDIT_PER_MONTH = 0.00667   # 8%/year after FRA

# Tax parameters (simplified 2026 US federal, single filer)
TAX_BRACKETS_2026 = [
    (11_600, 0.10),
    (47_150, 0.12),
    (100_525, 0.22),
    (191_950, 0.24),
    (243_725, 0.32),
    (609_350, 0.35),
    (float('inf'), 0.37),
]
STANDARD_DEDUCTION_2026 = 15_700
LTCG_RATE = 0.15


# ============================================================================
# DATA GENERATION (equivalent to downloading dataset)
# ============================================================================

def generate_return_scenarios(n_sims: int, n_years: int, seed: int = RANDOM_SEED) -> Dict:
    """Generate correlated stock/bond return scenarios using forward-looking CMAs.
    Returns are NOMINAL (real returns + inflation). Spending targets are also
    inflation-adjusted, so both sides are in nominal dollars."""
    rng = np.random.default_rng(seed)

    # Build correlation matrix for REAL returns
    cov_matrix = np.array([
        [STOCK_STD**2, STOCK_BOND_CORR * STOCK_STD * BOND_STD],
        [STOCK_BOND_CORR * STOCK_STD * BOND_STD, BOND_STD**2]
    ])
    mean_returns = np.array([STOCK_REAL_RETURN, BOND_REAL_RETURN])

    # Generate correlated REAL returns
    real_returns = rng.multivariate_normal(mean_returns, cov_matrix, size=(n_sims, n_years))

    # Generate inflation scenarios
    inflation = rng.normal(INFLATION_MEAN, INFLATION_STD, size=(n_sims, n_years))
    inflation = np.clip(inflation, -0.02, 0.12)  # bound to realistic range

    # Convert to NOMINAL returns: (1+r_nominal) = (1+r_real)*(1+inflation)
    stock_returns = (1 + real_returns[:, :, 0]) * (1 + inflation) - 1
    bond_returns = (1 + real_returns[:, :, 1]) * (1 + inflation) - 1

    return {
        'stock_returns': stock_returns,
        'bond_returns': bond_returns,
        'inflation': inflation,
        'n_sims': n_sims,
        'n_years': n_years,
    }


# ============================================================================
# SOCIAL SECURITY CALCULATOR
# ============================================================================

def calculate_ss_annual(claiming_age: int) -> float:
    """Calculate annual Social Security benefit based on claiming age.
    Uses SSA two-tier reduction: 5/9 of 1% per month for first 36 months
    early, 5/12 of 1% per month for months 37-60 early.
    Delayed credits: 8%/year (2/3 of 1% per month) after FRA."""
    claiming_age = int(np.clip(claiming_age, 62, 70))
    monthly_benefit = SOCIAL_SECURITY_MONTHLY_FRA

    if claiming_age < SOCIAL_SECURITY_FRA:
        months_early = (SOCIAL_SECURITY_FRA - claiming_age) * 12
        if months_early <= 36:
            reduction = months_early * (5 / 9) / 100
        else:
            reduction = 36 * (5 / 9) / 100 + (months_early - 36) * (5 / 12) / 100
        monthly_benefit *= (1 - reduction)
    elif claiming_age > SOCIAL_SECURITY_FRA:
        months_late = (claiming_age - SOCIAL_SECURITY_FRA) * 12
        monthly_benefit *= (1 + SS_DELAYED_CREDIT_PER_MONTH * months_late)

    return monthly_benefit * 12


# ============================================================================
# TAX CALCULATOR
# ============================================================================

def calculate_federal_tax(taxable_income: float) -> float:
    """Calculate federal income tax (simplified 2026 brackets, single filer)."""
    if taxable_income <= 0:
        return 0.0
    agi = max(0, taxable_income - STANDARD_DEDUCTION_2026)
    tax = 0.0
    prev_limit = 0
    for limit, rate in TAX_BRACKETS_2026:
        bracket_income = min(agi, limit) - prev_limit
        if bracket_income > 0:
            tax += bracket_income * rate
        prev_limit = limit
        if agi <= limit:
            break
    return tax


# ============================================================================
# CORE EVALUATION FUNCTION
# ============================================================================

@dataclass
class SimulationResult:
    """Results from a single strategy evaluation."""
    survival_rate: float          # P(portfolio > 0 at end of horizon)
    mean_spending_ratio: float    # mean(actual spending / target spending) across all sims
    median_terminal_wealth: float # median portfolio value at end of horizon
    mean_terminal_wealth: float
    spending_shortfall_years: float  # mean years with spending < 80% of target
    worst_5pct_spending: float    # mean spending ratio in worst 5% of simulations
    cvar_5: float                 # conditional value at risk (worst 5% terminal wealth)
    spending_volatility: float    # std of year-over-year spending changes
    composite_score: float        # the primary optimization metric
    raw_data: Dict = field(default_factory=dict)  # for analysis

    def to_dict(self) -> Dict:
        d = {k: v for k, v in self.__dict__.items() if k != 'raw_data'}
        return d


def evaluate_strategy(
    strategy_fn: Callable,
    scenarios: Dict,
    initial_portfolio: float = INITIAL_PORTFOLIO,
    spending_target: float = ANNUAL_SPENDING_TARGET,
    retirement_age: int = 65,
) -> SimulationResult:
    """
    Evaluate a withdrawal strategy across all Monte Carlo scenarios.

    This is the GROUND TRUTH metric function. Analogous to evaluate_bpb in
    Karpathy's AutoResearch. The agent CANNOT modify this function.

    Parameters
    ----------
    strategy_fn : callable
        Function with signature:
        strategy_fn(year, portfolio_value, spending_target, cumulative_inflation,
                     stock_return_last_year, bond_return_last_year, ss_income,
                     state_dict) -> (withdrawal_amount, equity_allocation)
    scenarios : dict
        Output from generate_return_scenarios()
    """
    n_sims = scenarios['n_sims']
    n_years = scenarios['n_years']
    stock_returns = scenarios['stock_returns']
    bond_returns = scenarios['bond_returns']
    inflation = scenarios['inflation']

    # Track outcomes
    portfolios = np.zeros((n_sims, n_years + 1))
    portfolios[:, 0] = initial_portfolio
    actual_spending = np.zeros((n_sims, n_years))
    depleted = np.zeros(n_sims, dtype=bool)

    # Each simulation gets its own strategy state
    states = [dict() for _ in range(n_sims)]

    # Determine Social Security income from strategy's claiming age
    # Strategy can set ss_claiming_age in its state dict during year 0
    # Default to FRA (67)

    for year in range(n_years):
        current_age = retirement_age + year
        cumulative_inflation = np.prod(1 + inflation[:, :year], axis=1) if year > 0 else np.ones(n_sims)
        inflation_adjusted_target = spending_target * cumulative_inflation

        for sim in range(n_sims):
            if depleted[sim]:
                actual_spending[sim, year] = 0.0
                portfolios[sim, year + 1] = 0.0
                continue

            pv = portfolios[sim, year]
            if pv <= 0:
                depleted[sim] = True
                actual_spending[sim, year] = 0.0
                portfolios[sim, year + 1] = 0.0
                continue

            # Get Social Security
            ss_claiming_age = states[sim].get('ss_claiming_age', 67)
            ss_income = calculate_ss_annual(ss_claiming_age) if current_age >= ss_claiming_age else 0.0
            # Adjust SS for inflation (COLA)
            ss_income *= cumulative_inflation[sim]

            # Get last year returns for strategy info
            sr_last = stock_returns[sim, year - 1] if year > 0 else 0.0
            br_last = bond_returns[sim, year - 1] if year > 0 else 0.0

            # Call the strategy
            try:
                withdrawal, equity_alloc = strategy_fn(
                    year=year,
                    portfolio_value=pv,
                    spending_target=inflation_adjusted_target[sim],
                    cumulative_inflation=cumulative_inflation[sim],
                    stock_return_last_year=sr_last,
                    bond_return_last_year=br_last,
                    ss_income=ss_income,
                    state=states[sim],
                )
            except Exception:
                withdrawal = inflation_adjusted_target[sim]
                equity_alloc = 0.5

            # Clamp equity allocation
            equity_alloc = float(np.clip(equity_alloc, 0.0, 1.0))

            # Total spending need = target spending - SS income
            net_withdrawal = max(0, withdrawal - ss_income)
            net_withdrawal = min(net_withdrawal, pv)  # can't withdraw more than portfolio

            actual_total_spending = net_withdrawal + ss_income
            actual_spending[sim, year] = actual_total_spending

            # Apply tax on withdrawal (simplified: treat all as ordinary income)
            # Assumes tax-deferred accounts; Roth/taxable mix would reduce this
            tax = calculate_federal_tax(net_withdrawal + ss_income * 0.85)
            after_tax_portfolio = pv - net_withdrawal - tax

            after_tax_portfolio = max(0, after_tax_portfolio)

            # Grow remaining portfolio
            stock_portion = after_tax_portfolio * equity_alloc
            bond_portion = after_tax_portfolio * (1 - equity_alloc)

            stock_growth = stock_portion * (1 + stock_returns[sim, year])
            bond_growth = bond_portion * (1 + bond_returns[sim, year])

            portfolios[sim, year + 1] = max(0, stock_growth + bond_growth)

    # ========================================================================
    # COMPUTE METRICS
    # ========================================================================
    terminal_wealth = portfolios[:, -1]
    survival = terminal_wealth > 0
    survival_rate = np.mean(survival)

    # Spending ratio relative to inflation-adjusted target
    cumulative_infl_all = np.cumprod(1 + inflation, axis=1)
    targets_matrix = spending_target * cumulative_infl_all
    spending_ratios = np.where(targets_matrix > 0, actual_spending / targets_matrix, 0)
    mean_spending_ratio = np.mean(spending_ratios)

    # Shortfall years (spending < 80% of target)
    shortfall = spending_ratios < 0.80
    spending_shortfall_years = np.mean(np.sum(shortfall, axis=1))

    # Worst 5% spending
    sim_mean_spending_ratio = np.mean(spending_ratios, axis=1)
    sorted_ratios = np.sort(sim_mean_spending_ratio)
    worst_5pct_idx = max(1, int(0.05 * n_sims))
    worst_5pct_spending = np.mean(sorted_ratios[:worst_5pct_idx])

    # CVaR (worst 5% terminal wealth)
    sorted_terminal = np.sort(terminal_wealth)
    cvar_5 = np.mean(sorted_terminal[:worst_5pct_idx])

    # Spending volatility (year-over-year changes)
    spending_changes = np.diff(actual_spending, axis=1)
    spending_vol = np.mean(np.std(spending_changes, axis=1))

    # ========================================================================
    # COMPOSITE SCORE (the single scalar metric)
    # ========================================================================
    # Weighted combination penalizing both depletion AND spending suppression
    composite_score = (
        0.35 * survival_rate +
        0.30 * min(1.0, mean_spending_ratio) +
        0.15 * min(1.0, worst_5pct_spending / 0.8) +  # worst-case floor
        0.10 * max(0, 1.0 - spending_shortfall_years / n_years) +
        0.10 * max(0, 1.0 - spending_vol / spending_target)
    )

    return SimulationResult(
        survival_rate=float(survival_rate),
        mean_spending_ratio=float(mean_spending_ratio),
        median_terminal_wealth=float(np.median(terminal_wealth)),
        mean_terminal_wealth=float(np.mean(terminal_wealth)),
        spending_shortfall_years=float(spending_shortfall_years),
        worst_5pct_spending=float(worst_5pct_spending),
        cvar_5=float(cvar_5),
        spending_volatility=float(spending_vol),
        composite_score=float(composite_score),
        raw_data={
            'terminal_wealth': terminal_wealth.tolist(),
            'spending_ratios_mean': sim_mean_spending_ratio.tolist(),
            'portfolios_median': np.median(portfolios, axis=0).tolist(),
            'portfolios_10th': np.percentile(portfolios, 10, axis=0).tolist(),
            'portfolios_90th': np.percentile(portfolios, 90, axis=0).tolist(),
        }
    )


# ============================================================================
# UTILITY: Run and log a single experiment
# ============================================================================

def run_experiment(strategy_fn: Callable, strategy_name: str, scenarios: Dict) -> Dict:
    """Run a single experiment and return a results dict for logging."""
    start = time.time()
    result = evaluate_strategy(strategy_fn, scenarios)
    elapsed = time.time() - start

    return {
        'strategy_name': strategy_name,
        'composite_score': result.composite_score,
        'survival_rate': result.survival_rate,
        'mean_spending_ratio': result.mean_spending_ratio,
        'worst_5pct_spending': result.worst_5pct_spending,
        'spending_shortfall_years': result.spending_shortfall_years,
        'median_terminal_wealth': result.median_terminal_wealth,
        'spending_volatility': result.spending_volatility,
        'cvar_5': result.cvar_5,
        'elapsed_seconds': elapsed,
        'raw_data': result.raw_data,
    }


if __name__ == "__main__":
    print("Generating return scenarios...")
    scenarios = generate_return_scenarios(N_SIMULATIONS, RETIREMENT_HORIZON)
    print(f"Generated {scenarios['n_sims']} simulations x {scenarios['n_years']} years")
    print(f"Stock returns shape: {scenarios['stock_returns'].shape}")
    print(f"Mean stock return: {np.mean(scenarios['stock_returns']):.4f}")
    print(f"Mean bond return: {np.mean(scenarios['bond_returns']):.4f}")
    print("prepare.py ready.")
