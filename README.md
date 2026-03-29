# AutoResearch for Financial Planning

### Adapting Karpathy's Autonomous Experimentation Framework for Retirement Income Strategy Discovery

**Author**: Harry Vadalkar, CFA  
**Affiliation**: Texas Tech University (PhD, Personal Financial Planning) / Southern Alberta Institute of Technology  
**Paper Status**: Submitted to *Financial Planning Review*

---

## Overview

This repository contains the complete code, data, and experiment logs supporting the paper *"The Karpathy Loop for Financial Planning Research: Adapting Autonomous Experimentation for Simulation-Based Strategy Discovery."*

The paper adapts [Karpathy's AutoResearch](https://github.com/karpathy/autoresearch) pattern — an autonomous experimentation system for machine learning — to personal financial planning simulation. An AI agent proposes modifications to a retirement withdrawal strategy, evaluates them via Monte Carlo simulation, and retains only improvements. Over 50 experiments, the agent independently discovers a novel withdrawal strategy that outperforms the standard 4% rule.

## Repository Structure

```
├── code/
│   ├── prepare.py              # Immutable Monte Carlo simulation engine (DO NOT MODIFY)
│   ├── strategy.py             # Agent-modifiable strategy file (final state after 50 experiments)
│   ├── strategy_comparison.py  # 15 benchmark strategies for comparison analysis
│   ├── run_experiments.py      # Runs the 15-strategy comparison
│   ├── analysis.py             # Stress tests across 3 market environments
│   ├── run.py                  # Single-experiment runner for ratchet loop
│   ├── ratchet_loop.py         # Automated ratchet loop (experiments 20-49)
│   ├── generate_figures.py     # Publication figure generation
│   ├── diagnostics.py          # Simulation engine verification tests
│   └── final_verification.py   # Post-fix verification suite
│
├── data/
│   ├── results.tsv                    # 15-strategy comparison results
│   ├── comparison_results.json        # Cross-environment comparison data
│   ├── results_full.json              # Full results with raw simulation data
│   ├── stress_results.json            # Low-return stress test results
│   ├── sequence_results.json          # Sequence-of-returns risk results
│   ├── full_50_experiment_log.tsv     # Complete 50-experiment ratchet log
│   ├── full_50_experiment_log.json    # Machine-readable experiment log
│   └── ratchet_log.json              # Automated loop log (experiments 20-49)
│
├── figures/
│   ├── figure1_fan_chart.png          # Portfolio trajectory fan charts
│   ├── figure2_environment_comparison.png  # Cross-environment bar chart
│   ├── figure3_goodhart_scatter.png   # Goodhart's Law scatter plot
│   └── figure4_architecture.png       # Three-file architecture diagram
│
├── supplementary/
│   ├── git_history.txt                # Full git commit log from ratchet loop
│   └── agent_discovered_strategy.py   # The novel strategy discovered by the agent
│
└── README.md
```

## Reproducing Results

### Requirements

- Python 3.10+
- NumPy
- Matplotlib (for figures only)

### Quick Start

```bash
# Run the 15-strategy comparison
cd code
python run_experiments.py

# Run stress tests
python analysis.py

# Run a single experiment (ratchet loop baseline)
python run.py

# Verify simulation engine correctness
python final_verification.py

# Generate figures
pip install matplotlib
python generate_figures.py
```

### Running the Autonomous Ratchet Loop

To replicate the 50-experiment autonomous loop:

```bash
cd code
# Initialize git repo
git init
git add prepare.py run.py
git commit -m "Initial: immutable evaluator"

# Copy the baseline strategy
cp ../supplementary/baseline_strategy.py strategy.py
git add strategy.py
git commit -m "Baseline: fixed 4% rule"

# Run the automated loop (experiments 20-49)
# Note: experiments 1-19 were run manually; see full_50_experiment_log.tsv
python ratchet_loop.py
```

## Key Findings

1. **Dynamic strategies outperform under favorable conditions** but their advantage narrows under stress; the Morningstar 3.9% recommendation is most robust across environments.

2. **The agent discovers a novel strategy**: 4.2% initial withdrawal with inflation adjustments capped at 3.4%/year, 40% equities, Social Security at 70. This combination is not found in published research.

3. **Goodhart's Law applies**: a survival-maximizing strategy achieves 100% survival but only 41% of target spending. Multi-objective metrics are essential.

4. **Tax modeling matters**: actuarial and TPAW strategies that work in simplified models fail catastrophically (30-54% survival) under full federal income tax treatment.

## The Agent-Discovered Strategy

```python
4.2% initial withdrawal rate
Year-over-year inflation adjustment capped at 3.4% (floor: 0%, never cut nominal spending)
40% equities / 60% bonds
Social Security delayed to age 70
```

**Performance**: 100% survival | 100.3% of target spending | Zero shortfall years | Composite score: 0.998

## Citation

If you use this code or methodology in your research, please cite:

```
Vadalkar, H. (2026). The Karpathy Loop for Financial Planning Research:
Adapting Autonomous Experimentation for Simulation-Based Strategy Discovery.
Financial Planning Review. [Manuscript submitted for publication].
```

## License

MIT License. See LICENSE file.
