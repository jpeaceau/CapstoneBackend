"""
Feature Sensitivity Scrutiny: LOO (Leave-One-Out) and L2O (Leave-Two-Out)

Evaluates the representational stability of CoopBoost by identifying
which features (or pairs) are essential vs noisy.
Parallelized across all available cores.
"""

import sys
import os
import duckdb
import pandas as pd
import numpy as np
import json
import itertools
from pathlib import Path
from multiprocessing import Pool, cpu_count
from sklearn.model_selection import StratifiedKFold
from sklearn.metrics import accuracy_score

# Framework loading logic
def load_cb():
    # NOTE: The paths below reference local directories on Jake Peace's machine
    # containing his proprietary CoopBoost architecture. These paths will not 
    # resolve for external users; the code remains here for transparency of the 
    # modelling process.
    pkg_path = "/app/libs/SysKonos/CoopBoost/src"
    if pkg_path not in sys.path: sys.path.insert(0, pkg_path)
    _REC = "/app/libs/CoopBoostCPP2/case_studies/esp_pascal_decomp"
    if _REC not in sys.path: sys.path.insert(0, _REC)
    from coopboost.modes.predictive import CoopBoostPredictive
    return CoopBoostPredictive

def fetch_data():
    with duckdb.connect("data/master.duckdb") as con:
        df = con.execute("SELECT * FROM mart.vw_license_prediction_training").df()
    df = df.fillna(0)
    drop_cols = ['lga_code', 'year', 'target_new_entries', 'target_expansions', 
                 'target_has_new_entry', 'target_has_renewal', 'target_has_expansion']
    feature_cols = [c for c in df.columns if c not in drop_cols and df[c].std() > 0]
    X = df[feature_cols].values.astype(np.float64)
    y = df['target_has_new_entry'].values.astype(np.float64) # Focus on growth task
    return X, y, feature_cols

def evaluate_subset(args):
    """Worker function for parallel evaluation."""
    subset_indices, X, y, name = args
    skf = StratifiedKFold(n_splits=3, shuffle=True, random_state=42) # Faster CV for large search
    scores = []
    
    # Select only specified features
    X_sub = X[:, subset_indices]
    
    # Reload framework in worker process
    Predictive = load_cb()
    
    for tr_idx, te_idx in skf.split(X_sub, y > 0):
        model = Predictive(max_iter=50, lr=0.1, depth=3)
        model.fit(X_sub[tr_idx], y[tr_idx])
        preds = (model.predict(X_sub[te_idx]) >= 0.5).astype(int)
        scores.append(accuracy_score(y[te_idx], preds))
        
    return name, np.mean(scores)

def run_sensitivity_analysis():
    print("\n--- [Feature Sensitivity Scrutiny: LOO & L2O] ---")
    X, y, features = fetch_data()
    n_feats = len(features)
    
    tasks = []
    
    # 0. Baseline (All features)
    tasks.append((list(range(n_feats)), X, y, "BASELINE"))
    
    # 1. LOO (Leave-One-Out)
    for i in range(n_feats):
        subset = [j for j in range(n_feats) if j != i]
        tasks.append((subset, X, y, f"LOO: -{features[i]}"))
        
    # 2. L2O (Leave-Two-Out)
    for i, j in itertools.combinations(range(n_feats), 2):
        subset = [k for k in range(n_feats) if k != i and k != j]
        tasks.append((subset, X, y, f"L2O: -{features[i]}, -{features[j]}"))
        
    print(f"Total subsets to evaluate: {len(tasks)}")
    print(f"Parallelizing across {cpu_count()} cores...")
    
    with Pool(processes=cpu_count()) as pool:
        results = pool.map(evaluate_subset, tasks)
        
    # Process results
    results_dict = dict(results)
    baseline = results_dict["BASELINE"]
    
    print(f"\nBaseline Accuracy (All Features): {baseline:.2%}")
    
    print("\n--- Results: Potentially Useless Features (Improvement when removed) ---")
    improvements = sorted([(k, v) for k, v in results_dict.items() if v >= baseline], key=lambda x: x[1], reverse=True)
    for name, acc in improvements[:10]:
        print(f"{name:<50}: {acc:.2%} (Δ: {acc - baseline:+.2%})")

    print("\n--- Results: Essential Features (High degradation when removed) ---")
    degradations = sorted([(k, v) for k, v in results_dict.items() if v < baseline], key=lambda x: x[1])
    for name, acc in degradations[:10]:
        print(f"{name:<50}: {acc:.2%} (Δ: {acc - baseline:+.2%})")

    # Save to artefact
    out_path = "data/exports/feature_sensitivity.json"
    with open(out_path, "w") as f:
        json.dump(results_dict, f, indent=2)
    print(f"\nFull sensitivity report saved to {out_path}")

if __name__ == "__main__":
    run_sensitivity_analysis()
