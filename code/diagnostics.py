"""
diagnostics.py — Audit checks for prepare.py and strategy.py
=============================================================
"""
import numpy as np
from prepare import (calculate_ss_annual, calculate_federal_tax,
                     generate_return_scenarios, evaluate_strategy,
                     SOCIAL_SECURITY_FRA, SOCIAL_SECURITY_MONTHLY_FRA,
                     ANNUAL_SPENDING_TARGET, INFLATION_MEAN)

print("=" * 70)
print("DIAGNOSTIC 1: Social Security Early Claiming Accuracy")
print("=" * 70)

# SSA rules: first 36 months early = 5/9 of 1% per month reduction
# months 37-60 early = 5/12 of 1% per month reduction
# At age 62 (60 months early): 36 * 5/9% + 24 * 5/12% = 20% + 10% = 30% reduction
# Correct benefit at 62: $2000 * 0.70 = $1400/month = $16,800/year

for age in [62, 63, 64, 65, 66, 67, 68, 69, 70]:
    our_result = calculate_ss_annual(age)
    
    # Calculate correct SSA result
    monthly = SOCIAL_SECURITY_MONTHLY_FRA
    if age < SOCIAL_SECURITY_FRA:
        months_early = (SOCIAL_SECURITY_FRA - age) * 12
        if months_early <= 36:
            reduction = months_early * (5/9) / 100
        else:
            reduction = 36 * (5/9) / 100 + (months_early - 36) * (5/12) / 100
        correct = monthly * (1 - reduction) * 12
    elif age > SOCIAL_SECURITY_FRA:
        months_late = (age - SOCIAL_SECURITY_FRA) * 12
        correct = monthly * (1 + months_late * 0.00667) * 12
    else:
        correct = monthly * 12
    
    diff_pct = abs(our_result - correct) / correct * 100
    flag = " <-- MISMATCH" if diff_pct > 1 else ""
    print(f"  Age {age}: Our=${our_result:,.0f}  Correct=${correct:,.0f}  "
          f"Diff={diff_pct:.1f}%{flag}")


print("\n" + "=" * 70)
print("DIAGNOSTIC 2: Cumulative Inflation Off-by-One Check")
print("=" * 70)

# Test: with constant 2.5% inflation, year 0 should have target=$40K,
# year 1 should have target=$41K, year 2 should have target=$42,025
# Current code for year=1: np.prod(1+inflation[:, :2]) uses columns 0 AND 1
# Correct for year=1: np.prod(1+inflation[:, :1]) uses only column 0

rng = np.random.default_rng(99)
test_inflation = np.full((1, 5), 0.025)  # constant 2.5% inflation
target = ANNUAL_SPENDING_TARGET

for year in range(5):
    # Current code logic
    if year > 0:
        current_cumul = np.prod(1 + test_inflation[:, :year+1], axis=1)[0]
    else:
        current_cumul = 1.0
    current_target = target * current_cumul
    
    # Correct logic (year Y spending should reflect Y years of inflation)
    if year > 0:
        correct_cumul = np.prod(1 + test_inflation[:, :year], axis=1)[0]
    else:
        correct_cumul = 1.0
    correct_target = target * correct_cumul
    
    # What target SHOULD be
    expected = target * (1.025 ** year)
    
    print(f"  Year {year}: Current=${current_target:,.0f}  "
          f"Correct=${correct_target:,.0f}  Expected=${expected:,.0f}  "
          f"{'OFF-BY-ONE' if abs(current_target - expected) > 1 else 'OK'}")


print("\n" + "=" * 70)
print("DIAGNOSTIC 3: Tax Bracket Calculation Check")
print("=" * 70)

# Test: income of $60,000 single filer 2026
# AGI = 60000 - 15700 = 44300
# Tax = 11600*0.10 + (44300-11600)*0.12 = 1160 + 3924 = $5,084
test_income = 60000
our_tax = calculate_federal_tax(test_income)
agi = max(0, test_income - 15700)
correct_tax = 11600 * 0.10 + (agi - 11600) * 0.12
print(f"  Income=$60,000: Our tax=${our_tax:,.0f}  Expected=${correct_tax:,.0f}  "
      f"{'MATCH' if abs(our_tax - correct_tax) < 1 else 'MISMATCH'}")

test_income = 120000
our_tax = calculate_federal_tax(test_income)
agi = max(0, test_income - 15700)
correct_tax = 11600*0.10 + (47150-11600)*0.12 + (agi-47150)*0.22
print(f"  Income=$120,000: Our tax=${our_tax:,.0f}  Expected=${correct_tax:,.0f}  "
      f"{'MATCH' if abs(our_tax - correct_tax) < 1 else 'MISMATCH'}")


print("\n" + "=" * 70)
print("DIAGNOSTIC 4: Tax Drag Application (line 252)")
print("=" * 70)
print("  Code: after_tax_portfolio = pv - net_withdrawal - tax * 0.3")
print("  Issue: only 30% of calculated tax is deducted from portfolio.")
print("  This is an arbitrary 'rough tax drag' factor.")
print("  Full tax should be deducted, or the 0.3 factor needs justification.")
print("  A withdrawal of $40K + $20.4K SS*0.85 = $57.3K taxable income.")
full_tax = calculate_federal_tax(40000 + 20400*0.85)
print(f"  Full tax on that: ${full_tax:,.0f}")
print(f"  Applied to portfolio (current): ${full_tax * 0.3:,.0f}")
print(f"  Applied to portfolio (corrected): ${full_tax:,.0f}")
print(f"  Difference: ${full_tax * 0.7:,.0f} per year not accounted for")


print("\n" + "=" * 70)
print("DIAGNOSTIC 5: Returns Framework Consistency")
print("=" * 70)
print("  Returns are labeled 'real' (6.7% stock, 2.0% bond)")
print("  But spending target is inflation-adjusted (+2.5%/yr)")
print("  This creates a double-count: portfolio earns real returns")
print("  while spending grows at nominal rates.")
print()
print("  Framework options:")
print("  A) REAL returns + FLAT spending target (constant real $)")
print("  B) NOMINAL returns + inflation-adjusted spending")
print("  Current code: REAL returns + inflation-adjusted spending (MIXED)")
print()
# Show the impact
print("  Impact over 30 years at 2.5% inflation:")
real_growth_30 = (1.067)**30
inflation_30 = (1.025)**30
print(f"    $1M portfolio grows to: ${1_000_000 * real_growth_30:,.0f} (real)")
print(f"    $40K spending grows to: ${40_000 * inflation_30:,.0f} (nominal)")
print(f"    Spending as % of portfolio year 30: {40000*inflation_30 / (1000000*real_growth_30) * 100:.1f}%")
print(f"    If spending stayed flat: {40000 / (1000000*real_growth_30) * 100:.1f}%")
print()
print("  NOTE: Since this bias is CONSISTENT across all strategies,")
print("  RELATIVE rankings are unaffected. Only absolute survival rates shift.")


print("\n" + "=" * 70)
print("DIAGNOSTIC 6: Endowment Strategy Shared State Bug")
print("=" * 70)
# In the endowment strategy, year 0 sets history=[pv], but year>0 appends.
# However, each simulation gets its OWN state dict (states = [dict() for _ ...])
# so this should be fine. Let me verify.
from strategy import strategy_endowment
state1 = {}
state2 = {}
strategy_endowment(0, 1000000, 40000, 1.0, 0, 0, 0, state1)
strategy_endowment(0, 1000000, 40000, 1.0, 0, 0, 0, state2)
strategy_endowment(1, 900000, 41000, 1.025, -0.05, 0.01, 0, state1)
print(f"  State1 history: {state1['history']}  (should be [1000000, 900000])")
print(f"  State2 history: {state2['history']}  (should be [1000000])")
print(f"  States isolated: {'YES' if len(state2['history']) == 1 else 'NO -- BUG'}")


print("\n" + "=" * 70)
print("DIAGNOSTIC 7: Composite Score Weight Verification")
print("=" * 70)
# Verify weights sum to 1.0
weights = [0.35, 0.30, 0.15, 0.10, 0.10]
print(f"  Weights: {weights}")
print(f"  Sum: {sum(weights)} {'OK' if abs(sum(weights) - 1.0) < 0.001 else 'ERROR'}")
print(f"  Max possible score: {sum(weights)} (all components = 1.0)")

# Verify spending ratio cap behavior
print(f"  Spending ratio > 1.0 capped at 1.0: strategies that overspend")
print(f"  get no extra credit. This penalizes actuarial/TPAW approaches")
print(f"  that deliberately spend more. Should be noted as design choice.")


print("\n" + "=" * 70)
print("DIAGNOSTIC 8: Paper Content Cross-Check")
print("=" * 70)
# Verify the numbers in the paper match the experiment output
import json
with open('results_full.json', 'r') as f:
    results = json.load(f)

baseline = next(r for r in results if r['strategy_name'] == '01_baseline_4pct')
morningstar = next(r for r in results if r['strategy_name'] == '02_morningstar_3.9pct')
goodhart = next(r for r in results if r['strategy_name'] == '08_survival_maximizer')

print(f"  4% Rule composite: {baseline['composite_score']:.4f} (paper says 0.995)")
print(f"  4% Rule survival:  {baseline['survival_rate']:.4f} (paper says 99.3%)")
print(f"  4% Rule spending:  {baseline['mean_spending_ratio']:.4f} (paper says 0.999)")
print(f"  Morningstar score: {morningstar['composite_score']:.4f} (paper says 0.9899)")
print(f"  Goodhart survival: {goodhart['survival_rate']:.4f} (paper says 100%)")
print(f"  Goodhart spending: {goodhart['mean_spending_ratio']:.4f} (paper says 39.6%)")
print(f"  Goodhart score:    {goodhart['composite_score']:.4f} (paper says 0.6411)")

with open('comparison_results.json', 'r') as f:
    comp = json.load(f)
baseline_comp = next(d for d in comp if d['strategy'] == '01_baseline_4pct')
print(f"  4% Rule stress drop: {baseline_comp['score_drop_pct']:.1f}% (paper says 11.4%)")
print(f"  4% Rule stress surv: {baseline_comp['stress_survival']:.3f} (paper says 76.0%)")

actuarial_comp = next(d for d in comp if d['strategy'] == '06_actuarial')
min_score = min(actuarial_comp['base_score'], actuarial_comp['stress_score'], actuarial_comp['seq_score'])
print(f"  Actuarial min score: {min_score:.4f} (paper says 0.9251)")
print(f"  Actuarial drop:      {actuarial_comp['score_drop_pct']:.1f}% (paper says 3.8%)")


print("\n" + "=" * 70)
print("SUMMARY OF ISSUES FOUND")
print("=" * 70)
print("""
CRITICAL (must fix before submission):
  1. CUMULATIVE INFLATION OFF-BY-ONE (line 198 of prepare.py)
     Spending targets are inflated one year too fast.
     Fix: change inflation[:, :year+1] to inflation[:, :year]

  2. SOCIAL SECURITY EARLY CLAIMING FORMULA (line 100-102)
     Uses flat 0.556%/month reduction for ALL months early.
     SSA uses 5/9% for first 36 months, 5/12% for months 37-60.
     At age 62: our model reduces by 33.4% vs correct 30.0%.

  3. TAX DRAG FACTOR OF 0.3 (line 252)
     Only 30% of calculated tax is deducted. This is arbitrary.
     Should be 1.0 (full tax) or explicitly justified as representing
     mix of tax-deferred/Roth/taxable accounts.

MODERATE (should fix or clearly disclose):
  4. RETURNS FRAMEWORK MISMATCH
     Real returns + inflation-adjusted spending creates systematic
     pessimism. All survival rates are lower than intended.
     Fix: either use nominal returns or keep spending flat.
     Since all strategies are equally affected, relative rankings
     hold. Must be disclosed as a limitation.

  5. SPENDING RATIO CAPPING AT 1.0
     Strategies delivering >100% of target get no credit.
     Actuarial method delivers 159% but scores same as 100%.
     Design choice, but should be explicitly justified in paper.

MINOR (note in limitations):
  6. Simplified SS taxation (85% of benefits taxable regardless)
  7. No state taxes, no healthcare costs, single filer only
  8. Tax brackets may not reflect post-TCJA 2026 reality
""")
