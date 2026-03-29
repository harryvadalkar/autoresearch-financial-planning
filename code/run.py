"""run.py — Run one experiment and print results."""
import time
from prepare import generate_return_scenarios, evaluate_strategy
from strategy import strategy

scenarios = generate_return_scenarios(10000, 30)
start = time.time()
result = evaluate_strategy(strategy, scenarios)
elapsed = time.time() - start

print(f"composite_score: {result.composite_score:.6f}")
print(f"survival_rate: {result.survival_rate:.4f}")
print(f"mean_spending_ratio: {result.mean_spending_ratio:.4f}")
print(f"worst_5pct_spending: {result.worst_5pct_spending:.4f}")
print(f"spending_shortfall_years: {result.spending_shortfall_years:.1f}")
print(f"median_terminal_wealth: {result.median_terminal_wealth:.0f}")
print(f"spending_volatility: {result.spending_volatility:.0f}")
print(f"elapsed_seconds: {elapsed:.1f}")
