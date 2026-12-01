# Original Alien Crossfire TRACE720 terminal-boundary pilot

Run this route only after the operator independently verifies authentic
`TRACE720.SAV` at native turn 721. The earlier TRACE710 turn, 47 bases,
and sole pending Hive market motivated the route. The operator supplies
the observed TRACE720 base count. Nothing here predicts an ending.

Use a separate owner-only input directory with `TRACE720.SAV` and
`manifest.json`. Both files must be regular files owned by the runner,
with no group or other permissions. The manifest has these fields:

- `version` 1, `save_name` `TRACE720.SAV`, and `native_turn` 721.
- `byte_count`, `sha256` and `base_count` from the independently verified save.
- `market` equal to
  `{"owner_slot":2,"deadline_turn":726,"stake":1000,"hq_base_slot":0,"hq_tile_xy":[1,3]}`.
- `runtime` containing the verified `executable_sha256`, `assets_sha256`
  and `engine_version` from the original runner.

The adapter opens a private Wine copy with an initially empty save list,
copies only the sealed file and marks the copy read-only. Source and copy
hashes are checked before advance and on return. No map synthesis, RNG
staging or original memory writes are part of this route.

The retained title Load Game prefix uses original geometry measured
in the two earlier owner probes. V3 loaded the exact private save and
clicked Turn Complete at (890,584) through ready native 721–725. It
stopped at native 726 with modal flag 1. The owner identified Applied
Relativity in the fresh frame. The uninterrupted original independently
observed the same award, the directed research choice, and ready maps at
726 and 727. These are separate sessions.

V4 can send two specific inputs at native 726. It requires the observed
Applied Relativity caption, an exact OK face [252,649,772,669], and the
measured point (512,658). Next it requires SELECT RESEARCH GOAL and the
actual card border [606,206,785,587]. Its first title line must read
ADV. ECOLOGICAL at [627,216,752,235]. The second line at
[646,240,740,255] accepts ENGINEERING or the owner's observed OCR
ENAINEERINA at that same geometry. The adapter clicks the measured
card interior. Both inputs require the original native modal, all seven
slots, Gaians and Hive alive, both HQs, the sole live Hive market with
deadline 726 and stake 1000, and Gaian tech 9 with research target −1.
Every input is preceded by a fresh paint and native check.

A subsequent ready native 726 requires both guarded events and native
Gaian target 62, tech 9 and labs 0, with the market and HQ witnesses
still present. Only then can one ordinary click advance toward 727.
Native 727 is observation-only. Any unsupported original modal, guard
failure or unresolved ready map bounds the observation. No AI ending is
inferred or acknowledged. The native campaign reader supports the pinned
Gaian 40×80 fixture.

Exact repeat output covers the guarded controls, native clock and phase,
camera, faction slots and liveness, markets, research and bounded
boundary paint. Full actor, project, research and diplomacy readbacks,
per-stage screenshots and the unprojected `observation.private.json`
stay in the owner scratch directory. Compare that JSON and the full
per-stage worlds independently as exact side evidence. Successful scoped
comparison alone does not establish exact agreement of ambient state.
The fresh outcome after the v4 inputs remains unmeasured.

## Owner command

Run from the checkout root inside the private offline original sandbox
with read-only supported inputs and owner-only writable scratch.

```sh
export SMAC_UI_WINDOWS_PYTHON_ROOT=/reference/windows-python
export PYTHONPATH=tools/behavior-tests
export PYTHONDONTWRITEBYTECODE=1
export TMPDIR=/scratch
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/alien-crossfire-late-economic-terminal-pilot.json \
  --command 'python3 -m state_trace.alien_crossfire_late_economic_terminal_pilot_original --assets /reference/game --wine /reference/wine/bin/wine --inputs /reference/owner-trace720 --artifacts /scratch/trace720-v4-pilot' \
  --output /scratch/trace720-economic-terminal-v4.json \
  --timeout 600 --repeat 2 --jobs 1
```

All screenshots, full worlds, save manifest and boundary diagnostics
belong in private scratch. Review any early stop before using the repeat
output as evidence. The response carries scoped observations and no
owner path or save bytes.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover \
  -s tools/behavior-tests -p 'test_alien_crossfire_late_economic_terminal_pilot.py'
```
