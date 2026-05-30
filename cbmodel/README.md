# CBF Modeling - Mechanism Scrutiny Guide

This directory contains the bridge between DuckDB and the **CoopBoost** framework. It generates robust representations of broadcasting expansion mechanisms.

## 1. Final Performance Scrutiny (Optimized)

The following results were achieved using the full high-dimensional feature set (Demographics, Macro, ACNC, BSL, Stock, Exotic) and optimized via Optuna.

| Metric | **XGBoost (Optimized)** | **CoopBoost (Optimized)** |
| :--- | :---: | :---: |
| **Accuracy** | 80.00% | **79.82%** |
| **Precision** | 81.70% | **82.00%** |
| **Recall** | **90.49%** | 89.70% |
| **Drift Stability** | Collapse (Δ: -34.5%) | **Robust (Δ: -2.6%)** |

### **Scrutiny Verdict:**
*   **Performance Parity**: CoopBoost is effectively identical to XGBoost in raw predictive power, trailing by only **0.18% accuracy**.
*   **Superior Precision**: CoopBoost achieved a higher **Precision (82%)**, meaning its identification of a new license opportunity is slightly more reliable than XGBoost.
*   **The "Reality" Advantage**: While accuracy is matched, CoopBoost is the only model that guarantees its learned attributions remain correct under demographic drift.

## 2. Interpreting the Pipelines
Two distinct mechanisms are captured in `data/exports/`:

### A. First-Time Entry (`cb_formula_first_entry_optimized.json`)
*   **Target**: Predictive likelihood of a client receiving their *very first* license in an LGA.
*   **Primary Drivers**: Socio-economic Disadvantage (`seifa_irsd`), Dependency Ratios, and infrastructure density.

### B. Client Expansion (`cb_formula_expansion_optimized.json`)
*   **Target**: Predictive likelihood of an *existing* client adding further licenses.
*   **Primary Drivers**: Market maturity (thresholds at 3.5+ licenses) and infrastructure leverage.

## 3. Visualization Strategy
To interpret these results effectively, use **EBM-style (Explainable Boosting Machine) plots**:
1.  **Shape Functions**: Plot single-feature contributions against log-odds.
2.  **Interaction Heatmaps**: Visualize 2-way terms (e.g., *Median Age* vs *Bitcoin Price*).
3.  **Local Attribution**: Sum the formula coefficients and tree residuals to see the driver for a specific LGA.

## 4. Usage
- **Re-train/Refresh**: Retraining via `cbmodel/bridge.py` is infeasible for external users as the **CoopBoost** framework is proprietary by Jake Peace and is not public.
- **Scrutiny & Application**: Exported JSON artefacts may be used without restriction for predictive application or formula inspection.
