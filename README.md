# Analog Layout Optimization

An automated analog layout optimization workflow using Python, KLayout, Magic, ngspice, and Optuna.

## Project Overview

This project explores the optimization of analog layout geometry to improve circuit propagation delay.

The workflow starts from a fixed comparator layout. Optuna proposes a new routing-path width, KLayout generates a separate candidate layout, Magic extracts parasitic effects, and ngspice simulates the resulting circuit.

The measured propagation delays are returned to Optuna to guide subsequent iterations.

## Workflow

1. Load the fixed starting GDS layout.
2. Generate a candidate layout with a modified routing-path width using KLayout.
3. Run Magic parasitic extraction (PEX).
4. Generate an extracted SPICE netlist.
5. Simulate the circuit using ngspice.
6. Measure `tPLH` and `tPHL`.
7. Calculate the worst-case propagation delay.
8. Return the objective value to Optuna.
9. Repeat until the requested number of trials is completed.

## Optimization Objective

Minimize:

`worst_delay = max(tPLH, tPHL)`

The routing-path width is the optimization parameter.

## Technologies

- Python
- KLayout
- Magic VLSI
- ngspice
- Optuna
- SQLite
- Windows and WSL2 Ubuntu

## Project Structure

```text
comparator_optimization/
├── config.py
├── RUN_OPTIMIZATION.bat
├── layout/
│   ├── flatten_layout.py
│   ├── inspect_target_path.py
│   └── layout_editor.py
├── extraction/
│   └── pex_runner.py
├── simulation/
│   ├── testbench.spice
│   ├── simulation_runner.py
│   └── delay_measurement.py
└── optimization/
    ├── objective.py
    ├── optimizer.py
    └── wsl_evaluate.py
```

## Execution

The optimization is launched from Windows using:

`RUN_OPTIMIZATION.bat`

The launcher runs Optuna through Windows Python and invokes the evaluation pipeline in WSL.

## Important Notes

- Every candidate is generated from the same fixed starting layout.
- The original starting GDS is never modified.
- Each optimization trial has an independent output directory.
- Generated trial results and the Optuna database are stored locally and are not included in the source repository.
- The Sky130 PDK and its models must be installed separately.
- A valid license and permission to use all design files are required.

## Current Status

The automated Windows–WSL workflow has been integrated and successfully tested. Further experiments are needed to establish the effect of routing-path width on extracted parasitics and propagation delay.

<img width="1536" height="1024" alt="Analog Layout Optimization Flow" src="https://github.com/user-attachments/assets/5494acb6-c43e-40cf-848e-203850b1c85e" />
