# Vortex (sevivon)

- Whenever a simulation runs (`simulate.py`), open the live 3D view in the browser right away, as soon as the run starts: start `server.py` and open `http://127.0.0.1:8765/viewer.html?run=<out_name>`.
- The evolution (`evolve.py`) has its own live page: `http://127.0.0.1:8765/evolution.html`.
- Give every long command a timeout so nothing hangs.
- Goal of Vortex: the longest possible spin time without falling. PLA only, spun by fingers.
- Open source, MIT license, author GIAMAT13.
- Versions are named `preN-VM` (for example pre1-V1, then pre2-V1). Never raise the V number yourself; it goes up only after the user approves a real print. Each new attempt raises N. Keep `VERSION` in design.py, the file names and the README versions table in sync.
- A committed preN is frozen: never change it or give new files/runs its name. Anything new (even a re-check of the same shape under a fixed model) belongs to the version in progress (preN+1).
- Releases are automatic (`.github/workflows/release.yml`): a push to main whose `VERSION` has no release yet creates one, as a GitHub pre-release for `preN-VM` and a full release for `VM`, with the 3MF attached. So the README versions table row for a new version must exist before that push.
- Measured on a real print: V1 spins 2:45 (165 s) with finger launch. The simulation overestimates (196 s as printed, 223 s ideal), so compare designs by relative difference.
