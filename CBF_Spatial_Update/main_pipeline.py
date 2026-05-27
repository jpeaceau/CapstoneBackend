import subprocess
import sys

scripts = [
    "generate_concordance.py",   
    "process_spatial.py",         
    "calculate_effect_ranges.py", 
    "build_duckdb.py"              
]

print("Starting Pipeline")
for script in scripts:
    print(f"\n--- Running {script} ---")
    result = subprocess.run([sys.executable, script])
    if result.returncode != 0:
        print(f"Error: Pipeline failed at {script}. Stopping execution.")
        sys.exit(1)

print("\nPipeline complete")