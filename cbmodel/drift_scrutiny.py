"""
CBF Modeling Bridge - Drift Scrutiny

Compares model degradation when key features (Population, Income) 
undergo significant distributional drift.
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
from sklearn.metrics import accuracy_score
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

def fetch_training_data(db_path: str = "data/master.duckdb"):
    with duckdb.connect(db_path) as con:
        df = con.execute("SELECT * FROM mart.vw_license_prediction_training").df()
    df = df.fillna(0)
    drop_cols = ['lga_code', 'year', 'target_licenses_issued', 'target_has_new_license']
    feature_cols = [c for c in df.columns if c not in drop_cols and df[c].std() > 0]
    X = df[feature_cols].values.astype(np.float64)
    y = df['target_has_new_license'].values.astype(np.float64)
    return X, y, feature_cols

def run_drift_scrutiny():
    print("\n--- [CoopBoost vs XGBoost Drift Scrutiny] ---")
    X, y, features = fetch_training_data()
    
    # 1. Split Train/Test (80/20)
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    train_idx, test_idx = next(skf.split(X, y > 0))
    X_train, X_test = X[train_idx], X[test_idx]
    y_train, y_test = y[train_idx], y[test_idx]

    # 2. Train Models
    cb = load_coopboost_framework()
    
    print("Training models on baseline data...")
    xgb_model = xgb.XGBClassifier(n_estimators=100, max_depth=3, random_state=42)
    xgb_model.fit(X_train, y_train.astype(int))
    
    cb_model = None
    if cb:
        cb_model = cb["Predictive"](max_iter=100, lr=0.1)
        cb_model.fit(X_train, y_train)

    # 3. Simulate Drift on Test Set
    # We shift 'total_population' (idx 0) and 'median_household_income' (idx 4) by +100% (Double)
    # This is a heavy distribution shift to test robustness.
    X_test_drift = X_test.copy()
    X_test_drift[:, 0] *= 2.0 
    X_test_drift[:, 4] *= 2.0 
    print("\nSimulating +100% Drift (Doubling) on 'Total Population' and 'Median Household Income'...")

    # 4. Evaluate Baseline vs Drift
    print("\n[Baseline Results (No Drift)]")
    xgb_base_acc = accuracy_score(y_test, xgb_model.predict(X_test))
    print(f"XGBoost Baseline:   {xgb_base_acc:.4%}")
    if cb_model:
        cb_base_acc = accuracy_score(y_test, (cb_model.predict(X_test) >= 0.5).astype(int))
        print(f"CoopBoost Baseline: {cb_base_acc:.4%}")

    print("\n[Drift Results (Shifted Features)]")
    xgb_drift_acc = accuracy_score(y_test, xgb_model.predict(X_test_drift))
    print(f"XGBoost Drift:      {xgb_drift_acc:.4%} (Δ: {xgb_drift_acc - xgb_base_acc:+.2%})")
    if cb_model:
        cb_drift_acc = accuracy_score(y_test, (cb_model.predict(X_test_drift) >= 0.5).astype(int))
        print(f"CoopBoost Drift:    {cb_drift_acc:.4%} (Δ: {cb_drift_acc - cb_base_acc:+.2%})")

    print("\nScrutiny Verdict:")
    if cb_model:
        xgb_drop = xgb_base_acc - xgb_drift_acc
        cb_drop = cb_base_acc - cb_drift_acc
        if cb_drop < xgb_drop:
            print(f"CoopBoost is {xgb_drop - cb_drop:.2%} more robust to covariate drift than XGBoost.")
        else:
            print("XGBoost maintained accuracy despite the feature shift.")

if __name__ == "__main__":
    run_drift_scrutiny()
