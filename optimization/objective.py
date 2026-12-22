import json
import subprocess
import sys
from pathlib import Path

# Make the project root available for imports.
PROJECT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_DIR))

from config import (
    ORIGINAL_GDS,
    TRIALS_DIR,
    WINDOWS_PYTHON,
)

from extraction.pex_runner import run_pex, to_windows_path
from simulation.simulation_runner import run_simulation
from simulation.delay_measurement import measure_delays


MIN_WIDTH_UM = 0.5
MAX_WIDTH_UM = 1.5


def evaluate_candidate(trial_number, width_um):

    # --------------------------------------------------
    # 1. Validate inputs and fixed starting layout.
    # --------------------------------------------------

    if not isinstance(trial_number, int) or trial_number < 1:
        raise ValueError("trial_number must be a positive integer.")

    width_um = float(width_um)

    if not MIN_WIDTH_UM <= width_um <= MAX_WIDTH_UM:
        raise ValueError(
            f"Width must be between {MIN_WIDTH_UM} and "
            f"{MAX_WIDTH_UM} um."
        )

    if not ORIGINAL_GDS.is_file():
        raise FileNotFoundError(
            f"Fixed starting GDS not found: {ORIGINAL_GDS}"
        )

    if not WINDOWS_PYTHON.is_file():
        raise FileNotFoundError(
            f"Windows Python not found: {WINDOWS_PYTHON}"
        )

    # --------------------------------------------------
    # 2. Create a new, isolated trial directory.
    # --------------------------------------------------

    trial_dir = TRIALS_DIR / f"trial_{trial_number:03d}"

    if trial_dir.exists():
        raise FileExistsError(
            f"{trial_dir} already exists. "
            "Existing trial data will not be overwritten."
        )

    layout_dir = trial_dir / "layout"
    layout_dir.mkdir(parents=True)

    candidate_gds = layout_dir / "candidate.gds"

    print("\n========== NEW OPTIMIZATION TRIAL ==========")
    print(f"Trial number: {trial_number}")
    print(f"Requested width: {width_um:.6f} um")
    print(f"Fixed source GDS: {ORIGINAL_GDS}")
    print(f"Trial directory: {trial_dir}")

    # --------------------------------------------------
    # 3. Generate candidate GDS using Windows KLayout.
    # --------------------------------------------------

    layout_editor = PROJECT_DIR / "layout" / "layout_editor.py"

    command = [
        str(WINDOWS_PYTHON),
        to_windows_path(layout_editor),
        to_windows_path(ORIGINAL_GDS),
        to_windows_path(candidate_gds),
        str(width_um),
    ]

    print("\n========== CANDIDATE GENERATION ==========")

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        timeout=300,
    )

    if result.stdout:
        print(result.stdout)

    if result.stderr:
        print(result.stderr)

    if result.returncode != 0:
        raise RuntimeError("KLayout candidate generation failed.")

    if not candidate_gds.is_file() or candidate_gds.stat().st_size == 0:
        raise RuntimeError("Candidate GDS is missing or empty.")

    # --------------------------------------------------
    # 4. Run Magic parasitic extraction.
    # --------------------------------------------------

    print("\n========== MAGIC PEX ==========")

    netlist_path = run_pex(
        gds_path=candidate_gds,
        trial_dir=trial_dir,
    )

    # --------------------------------------------------
    # 5. Run ngspice simulation.
    # --------------------------------------------------

    print("\n========== NGSPICE SIMULATION ==========")

    log_path = run_simulation(
        netlist_path=netlist_path,
        trial_dir=trial_dir,
    )

    # --------------------------------------------------
    # 6. Extract propagation delays.
    # --------------------------------------------------

    print("\n========== DELAY MEASUREMENT ==========")

    measurements = measure_delays(log_path)

    # --------------------------------------------------
    # 7. Save successful trial results.
    # --------------------------------------------------

    trial_result = {
        "trial_number": trial_number,
        "width_um": width_um,
        **measurements,
        "candidate_gds": str(candidate_gds),
        "extracted_netlist": str(netlist_path),
        "ngspice_log": str(log_path),
    }

    result_path = trial_dir / "result.json"

    result_path.write_text(
        json.dumps(trial_result, indent=4)
    )

    print("\n========== TRIAL COMPLETED ==========")
    print(f"Trial: {trial_number}")
    print(f"Width: {width_um:.6f} um")
    print(f"Worst delay: {measurements['worst_delay_ns']:.6f} ns")
    print(f"Saved result: {result_path}")

    return trial_result
