"""
check_reproducibility.py - proves the dataset is reproducible.

Runs generate_data.py twice and compares the SHA-256 checksum of the CSV.
Run from the repo root:  python scripts/check_reproducibility.py
"""
import hashlib
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSV = ROOT / "data" / "urbannest_listings_raw.csv"


def run_and_hash():
    subprocess.run([sys.executable, str(ROOT / "scripts" / "generate_data.py")],
                   check=True, stdout=subprocess.DEVNULL)
    return hashlib.sha256(CSV.read_bytes()).hexdigest()


first, second = run_and_hash(), run_and_hash()
rows = sum(1 for _ in CSV.open()) - 1
print(f"Run 1 checksum: {first[:16]}...")
print(f"Run 2 checksum: {second[:16]}...")
print(f"Rows: {rows}")
assert first == second, "FAIL: outputs differ"
assert rows == 2000, "FAIL: expected 2000 rows"
print("PASS: identical output, 2000 rows, seed 42")
