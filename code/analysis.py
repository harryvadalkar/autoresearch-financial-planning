"""
analysis.py — Extended analysis for the paper
==============================================
1. Stress tests under adverse market conditions
2. Convergence analysis
3. Data for all paper figures
"""

import json
import numpy as np
import csv
from prepare import (generate_return_scenarios, evaluate_strategy, run_experiment,
                     N_SIMULATIONS, RETIREMENT_HORIZON, INITIAL_PORTFOLIO, ANNUAL_SPENDING_TARGET)
from strategy import STRATEGIES

def run_stress_tests():
    """Run strategies under adverse conditions: lower returns, higher volatility."""
    print("=" * 70)
    print("STRESS TEST: LOW-RETURN ENVIRONMENT")
    print("(Stock real return 3.5%, Bond real return 0.5%, Higher vol)")
    print("=" * 70)

    # Override return assumptions for stress test
    rng = np.random.default_rng(42)
    n_sims, n_years = 10000, 30

    # Low-return regime
    stress_stock_return = 0.035
    stress_bond_return = 0.005
    stress_stock_std = 0.20
    stress_bond_std = 0.06

    cov = np.array([
        [stress_stock_std**2, 0.15 * stress_stock_std * stress_bond_std],
        [0.15 * stress_stock_std * stress_bond_std, stress_bond_std**2]
    ])
    means = np.array([stress_stock_return, stress_bond_return])
    real_returns = rng.multivariate_normal(means, cov, size=(n_sims, n_years))

    inflation = rng.normal(0.035, 0.015, size=(n_sims, n_years))
    inflation = np.clip(inflation, -0.01, 0.12)

    # Convert to nominal
    stock_nominal = (1 + real_returns[:, :, 0]) * (1 + inflation) - 1
    bond_nominal = (1 + real_returns[:, :, 1]) * (1 + inflation) - 1

    stress_scenarios = {
        'stock_returns': stock_nominal,
        'bond_returns': bond_nominal,
        'inflation': inflation,
        'n_sims': n_sims,
        'n_years': n_years,
    }

    stress_results = []
    for name, strategy_fn in STRATEGIES:
        result = run_experiment(strategy_fn, name, stress_scenarios)
        stress_results.append(result)
        print(f"{name:<35} Score:{result['composite_score']:.4f} "
              f"Surv:{result['survival_rate']:.3f} "
              f"Spend:{result['mean_spending_ratio']:.3f} "
              f"Worst5:{result['worst_5pct_spending']:.3f}")

    return stress_results


def run_sequence_risk_test():
    """Test with forced poor early returns (sequence-of-returns risk)."""
    print("\n" + "=" * 70)
    print("STRESS TEST: SEQUENCE-OF-RETURNS RISK")
    print("(Forced -20% stock return in years 1-3)")
    print("=" * 70)

    rng = np.random.default_rng(42)
    n_sims, n_years = 10000, 30

    cov = np.array([
        [0.175**2, 0.10 * 0.175 * 0.055],
        [0.10 * 0.175 * 0.055, 0.055**2]
    ])
    means = np.array([0.067, 0.020])
    real_returns = rng.multivariate_normal(means, cov, size=(n_sims, n_years))

    # Force poor early REAL returns
    real_returns[:, 0, 0] = rng.normal(-0.20, 0.05, n_sims)  # year 1: ~-20%
    real_returns[:, 1, 0] = rng.normal(-0.15, 0.08, n_sims)  # year 2: ~-15%
    real_returns[:, 2, 0] = rng.normal(-0.05, 0.10, n_sims)  # year 3: ~-5%

    inflation = rng.normal(0.025, 0.012, size=(n_sims, n_years))
    inflation = np.clip(inflation, -0.02, 0.12)

    # Convert to nominal
    stock_nominal = (1 + real_returns[:, :, 0]) * (1 + inflation) - 1
    bond_nominal = (1 + real_returns[:, :, 1]) * (1 + inflation) - 1

    seq_scenarios = {
        'stock_returns': stock_nominal,
        'bond_returns': bond_nominal,
        'inflation': inflation,
        'n_sims': n_sims,
        'n_years': n_years,
    }

    seq_results = []
    for name, strategy_fn in STRATEGIES:
        result = run_experiment(strategy_fn, name, seq_scenarios)
        seq_results.append(result)
        print(f"{name:<35} Score:{result['composite_score']:.4f} "
              f"Surv:{result['survival_rate']:.3f} "
              f"Spend:{result['mean_spending_ratio']:.3f} "
              f"Worst5:{result['worst_5pct_spending']:.3f}")

    return seq_results


def main():
    # Load base results
    with open('results_full.json', 'r') as f:
        base_results = json.load(f)

    # Run stress tests
    stress_results = run_stress_tests()
    seq_results = run_sequence_risk_test()

    # Summary comparison
    print("\n" + "=" * 70)
    print("COMPARISON: BASE vs STRESS vs SEQUENCE RISK")
    print("=" * 70)
    print(f"\n{'Strategy':<30} {'Base':>8} {'Stress':>8} {'SeqRisk':>8} {'Drop':>8}")
    print("-" * 70)

    comparison_data = []
    for i, (name, _) in enumerate(STRATEGIES):
        short_name = name.split('_', 1)[1][:28]
        base_score = base_results[i]['composite_score']
        stress_score = stress_results[i]['composite_score']
        seq_score = seq_results[i]['composite_score']
        drop = ((base_score - stress_score) / base_score) * 100

        print(f"{short_name:<30} {base_score:>8.4f} {stress_score:>8.4f} {seq_score:>8.4f} {drop:>7.1f}%")

        comparison_data.append({
            'strategy': name,
            'base_score': base_score,
            'base_survival': base_results[i]['survival_rate'],
            'base_spending': base_results[i]['mean_spending_ratio'],
            'base_worst5': base_results[i]['worst_5pct_spending'],
            'stress_score': stress_score,
            'stress_survival': stress_results[i]['survival_rate'],
            'stress_spending': stress_results[i]['mean_spending_ratio'],
            'seq_score': seq_score,
            'seq_survival': seq_results[i]['survival_rate'],
            'seq_spending': seq_results[i]['mean_spending_ratio'],
            'score_drop_pct': drop,
        })

    # Find which strategy is most robust
    robustness = [(d['strategy'], min(d['base_score'], d['stress_score'], d['seq_score']))
                  for d in comparison_data if d['strategy'] != '08_survival_maximizer']
    robustness.sort(key=lambda x: x[1], reverse=True)

    print(f"\nMost robust strategy (min score across conditions): {robustness[0][0]} ({robustness[0][1]:.4f})")

    # Save for paper
    with open('comparison_results.json', 'w') as f:
        json.dump(comparison_data, f, indent=2)

    # Save stress results
    with open('stress_results.json', 'w') as f:
        json.dump([{k: v for k, v in r.items() if k != 'raw_data'} for r in stress_results], f, indent=2)

    with open('sequence_results.json', 'w') as f:
        json.dump([{k: v for k, v in r.items() if k != 'raw_data'} for r in seq_results], f, indent=2)


if __name__ == "__main__":
    main()
