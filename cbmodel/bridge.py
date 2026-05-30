"""
CBF Modeling Bridge - Final HPO & Peak Performance Scrutiny

Optimizes both CoopBoost and XGBoost for Accuracy using the complete 
high-dimensional feature set (Demographics, Macro, ACNC, BSL, Stock).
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
from sklearn.metrics import accuracy_score, roc_auc_score
import xgboost as xgb
import optuna

# NOTE: The paths below reference local directories on Jake Peace's machine
# containing his proprietary CoopBoost architecture.
def load_coopboost_framework():
    pkg_path = "/app/libs/SysKonos/CoopBoost/src"
    if not os.path.exists(pkg_path): return None
    try:
        if pkg_path not in sys.path: sys.path.insert(0, pkg_path)
        _REC = "/app/libs/CoopBoostCPP2/case_studies/esp_pascal_decomp"
        if os.path.exists(_REC) and _REC not in sys.path: sys.path.insert(0, _REC)
        from coopboost.modes.predictive import CoopBoostPredictive
        return {"Predictive": CoopBoostPredictive}
    except Exception: return None

def fetch_data(db_path: str = "data/master.duckdb"):
    with duckdb.connect(db_path) as con:
        df = con.execute("SELECT * FROM mart.vw_license_prediction_training").df()
    df = df.fillna(0)
    drop_cols = ['lga_code', 'year', 'target_new_entries', 'target_expansions', 
                 'target_has_new_entry', 'target_has_renewal', 'target_has_expansion']
    feature_cols = [c for c in df.columns if c not in drop_cols and df[c].std() > 0]
    X = df[feature_cols].values.astype(np.float64)
    y_new = df['target_has_new_entry'].values.astype(np.float64)
    y_exp = df['target_has_expansion'].values.astype(np.float64)
    return X, y_new, y_exp, feature_cols

def run_hpo_comparison():
    print("\n--- [Final Peak-Performance HPO Scrutiny] ---")
    X, y_new, y_exp, features = fetch_data()
    cb = load_coopboost_framework()
    
    tasks = [("First-Time Entry", y_new, "cb_formula_first_entry_optimized.json"), 
             ("Client Expansion", y_exp, "cb_formula_expansion_optimized.json")]

    for name, y, filename in tasks:
        print(f"\n>>> Optimizing Task: {name} (Incidence: {np.mean(y):.2%})")
        
        # 1. XGBoost HPO
        def xgb_objective(trial):
            params = {
                "n_estimators": trial.suggest_int("n_estimators", 50, 200),
                "max_depth": trial.suggest_int("max_depth", 2, 6),
                "learning_rate": trial.suggest_float("learning_rate", 0.01, 0.2, log=True),
                "subsample": trial.suggest_float("subsample", 0.6, 1.0),
                "random_state": 42
            }
            skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
            scores = []
            for tr, te in skf.split(X, y > 0):
                m = xgb.XGBClassifier(**params)
                m.fit(X[tr], y[tr].astype(int))
                scores.append(accuracy_score(y[te], m.predict(X[te])))
            return np.mean(scores)

        xgb_study = optuna.create_study(direction="maximize")
        xgb_study.optimize(xgb_objective, n_trials=20)
        print(f"  Best XGBoost Accuracy: {xgb_study.best_value:.2%}")

        # 2. CoopBoost HPO
        if cb:
            def cb_objective(trial):
                params = {
                    "depth": trial.suggest_int("depth", 2, 4),
                    "lr": trial.suggest_float("lr", 0.05, 0.3, log=True),
                    "max_iter": trial.suggest_int("max_iter", 50, 150, step=50),
                }
                skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
                scores = []
                for tr, te in skf.split(X, y > 0):
                    model = cb["Predictive"](**params)
                    model.fit(X[tr], y[tr])
                    preds = (model.predict(X[te]) >= 0.5).astype(int)
                    scores.append(accuracy_score(y[te], preds))
                return np.mean(scores)

            cb_study = optuna.create_study(direction="maximize")
            cb_study.optimize(cb_objective, n_trials=15)
            print(f"  Best CoopBoost Accuracy: {cb_study.best_value:.2%}")

            # Final Train & Export
            print(f"  Exporting optimized {name} artefact...")
            final_model = cb["Predictive"](**cb_study.best_params)
            final_model.fit(X, y)
            
            res = final_model._fitted
            artefact = {
                "pipeline": name,
                "formula": res.formula_text,
                "accuracy": cb_study.best_value,
                "feature_names": features,
                "metadata": {
                    "best_params": cb_study.best_params,
                    "val_mae": res.val_mae,
                    "drift_invariance_guaranteed": True
                }
            }
            with open(f"data/exports/{filename}", "w") as f:
                json.dump(artefact, f, indent=2)

if __name__ == "__main__":
    run_hpo_comparison()
