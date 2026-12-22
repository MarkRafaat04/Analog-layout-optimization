import subprocess
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from config import (
    NGSPICE_EXECUTABLE,
    NGSPICE_MODELS,
    SUPPLY_VOLTAGE,
    BIAS_VBP,
    BIAS_VBN,
    SIMULATION_STEP,
    SIMULATION_DURATION,
    INPUT_HIGH,
    INPUT_LOW,
    INPUT_THRESHOLD,
)


def generate_testbench(netlist_path, simulation_dir):
    netlist_path = Path(netlist_path).resolve()
    simulation_dir = Path(simulation_dir).resolve()

    if not netlist_path.is_file():
        raise FileNotFoundError(f"Extracted netlist not found: {netlist_path}")

    if not NGSPICE_MODELS.is_file():
        raise FileNotFoundError(f"Sky130 TT models not found: {NGSPICE_MODELS}")

    testbench_path = simulation_dir / "testbench.spice"
    waveform_path = simulation_dir / "comparator_transient.dat"

    # The input starts HIGH, falls at 41 ns, then rises at 101 ns.
    # These are the same transitions used by the previously tested bench.
    input_pwl = (
        f"PWL(0 {INPUT_HIGH} "
        f"40n {INPUT_HIGH} "
        f"41n {INPUT_LOW} "
        f"100n {INPUT_LOW} "
        f"101n {INPUT_HIGH} "
        f"160n {INPUT_HIGH})"
    )

    testbench = f"""
* Automatically generated comparator testbench
* Generated for one optimization trial.

.param mc_mm_switch=0

.include "{NGSPICE_MODELS}"
.include "{netlist_path}"

V_SUPPLY vdd 0 DC {SUPPLY_VOLTAGE}
V_INP inp 0 {input_pwl}
V_INM inm 0 PWL(0 {INPUT_LOW} 40n {INPUT_LOW} 41n {INPUT_HIGH} 100n {INPUT_HIGH} 101n {INPUT_LOW} 160n {INPUT_LOW})
V_BPP vbp 0 DC {BIAS_VBP}
V_BNN vbn 0 DC {BIAS_VBN}

* Comparator extracted subcircuit pin order:
* VOUT VINM VINP VBP VBN VSS VDD
XCOMP out inm inp vbp vbn 0 vdd comparator

.control
set noaskquit
set wr_singlescale
set wr_vecnames

tran {SIMULATION_STEP} {SIMULATION_DURATION}

* Input transition reference times.
meas tran t_in_rise WHEN v(inp)={INPUT_THRESHOLD} RISE=1
meas tran t_in_fall WHEN v(inp)={INPUT_THRESHOLD} FALL=1

* Output transition times.
meas tran t_out_rise WHEN v(out)={INPUT_THRESHOLD} RISE=1
meas tran t_out_fall WHEN v(out)={INPUT_THRESHOLD} FALL=1

* Propagation delays, paired with the corresponding input edges.
meas tran tPLH TRIG v(inp) VAL={INPUT_THRESHOLD} RISE=1 TARG v(out) VAL={INPUT_THRESHOLD} RISE=1
meas tran tPHL TRIG v(inp) VAL={INPUT_THRESHOLD} FALL=1 TARG v(out) VAL={INPUT_THRESHOLD} FALL=1

meas tran vout_min MIN v(out)
meas tran vout_max MAX v(out)

wrdata "comparator_transient.dat" v(inp) v(inm) v(out)

print vout_min
print vout_max
.endc

.end
"""

    simulation_dir.mkdir(parents=True, exist_ok=True)
    testbench_path.write_text(testbench)

    return testbench_path, waveform_path


def run_simulation(netlist_path, trial_dir):
    trial_dir = Path(trial_dir).resolve()
    simulation_dir = trial_dir / "simulation"
    simulation_dir.mkdir(parents=True, exist_ok=True)

    testbench_path, waveform_path = generate_testbench(
        netlist_path,
        simulation_dir,
    )

    log_path = simulation_dir / "ngspice.log"

    # Remove old outputs so that a failed run cannot reuse stale data.
    for old_file in (log_path, waveform_path):
        if old_file.exists():
            old_file.unlink()

    command = [
        NGSPICE_EXECUTABLE,
        "-b",
        "-o",
        str(log_path),
        str(testbench_path),
    ]

    print("===== STARTING NGSPICE SIMULATION =====")
    print(f"Netlist:    {netlist_path}")
    print(f"Testbench:  {testbench_path}")
    print(f"Working dir: {simulation_dir}")

    result = subprocess.run(
        command,
        cwd=simulation_dir,
        capture_output=True,
        text=True,
        timeout=300,
    )

    if result.stdout:
        print(result.stdout)

    if result.stderr:
        print(result.stderr)

    if not log_path.is_file():
        raise RuntimeError("ngspice did not create its log file.")

    if result.returncode != 0:
        raise RuntimeError(
            f"ngspice failed with exit code {result.returncode}. "
            f"Check: {log_path}"
        )

    print("===== NGSPICE SIMULATION COMPLETED =====")
    print(f"Log:      {log_path}")

    if waveform_path.is_file() and waveform_path.stat().st_size > 0:
        print(f"Waveform: {waveform_path}")
    else:
        print("WARNING: Waveform was not found in the trial directory.")
        print("Delay measurements can still be extracted from the log.")

    return log_path


if __name__ == "__main__":
    print(
        "This module is intended to be called by the optimization pipeline. "
        "It needs an extracted netlist and a trial directory."
    )
