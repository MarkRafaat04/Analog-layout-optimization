import argparse
from pathlib import Path
import klayout.db as kdb


def flatten_gds(input_gds, output_gds, top_cell_name):
    input_gds = Path(input_gds)
    output_gds = Path(output_gds)

    if not input_gds.is_file():
        raise FileNotFoundError(f"Input GDS not found: {input_gds}")

    output_gds.parent.mkdir(parents=True, exist_ok=True)

    # Read the candidate layout.
    layout = kdb.Layout()
    layout.read(str(input_gds))

    # Find the design's top cell.
    top = layout.cell(top_cell_name)
    if top is None:
        raise RuntimeError(
            f"Top cell '{top_cell_name}' not found in {input_gds}"
        )

    print(f"Input GDS: {input_gds}")
    print(f"Top cell: {top.name}")

    # Flatten all hierarchy below the top cell.
    top.flatten(-1, True)

    # Confirm there are no remaining instances in the top cell.
    remaining_instances = sum(1 for _ in top.each_inst())
    if remaining_instances != 0:
        raise RuntimeError(
            f"Flattening incomplete: {remaining_instances} instances remain"
        )

    # Save the flattened layout.
    layout.write(str(output_gds))

    if not output_gds.is_file() or output_gds.stat().st_size == 0:
        raise RuntimeError("Flattened GDS was not written successfully")

    # Reopen the output and verify it.
    check_layout = kdb.Layout()
    check_layout.read(str(output_gds))

    check_top = check_layout.cell(top_cell_name)
    if check_top is None:
        raise RuntimeError("Top cell missing from flattened output")

    check_instances = sum(1 for _ in check_top.each_inst())
    if check_instances != 0:
        raise RuntimeError(
            f"Output verification failed: {check_instances} instances remain"
        )

    print("Flattening completed successfully.")
    print(f"Output GDS: {output_gds}")
    print(f"Output size: {output_gds.stat().st_size} bytes")
    print(f"Remaining top-cell instances: {check_instances}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Flatten a GDS layout using KLayout."
    )
    parser.add_argument("input_gds")
    parser.add_argument("output_gds")
    parser.add_argument("--top-cell", default="comparator")

    args = parser.parse_args()

    flatten_gds(
        args.input_gds,
        args.output_gds,
        args.top_cell,
    )
