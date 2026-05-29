# CoopBoost Modeling - Mechanism Attribution

This directory contains the bridge between the analytical ETL pipeline and the **CoopBoost** framework.

## Methodology: Representation over Universal Laws

The modeling approach here diverges from traditional causal inference. Instead of attempting to isolate variables in artificial environments (which often ignore unobserved heterogeneity), we focus on **Mechanism Intervention within Reality**.

### Key Principles:
1. **Reality-Baseline**: We acknowledge that every prediction occurs within a complex system of observed (Census/Macro) and unobserved heterogeneity.
2. **Robust Representation**: CoopBoost (specifically in `invariant` mode) identifies how features are attributed towards predictions such that those attributions remain correct even under demographic drift.
3. **Non-Isolation**: We do not attempt to "zero out" the rest of the world. We ask: *"Given reality as it exists, what is the predictive contribution of this specific mechanism intervention?"*

## Artefacts

The bridge produces a portable JSON artefact (`data/exports/cb_model_artefact.json`) containing:
- **The Closed-form Formula**: The primary linear/cooperative relationship between predictors and license activity.
- **Corrective Trees**: The non-linear residuals that capture complex, real-world interactions that the formula alone cannot describe.

## Usage

1. **Training**: `python3 cbmodel/bridge.py`
2. **Analysis**: Scrutinize the exported JSON to understand local feature attribution—identifying which demographic and macroeconomic joint-effects are the most stable predictors of broadcasting activity in the real world.
