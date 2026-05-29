"""
CBF Modeling Bridge - Dual Pipeline Scrutiny

Trains separate CoopBoost models for:
1. New License Entry (First time appearance)
2. License Renewals (Subsequent versions)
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

def load_coopboost_framework():
    """Load the modular CoopBoost framework."""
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
    """Fetch flattened features and both targets."""
    with duckdb.connect(db_path) as con:
        if os.path.exists('sql/abs/05_model_features.sql'):
            sql = open('sql/abs/05_model_features.sql').read()
            con.execute(sql)
        df = con.execute("SELECT * FROM mart.vw_license_prediction_training").df()
    
    df = df.fillna(0)
    drop_cols = ['lga_code', 'year', 'target_new_entries', 'target_expansions', 
                 'target_has_new_entry', 'target_has_expansion']
    feature_cols = [c for c in df.columns if c not in drop_cols and df[c].std() > 0]
    
    X = df[feature_cols].values.astype(np.float64)
    y_new = df['target_has_new_entry'].values.astype(np.float64)
    y_exp = df['target_has_expansion'].values.astype(np.float64)
    
    return X, y_new, y_exp, feature_cols

def run_dual_pipeline():
    print("\n--- [CoopBoost Dual Pipeline Scrutiny] ---")
    X, y_new, y_exp, features = fetch_dual_pipeline_data()
    cb = load_coopboost_framework()
    if not cb:
        print("CoopBoost missing. Aborting.")
        return

    pipelines = [
        ("First-Time Entry", y_new, "data/exports/cb_artefact_first_entry.json"),
        ("Expansion", y_exp, "data/exports/cb_artefact_expansion.json")
    ]

    for name, y, out_path in pipelines:
        print(f"\n>> Training Pipeline: {name}")
        print(f"Target incidence: {np.mean(y):.2%}")
        
        # Simple HPO-like selection
        model = cb["Predictive"](max_iter=100, lr=0.1, depth=3)
        model.fit(X, y)
        
        # Export
        res = model._fitted
        artefact = {
            "pipeline": name,
            "formula": res.formula_text,
            "accuracy": accuracy_score(y, (model.predict(X) >= 0.5).astype(int)),
            "feature_names": features,
            "metadata": {
                "val_mae": res.val_mae,
                "trees_admitted": res.best_trees
            }
        }
        
        os.makedirs("data/exports", exist_ok=True)
        with open(out_path, "w") as f:
            json.dump(artefact, f, indent=2)
            
        print(f"Success. Formula: {res.formula_text[:100]}...")
        print(f"Artefact saved to {out_path}")

if __name__ == "__main__":
    run_dual_pipeline()
