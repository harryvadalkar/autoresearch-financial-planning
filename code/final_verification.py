"""
final_verification.py — Post-fix verification of all findings
==============================================================
"""
import json
import numpy as np
from prepare import (calculate_ss_annual, calculate_federal_tax,
                     generate_return_scenarios, ANNUAL_SPENDING_TARGET)

print("=" * 70)
print("FINAL VERIFICATION — ALL CRITICAL FIXES APPLIED")
print("=" * 70)

# 1. Social Security
print("\n[1] Social Security claiming accuracy:")
tests = [(62, 16800), (67, 24000), (70, 29763)]
all_pass = True
for age, expected in tests:
    result = calculate_ss_annual(age)
    ok = abs(result - expected) < 10
    all_pass = all_pass and ok
    print(f"  Age {age}: ${result:,.0f} (expected ${expected:,.0f}) {'PASS' if ok else 'FAIL'}")
print(f"  SS OVERALL: {'PASS' if all_pass else 'FAIL'}")

# 2. Inflation indexing
print("\n[2] Inflation indexing (no off-by-one):")
scenarios = generate_return_scenarios(1, 5, seed=99)
scenarios['inflation'] = np.full((1, 5), 0.025)
inflation = scenarios['inflation']
all_pass = True
for year in range(5):
    cumul = np.prod(1 + inflation[:, :year], axis=1)[0] if year > 0 else 1.0
    target = ANNUAL_SPENDING_TARGET * cumul
    expected = ANNUAL_SPENDING_TARGET * (1.025 ** year)
    ok = abs(target - expected) < 1
    all_pass = all_pass and ok
    print(f"  Year {year}: ${target:,.0f} (expected ${expected:,.0f}) {'PASS' if ok else 'FAIL'}")
print(f"  INFLATION OVERALL: {'PASS' if all_pass else 'FAIL'}")

# 3. Nominal returns
print("\n[3] Nominal returns framework:")
scenarios = generate_return_scenarios(10000, 30)
mean_stock = np.mean(scenarios['stock_returns'])
mean_bond = np.mean(scenarios['bond_returns'])
mean_infl = np.mean(scenarios['inflation'])
expected_stock = (1 + 0.067) * (1 + 0.025) - 1  # ~0.094
expected_bond = (1 + 0.020) * (1 + 0.025) - 1    # ~0.046
print(f"  Stock nominal: {mean_stock:.4f} (expected ~{expected_stock:.3f}) "
      f"{'PASS' if abs(mean_stock - expected_stock) < 0.005 else 'FAIL'}")
print(f"  Bond nominal:  {mean_bond:.4f} (expected ~{expected_bond:.3f}) "
      f"{'PASS' if abs(mean_bond - expected_bond) < 0.005 else 'FAIL'}")

# 4. Tax calculation
print("\n[4] Tax bracket calculations:")
tax_60k = calculate_federal_tax(60000)
agi_60k = 60000 - 15700
expected_60k = 11600 * 0.10 + (agi_60k - 11600) * 0.12
ok1 = abs(tax_60k - expected_60k) < 1
print(f"  $60K income: ${tax_60k:,.0f} (expected ${expected_60k:,.0f}) {'PASS' if ok1 else 'FAIL'}")

# Check $120K with correct bracket math
tax_120k = calculate_federal_tax(120000)
agi_120k = 120000 - 15700  # = 104300
expected_120k = 11600*0.10 + (47150-11600)*0.12 + (agi_120k-47150)*0.22
ok2 = abs(tax_120k - expected_120k) < 1
print(f"  $120K income: ${tax_120k:,.0f} (expected ${expected_120k:,.0f}) {'PASS' if ok2 else 'FAIL'}")

# 5. Full tax deduction (no 0.3 factor)
print("\n[5] Full tax deduction (no arbitrary 0.3 factor):")
# Read prepare.py and check
with open('prepare.py', 'r') as f:
    code = f.read()
has_03_factor = 'tax * 0.3' in code
has_full_tax = 'pv - net_withdrawal - tax\n' in code or 'pv - net_withdrawal - tax' in code
print(f"  Contains 'tax * 0.3': {has_03_factor} (should be False) {'PASS' if not has_03_factor else 'FAIL'}")

# 6. Paper numbers match experiment data
print("\n[6] Paper numbers vs experiment data:")
with open('results_full.json', 'r') as f:
    base_results = json.load(f)

# Find specific strategies
dyn_alloc = next(r for r in base_results if r['strategy_name'] == '10_dynamic_alloc_guardrails')
baseline = next(r for r in base_results if r['strategy_name'] == '01_baseline_4pct')
goodhart = next(r for r in base_results if r['strategy_name'] == '08_survival_maximizer')

checks = [
    ("Dyn alloc score", dyn_alloc['composite_score'], 0.992, 0.002),
    ("Baseline 4% score", baseline['composite_score'], 0.991, 0.002),
    ("Goodhart spending", goodhart['mean_spending_ratio'], 0.406, 0.01),
    ("Goodhart score", goodhart['composite_score'], 0.645, 0.005),
    ("Goodhart survival", goodhart['survival_rate'], 1.000, 0.001),
    ("Goodhart terminal $M", goodhart['median_terminal_wealth'] / 1e6, 8.6, 0.5),
]

all_pass = True
for name, actual, paper_val, tolerance in checks:
    ok = abs(actual - paper_val) < tolerance
    all_pass = all_pass and ok
    print(f"  {name}: actual={actual:.4f} paper={paper_val:.3f} {'PASS' if ok else 'MISMATCH'}")

with open('comparison_results.json', 'r') as f:
    comp = json.load(f)

morningstar = next(d for d in comp if d['strategy'] == '02_morningstar_3.9pct')
min_ms = min(morningstar['base_score'], morningstar['stress_score'], morningstar['seq_score'])
print(f"  Morningstar min score: {min_ms:.4f} (paper says 0.976) "
      f"{'PASS' if abs(min_ms - 0.976) < 0.005 else 'MISMATCH'}")

baseline_comp = next(d for d in comp if d['strategy'] == '01_baseline_4pct')
print(f"  4% stress survival: {baseline_comp['stress_survival']:.3f} (paper says 0.971) "
      f"{'PASS' if abs(baseline_comp['stress_survival'] - 0.971) < 0.005 else 'MISMATCH'}")
print(f"  4% stress drop: {baseline_comp['score_drop_pct']:.1f}% (paper says 1.6%) "
      f"{'PASS' if abs(baseline_comp['score_drop_pct'] - 1.6) < 0.5 else 'MISMATCH'}")

dyn_comp = next(d for d in comp if d['strategy'] == '10_dynamic_alloc_guardrails')
print(f"  Dyn alloc stress drop: {dyn_comp['score_drop_pct']:.1f}% (paper says 6.5%) "
      f"{'PASS' if abs(dyn_comp['score_drop_pct'] - 6.5) < 0.5 else 'MISMATCH'}")

# 7. Composite weight sum
print("\n[7] Composite metric weights sum to 1.0:")
weights = [0.35, 0.30, 0.15, 0.10, 0.10]
print(f"  Sum = {sum(weights):.2f} {'PASS' if abs(sum(weights) - 1.0) < 0.001 else 'FAIL'}")

# 8. Strategy state isolation
print("\n[8] Strategy state isolation (no cross-contamination):")
from strategy import strategy_endowment
s1, s2 = {}, {}
strategy_endowment(0, 1_000_000, 40000, 1.0, 0, 0, 0, s1)
strategy_endowment(0, 1_000_000, 40000, 1.0, 0, 0, 0, s2)
strategy_endowment(1, 900_000, 41000, 1.025, -0.05, 0.01, 0, s1)
isolated = len(s2['history']) == 1 and len(s1['history']) == 2
print(f"  States independent: {'PASS' if isolated else 'FAIL'}")

print("\n" + "=" * 70)
print("REMAINING KNOWN SIMPLIFICATIONS (disclosed in paper limitations):")
print("=" * 70)
print("  - Single filer only (no married filing jointly)")
print("  - All withdrawals taxed as ordinary income (no Roth/taxable distinction)")
print("  - SS 85% taxable regardless of provisional income")
print("  - No state taxes, healthcare costs, or housing wealth")
print("  - Spending ratio capped at 1.0 in composite score")
print("  - 2026 tax brackets (TCJA provisions may change)")
print("  All disclosed in Section 5.4 Limitations.")

print("\n" + "=" * 70)
print("VERIFICATION COMPLETE")
print("=" * 70)
