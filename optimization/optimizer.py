import json
import subprocess
import sys
from pathlib import Path
import shutil

import optuna


PROJECT_DIR = Path(__file__).resolve().parents[1]
OPTIMIZATION_DIR = PROJECT_DIR / "optimization"

WSL_EVALUATOR = OPTIMIZATION_DIR / "wsl_evaluate.py"
WSL_DISTRO = "Ubuntu-D"

DB_PATH = OPTIMIZATION_DIR / "optuna_study.db"
STUDY_NAME = "comparator_delay_optimization"

MIN_WIDTH_UM = 0.5
MAX_WIDTH_UM = 1.5

FIRST_PIPELINE_TRIAL = 3
EVALUATION_TIMEOUT = 3600

def save_best_solution(study):
    best_trial = study.best_trial

    pipeline_trial_number = (
        best_trial.number + FIRST_PIPELINE_TRIAL
    )

    trial_dir = (
        PROJECT_DIR / "results" / "trials"
        / f"trial_{pipeline_trial_number:03d}"
    )

    candidate_gds = trial_dir / "layout" / "candidate.gds"

    best_dir = PROJECT_DIR / "results" / "best_solution"
    best_dir.mkdir(parents=True, exist_ok=True)

    shutil.copy2(
        candidate_gds,
        best_dir / "best_candidate.gds"
    )

    result = {
        "optuna_trial": best_trial.number,
        "pipeline_trial": pipeline_trial_number,
        "best_width_um": best_trial.params["width_um"],
        "best_worst_delay_ns": best_trial.value,
        "tPLH_ns": best_trial.user_attrs.get("tPLH_ns"),
        "tPHL_ns": best_trial.user_attrs.get("tPHL_ns"),
    }

    (best_dir / "best_result.json").write_text(
        json.dumps(result, indent=4)
    )

    print(f"Best width: {result['best_width_um']:.6f} um")
    print(f"Best delay: {result['best_worst_delay_ns']:.6f} ns")
    print(f"Best GDS: {best_dir / 'best_candidate.gds'}")
def windows_to_wsl_path(path):
    result = subprocess.run(
        [
            "wsl.exe",
            "-d", WSL_DISTRO,
            "--",
            "wslpath", "-u", str(path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )

    return result.stdout.strip()


def evaluate_in_wsl(trial_number, width_um):

    evaluator_path = windows_to_wsl_path(WSL_EVALUATOR)

    command = [
        "wsl.exe",
        "-d", WSL_DISTRO,
        "--",
        "python3",
        evaluator_path,
        str(trial_number),
        str(width_um),
    ]

    print("\n========== CALLING WSL EVALUATOR ==========")
    print(f"Pipeline trial: {trial_number}")
    print(f"Requested width: {width_um:.6f} um")

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        timeout=EVALUATION_TIMEOUT,
    )

    if result.stderr:
        print(result.stderr, file=sys.stderr)

    if result.returncode != 0:
        raise RuntimeError(
            "WSL evaluation failed.\n"
            f"Exit code: {result.returncode}\n"
            f"Output: {result.stdout}\n"
            f"Errors: {result.stderr}"
        )

    try:
        measurements = json.loads(result.stdout.strip())
    except json.JSONDecodeError as error:
        raise RuntimeError(
            f"Could not parse WSL evaluation result: {result.stdout}"
        ) from error

    actual_width = float(measurements["width_um"])

    if abs(actual_width - width_um) > 1e-9:
        raise RuntimeError(
            f"Width mismatch: requested {width_um}, "
            f"reported {actual_width}."
        )

    return measurements


def objective(trial):

    width_um = trial.suggest_float(
        "width_um",
        MIN_WIDTH_UM,
        MAX_WIDTH_UM,
    )

    # Optuna trial 0 maps to pipeline trial_003.
    pipeline_trial_number = (
        trial.number + FIRST_PIPELINE_TRIAL
    )

    measurements = evaluate_in_wsl(
        pipeline_trial_number,
        width_um,
    )

    t_plh = float(measurements["tPLH_ns"])
    t_phl = float(measurements["tPHL_ns"])
    worst_delay = float(measurements["worst_delay_ns"])

    trial.set_user_attr("pipeline_trial_number", pipeline_trial_number)
    trial.set_user_attr("tPLH_ns", t_plh)
    trial.set_user_attr("tPHL_ns", t_phl)

    print("\n========== OPTUNA RESULT ==========")
    print(f"Optuna trial: {trial.number}")
    print(f"Pipeline trial: {pipeline_trial_number}")
    print(f"Width: {width_um:.6f} um")
    print(f"tPLH: {t_plh:.6f} ns")
    print(f"tPHL: {t_phl:.6f} ns")
    print(f"Worst delay: {worst_delay:.6f} ns")

    return worst_delay


def main():

    n_trials = int(sys.argv[1]) if len(sys.argv) > 1 else 1

    if n_trials < 1:
        raise ValueError("Number of trials must be positive.")

    if not WSL_EVALUATOR.is_file():
        raise FileNotFoundError(WSL_EVALUATOR)

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    storage_url = f"sqlite:///{DB_PATH.as_posix()}"

    study = optuna.create_study(
        study_name=STUDY_NAME,
        storage=storage_url,
        direction="minimize",
        sampler=optuna.samplers.TPESampler(seed=20261222),
        load_if_exists=True,
    )

    print("========== OPTUNA OPTIMIZATION ==========")
    print(f"Study: {STUDY_NAME}")
    print(f"Database: {DB_PATH}")
    print(f"New trials requested: {n_trials}")

    study.optimize(
        objective,
        n_trials=n_trials,
    )
    save_best_solution(study)
    # print("\n========== OPTIMIZATION RESULTS ==========")

    # best_trial = study.best_trial

    # print(f"Best trial number: {best_trial.number}")
    # print(f"Best width: {best_trial.params['width_um']:.6f} um")
    # print(f"Best worst-case delay: {best_trial.value:.6f} ns")

    # print("==========================================")

    print("\n========== BEST RESULT ==========")

    if study.best_trial is not None:
        print(f"Best Optuna trial: {study.best_trial.number}")
        print(f"Best width: {study.best_params['width_um']:.6f} um")
        print(f"Best worst delay: {study.best_value:.6f} ns")
        print(f"Database: {DB_PATH}")


if __name__ == "__main__":
    main()
