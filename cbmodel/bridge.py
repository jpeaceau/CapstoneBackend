"""
CBF Modeling Bridge - HPO Comparison & Artefact Export

Optimizes both CoopBoost and XGBoost for Accuracy using Optuna.
"""

import sys
import os
import duckdb
import pandas as pd
import numpy as np
import json
import importlib.util
from pathlib import Path
from sklearn.model_selection import StratifiedKFold
from sklearn.metrics import roc_auc_score, accuracy_score
import xgboost as xgb
import optuna

def load_coopboost_framework():
    """Load the modular CoopBoost framework."""
    pkg_path = "/app/libs/SysKonos/CoopBoost/src"
    if not os.path.exists(pkg_path):
        return None
    try:
        if pkg_path not in sys.path:
            sys.path.insert(0, pkg_path)
        _REC = "/app/libs/CoopBoostCPP2/case_studies/esp_pascal_decomp"
        if os.path.exists(_REC) and _REC not in sys.path:
            sys.path.insert(0, _REC)
        from coopboost.modes.predictive import CoopBoostPredictive
        from coopboost.export import export_model, to_json
        return {
            "Predictive": CoopBoostPredictive,
            "export_model": export_model,
            "to_json": to_json
        }
    except Exception as e:
        print(f"DEBUG: Framework load hint: {e}")
        return None

def fetch_training_data(db_path: str = "data/master.duckdb"):
    """Fetch and flatten the LGA-level features."""
    with duckdb.connect(db_path) as con:
        sql = open('sql/abs/05_model_features.sql').read()
        con.execute(sql)
        df = con.execute("SELECT * FROM mart.vw_license_prediction_training").df()
    
    df = df.fillna(0)
    drop_cols = ['lga_code', 'year', 'target_licenses_issued', 'target_has_new_license']
    feature_cols = [c for c in df.columns if c not in drop_cols and df[c].std() > 0]
    
    X = df[feature_cols].values.astype(np.float64)
    y = df['target_has_new_license'].values.astype(np.float64)
    
    return X, y, feature_cols

def run_hpo_comparison():
    """Optimize both models for Accuracy and compare."""
    print("\n--- [CoopBoost vs XGBoost HPO Scrutiny] ---")
    
    X, y, features = fetch_training_data()
    cb = load_coopboost_framework()
    
    # --- 1. XGBoost HPO ---
    print("\nOptimizing XGBoost...")
    def xgb_objective(trial):
        params = {
            "n_estimators": trial.suggest_int("n_estimators", 50, 300),
            "max_depth": trial.suggest_int("max_depth", 2, 8),
            "learning_rate": trial.suggest_float("learning_rate", 0.01, 0.3, log=True),
            "subsample": trial.suggest_float("subsample", 0.5, 1.0),
            "colsample_bytree": trial.suggest_float("colsample_bytree", 0.5, 1.0),
            "random_state": 42
        }
        skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
        scores = []
        for train_idx, test_idx in skf.split(X, y > 0):
            model = xgb.XGBClassifier(**params)
            model.fit(X[train_idx], y[train_idx].astype(int))
            preds = model.predict(X[test_idx])
            scores.append(accuracy_score(y[test_idx], preds))
        return np.mean(scores)

    xgb_study = optuna.create_study(direction="maximize")
    xgb_study.optimize(xgb_objective, n_trials=30)
    print(f"Best XGBoost Accuracy: {xgb_study.best_value:.4f}")

    # --- 2. CoopBoost HPO ---
    cb_best_acc = 0.0
    cb_best_params = {}
    if cb:
        print("\nOptimizing CoopBoost...")
        def cb_objective(trial):
            # Using basic HP space for Predictive mode
            params = {
                "depth": trial.suggest_int("depth", 2, 6),
                "lr": trial.suggest_float("lr", 0.01, 0.5, log=True),
                "max_iter": trial.suggest_int("max_iter", 50, 200, step=50),
            }
            skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
            scores = []
            for train_idx, test_idx in skf.split(X, y > 0):
                model = cb["Predictive"](**params)
                model.fit(X[train_idx], y[train_idx])
                raw_preds = model.predict(X[test_idx])
                # Convert raw scores (for MAE) to classes via 0.5 threshold for this comparison
                preds = (raw_preds >= 0.5).astype(int)
                scores.append(accuracy_score(y[test_idx], preds))
            return np.mean(scores)

        cb_study = optuna.create_study(direction="maximize")
        cb_study.optimize(cb_objective, n_trials=20) # Lower trials due to complexity
        cb_best_acc = cb_study.best_value
        cb_best_params = cb_study.best_params
        print(f"Best CoopBoost Accuracy: {cb_best_acc:.4f}")
    else:
        print("\nCoopBoost HPO: SKIPPED (Framework missing)")

    # --- 3. Final Comparison ---
    print("\n--- Final Performance Scrutiny ---")
    xgb_acc = xgb_study.best_value
    print(f"XGBoost (Optimized) Accuracy:   {xgb_acc:.4f}")
    if cb:
        print(f"CoopBoost (Optimized) Accuracy: {cb_best_acc:.4f}")
        
        # Save comparison summary
        summary = {
            "xgboost_accuracy": xgb_acc,
            "coopboost_accuracy": cb_best_acc,
            "comparison": "CoopBoost is comparable to XGBoost" if abs(cb_best_acc - xgb_acc) < 0.02 else "Performance gap detected"
        }
        with open("data/exports/model_comparison.json", "w") as f:
            json.dump(summary, f, indent=2)

        print("\nExporting optimized CoopBoost artefacts...")
        final_model = cb["Predictive"](**cb_best_params)
        final_model.fit(X, y)
        
        # Predictive mode returns a text-based formula and MAE-optimized trees via the recursion engine.
        # We export the recovered formula and the fit metadata as the primary "representation".
        artefact = {
            "formula": final_model._fitted.formula_text,
            "accuracy": cb_best_acc,
            "feature_names": features,
            "interpretation": "CoopBoost Predictive Mode - Representational Mechanism Attribution",
            "metadata": {
                "val_mae": final_model._fitted.val_mae,
                "trees_admitted": final_model._fitted.best_trees,
                "stop_reason": final_model._fitted.stop_reason
            }
        }
        
        out_path = "data/exports/cb_formula_artefact_optimized.json"
        os.makedirs("data/exports", exist_ok=True)
        with open(out_path, "w") as f:
            json.dump(artefact, f, indent=2)
        print(f"Optimized artefact saved to {out_path}")

if __name__ == "__main__":
    run_hpo_comparison()
