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

## pre3-V2 candidate (in progress)

pre3-V2 fixes [issue #1](https://github.com/giamat13/Vortex-spinning-top/issues/1): V1 was hard to spin by hand, and pre2-V2 had the same stem and body height. The stem was thin and short, the tip was a short cone right under the bowl, and the body was so close to the table that a slightly tilted launch hit the rim on the floor.

- **Grip:** 7 mm thick (was 5 mm) and 16 mm free above the highest point of the body (was 13 mm). It is a hollow tube with a 0.8 mm wall, so the bigger grip adds almost no weight high up. These are fixed constants in `design.py`, not genes, so an evolution cannot make the grip uncomfortable again.
- **Body higher off the table:** the body touches the table only at **13.5°** of tilt (was 12°). Each degree costs about 3.5 s of spin, so 13.5° is the highest angle that keeps the realistic simulation above 170 s.
- **Tip on a stick:** the tip cone stands on a 4 mm stick (3.6 mm thick), so it reaches 6.2 mm below the body instead of 3.3 mm. From the foot of the stick the underside slopes down gently (15 %) to the clearance cone; its lowest point is 4.0 mm above the table (was 3.3 mm). A flat underside at the stick height would cost 1.5 s; the gentle slope costs nothing.
- **Lighter inner disc:** 1.2 mm (5 layers of 0.24 mm) instead of 1.6 mm. The inner disc adds weight, and so tip friction, but almost no spin; this wins back about 2.5 s.

The exported mesh is **62.6 mm diameter × 29.2 mm high**, **13.3 g CAD mass**, 7,168 faces, watertight.

The normal launch is **4° tilt, 0.03 m/s sideways push, full finger-twist energy**. With the V1 P1S G-code print corrections (mass ×1.087, I1 ×1.061, I3 ×1.051, axial centre-of-mass distance ×0.980 and 87 µm eccentricity), the 6-DOF simulation of the final mesh gives (pre2-V2 under the same model for comparison):

| Launch | Initial tilt | Side push | pre3-V2 | pre2-V2 |
|---|---:|---:|---:|---:|
| Gentle | 3° | 0.02 m/s | 171.7 s | 174.0 s |
| **Normal** | 4° | 0.03 m/s | **170.9 s** | 173.1 s |
| Hard | 8° | 0.08 m/s | **142.5 s** | 130.6 s |
| Weak twist | 5° | 0.05 m/s | 157.7 s | 159.3 s |

The four-launch mean is **160.7 s** (pre2-V2: 159.3 s). The higher body costs 2.2 s on the normal launch but gains 11.9 s on the hard, tilted launch.

The P1S correction is still an estimate carried over from V1, not a slice of this geometry. This candidate has **not** been sliced in Bambu Studio and has **not** been physically printed or timed. After opening the 3MF in Bambu Studio, verify the P1S 0.4 mm nozzle, PLA, 0.24 mm layer height, 100% concentric infill, concentric top/bottom, random seam, tree supports and 5 mm brim, then run `printcheck.py` against the resulting G-code. The actual print balance and spin time may differ materially from the 87 µm estimate.

The candidate's gene vector is stored in `seed_pre3-V2.json`. Run `python finalize_seed.py` to regenerate the watertight mesh, properties and 3MF from that seed. The 3-minute target remains an optimisation goal, not a claimed result.

Do not call this V2 until a real print has been tested and approved. The measured reference remains V1 at 155 s.

## How the design was made

`design.py` describes the top as a free-form solid of revolution with 19 genes: the outer radius, the clearance angle, the stem radius, and the body's thickness at 16 points from the stem to the rim.
The underside follows the clearance cone from the tip, so all the mass sits as low as the table allows.

`evolve.py` then evolves the shape with CMA-ES, an evolution strategy:

1. Each generation makes random changes to the genes.
2. Every child is spun in the full 6-DOF simulation (below) under 4 finger launches: gentle, normal, hard, and a weak twist.
3. The reward gives 90% weight to the normal 4° finger launch and 10% to the mean over all four launches, using estimated as-printed mass, inertia and balance rather than the ideal CAD solid.
4. The strategy learns from the ranking which kinds of change pay off and steers its next mutations that way.
5. When it stops improving, it restarts. Restarts alternate between refining the champion and exploring from a random shape with a larger population.

The simulation is compiled with numba, so one spin takes about 0.25 s. V1 came from one night: 334,096 simulated tops in 7,038 generations.
All five restarts, including the ones from random shapes, ended within 0.2 % of the same score, so this looks like the best shape the model allows.

The simulation and reward model:

- **Air drag** is the main loss. It uses the laminar von Kármán rotating-disc torque and skin friction on walls, summed along the outline, and scales as R⁴·ω^1.5.
- **Tip friction** is spin friction over the Hertz or plastic contact patch of a 0.4 mm printed tip.
- **The finger launch is limited** by stem surface speed (0.47 m/s) and by energy (61 mJ). Making the top heavier therefore lowers its launch speed, which keeps the optimisation honest.
- **Rim clearance:** the body may touch the table only at 13.5° of tilt or more (12° up to pre2-V2, which was too low for a hand launch). Without this limit the evolution lowered it to 8.8°, which would barely survive a hard launch.
- **Grip and tip:** a fixed 7 mm hollow tube, 16 mm free above the body, and a fixed 4 mm stick under the tip cone. It is not a gene, so the evolution cannot trade comfort for spin time.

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
| pre2-V2 | **173.1 s final-mesh simulated estimate** on the normal 4° launch (CMA-ES search best: 173.8 s); 159.3 s mean over four final-mesh launches. Not physically printed; 180 s target not yet verified. | Optimised candidate, watertight mesh, 59.55 mm diameter, 12.55 g CAD. |
| pre3-V2 | **170.9 s final-mesh simulated estimate** on the normal 4° launch; 142.5 s on the hard 8° launch (pre2-V2: 130.6 s); 160.7 s mean over four launches. Not physically printed. | Easy to spin (issue #1): 7 mm hollow grip, 16 mm long; tip on a 4 mm stick; body touches the table at 13.5° instead of 12°; 1.2 mm inner disc. 62.6 mm diameter, 13.3 g CAD. |

### Dreidel versions (part of V1, not printed)

`Vortex_V1_NGHP.3mf` (נ ג ה פ, "a great miracle happened here") and `Vortex_V1_NGHSH.3mf` (נ ג ה ש, "... there") have four letters on the rim wall, one every 90 degrees, readable with the stem up. `dreidel.py` makes them. The plain V1 has no letters.
To disturb the spin as little as possible, each letter is a separate part sitting 0.4 mm below the wall, so it shows as a shallow groove in one colour, and as a coloured letter in two. Only 0.012 g is left out (0.05 %), and the four letters have equal volume, so the centre of mass stays on the axis (under 2 µm). They were not printed: they are close enough to V1 that a print would add little (as-printed check: 155 to 157 s, like V1).
The `store/` folder has the MakerWorld page text, pictures and the files.

## License

MIT © 2026 GIAMAT13
