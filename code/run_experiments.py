"""
run_experiments.py — Experiment Runner
======================================
Simulates the AutoResearch ratchet loop: run each strategy, evaluate,
keep improvements, log everything to results.tsv.
"""

import json
import csv
import time
import sys
from prepare import generate_return_scenarios, run_experiment, N_SIMULATIONS, RETIREMENT_HORIZON
from strategy import STRATEGIES

def main():
    print("=" * 70)
    print("AUTORESEARCH FOR FINANCIAL PLANNING — EXPERIMENT RUN")
    print("=" * 70)
    print(f"Simulations per strategy: {N_SIMULATIONS}")
    print(f"Retirement horizon: {RETIREMENT_HORIZON} years")
    print(f"Strategies to evaluate: {len(STRATEGIES)}")
    print()

    # Generate scenarios (equivalent to prepare.py data download)
    print("Generating return scenarios...")
    scenarios = generate_return_scenarios(N_SIMULATIONS, RETIREMENT_HORIZON)
    print(f"  Done. Shape: {scenarios['stock_returns'].shape}")
    print()

    # Run experiments
    results = []
    best_score = -1.0
    best_name = ""

    for i, (name, strategy_fn) in enumerate(STRATEGIES):
        print(f"[Experiment {i+1:02d}/{len(STRATEGIES)}] {name}")
        sys.stdout.flush()

        result = run_experiment(strategy_fn, name, scenarios)
        results.append(result)

        # Ratchet logic
        if result['composite_score'] > best_score:
            status = "KEEP"
            improvement = result['composite_score'] - best_score if best_score > 0 else 0
            best_score = result['composite_score']
            best_name = name
        else:
            status = "discard"
            improvement = 0

        # Special case: Goodhart demonstration
        if name == "08_survival_maximizer":
            status = "GOODHART"

        print(f"  composite_score: {result['composite_score']:.6f}")
        print(f"  survival_rate:   {result['survival_rate']:.4f}")
        print(f"  mean_spending:   {result['mean_spending_ratio']:.4f}")
        print(f"  worst_5pct:      {result['worst_5pct_spending']:.4f}")
        print(f"  shortfall_yrs:   {result['spending_shortfall_years']:.1f}")
        print(f"  median_terminal: ${result['median_terminal_wealth']:,.0f}")
        print(f"  elapsed:         {result['elapsed_seconds']:.1f}s")
        print(f"  status:          {status} (best so far: {best_name} @ {best_score:.6f})")
        print()
        sys.stdout.flush()

    # Write results TSV
    print("Writing results.tsv...")
    with open('results.tsv', 'w', newline='') as f:
        writer = csv.writer(f, delimiter='\t')
        writer.writerow([
            'experiment', 'strategy_name', 'composite_score', 'survival_rate',
            'mean_spending_ratio', 'worst_5pct_spending', 'spending_shortfall_years',
            'median_terminal_wealth', 'spending_volatility', 'cvar_5', 'elapsed_seconds'
        ])
        for i, r in enumerate(results):
            writer.writerow([
                i + 1, r['strategy_name'],
                f"{r['composite_score']:.6f}", f"{r['survival_rate']:.4f}",
                f"{r['mean_spending_ratio']:.4f}", f"{r['worst_5pct_spending']:.4f}",
                f"{r['spending_shortfall_years']:.1f}",
                f"{r['median_terminal_wealth']:.0f}",
                f"{r['spending_volatility']:.0f}", f"{r['cvar_5']:.0f}",
                f"{r['elapsed_seconds']:.1f}"
            ])

    # Write full JSON for analysis
    print("Writing results_full.json...")
    json_results = []
    for r in results:
        jr = {k: v for k, v in r.items() if k != 'raw_data'}
        jr['raw_data'] = r['raw_data']
        json_results.append(jr)
    with open('results_full.json', 'w') as f:
        json.dump(json_results, f, indent=2)

    # Print summary
    print()
    print("=" * 70)
    print("EXPERIMENT SUMMARY")
    print("=" * 70)
    sorted_results = sorted(results, key=lambda x: x['composite_score'], reverse=True)
    print(f"\n{'Rank':<5} {'Strategy':<35} {'Score':>8} {'Surv%':>7} {'Spend':>7} {'Worst5':>7}")
    print("-" * 70)
    for rank, r in enumerate(sorted_results, 1):
        print(f"{rank:<5} {r['strategy_name']:<35} {r['composite_score']:.4f} "
              f"{r['survival_rate']:.3f}  {r['mean_spending_ratio']:.3f}  "
              f"{r['worst_5pct_spending']:.3f}")

    # Goodhart's Law analysis
    print("\n" + "=" * 70)
    print("GOODHART'S LAW ANALYSIS")
    print("=" * 70)
    surv_max = next(r for r in results if r['strategy_name'] == '08_survival_maximizer')
    best = sorted_results[0]
    print(f"\nSurvival Maximizer:")
    print(f"  Survival rate: {surv_max['survival_rate']:.4f} (likely highest)")
    print(f"  Mean spending ratio: {surv_max['mean_spending_ratio']:.4f} (severely suppressed)")
    print(f"  Composite score: {surv_max['composite_score']:.4f} (penalized by composite metric)")
    print(f"\nBest Composite Strategy: {best['strategy_name']}")
    print(f"  Survival rate: {best['survival_rate']:.4f}")
    print(f"  Mean spending ratio: {best['mean_spending_ratio']:.4f}")
    print(f"  Composite score: {best['composite_score']:.4f}")

    print("\nAll experiments complete.")


if __name__ == "__main__":
    main()
