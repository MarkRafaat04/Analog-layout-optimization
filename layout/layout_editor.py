from pathlib import Path
import argparse
import klayout.db as pya


TOP_CELL = "comparator"
TARGET_LAYER = 69
TARGET_DATATYPE = 20

TARGET_START_UM = (43.425, -2.075)
TARGET_END_UM = (44.830, -2.075)

EXPECTED_SOURCE_WIDTH_UM = 1.0
TOLERANCE_DBU = 1


def points_match(path, dbu):
    points = list(path.each_point())

    if len(points) != 2:
        return False

    start = tuple(round(v / dbu) for v in TARGET_START_UM)
    end = tuple(round(v / dbu) for v in TARGET_END_UM)

    actual_start = (points[0].x, points[0].y)
    actual_end = (points[-1].x, points[-1].y)

    def close(a, b):
        return (
            abs(a[0] - b[0]) <= TOLERANCE_DBU
            and abs(a[1] - b[1]) <= TOLERANCE_DBU
        )

    return (
        close(actual_start, start) and close(actual_end, end)
    ) or (
        close(actual_start, end) and close(actual_end, start)
    )


def create_candidate_gds(source_gds, output_gds, new_width_um):
    source_gds = Path(source_gds)
    output_gds = Path(output_gds)

    if not source_gds.is_file():
        raise FileNotFoundError(f"Source GDS not found: {source_gds}")

    if new_width_um <= 0:
        raise ValueError("New width must be greater than zero.")

    layout = pya.Layout()
    layout.read(str(source_gds))

    dbu = layout.dbu
    top = layout.cell(TOP_CELL)

    if top is None:
        raise RuntimeError(f"Cell '{TOP_CELL}' not found.")

    layer_index = layout.layer(
        pya.LayerInfo(TARGET_LAYER, TARGET_DATATYPE)
    )

    matches = [
        shape
        for shape in top.shapes(layer_index).each()
        if shape.is_path() and points_match(shape.path, dbu)
    ]

    if len(matches) != 1:
        raise RuntimeError(
            f"Expected one matching path, found {len(matches)}. "
            "Candidate was not created."
        )

    old_shape = matches[0]
    old_path = old_shape.path
    old_width_um = old_path.width * dbu

    if abs(old_width_um - EXPECTED_SOURCE_WIDTH_UM) > dbu:
        raise RuntimeError(
            f"Unexpected source width: {old_width_um:.6f} um. "
            f"Expected {EXPECTED_SOURCE_WIDTH_UM:.3f} um."
        )

    new_width_dbu = round(new_width_um / dbu)

    if new_width_dbu <= 0:
        raise ValueError("Requested width is below the GDS resolution.")

    new_path = pya.Path(
        list(old_path.each_point()),
        new_width_dbu,
        old_path.bgn_ext,
        old_path.end_ext,
    )

    old_shape.delete()
    top.shapes(layer_index).insert(new_path)

    output_gds.parent.mkdir(parents=True, exist_ok=True)
    layout.write(str(output_gds))

    # Reopen the saved GDS to verify the actual output.
    check_layout = pya.Layout()
    check_layout.read(str(output_gds))

    check_top = check_layout.cell(TOP_CELL)
    check_layer = check_layout.layer(
        pya.LayerInfo(TARGET_LAYER, TARGET_DATATYPE)
    )

    verified = [
        shape
        for shape in check_top.shapes(check_layer).each()
        if shape.is_path() and points_match(shape.path, check_layout.dbu)
    ]

    if len(verified) != 1:
        raise RuntimeError("Saved candidate failed path verification.")

    actual_width_um = verified[0].path.width * check_layout.dbu

    if abs(actual_width_um - new_width_um) > check_layout.dbu:
        raise RuntimeError(
            f"Width verification failed: requested {new_width_um}, "
            f"saved {actual_width_um} um."
        )

    print("===== CANDIDATE GDS CREATED =====")
    print(f"Source:          {source_gds}")
    print(f"Candidate:       {output_gds}")
    print(f"Source width:    {old_width_um:.3f} um")
    print(f"Candidate width: {actual_width_um:.3f} um")
    print("Source GDS was not modified.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source_gds")
    parser.add_argument("output_gds")
    parser.add_argument("new_width_um", type=float)
    args = parser.parse_args()

    create_candidate_gds(
        args.source_gds,
        args.output_gds,
        args.new_width_um,
    )
