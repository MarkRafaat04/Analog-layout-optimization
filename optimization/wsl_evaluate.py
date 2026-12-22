import contextlib
import json
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_DIR))

from optimization.objective import evaluate_candidate


def main():
    if len(sys.argv) != 3:
        raise ValueError(
            "Usage: wsl_evaluate.py TRIAL_NUMBER WIDTH_UM"
        )

    trial_number = int(sys.argv[1])
    width_um = float(sys.argv[2])

    # Keep evaluation logs separate from the JSON result.
    with contextlib.redirect_stdout(sys.stderr):
        result = evaluate_candidate(trial_number, width_um)

    print(json.dumps(result))


if __name__ == "__main__":
    main()
