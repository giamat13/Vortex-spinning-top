"""Build the current version's seed into a watertight mesh and P1S-ready 3MF.

Run from the repository root:
    python finalize_seed.py

This deliberately builds the current seed directly, without requiring an evo_*.json state.
"""
import json
import design

g = json.load(open(f"seed_{design.VERSION}.json", encoding="utf-8"))
prefix = f"vortex_{design.VERSION}"
threemf = f"Vortex_{design.VERSION}.3mf"

d = design.finalize(g, design.NAME, prefix, threemf)
printed = design.as_printed(d)
printed.update(
    name=f"{design.NAME} — as-printed P1S estimate",
    mesh=f"{prefix}_mesh.bin",
)
json.dump(
    printed,
    open(f"{prefix}_printed_estimate_props.json", "w", encoding="utf-8"),
    indent=1,
)
print(f"Built {threemf}: {d['t']:.1f} s ideal CAD spin-down estimate")
