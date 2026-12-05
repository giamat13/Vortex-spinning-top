# Vortex (sevivon)

- Whenever a simulation runs (`simulate.py`), open the live 3D view in the browser right away, as soon as the run starts: start `server.py` and open `http://127.0.0.1:8765/viewer.html?run=<out_name>`.
- Give every long command a timeout so nothing hangs.
- Goal of Vortex: the longest possible spin time without falling. PLA only, spun by fingers.
- Open source, MIT license, author GIAMAT13.
- Versions are named `preN-VM` (for example pre1-V1, then pre2-V1). Never raise the V number yourself; it goes up only after the user approves a real print. Each new attempt raises N. Keep `VERSION` in design.py, the file names and the README versions table in sync.
- A committed preN is frozen: never change it or give new files/runs its name. Anything new (even a re-check of the same shape under a fixed model) belongs to the version in progress (preN+1).
