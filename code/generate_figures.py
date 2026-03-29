"""
generate_figures.py — Publication-quality figures for the paper
===============================================================
"""
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker

plt.rcParams.update({
    'font.family': 'serif',
    'font.size': 10,
    'axes.titlesize': 11,
    'axes.labelsize': 10,
    'xtick.labelsize': 9,
    'ytick.labelsize': 9,
    'legend.fontsize': 8,
    'figure.dpi': 300,
    'savefig.dpi': 300,
    'savefig.bbox': 'tight',
    'axes.spines.top': False,
    'axes.spines.right': False,
})

NAVY = '#1B3A5C'
TEAL = '#0F6E56'
CORAL = '#D85A30'
GOLD = '#BA7517'
GRAY = '#5F5E5A'
LIGHT_GRAY = '#B4B2A9'

with open('results_full.json', 'r') as f:
    base_results = json.load(f)
with open('comparison_results.json', 'r') as f:
    comparison = json.load(f)

# =====================================================================
# FIGURE 1: Portfolio Trajectory Fan Chart (Top 3 strategies)
# =====================================================================
fig, axes = plt.subplots(1, 3, figsize=(10, 3.5), sharey=True)

top3 = [
    ('10_dynamic_alloc_guardrails', 'Dynamic allocation\nwith guardrails', NAVY),
    ('01_baseline_4pct', 'Fixed 4% rule\n(Bengen 1994)', TEAL),
    ('14_rising_equity_dynamic', 'Rising equity with\ndynamic spending', CORAL),
]

years = np.arange(0, 31)

for ax, (name, label, color) in zip(axes, top3):
    r = next(r for r in base_results if r['strategy_name'] == name)
    median = np.array(r['raw_data']['portfolios_median']) / 1e6
    p10 = np.array(r['raw_data']['portfolios_10th']) / 1e6
    p90 = np.array(r['raw_data']['portfolios_90th']) / 1e6

    ax.fill_between(years, p10, p90, alpha=0.15, color=color, linewidth=0)
    ax.plot(years, median, color=color, linewidth=1.8, label='Median')
    ax.plot(years, p10, color=color, linewidth=0.7, linestyle='--', alpha=0.6, label='10th pctl')
    ax.plot(years, p90, color=color, linewidth=0.7, linestyle='--', alpha=0.6, label='90th pctl')
    ax.axhline(y=1.0, color=LIGHT_GRAY, linewidth=0.5, linestyle=':')
    ax.set_title(label, fontsize=9, pad=8)
    ax.set_xlabel('Year of retirement')
    ax.set_xlim(0, 30)
    ax.set_ylim(0, None)
    ax.yaxis.set_major_formatter(mticker.FormatStrFormatter('$%.1fM'))

axes[0].set_ylabel('Portfolio value')
axes[0].legend(loc='upper left', frameon=False)
fig.suptitle('Figure 1. Portfolio trajectory fan charts for top three strategies (N = 10,000 simulations)',
             fontsize=10, y=1.02)
plt.tight_layout()
plt.savefig('figure1_fan_chart.png', dpi=300, bbox_inches='tight')
plt.close()
print("Figure 1 saved.")

# =====================================================================
# FIGURE 2: Composite Score Comparison Across Environments
# =====================================================================
fig, ax = plt.subplots(figsize=(8, 5))

# Select strategies to show (exclude survival_maximizer for clarity, show it separately)
show_strategies = [d for d in comparison if d['strategy'] != '08_survival_maximizer'
                   and d['strategy'] not in ('06_actuarial', '13_tpaw')]  # exclude failed ones

# Sort by base score
show_strategies.sort(key=lambda x: x['base_score'], reverse=True)

labels = [d['strategy'].split('_', 1)[1].replace('_', ' ').title()[:22] for d in show_strategies]
base_scores = [d['base_score'] for d in show_strategies]
stress_scores = [d['stress_score'] for d in show_strategies]
seq_scores = [d['seq_score'] for d in show_strategies]

x = np.arange(len(labels))
width = 0.25

bars1 = ax.bar(x - width, base_scores, width, label='Base case', color=NAVY, alpha=0.85)
bars2 = ax.bar(x, stress_scores, width, label='Low-return stress', color=CORAL, alpha=0.85)
bars3 = ax.bar(x + width, seq_scores, width, label='Sequence-of-returns', color=TEAL, alpha=0.85)

ax.set_ylabel('Composite score')
ax.set_xticks(x)
ax.set_xticklabels(labels, rotation=45, ha='right', fontsize=7.5)
ax.set_ylim(0.85, 1.005)
ax.legend(loc='lower left', frameon=False)
ax.set_title('Figure 2. Composite scores across three market environments', pad=10)
ax.yaxis.set_major_formatter(mticker.FormatStrFormatter('%.3f'))

plt.tight_layout()
plt.savefig('figure2_environment_comparison.png', dpi=300, bbox_inches='tight')
plt.close()
print("Figure 2 saved.")

# =====================================================================
# FIGURE 3: Goodhart's Law Scatter Plot
# =====================================================================
fig, ax = plt.subplots(figsize=(6, 5))

for r in base_results:
    name = r['strategy_name']
    surv = r['survival_rate']
    spend = r['mean_spending_ratio']
    score = r['composite_score']

    short_name = name.split('_', 1)[1].replace('_', ' ')

    if name == '08_survival_maximizer':
        color, marker, size = '#991b1b', 'X', 100
        ax.annotate('Goodhart strategy:\n100% survival,\n41% spending',
                     xy=(surv, spend), xytext=(0.82, 0.55),
                     fontsize=7.5, color='#991b1b',
                     arrowprops=dict(arrowstyle='->', color='#991b1b', lw=0.8))
    elif name in ('06_actuarial', '13_tpaw'):
        color, marker, size = GOLD, 's', 50
    elif name == '10_dynamic_alloc_guardrails':
        color, marker, size = NAVY, '*', 120
        ax.annotate('Best composite\nscore (0.992)',
                     xy=(surv, spend), xytext=(0.92, 1.35),
                     fontsize=7.5, color=NAVY,
                     arrowprops=dict(arrowstyle='->', color=NAVY, lw=0.8))
    elif name == '01_baseline_4pct':
        color, marker, size = TEAL, 'D', 60
        ax.annotate('4% rule',
                     xy=(surv, spend), xytext=(0.96, 0.90),
                     fontsize=7.5, color=TEAL)
    else:
        color, marker, size = GRAY, 'o', 35

    ax.scatter(surv, spend, c=color, marker=marker, s=size, zorder=5, edgecolors='white', linewidth=0.5)

# Add reference lines
ax.axhline(y=1.0, color=LIGHT_GRAY, linewidth=0.5, linestyle=':', label='100% of target spending')
ax.axvline(x=1.0, color=LIGHT_GRAY, linewidth=0.5, linestyle=':')

# Quadrant labels
ax.text(0.40, 1.7, 'High spend, low survival\n(unsustainable)', fontsize=7, color=LIGHT_GRAY, ha='center')
ax.text(0.97, 1.7, 'High spend, high survival\n(ideal zone)', fontsize=7, color=LIGHT_GRAY, ha='center')
ax.text(0.97, 0.30, 'Low spend, high survival\n(Goodhart zone)', fontsize=7, color='#991b1b', ha='center', alpha=0.6)

ax.set_xlabel('Portfolio survival rate (30 years)')
ax.set_ylabel('Mean spending ratio (actual / target)')
ax.set_title("Figure 3. Goodhart's Law in financial planning simulation", pad=10)
ax.set_xlim(0.25, 1.05)
ax.set_ylim(0.2, 2.2)

plt.tight_layout()
plt.savefig('figure3_goodhart_scatter.png', dpi=300, bbox_inches='tight')
plt.close()
print("Figure 3 saved.")

# =====================================================================
# FIGURE 4: The Three-File Architecture Diagram
# =====================================================================
fig, ax = plt.subplots(figsize=(7, 4.5))
ax.set_xlim(0, 10)
ax.set_ylim(0, 7)
ax.axis('off')

# Boxes
box_props_fixed = dict(boxstyle='round,pad=0.4', facecolor='#E6F1FB', edgecolor=NAVY, linewidth=1.2)
box_props_agent = dict(boxstyle='round,pad=0.4', facecolor='#FAECE7', edgecolor=CORAL, linewidth=1.2)
box_props_human = dict(boxstyle='round,pad=0.4', facecolor='#E1F5EE', edgecolor=TEAL, linewidth=1.2)
box_props_metric = dict(boxstyle='round,pad=0.4', facecolor='#FAEEDA', edgecolor=GOLD, linewidth=1.2)

ax.text(2, 5.8, 'prepare.py\n(Immutable Evaluator)', ha='center', va='center',
        fontsize=9, fontweight='bold', color=NAVY, bbox=box_props_fixed)
ax.text(2, 5.0, 'Monte Carlo engine\nTax rules, SS calculator\nReturn distributions', ha='center', va='top',
        fontsize=7, color=GRAY)

ax.text(5, 5.8, 'strategy.py\n(Agent-Modifiable)', ha='center', va='center',
        fontsize=9, fontweight='bold', color=CORAL, bbox=box_props_agent)
ax.text(5, 5.0, 'Withdrawal logic\nAsset allocation\nSS claiming age', ha='center', va='top',
        fontsize=7, color=GRAY)

ax.text(8, 5.8, 'research_agenda.md\n(Human-Authored)', ha='center', va='center',
        fontsize=9, fontweight='bold', color=TEAL, bbox=box_props_human)
ax.text(8, 5.0, 'Research question\nConstraints\nEvaluation criteria', ha='center', va='top',
        fontsize=7, color=GRAY)

# Ratchet loop
loop_y = 2.2
ax.text(1.5, loop_y, '1. Propose\nmodification', ha='center', va='center', fontsize=8,
        bbox=dict(boxstyle='round,pad=0.3', facecolor='white', edgecolor=GRAY, linewidth=0.8))
ax.text(3.8, loop_y, '2. Run\nsimulation', ha='center', va='center', fontsize=8,
        bbox=dict(boxstyle='round,pad=0.3', facecolor='white', edgecolor=GRAY, linewidth=0.8))
ax.text(6.1, loop_y, '3. Evaluate\ncomposite score', ha='center', va='center', fontsize=8,
        bbox=dict(boxstyle='round,pad=0.3', facecolor='white', edgecolor=GRAY, linewidth=0.8))
ax.text(8.5, loop_y, '4. Keep or\nrevert (git)', ha='center', va='center', fontsize=8,
        bbox=dict(boxstyle='round,pad=0.3', facecolor='white', edgecolor=GRAY, linewidth=0.8))

# Arrows in loop
arrow_props = dict(arrowstyle='->', color=GRAY, lw=1.2)
ax.annotate('', xy=(3.0, loop_y), xytext=(2.4, loop_y), arrowprops=arrow_props)
ax.annotate('', xy=(5.3, loop_y), xytext=(4.6, loop_y), arrowprops=arrow_props)
ax.annotate('', xy=(7.7, loop_y), xytext=(6.9, loop_y), arrowprops=arrow_props)

# Return arrow
ax.annotate('', xy=(1.5, 1.1), xytext=(8.5, 1.1),
            arrowprops=dict(arrowstyle='->', color=NAVY, lw=1, linestyle='--'))
ax.text(5, 0.75, 'Repeat autonomously (~12 experiments/minute on CPU)', ha='center',
        fontsize=8, color=NAVY, style='italic')

# Connection arrows from files to loop
ax.annotate('', xy=(2, 3.8), xytext=(2, 2.9), arrowprops=dict(arrowstyle='->', color=NAVY, lw=0.8))
ax.annotate('', xy=(5, 3.8), xytext=(5, 2.9), arrowprops=dict(arrowstyle='->', color=CORAL, lw=0.8))
ax.annotate('', xy=(8, 3.8), xytext=(8, 2.9), arrowprops=dict(arrowstyle='->', color=TEAL, lw=0.8))

ax.text(2, 3.5, 'LOCKED', ha='center', fontsize=7, color=NAVY, fontweight='bold')
ax.text(5, 3.5, 'EDITABLE', ha='center', fontsize=7, color=CORAL, fontweight='bold')
ax.text(8, 3.5, 'LOCKED', ha='center', fontsize=7, color=TEAL, fontweight='bold')

ax.set_title('Figure 4. Three-file architecture adapted from AutoResearch (Karpathy, 2026)',
             fontsize=10, pad=15)

plt.tight_layout()
plt.savefig('figure4_architecture.png', dpi=300, bbox_inches='tight')
plt.close()
print("Figure 4 saved.")

print("\nAll figures generated.")
