# Vortex

A 3D-printable spinning top designed for one goal: to keep spinning as long as possible without falling.
It is printed in PLA only (no metal parts), spun by hand, and the shape is optimised with physics.

Current version: **V1**, the first shape found by evolution, printed and tested. See [Versions](#versions).

![Cross-section of Vortex V1 (evolved) compared with pre3-V1](docs/vortex_V1.png)

| | Vortex V1 |
|---|---|
| **Measured spin time (real print, P1S, finger launch, wooden table)** | **2:35 (155 s)** |
| Simulated, as printed (weight and balance from the G-code), calibrated model | 155 s; 170 s for an ideal perfectly balanced top |
| Hard launch (8° tilt, sideways push) | 97 s; tilts to 9.2° at most, so the rim never touches |
| 30 different launches (2° to 10° tilt, pushes, weak twists) | 114 s on average, 34 s at worst (a launch with a 10° tilt and a push can end early) |
| Diameter × height | 62.6 × 27.9 mm |
| Mass (PLA, 100 % infill) | 21.5 g designed, 23.4 g as printed |
| Launch speed (finger twist) | 15.5 rev/s |
| Falls at | 3.3 rev/s |

## Print it

Also on [MakerWorld](https://makerworld.com/en/models/3761677-vortex-v1-longest-spinning-3d-printed-top#profileId-4329810) (V1; dreidel versions: [NGHP](https://makerworld.com/en/models/3761677-vortex-v1-longest-spinning-3d-printed-top#profileId-4333339), [NGHSH](https://makerworld.com/en/models/3761677-vortex-v1-longest-spinning-3d-printed-top#profileId-4333346)), [Thingiverse](https://www.thingiverse.com/thing:7447334) and [Printables](https://www.printables.com/model/1945296-vortex-v1-longest-spinning-3d-printed-top). Open `Vortex_V1_parts.3mf` in Bambu Studio (choose "Open as project"). It is one object with three parts (stem, disc, rim) so each can get its own colour; `Vortex_V1.3mf` is the same top as one part, the one that was timed. Neither has letters. It works on any printer: it has no printer inside, so choose your own printer and PLA filament, and the print settings stay with the model:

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
With the calibrated model that check gives 155 s, which is what the real print spun.

## pre1-V2 candidate (not yet physically tested)

The current V2 candidate is tuned for longer spin time, not appearance. It keeps the mass low and concentrates the flywheel mass toward the outer part of the body while maintaining a clearance angle above the hard-launch tilt. The new design is **56.7 mm diameter × 25.5 mm high**, **13.06 g in CAD** (about **14.19 g estimated printed mass** using the V1 P1S G-code correction), with a **12.49°** body-clearance angle. Minimum profile thickness is about 1.7 mm.

The pre1-V2 candidate was tested in the same full 6-DOF rigid-body simulator as V1. With four standard finger-launch profiles, its estimated as-printed mean is **154.7 s**, versus **136.3 s** for V1 (+13.5%). On 30 identical randomized launch conditions, the means were **142.6 s** versus **120.8 s** (+18.0%). These are simulation results, **not measured spin times**. The estimate applies V1's P1S G-code print factors (mass, moments of inertia, axial centre of mass and 87 µm eccentricity); it is not a substitute for slicing this exact candidate.

The 3MF is named Vortex_pre1-V2.3mf. For the P1S, use PLA, 100% concentric infill, 0.24 mm layer height, concentric top/bottom surfaces, random seam, tree supports and a 5 mm brim. Keep the outer wall/infill speeds at 40/60 mm/s and gentle accelerations as for V1. Open it in Bambu Studio and confirm the P1S 0.4 mm nozzle is selected. **Bambu Studio slicing and G-code-based printcheck.py were not run for this candidate** in this build environment. After slicing, run `python printcheck.py Vortex_pre1-V2.3mf vortex_pre1-V2_props.json` to calculate its actual estimated mass and balance from the G-code before printing.

Do not call this V2 yet: per the versioning rule it remains pre1-V2 until a real print has been tested and approved. The measured reference remains V1 at 155 s.

## How the design was made

`design.py` describes the top as a free-form solid of revolution with 19 genes: the outer radius, the clearance angle, the stem radius, and the body's thickness at 16 points from the stem to the rim.
The underside follows the clearance cone from the tip, so all the mass sits as low as the table allows.

`evolve.py` then evolves the shape with CMA-ES, an evolution strategy:

1. Each generation makes random changes to the genes.
2. Every child is spun in the full 6-DOF simulation (below) under 4 finger launches: gentle, normal, hard, and a weak twist.
3. The reward is the average spin time over four launches, using estimated as-printed mass, inertia and balance rather than the ideal CAD solid.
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
python evolve.py --finalize                                  # build the current V2 candidate 3MF and mesh
python simulate.py vortex_pre1-V2_printed_estimate_props.json run_pre1-V2 &  # estimated P1S candidate
python simulate.py old run_old &                         # simulate the reference top
# open http://127.0.0.1:8765/viewer.html?run=run_V1   (live 3D view)
python simulate.py vortex_V1_props.json run_hard - 8 0.08   # hard launch: 8 deg tilt, 8 cm/s push
```

Add `&record=1` to the viewer URL to record a 1080p/60 fps video. It is saved next to the files as `<run>.webm`.

## Model calibration

The model has two uncertain numbers: how much air drag the top really has, and how much friction its printed tip has. `calibrate.py` fits both to real prints, spun by hand and timed with a watch:

| Top | Real | Model |
|---|---|---|
| the first top, ideal body | 2:22 (142 s) | 142 s |
| Vortex V1, as printed | 2:35 (155 s) | 155 s |

The fit multiplies the air drag by 0.64 and the tip friction by 3.1 (`AIR_SCALE`, `PIVOT_SCALE` in `design.py`). Before it, the model gave 123 s for the first top (too low) and 202 s for V1 (too high).
Every later print should be added to `calibrate.py`, so the model gets more exact.

Check that was not used in the fit: a worse launch of V1 spun 2:15 (135 s). The model gives 97 s to 157 s for V1 depending on the launch (a weak twist gives 136 s), so this is inside its range.

## Limits of the model

- Two prints fix two numbers, so there is nothing left to test the calibration against yet. The next print will show how good it is.
- The finger launch is the same estimate for every top (a limit on stem speed and energy). A weaker or stronger twist moves V1 by about 4 % per 10 % of launch energy.
- The balance of a real print is taken from the G-code. Real printers differ a little from it.
- Compare designs by their relative difference, which is more reliable than the absolute seconds.

## Versions

Versions are named `preN-VM`, meaning candidate N of version M. The version number M goes up only after a real print has been tested and approved, and then the name is just `VM`.
Each new version is published automatically on GitHub Releases with its 3MF: candidates as pre-releases, approved versions as full releases.

| Version | Spin time (measured or simulated; see notes) | Notes |
|---|---|---|
| pre1-V1 | 188.6 s simulated (175.0 s under the pre2 model) | first optimised design |
| pre2-V1 | 190.5 s simulated | air drag model now includes the ring's inner wall; squarer, lower and wider ring on a thinner disc. +9 % over pre1's shape under the same model |
| pre3-V1 | 204.9 s simulated (210.1 s under the V1 model) | disc and ring underside follow the 12° clearance cone, so the centre of mass drops 1.1 mm. +7.6 % over pre2 |
| V1 | **155 s measured** (2:35, real print on a P1S); the model was calibrated to it (155 s as printed, 170 s ideal); 223.2 s under the earlier uncalibrated model | free-form shape found by an overnight evolution with the full simulation as the reward. +6.2 % over pre3's shape under the same model. Approved after the real print |
| pre1-V2 | **154.7 s simulated** mean over the four standard launches, using V1's P1S print correction; **142.6 s** mean over 30 randomized launches vs V1's 120.8 s (+18.0%). Not physically printed. | New flywheel profile optimised for longer spin time; 56.7 mm diameter, 13.06 g CAD. Awaiting P1S slicing, printcheck and a real timed print. |

### Dreidel versions (part of V1, not printed)

`Vortex_V1_NGHP.3mf` (נ ג ה פ, "a great miracle happened here") and `Vortex_V1_NGHSH.3mf` (נ ג ה ש, "... there") have four letters on the rim wall, one every 90 degrees, readable with the stem up. `dreidel.py` makes them. The plain V1 has no letters.
To disturb the spin as little as possible, each letter is a separate part sitting 0.4 mm below the wall, so it shows as a shallow groove in one colour, and as a coloured letter in two. Only 0.012 g is left out (0.05 %), and the four letters have equal volume, so the centre of mass stays on the axis (under 2 µm). They were not printed: they are close enough to V1 that a print would add little (as-printed check: 155 to 157 s, like V1).
The `store/` folder has the MakerWorld page text, pictures and the files.

## License

MIT © 2026 GIAMAT13
