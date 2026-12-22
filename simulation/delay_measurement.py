import math
import re
from pathlib import Path


def extract_measurement(log_text, measurement_name):
    pattern = (
        rf"^\s*{re.escape(measurement_name)}\s*=\s*"
        rf"([-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?)"
    )

    match = re.search(pattern, log_text, flags=re.IGNORECASE | re.MULTILINE)

    if match is None:
        raise RuntimeError(
            f"Measurement '{measurement_name}' was not found "
            "in the ngspice log."
        )

    value_seconds = float(match.group(1))

    if not math.isfinite(value_seconds) or value_seconds <= 0:
        raise RuntimeError(
            f"Invalid value for {measurement_name}: {value_seconds}"
        )

    return value_seconds * 1e9


def measure_delays(log_path):
    log_path = Path(log_path)

    if not log_path.is_file():
        raise FileNotFoundError(f"ngspice log not found: {log_path}")

    log_text = log_path.read_text(errors="replace")

    t_plh_ns = extract_measurement(log_text, "tPLH")
    t_phl_ns = extract_measurement(log_text, "tPHL")

    worst_delay_ns = max(t_plh_ns, t_phl_ns)

    results = {
        "tPLH_ns": t_plh_ns,
        "tPHL_ns": t_phl_ns,
        "worst_delay_ns": worst_delay_ns,
    }

    print("===== DELAY MEASUREMENTS =====")
    print(f"tPLH:        {t_plh_ns:.6f} ns")
    print(f"tPHL:        {t_phl_ns:.6f} ns")
    print(f"Worst delay: {worst_delay_ns:.6f} ns")

    return results
