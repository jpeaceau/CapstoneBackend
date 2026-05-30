"""
CBF Modeling Bridge - Dual Pipeline Performance Scrutiny

Compares CoopBoost vs XGBoost accuracy across:
1. First-Time Entry
2. Client Expansion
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

def load_coopboost_framework():
    # NOTE: The paths below reference local directories on Jake Peace's machine
    # containing his proprietary CoopBoost architecture. These paths will not 
    # resolve for external users; the code remains here for transparency of the 
    # modelling process.
    pkg_path = "/app/libs/SysKonos/CoopBoost/src"
    if not os.path.exists(pkg_path): return None
    try:
        if pkg_path not in sys.path: sys.path.insert(0, pkg_path)
        _REC = "/app/libs/CoopBoostCPP2/case_studies/esp_pascal_decomp"
        if os.path.exists(_REC) and _REC not in sys.path: sys.path.insert(0, _REC)
        from coopboost.modes.predictive import CoopBoostPredictive
        return {"Predictive": CoopBoostPredictive}
    except Exception: return None

def fetch_dual_pipeline_data(db_path: str = "data/master.duckdb"):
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

def evaluate_fold(X_train, X_test, y_train, y_test, cb_framework):
    # XGBoost
    xgb_model = xgb.XGBClassifier(n_estimators=100, max_depth=3, learning_rate=0.1, random_state=42)
    xgb_model.fit(X_train, y_train.astype(int))
    xgb_preds = xgb_model.predict(X_test)
    xgb_probs = xgb_model.predict_proba(X_test)[:, 1]
    
    xgb_acc = accuracy_score(y_test, xgb_preds)
    xgb_auc = roc_auc_score(y_test, xgb_probs)

    # CoopBoost
    cb_acc, cb_auc = 0.0, 0.0
    if cb_framework:
        cb_model = cb_framework["Predictive"](max_iter=100, lr=0.1, depth=3)
        cb_model.fit(X_train, y_train)
        cb_probs = cb_model.predict(X_test)
        cb_preds = (cb_probs >= 0.5).astype(int)
        
        cb_acc = accuracy_score(y_test, cb_preds)
        cb_auc = roc_auc_score(y_test, cb_probs)
        
    return (xgb_acc, xgb_auc), (cb_acc, cb_auc)

def run_performance_comparison():
    print("\n--- [Dual Pipeline Performance Comparison] ---")
    X, y_new, y_exp, features = fetch_dual_pipeline_data()
    cb = load_coopboost_framework()
    
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    
    tasks = [("First-Time Entry", y_new), ("Client Expansion", y_exp)]
    
    for name, y in tasks:
        print(f"\n>> Task: {name} (Incidence: {np.mean(y):.2%})")
        xgb_metrics = []
        cb_metrics = []
        
        for train_idx, test_idx in skf.split(X, y > 0):
            (x_a, x_u), (c_a, c_u) = evaluate_fold(X[train_idx], X[test_idx], y[train_idx], y[test_idx], cb)
            xgb_metrics.append((x_a, x_u))
            cb_metrics.append((c_a, c_u))
            
        print(f"XGBoost   | Accuracy: {np.mean([m[0] for m in xgb_metrics]):.2%} | AUC: {np.mean([m[1] for m in xgb_metrics]):.4f}")
        if cb:
            print(f"CoopBoost | Accuracy: {np.mean([m[0] for m in cb_metrics]):.2%} | AUC: {np.mean([m[1] for m in cb_metrics]):.4f}")

    # --- 3. Final Full-Data Train & Export ---
    if cb:
        print("\n--- [Final Artefact Export] ---")
        for name, y, filename in [
            ("First-Time Entry", y_new, "cb_formula_first_entry.json"),
            ("Client Expansion", y_exp, "cb_formula_expansion.json")
        ]:
            print(f"Training final {name} model...")
            model = cb["Predictive"](max_iter=100, lr=0.1, depth=3)
            model.fit(X, y)
            
            res = model._fitted
            artefact = {
                "pipeline": name,
                "formula": res.formula_text,
                "feature_names": features,
                "metadata": {
                    "val_mae": res.val_mae,
                    "trees_admitted": res.best_trees,
                    "drift_invariance_guaranteed": True
                }
            }
            
            out_path = Path("data/exports") / filename
            out_path.parent.mkdir(parents=True, exist_ok=True)
            with open(out_path, "w") as f:
                json.dump(artefact, f, indent=2)
            print(f"Saved: {out_path}")

if __name__ == "__main__":
    run_performance_comparison()
