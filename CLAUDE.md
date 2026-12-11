# Vortex (sevivon)

- Whenever a simulation runs (`simulate.py`), open the live 3D view in the browser right away, as soon as the run starts: start `server.py` and open `http://127.0.0.1:8765/viewer.html?run=<out_name>`.
- The evolution (`evolve.py`) has its own live page: `http://127.0.0.1:8765/evolution.html`.
- Give every long command a timeout so nothing hangs.
- Goal of Vortex: the longest possible spin time without falling. PLA only, spun by fingers.
- Comfort is a requirement, not a tuning target (issue #1): the top must be easy to spin by hand, and the spin time must stay at least 170 s on the normal launch. Keep the comfort features in `design.py` as fixed constants, not genes, so the evolution cannot trade them away: grip radius `GRIP_R` 3.5 mm (7 mm thick) and `GRIP` 16 mm free above the body, hollow with `GRIP_WALL`; a tip stick `TIP_STICK` 4 mm; body clearance `MIN_TOUCH` 13.5 deg or more. Check these after any shape change, and do not lower a comfort value to gain spin time without asking the user.
- Open source, MIT license, author GIAMAT13.
- Versions are named `preN-VM` (for example pre1-V1, then pre2-V1). Never raise the V number yourself; it goes up only after the user approves a real print. Each new attempt raises N. Keep `VERSION` in design.py, the file names and the README versions table in sync.
- Naming (the user's rule): a real version is `V<integer>`. Fixes to parts, colours or files of an approved version (no new design) are `V<N>.1`, `V<N>.2`. A new design is the next integer: the next one is **V3**, with candidates `pre1-V3`, `pre2-V3`, ...
- The repo files hold only one version at a time (the one in progress). Older versions are deleted from the files and live only in git history and their tags/releases (for example `git show V1:vortex_V1_props.json`).
- When work starts on a new candidate (`preN-VM`), delete every file of earlier versions and candidates in the same change: 3MF, props, mesh, seed, evo state, simulation reports and version-specific workflows. They are kept only in git history (for example `git show main:vortex_pre2-V2_props.json`). The folder holds the current version only.
- A `preN-VM` candidate is frozen only after its commit is on `main` (or it has otherwise been explicitly released/tagged as a frozen artifact). Commits that exist only on a secondary working branch remain editable: continue refining that same `preN-VM` name and branch; do not increment N merely because a commit was made on that branch. Once the candidate is merged/committed to `main`, treat it as frozen. If work must continue after that point, use the next `preN+1-VM` candidate.
- Releases are automatic (`.github/workflows/release.yml`): a push to main whose `VERSION` has no release yet creates one, as a GitHub pre-release for `preN-VM` and a full release for `VM`, with the 3MF attached. So the README versions table row for a new version must exist before that push.
- Measured on real prints (finger launch): the first top 2:22 (142 s), Vortex V1 2:35 (155 s), V2 (user's launches) 2:42 on smooth marble. The simulation is calibrated to them (`AIR_SCALE`, `PIVOT_SCALE` in design.py, fitted by `calibrate.py`). Add every new real print to `calibrate.py` and refit.

## Simulation and naming rules

- Name files and runs after the design the user says they are. A report's label (for example "C") does not rename the design; if the user corrects a name, fix the files and runs, and do not keep the old name.
- Before saying a viewer is open, check that the run has frames (the `.bin` is not just a few frames) and that the mesh is a closed solid of the right height. A run that falls in the first 0.1 s shows nothing; use a launch tilt where the top spins, and say which tilt was used.
- Never overwrite or delete a run or props file that is not yours to remove without the user's confirmation.
- Untracked data files (for example `C_profile.csv`, `eitan_variants.json`) are not committed unless the user asks.

## Store photos

- Store photos are edited the same way as the V1 photos (`store_photos.py`), not by hand: cut the top out of the photo, white balance it so the top is white, put it on the plain grey backdrop with a soft shadow, and on the spinning photo add a stopwatch with the measured time. The title is `Vortex <VM>`, and the label gives the printed size and weight. Output is `store/photos/<VM>/photo_1..3.jpg` at 1600×1200.
- Keep the raw photos in `store/photos/<VM>/raw/`. For a new version, copy `store_photos_V2.py` to `store_photos_<VM>.py` and set its raw folder, crop boxes and labels; do not change the older scripts.
- Check the result at small size and at full size on the rim; a piece of table left on the edge is a fail.
- Dreidel pictures: one set for both NGHP and NGHSH, so the 4th letter must not be visible (`store_letters_V2.py` renders them in Blender and fails if the two files differ). Close Blender when done.
