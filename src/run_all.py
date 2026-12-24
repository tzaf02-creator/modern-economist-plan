import subprocess
import sys

PIPELINES = [
    "src/ecb_pipeline.py",
    "src/eurostat_pipeline.py",
    "src/fred_pipeline.py",
    "src/gold_pipeline.py",
]


def run_all() -> None:
    """Εκτελεί διαδοχικά όλα τα pipelines (Bronze -> Silver -> Gold)."""
    for script in PIPELINES:
        print(f"\n{'=' * 50}")
        print(f"[Orchestrator] Εκτέλεση: {script}")
        print(f"{'=' * 50}")
        subprocess.run([sys.executable, script], check=True)

    print(f"\n{'=' * 50}")
    print("[Orchestrator] Όλα τα pipelines ολοκληρώθηκαν επιτυχώς!")
    print(f"{'=' * 50}")


if __name__ == "__main__":
    run_all()
