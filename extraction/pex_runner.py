import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from config import (
    MAGIC_EXECUTABLE,
    MAGIC_RCFILE,
    TOP_CELL,
    GDS_FILENAME,
    WINDOWS_PYTHON,
    FLATTEN_SCRIPT,
)


def create_trial_directories(trial_dir):
    trial_dir = Path(trial_dir)

    layout_dir = trial_dir / "layout"
    extraction_dir = trial_dir / "extraction"

    layout_dir.mkdir(parents=True, exist_ok=True)
    extraction_dir.mkdir(parents=True, exist_ok=True)

    return layout_dir, extraction_dir


def to_windows_path(path):
    """Convert a WSL path into a Windows path."""
    result = subprocess.run(
        ["wslpath", "-w", str(Path(path).resolve())],
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.strip()


def flatten_candidate(candidate_gds, flattened_gds):
    """Run KLayout on Windows Python to flatten the candidate GDS."""

    if not WINDOWS_PYTHON.is_file():
        raise FileNotFoundError(
            f"Windows Python not found: {WINDOWS_PYTHON}"
        )

    if not FLATTEN_SCRIPT.is_file():
        raise FileNotFoundError(
            f"Flattening script not found: {FLATTEN_SCRIPT}"
        )

    flattened_gds = Path(flattened_gds)

    # Remove an old result to prevent accidentally using stale output.
    if flattened_gds.exists():
        flattened_gds.unlink()

    command = [
        str(WINDOWS_PYTHON),
        to_windows_path(FLATTEN_SCRIPT),
        to_windows_path(candidate_gds),
        to_windows_path(flattened_gds),
        "--top-cell",
        TOP_CELL,
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        timeout=300,
    )

    print("===== KLAYOUT FLATTENING =====")
    print(result.stdout)

    if result.stderr:
        print(result.stderr)

    if result.returncode != 0:
        raise RuntimeError("KLayout flattening failed.")

    if not flattened_gds.is_file() or flattened_gds.stat().st_size == 0:
        raise RuntimeError("Flattened GDS is missing or empty.")

    print(f"Verified flattened GDS: {flattened_gds}")

    return flattened_gds


def generate_magic_script():
    return f"""
gds read {{../layout/{GDS_FILENAME}}}
load {TOP_CELL}

puts "===== FLATTENED LAYOUT RC EXTRACTION ====="

select top cell
extract do unique
extract do resistance
extresist threshold 0
extresist mindelay 0
extract all

puts "===== RC EXTRACTION COMPLETED ====="

ext2spice lvs
ext2spice cthresh 0.1
ext2spice extresist on
ext2spice

puts "===== SPICE NETLIST GENERATION COMPLETED ====="

quit -noprompt
"""


def run_pex(gds_path, trial_dir):


    gds_path = Path(gds_path).resolve()
    trial_dir = Path(trial_dir).resolve()

    if not gds_path.is_file():
        raise FileNotFoundError(f"Candidate GDS not found: {gds_path}")

    if not MAGIC_RCFILE.is_file():
        raise FileNotFoundError(f"Magic RC file not found: {MAGIC_RCFILE}")

    # Prepare trial directories.
    layout_dir, extraction_dir = create_trial_directories(trial_dir)

    # Preserve the unflattened candidate separately.
    candidate_gds = (layout_dir / "candidate.gds").resolve()

    if gds_path != candidate_gds:
        shutil.copy2(gds_path, candidate_gds)
    else:
        print("Candidate is already in the trial directory; skipping copy.")

    # Mandatory flattening stage.
    flattened_gds = layout_dir / GDS_FILENAME
    flatten_candidate(candidate_gds, flattened_gds)

    # Magic receives ONLY the flattened GDS.
    magic_script = generate_magic_script()

    script_path = extraction_dir / "extract_rcx.tcl"
    script_path.write_text(magic_script)

    log_path = extraction_dir / "magic.log"

    # Remove previous extraction outputs to prevent stale results.
    for filename in (
        f"{TOP_CELL}.spice",
        f"{TOP_CELL}.ext",
        f"{TOP_CELL}.res.ext",
    ):
        old_file = extraction_dir / filename
        if old_file.exists():
            old_file.unlink()

    result = subprocess.run(
        [
            MAGIC_EXECUTABLE,
            "-dnull",
            "-noconsole",
            "-rcfile",
            str(MAGIC_RCFILE),
        ],
        input=magic_script,
        text=True,
        capture_output=True,
        cwd=extraction_dir,
        timeout=300,
    )

    log_path.write_text(result.stdout + "\n" + result.stderr)

    if result.returncode != 0:
        raise RuntimeError(
            f"Magic failed. Check its log: {log_path}"
        )

    netlist_path = extraction_dir / f"{TOP_CELL}.spice"
    ext_path = extraction_dir / f"{TOP_CELL}.ext"
    res_path = extraction_dir / f"{TOP_CELL}.res.ext"

    for output_file in (netlist_path, ext_path, res_path):
        if not output_file.is_file() or output_file.stat().st_size == 0:
            raise RuntimeError(
                f"Missing or empty Magic output: {output_file}"
            )

    netlist = netlist_path.read_text(errors="replace")
    expected_header = f".subckt {TOP_CELL} "

    if expected_header.lower() not in netlist.lower():
        raise RuntimeError(
            f"Expected subcircuit '{TOP_CELL}' not found."
        )

    print("Magic RC extraction completed successfully.")
    print(f"Flattened input: {flattened_gds}")
    print(f"SPICE netlist: {netlist_path}")

    return netlist_path
