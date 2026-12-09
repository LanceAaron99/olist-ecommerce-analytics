"""Run the full pipeline in order:  python run_all.py"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STEPS = [
    "scripts/download_data.py",
    "src/clean.py",
    "src/run_sql.py",
    "src/stats_tests.py",
    "src/charts.py",
    "src/build_excel.py",
    "src/export_powerbi.py",
]

for step in STEPS:
    print(f"\n>>> {step}")
    result = subprocess.run([sys.executable, str(ROOT / step)], cwd=ROOT)
    if result.returncode != 0:
        sys.exit(f"Stopped: {step} failed.")
print("\nDone. See reports/, excel/ and powerbi/.")
