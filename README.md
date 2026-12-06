# Vortex

A 3D-printable spinning top designed for one goal: to keep spinning as long as possible without falling.
It is printed in PLA only (no metal parts), spun by hand, and the shape is optimised with physics.

Current version: **V1**, the first shape found by evolution, printed and tested. See [Versions](#versions).

![Cross-section of Vortex V1 (evolved) compared with pre3-V1](docs/vortex_V1.png)

| | Vortex V1 |
|---|---|
| **Measured spin time (real print, P1S, finger launch, wooden table)** | **2:45 (165 s)** |
| Simulated, as printed (weight and balance from the G-code) | 196 s |
| Simulated, ideal perfectly balanced top | 223.2 s |
| Same, hard launch (8° tilt, sideways push) | 211.0 s; tilts to 8.9° at most, so the rim never touches |
| 30 different launches (2° to 10° tilt, pushes, weak twists) | 204 s on average, 166 s at worst, never falls early |
| Diameter × height | 62.6 × 27.9 mm |
| Mass (PLA, 100 % infill) | 21.5 g designed, 23.4 g as printed |
| Launch speed (finger twist) | 15.5 rev/s |
| Falls at | 2.8 rev/s |

## Print it

Open `Vortex_V1.3mf` in Bambu Studio (choose "Open as project"). It works on any printer: it has no printer inside, so choose your own printer and PLA filament, and the print settings stay with the model:

- Layer height: **0.24 mm**. `printcheck.py` rebuilds the printed top from the G-code; of 0.08 to 0.24 mm, this layer height printed the best-balanced top.
- Infill: **100 %**, concentric. The spin time depends on a heavy rim, and round paths spread the mass evenly around the axis.
- Top and bottom surfaces: concentric
- Seam: random. An aligned seam puts the centre of mass 5 times further off the axis.
- Speeds: slow (outer wall 40 mm/s, infill 60 mm/s) and gentle accelerations. Time does not matter here.
- Orientation: as provided (stem on the bed, tip up)
- Supports: on, tree style, under the disc and rim
- Brim: 5 mm, because the stem has a small footprint

Checked by slicing for a P1S and for an A1. Check that the layer height reads 0.24 and the supports are on. OrcaSlicer and PrusaSlicer were not tested.

`python printcheck.py Vortex_V1.3mf vortex_V1_props.json` simulates the top as it would print: its weight from the G-code (23.4 g), and the centre of mass 87 µm off the axis, which costs about 10 % of the spin time.
In that check V1 spins about 196 s, against 216 s for the ideal model; the real print spun 165 s.

## How the design was made

`design.py` describes the top as a free-form solid of revolution with 19 genes: the outer radius, the clearance angle, the stem radius, and the body's thickness at 16 points from the stem to the rim.
The underside follows the clearance cone from the tip, so all the mass sits as low as the table allows.

`evolve.py` then evolves the shape with CMA-ES, an evolution strategy:

1. Each generation makes random changes to the genes.
2. Every child is spun in the full 6-DOF simulation (below) under 4 finger launches: gentle, normal, hard, and a weak twist.
3. The reward is the average spin time.
4. The strategy learns from the ranking which kinds of change pay off and steers its next mutations that way.
5. When it stops improving, it restarts. Restarts alternate between refining the champion and exploring from a random shape with a larger population.

The simulation is compiled with numba, so one spin takes about 0.25 s. V1 came from one night: 334,096 simulated tops in 7,038 generations.
All five restarts, including the ones from random shapes, ended within 0.2 % of the same score, so this looks like the best shape the model allows.

The simulation and reward model:

- **Air drag** is the main loss. It uses the laminar von Kármán rotating-disc torque and skin friction on walls, summed along the outline, and scales as R⁴·ω^1.5.
- **Tip friction** is spin friction over the Hertz or plastic contact patch of a 0.4 mm printed tip.
- **The finger launch is limited** by stem surface speed (0.47 m/s) and by energy (61 mJ). Making the top heavier therefore lowers its launch speed, which keeps the optimisation honest.
- **Rim clearance:** the body may touch the table only at 12° of tilt or more. Without this limit the evolution lowered it to 8.8°, which would barely survive a hard launch.

What the evolution found (V1): a lighter top than pre3 (21.5 g instead of 24.6 g) with a ring that peaks about 27 mm from the axis and tapers toward the rim, on a 1.6 mm disc and a 5 mm stem.
The lower moment of inertia lets the same finger twist launch it faster (15.5 instead of 14.0 rev/s), and the tapered rim has about 21 % less air drag.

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
python server.py 8765 &                                  # local viewer server
python evolve.py 07:15                                   # evolve until 07:15, then write Vortex_<VERSION>.3mf
# open http://127.0.0.1:8765/evolution.html              (live evolution)
python simulate.py vortex_V1_props.json run_V1 &   # simulate the design
python simulate.py old run_old &                         # simulate the reference top
# open http://127.0.0.1:8765/viewer.html?run=run_V1   (live 3D view)
python simulate.py vortex_V1_props.json run_hard - 8 0.08   # hard launch: 8 deg tilt, 8 cm/s push
```

Add `&record=1` to the viewer URL to record a 1080p/60 fps video. It is saved next to the files as `<run>.webm`.

## Limits of the model

- The model assumes a perfectly balanced print. A real print has small imbalances that shorten the spin.
- The finger launch limits are estimates, not measurements.
- Laminar drag formulas are accurate to roughly ±20 %.
- Compare designs by their relative difference, which is more reliable than the absolute seconds.

## Versions

Versions are named `preN-VM`, meaning candidate N of version M. The version number M goes up only after a real print has been tested and approved, and then the name is just `VM`.
Each new version is published automatically on GitHub Releases with its 3MF: candidates as pre-releases, approved versions as full releases.

| Version | Spin time | Notes |
|---|---|---|
| pre1-V1 | 188.6 s simulated (175.0 s under the pre2 model) | first optimised design |
| pre2-V1 | 190.5 s simulated | air drag model now includes the ring's inner wall; squarer, lower and wider ring on a thinner disc. +9 % over pre1's shape under the same model |
| pre3-V1 | 204.9 s simulated (210.1 s under the V1 model) | disc and ring underside follow the 12° clearance cone, so the centre of mass drops 1.1 mm. +7.6 % over pre2 |
| V1 | **165 s measured** (2:45, real print on a P1S); 196 s simulated as printed, 223.2 s ideal | free-form shape found by an overnight evolution with the full simulation as the reward. +6.2 % over pre3's shape under the same model. Approved after the real print |

## License

MIT © 2026 GIAMAT13
