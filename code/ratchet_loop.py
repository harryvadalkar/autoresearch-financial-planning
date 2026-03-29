"""
ratchet_loop.py — Automated experiment loop (experiments 20-49)
================================================================
This script implements the actual Karpathy ratchet: modify strategy.py,
run simulation, keep if improved, revert if not. All via git.
"""
import subprocess, os, shutil, time, json

BEST_SCORE = 0.998389
LOG = []
EXP_NUM = 20

def run_experiment():
    """Run the simulation and return the composite score."""
    result = subprocess.run(["python", "run.py"], capture_output=True, text=True, timeout=30)
    for line in result.stdout.strip().split("\n"):
        if line.startswith("composite_score:"):
            return float(line.split(":")[1].strip())
    return 0.0

def get_full_output():
    """Get all metrics from the last run."""
    result = subprocess.run(["python", "run.py"], capture_output=True, text=True, timeout=30)
    metrics = {}
    for line in result.stdout.strip().split("\n"):
        parts = line.split(":")
        if len(parts) == 2:
            key = parts[0].strip()
            try:
                metrics[key] = float(parts[1].strip())
            except ValueError:
                metrics[key] = parts[1].strip()
    return metrics

def write_strategy(code):
    """Write strategy.py with the given function body."""
    with open("strategy.py", "w") as f:
        f.write(code)

def read_strategy():
    with open("strategy.py", "r") as f:
        return f.read()

def commit(msg):
    subprocess.run(["git", "add", "strategy.py"], capture_output=True)
    subprocess.run(["git", "commit", "-m", msg, "-q"], capture_output=True)

def revert():
    subprocess.run(["git", "reset", "--hard", "HEAD~1", "-q"], capture_output=True)

def experiment(description, new_code):
    global BEST_SCORE, EXP_NUM
    write_strategy(new_code)
    commit(f"Exp{EXP_NUM}: {description}")
    score = run_experiment()
    
    if score > BEST_SCORE:
        status = "KEEP"
        delta = score - BEST_SCORE
        BEST_SCORE = score
    else:
        status = "REVERT"
        delta = score - BEST_SCORE
        revert()
    
    LOG.append({
        "exp": EXP_NUM,
        "description": description,
        "score": score,
        "delta": delta,
        "status": status,
    })
    print(f"[Exp{EXP_NUM:02d}] {score:.6f} ({'+' if delta>=0 else ''}{delta:.6f}) {status:6s} | {description}")
    EXP_NUM += 1
    return status == "KEEP"

# Current best strategy template
BASE = '''"""
strategy.py — THE AGENT-MODIFIABLE FILE
========================================
"""
import numpy as np

def strategy(year, portfolio_value, spending_target, cumulative_inflation,
             stock_return_last_year, bond_return_last_year, ss_income, state):
    """{docstring}"""
    if year == 0:
        state['last_withdrawal'] = portfolio_value * {init_rate}
        state['last_target'] = spending_target
        state['ss_claiming_age'] = {ss_age}
        return state['last_withdrawal'], {eq_alloc}
    yr_inflation = (spending_target / state['last_target']) - 1.0 if state['last_target'] > 0 else 0.025
    state['last_target'] = spending_target
    capped = max({floor}, min(yr_inflation, {cap}))
    withdrawal = state['last_withdrawal'] * (1 + capped)
{extra_logic}    state['last_withdrawal'] = withdrawal
    equity_alloc = {eq_alloc_body}
    return withdrawal, equity_alloc
'''

def make_strategy(init_rate=0.042, ss_age=70, eq_alloc=0.40, eq_alloc_body="0.40",
                  cap=0.035, floor=-0.01, extra_logic="", docstring="Strategy"):
    return BASE.format(init_rate=init_rate, ss_age=ss_age, eq_alloc=eq_alloc,
                       eq_alloc_body=eq_alloc_body, cap=cap, floor=floor,
                       extra_logic=extra_logic, docstring=docstring)

print("=" * 80)
print(f"AUTONOMOUS RATCHET LOOP — Starting from score {BEST_SCORE:.6f}")
print("=" * 80)
start_time = time.time()

# ============================================================
# EXPERIMENTS 20-49: Systematic exploration
# ============================================================

# Exp20: Try initial rate 4.3% (more spending headroom)
experiment("raise initial rate 4.2% -> 4.3%",
    make_strategy(init_rate=0.043))

# Exp21: Try initial rate 4.25%
experiment("raise initial rate 4.2% -> 4.25%",
    make_strategy(init_rate=0.0425))

# Exp22: Try inflation cap 3.75% (between 3.5 and 4.0)
experiment("inflation cap 3.5% -> 3.75%",
    make_strategy(cap=0.0375))

# Exp23: Try deflation floor 0% (no nominal spending cuts ever)
experiment("deflation floor -1% -> 0% (never cut nominal)",
    make_strategy(floor=0.0))

# Exp24: Try deflation floor -0.5%
experiment("deflation floor -1% -> -0.5%",
    make_strategy(floor=-0.005))

# Exp25: Equity at 45% (slightly more growth)
experiment("equity 40% -> 45%",
    make_strategy(eq_alloc=0.45, eq_alloc_body="0.45"))

# Exp26: Equity at 35%
experiment("equity 40% -> 35%",
    make_strategy(eq_alloc=0.35, eq_alloc_body="0.35"))

# Exp27: SS at 68
experiment("SS claiming 70 -> 68",
    make_strategy(ss_age=68))

# Exp28: Add year-over-year spending smoothing (avg of capped and last)
experiment("add spending smoothing (blend 70% new + 30% old)",
    make_strategy(extra_logic="    withdrawal = 0.70 * withdrawal + 0.30 * state['last_withdrawal']\n"))

# Exp29: Spending smoothing 80/20
experiment("spending smoothing 80% new + 20% old",
    make_strategy(extra_logic="    withdrawal = 0.80 * withdrawal + 0.20 * state['last_withdrawal']\n"))

# Exp30: Spending smoothing 90/10
experiment("spending smoothing 90% new + 10% old",
    make_strategy(extra_logic="    withdrawal = 0.90 * withdrawal + 0.10 * state['last_withdrawal']\n"))

# Exp31: Cap at 3.6% (fine-tune near optimum)
experiment("inflation cap 3.5% -> 3.6%",
    make_strategy(cap=0.036))

# Exp32: Cap at 3.4%
experiment("inflation cap 3.5% -> 3.4%",
    make_strategy(cap=0.034))

# Exp33: Initial rate 4.15% with current caps
experiment("lower initial rate 4.2% -> 4.15%",
    make_strategy(init_rate=0.0415))

# Exp34: Initial rate 4.1% with current caps
experiment("lower initial rate 4.2% -> 4.1%",
    make_strategy(init_rate=0.041))

# Exp35: Rising equity glide + capped inflation
experiment("rising equity glide 35% -> 55% over 30yr",
    make_strategy(eq_alloc=0.35, eq_alloc_body="min(0.55, 0.35 + year * 0.0067)"))

# Exp36: Conditional: lower cap in later years when portfolio is larger
experiment("tighter cap after year 15 (2.5% vs 3.5%)",
    make_strategy(extra_logic="    if year > 15:\n        capped = max(-0.01, min(yr_inflation, 0.025))\n        withdrawal = state['last_withdrawal'] * (1 + capped)\n"))

# Exp37: Two-phase withdrawal: higher in early retirement, lower later
experiment("two-phase: 4.5% first 10yr, 3.8% after",
    make_strategy(extra_logic="    if year == 0:\n        state['last_withdrawal'] = portfolio_value * 0.045\n    if year == 10:\n        state['last_withdrawal'] = state['last_withdrawal'] * 0.85\n"))

# Exp38: Add portfolio floor check — if portfolio <$500K, freeze spending
experiment("freeze spending if portfolio < $500K",
    make_strategy(extra_logic="    if portfolio_value < 500000:\n        withdrawal = state['last_withdrawal']  # no increase\n"))

# Exp39: Freeze if portfolio < $600K
experiment("freeze spending if portfolio < $600K",
    make_strategy(extra_logic="    if portfolio_value < 600000:\n        withdrawal = state['last_withdrawal']\n"))

# Exp40: Asymmetric cap: 3.5% up, 1.5% down (slower cuts)
experiment("asymmetric: 3.5% up, 1.5% down",
    make_strategy(floor=-0.015, extra_logic=""))

# Exp41: Asymmetric: 3.5% up, 0.5% down
experiment("asymmetric: 3.5% up, 0.5% down",
    make_strategy(floor=-0.005))

# Exp42: Blend of inflation cap + portfolio awareness
experiment("portfolio-aware cap: widen cap if portfolio > 3M",
    make_strategy(extra_logic="    if portfolio_value > 3000000:\n        capped = max(-0.01, min(yr_inflation, 0.05))\n        withdrawal = state['last_withdrawal'] * (1 + capped)\n"))

# Exp43: Minimum withdrawal = spending_target * 0.95
experiment("minimum withdrawal floor at 95% of target",
    make_strategy(extra_logic="    withdrawal = max(withdrawal, spending_target * 0.95)\n"))

# Exp44: Minimum withdrawal = spending_target * 0.98
experiment("minimum withdrawal floor at 98% of target",
    make_strategy(extra_logic="    withdrawal = max(withdrawal, spending_target * 0.98)\n"))

# Exp45: Max withdrawal = spending_target * 1.05
experiment("max withdrawal ceiling at 105% of target",
    make_strategy(extra_logic="    withdrawal = min(withdrawal, spending_target * 1.05)\n"))

# Exp46: Both floor (95%) and ceiling (105%)
experiment("floor 95% + ceiling 105% of target",
    make_strategy(extra_logic="    withdrawal = max(withdrawal, spending_target * 0.95)\n    withdrawal = min(withdrawal, spending_target * 1.05)\n"))

# Exp47: Try 4.2% with cap 3.5%, floor -1%, smoothing 90/10
experiment("combine: cap 3.5% + 90/10 smoothing",
    make_strategy(extra_logic="    withdrawal = 0.90 * withdrawal + 0.10 * state['last_withdrawal']\n"))

# Exp48: Equity 42% (fine-tune)
experiment("equity 40% -> 42%",
    make_strategy(eq_alloc=0.42, eq_alloc_body="0.42"))

# Exp49: Initial rate 4.22% (micro-tune)
experiment("micro-tune initial rate to 4.22%",
    make_strategy(init_rate=0.0422))

elapsed = time.time() - start_time

print()
print("=" * 80)
print(f"LOOP COMPLETE — {len(LOG)} experiments in {elapsed:.0f} seconds")
print(f"Final best score: {BEST_SCORE:.6f}")
print("=" * 80)

# Print full log
print(f"\n{'Exp':>4} {'Score':>10} {'Delta':>10} {'Status':>7}  Description")
print("-" * 80)
for entry in LOG:
    print(f"{entry['exp']:4d} {entry['score']:10.6f} {entry['delta']:+10.6f} {entry['status']:>7}  {entry['description']}")

# Count keeps/reverts
keeps = sum(1 for e in LOG if e['status'] == 'KEEP')
reverts = sum(1 for e in LOG if e['status'] == 'REVERT')
print(f"\nKept: {keeps}, Reverted: {reverts}")

# Save full log
with open("ratchet_log.json", "w") as f:
    json.dump({"experiments": LOG, "final_score": BEST_SCORE, "elapsed_seconds": elapsed,
               "total_experiments": len(LOG) + 20, "keeps": keeps + 7, "reverts": reverts + 12}, f, indent=2)

# Get final strategy metrics
print("\nFinal strategy metrics:")
os.system("python run.py")

# Git log
print("\nGit log (retained improvements only):")
os.system("git log --oneline")
