from pathlib import Path

# ==================================================
# PROJECT PATHS
# ==================================================

PROJECT_DIR = Path(__file__).resolve().parent

INPUT_DIR = PROJECT_DIR / "input"
ORIGINAL_GDS = INPUT_DIR / "original" / "comparator_flat.gds"

RESULTS_DIR = PROJECT_DIR / "results"
TRIALS_DIR = RESULTS_DIR / "trials"

# ==================================================
# LAYOUT CONFIGURATION
# ==================================================

# We have explicitly selected the FLATTENED layout.
LAYOUT_TYPE = "flattened"

# Top cell name inside the flattened GDS.
TOP_CELL = "comparator"

GDS_FILENAME = "comparator_flat.gds"

# ==================================================
# MAGIC CONFIGURATION
# ==================================================

MAGIC_EXECUTABLE = "magic"

MAGIC_RCFILE = Path(
    "/usr/local/share/pdk/sky130A/libs.tech/magic/sky130A.magicrc"
)

# ==================================================
# SKY130 CONFIGURATION
# ==================================================

PDK_ROOT = Path("/usr/local/share/pdk")
PDK = "sky130A"

NGSPICE_MODELS = Path(
    "/usr/local/share/pdk/sky130A/libs.tech/ngspice/corners/tt.spice"
)

# ==================================================
# SIMULATION CONFIGURATION
# ==================================================

NGSPICE_EXECUTABLE = "ngspice"

SUPPLY_VOLTAGE = 5.0
BIAS_VBP = 4.0
BIAS_VBN = 1.0

SIMULATION_STEP = "100p"
SIMULATION_DURATION = "160n"

INPUT_HIGH = 2.75
INPUT_LOW = 2.25
INPUT_THRESHOLD = 2.5

# ==================================================
# BASELINE
# ==================================================

BASELINE_WORST_DELAY_NS = 38.5944

# ==================================================
# WINDOWS KLAYOUT CONFIGURATION
# ==================================================

# Windows Python installation, accessible through WSL.
WINDOWS_PYTHON = Path(
    "/mnt/c/Users/Admin/AppData/Local/Programs/Python/Python313/python.exe"
)

# KLayout-based GDS flattening script.
FLATTEN_SCRIPT = PROJECT_DIR / "layout" / "flatten_layout.py"
