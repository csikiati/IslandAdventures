# ELEMER, the Clawfield client

The minds that live in Clawfield (E.L.E.M.E.R., Olvasó readers on the Endolexis engine) and the driver that joins
them to the world as physical bodies, in lockstep. This folder mirrors `~/linux` on the machine that runs the lives
(`grid.sh`, `README.md`, `elemer/`), so `diff -r ~/linux/elemer Clients/elemer/elemer` shows any drift.

- `elemer/elemer_grid.py`: senses, body, hands and the session loop for Clawfield; the kinds of mind (1–10).
- `elemer/elemer_island.py`: the minds (SteadyReaders, the relief teacher), shared with the earlier island work.
- `endolexis-patches/`: the engine files changed since commit `1e88094` of csikiati/endolexis (olvaso, readers,
  routes).
- `setup.sh`: fetch the engine at that commit and lay the patches over it.
- `grid.sh`: run one session (default 86,400 moments) and pack an upload; `README.md` has the dated history of lives.

Lives (`elemer/grid_life*`) and uploads are not kept here.
