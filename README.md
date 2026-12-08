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

`python printcheck.py Vortex_V1.3mf vortex_V1_props.json` builds the printed model of V1 from the G-code (see [The printed model](#the-printed-model)): 21.9 g, a 0.58 mm printed tip, the centre of mass 16 µm off the tip axis.
With the calibrated model it spins 155 s, which is what the real print spun.

## pre5-V2 candidate (in progress)

pre5-V2 aims to be as easy to spin as pre4-V2 and to hold up on a rough wooden table, with a tip that prints clean. It keeps the comfort of issue #1: a 7 mm hollow grip, 16.1 mm free above the body, the tip on a 4 mm stick, and the body touching the table only at 13.5° of tilt in the CAD shape.

**What the pre4-V2 print taught.** It spun 2:30 on rough wood and 2:43 on smooth marble. V1, spun by the same hands on the same marble, gave 2:20. So the light V2 body is better for the same launch (+16 %). V1's 2:35 on wood came from a more practised launcher, not from the heavier shape. Searched by hand from three starts (pre4-V2, V1's body with the V2 grip, and a 50/50 blend), every search ended at a light top: in the physics a heavier top loses on every launch and on wood too. The tip of the pre4-V2 print was not clean.

**What is new:**
- **The printed model** ([below](#the-printed-model)): the design is now judged on the top rebuilt from the G-code, not on the CAD solid. It showed that where the layers fall matters by up to 13 s.
- **Layer phase:** the grip is 16.10 mm instead of 16.00 mm, so the last layer of the tip is a small dot (a 0.25 mm tip, not 0.48 mm) and the layer steps lower the rim clearance only to 12.6° (12.0° at 16.00 mm). The good window is 16.07 to 16.14 mm; the middle was chosen.
- **A thin cooling pillar:** a one-wall tube (6 mm wide, about 0.3 g, throw it away) printed at 2 mm/s beside the top, so each tiny tip layer cools while the nozzle is away; the nozzle also drops to 205 °C for the tip. Parking the nozzle and waiting instead (tried on a test print) pulled strings off the tip.
- **Thicker tip stick:** 3.6 mm (pre4-V2: 2.8 mm).
- **Concentric infill again:** the switch to zig-zag in pre4-V2 rested on a bug in `printcheck.py` (it counted the filament pushed back after every retraction as printed plastic, about 10 % of the mass, at the seam points). Fixed; on the printed model both patterns balance the same.
- **Shape:** 61.9 mm diameter, 12.1 g CAD, 12.3 g printed. It is almost the pre4-V2 shape: the hand search found only +0.3 s more.

Printed model (P1S, 0.28 mm layers, the settings in the 3MF), calibrated model, reference launch:

| Launch | Initial tilt | Side push | pre5-V2 | pre4-V2 | V1 |
|---|---:|---:|---:|---:|---:|
| Gentle | 3° | 0.02 m/s | 190 s | 190 s | 155 s |
| **Normal** | 4° | 0.03 m/s | **188 s** | 188 s | 155 s |
| Hard | 8° | 0.08 m/s | **148 s** | 144 s | 76 s |
| Weak twist | 5° | 0.05 m/s | 175 s | 174 s | 138 s |
| Rough wood (tip friction ×1.5) | 4° | 0.03 m/s | 157 s | 155 s | 117 s |

The model sees pre5-V2 almost equal to pre4-V2. Its real gain should come from the clean tip, which the model cannot see (the tip is taken as the G-code draws it). The reference launch is the practised one; pre4-V2 launched by less practised hands gave 150 s on wood (the model: 188 s), so expect about 80 to 90 % of these numbers from an average launch. Not yet printed.

`seed_pre5-V2.json` holds the shape; `python finalize_seed.py` builds the mesh, properties and 3MF; `python printcheck.py Vortex_pre5-V2.3mf vortex_pre5-V2_props.json` builds and spins the printed model.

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
- **Tip friction** is spin friction over the Hertz or plastic contact patch of the printed tip (0.4 mm unless the printed model gives its radius).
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
python printcheck.py Vortex_pre5-V2.3mf vortex_pre5-V2_props.json   # printed model from the G-code (needs Bambu Studio)
python simulate.py vortex_pre5-V2_printed_props.json run_pre5-V2 &  # spin the printed model
# open http://127.0.0.1:8765/viewer.html?run=run_V1   (live 3D view)
python simulate.py vortex_V1_props.json run_hard - 8 0.08   # hard launch: 8 deg tilt, 8 cm/s push
```

Add `&record=1` to the viewer URL to record a 1080p/60 fps video. It is saved next to the files as `<run>.webm`.

## The printed model

`printcheck.py` slices the 3MF with the Bambu Studio command line (P1S) and rebuilds the top from the G-code:

- every extruded bead with its line width and layer height (the re-priming after a retraction is not counted);
- mass, centre of mass and the full inertia tensor, so the spin axis is the real principal axis and the tip can sit off it;
- the outline with its layer steps, so the rim clearance is the printed one (the steps lower it by about 1°); air drag uses the outline smoothed over the steps, which sit inside the ~0.4 mm air layer that turns with the top;
- the printed tip: the last layer is a cap of its radius and layer height (never sharper than half a line);
- a voxel mesh of the printed top for the viewer (`*_printed_mesh.bin`, not stored in git).

The 6-DOF simulation then runs on that model, with its own tip radius.

## Model calibration

The model has two uncertain numbers: how much air drag the top really has, and how much friction its printed tip has. `calibrate.py` fits both to real prints, spun by hand and timed with a watch, on their printed models:

| Top | Real | Model |
|---|---|---|
| the first top, ideal body | 2:22 (142 s) | 142 s |
| Vortex V1, printed model | 2:35 (155 s) | 155 s |
| Vortex pre4-V2, printed model (check, not fitted: less practised launcher) | 2:30 on wood, 2:43 on marble | 189 s |

The fit multiplies the air drag by 0.63 and the tip friction by 3.25 (`AIR_SCALE`, `PIVOT_SCALE` in `design.py`).
pre4-V2 is not in the fit: it was launched by other hands, which got only 2:20 out of V1 on marble. Every later print should be added to `calibrate.py`, launched the same way, so the model gets more exact.

## Limits of the model

- Two prints fix two numbers; the third (pre4-V2) was launched by other hands, so it cannot test the fit. The model gives pre4-V2 188 s; those hands got 150 s on wood and 163 s on marble.
- The table is not in the model, except as more tip friction for rough wood.
- The tip is taken as the G-code draws it. A tip printed hot, or worn, is blunter and spins less.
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
| pre4-V2 | **150 s measured** (2:30, rough wooden table; 163 s on smooth marble). Predicted before printing: 168.0 s. | Same comfort as pre3-V2; zig-zag infill and 0.28 mm layers halve the print imbalance; 60.3 mm diameter, 12.5 g CAD. |
| pre5-V2 | **188 s printed-model simulation** on the reference 4° launch (pre4-V2 on the same model: 188 s; measured 150 s by other hands); 148 s on the hard launch, 157 s on rough wood. Printed, user's launches: best 2:31 on smooth marble, 2:20 on metal, 2:06 on a different wooden table; comfort rated 10/10. | Same comfort; judged on the printed model; layer phase set by a 16.10 mm grip for a sharp printed tip; thin cooling pillar for a clean tip; 3.6 mm tip stick; concentric infill. 61.9 mm diameter, 12.1 g CAD. |

### Dreidel versions (part of V1, not printed)

`Vortex_V1_NGHP.3mf` (נ ג ה פ, "a great miracle happened here") and `Vortex_V1_NGHSH.3mf` (נ ג ה ש, "... there") have four letters on the rim wall, one every 90 degrees, readable with the stem up. `dreidel.py` makes them. The plain V1 has no letters.
To disturb the spin as little as possible, each letter is a separate part sitting 0.4 mm below the wall, so it shows as a shallow groove in one colour, and as a coloured letter in two. Only 0.012 g is left out (0.05 %), and the four letters have equal volume, so the centre of mass stays on the axis (under 2 µm). They were not printed: they are close enough to V1 that a print would add little (as-printed check: 155 to 157 s, like V1).
The `store/` folder has the MakerWorld page text, pictures and the files.

## License

MIT © 2026 GIAMAT13
