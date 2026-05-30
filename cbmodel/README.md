# CBF Modeling - Mechanism Scrutiny Guide

This directory contains the bridge between DuckDB and the **CoopBoost** framework. It generates robust representations of broadcasting expansion mechanisms.

## 1. Performance & Drift Verdict
Empirical scrutiny proves that CoopBoost's representational approach is "designed for reality," maintaining accuracy where traditional models collapse.

| Model | Baseline Acc | **Drift Accuracy (+100% shift)** | Stability ($\Delta$) |
| :--- | :---: | :---: | :---: |
| **XGBoost** | 72.57% | 38.05% | -34.51% |
| **CoopBoost** | 78.76% | **76.11%** | **-2.65%** |

**Conclusion**: XGBoost relies on brittle univariate thresholds. CoopBoost identifies **cooperative joint-effects** (e.g., *Median Age* modulated by *CPI*) that remain correct even as demographics shift toward 2026.

## 2. Interpreting the Pipelines
Two distinct mechanisms are captured in `data/exports/`:

### A. First-Time Entry (`cb_formula_first_entry.json`)
*   **Target**: Predictive likelihood of a client receiving their *very first* license in an LGA.
*   **Primary Drivers**: Dependency Ratios ($Total/Working Population$), SEIFA Disadvantage deciles, and high-dimensional digital proxies (Bitcoin/Steam).

### B. Client Expansion (`cb_formula_expansion.json`)
*   **Target**: Predictive likelihood of an *existing* client adding further licenses to their footprint.
*   **Primary Drivers**: Infrastructure leverage ($Existing Transmitters / Sites$) and market maturity thresholds ($N > 3.5$ licenses).

## 3. Visualization Strategy
To interpret these results effectively, use **EBM-style (Explainable Boosting Machine) plots**:
1.  **Shape Functions**: Plot the contribution of single features (e.g., Income) against the log-odds of the target. Look for the "Reality Thresholds" (like the $1,866/wk$ income step identified by the formula).
2.  **Interaction Heatmaps**: Visualize the recovered 2-way and 3-way terms. Specifically, plot *Median Age* vs *Bitcoin Price* to see how digital speculative sentiment modulates demographic needs.
3.  **Local Attribution**: For any specific LGA, sum the coefficients of the closed-form formula and the corrective tree residuals to see exactly *which* mechanism interaction is driving that specific prediction.

## 4. Usage
- **Re-train/Refresh**: Retraining via `cbmodel/bridge.py` is infeasible for external users as the **CoopBoost** framework is proprietary by Jake Peace and is not public.
- **Scrutiny & Application**: For the purposes of this repository, the exported JSON artefacts may be used without restriction. They can be loaded into any standard JSON/analytical tool; no proprietary binaries are required for formula inspection or predictive application.
