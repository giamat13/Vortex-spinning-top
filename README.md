# Vortex

A 3D-printable spinning top designed for one goal: to keep spinning as long as possible without falling.
It is printed in PLA only (no metal parts), spun by hand, and the shape is optimised with physics.

Current candidate: **pre1-V1**. See [Versions](#versions).

![Vortex pre1-V1 in the live simulation viewer](docs/vortex_pre1-V1.jpg)

| | Vortex pre1-V1 | Earlier classic-style top |
|---|---|---|
| Simulated spin time (finger launch, wooden table) | **188.6 s** | 123.3 s |
| Diameter × height | 62.9 × 30.5 mm | 57 × 35 mm |
| Mass (PLA, 100 % infill) | 23.2 g | 9.4 g |
| Launch speed (finger twist) | 14.6 rev/s | 24.9 rev/s |
| Falls at | 3.3 rev/s | 4.4 rev/s |

## Print it

Open `Vortex_pre1-V1.3mf` in Bambu Studio, OrcaSlicer or PrusaSlicer.

- Material: PLA
- Infill: **100 %**. The spin time depends on a heavy rim.
- Orientation: as provided (stem on the bed, tip up)
- Supports: on, tree style, for the underside of the disc and rim
- Brim: recommended, because the stem has a small footprint

The file already contains these settings for Bambu Studio and OrcaSlicer.

## How the design was made

`design.py` builds an axisymmetric profile: a short 40° tip cone, a thin disc, a heavy rounded flywheel ring and a 6 mm finger stem.
It then searches the ring radius, width and height (differential evolution) for the longest spin time, using a spin-down model:

- **Air drag** is the main loss. It uses the laminar von Kármán rotating-disc torque plus skin friction on the ring's side, and scales as R⁴·ω^1.5.
- **Tip friction** is spin friction over the Hertz or plastic contact patch of a 0.4 mm printed tip.
- **The finger launch is limited** by stem surface speed (0.47 m/s) and by energy (61 mJ). Making the top heavier therefore lowers its launch speed, which keeps the optimisation honest.
- **The top falls** below the sleeping-top stability limit ω_c = 2√(m g l I₁′) / I₃.
- **Rim clearance:** the ring may touch the table only at 12° of tilt or more.

What the search found: a ring about 63 mm across, about 8 mm wide and 11.5 mm tall, placed as low as the 12° clearance allows.
This gives a large I₃ (spin inertia) with a small drag radius and a low centre of mass, so the top stays upright down to 3.3 rev/s.
A 6-arm spiral version spins about 5 % shorter because the arms add drag, so Vortex uses a solid disc.

`simulate.py` then checks the design with a full 6-DOF rigid-body simulation. The model includes:

- a spherical tip with unilateral contact
- Coulomb sliding friction
- pivot friction
- rolling resistance
- air drag on the spin and on wobble

The simulation stops when the rim touches the table.

## Run it yourself

```bash
pip install -r requirements.txt
python design.py                                         # optimise and write Vortex_<VERSION>.3mf
python server.py 8765 &                                  # local viewer server
python simulate.py vortex_pre1-V1_props.json run_pre1-V1 &   # simulate the design
python simulate.py old run_old &                         # simulate the reference top
# open http://127.0.0.1:8765/viewer.html?run=run_pre1-V1&cmp=run_old   (live 3D view)
```

Add `&record=1` to the viewer URL to record a 1080p/60 fps video. It is saved next to the files as `<run>.webm`.

## Limits of the model

- The model assumes a perfectly balanced print. A real print has small imbalances that shorten the spin.
- The finger launch limits are estimates, not measurements.
- Laminar drag formulas are accurate to roughly ±20 %.
- Compare designs by their relative difference, which is more reliable than the absolute seconds.

## Versions

Versions are named `preN-VM`, meaning candidate N of version M. The version number M goes up only after a real print has been tested and approved. For example, `pre1-V1` and `pre2-V1` are candidates for V1.

| Version | Simulated spin time | Notes |
|---|---|---|
| pre1-V1 | 188.6 s | first optimised design |

## License

MIT © 2026 GIAMAT13
