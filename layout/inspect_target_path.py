import klayout.db as db
from pathlib import Path

gds = Path(__file__).resolve().parents[1] / "input" / "original" / "comparator_flat.gds"

layout = db.Layout()
layout.read(str(gds))

print("GDS:", gds)
print("DBU:", layout.dbu, "microns")
print("Top cells:", [c.name for c in layout.top_cells()])

cell = layout.cell("comparator")
if cell is None:
    raise RuntimeError("Comparator cell not found")

layer_index = layout.find_layer(69, 20)
if layer_index is None:
    raise RuntimeError("Layer 69/20 not found")

count = 0

for shape in cell.shapes(layer_index).each():
    if not shape.is_path():
        continue

    path = shape.path
    points = [
        (p.x * layout.dbu, p.y * layout.dbu)
        for p in path.each_point()
    ]

    count += 1

    print(f"\nPath {count}")
    print("  Width:", path.width * layout.dbu, "um")
    print("  Points:", points)
    print("  Begin extension:", path.bgn_ext * layout.dbu, "um")
    print("  End extension:", path.end_ext * layout.dbu, "um")

print("\nTotal paths on layer 69/20:", count)
