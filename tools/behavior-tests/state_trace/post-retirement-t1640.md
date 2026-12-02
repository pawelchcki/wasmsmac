# Original Crossfire T1630–T1640

MY3731–3741 contains 11 strict settlements, ten ordinary turns, 98 journal
rows and seven faction slots. The last settlement preserves the observed
36-city, 1,997-actor census and the Gaian slot compaction at fixed city
coordinates. The original cadence Save is action 4072 and 330,648 bytes.

From `tools/behavior-tests`, set `typed_dir` to the owner-projected fixture
directory, `prior` to the frozen MY3731 archive, and `output_dir` to an
existing scratch directory with unused output paths.

```sh
for scope in live mirror; do
  python -B -m state_trace.post_retirement_t1640_extract \
    --typed "$typed_dir/$scope-1640.json" --prior-archive "$prior" \
    --out "$output_dir/$scope-my3741.json" || break
done
```

Set `CROSSFIRE_T1640_TYPED_DIR` and `CROSSFIRE_T1640_PRIOR` to run the private
fixture checks with `python -B -m unittest -v test_post_retirement_t1640`.
The calendar, published archive validation and published location checks run
without either variable or original-game assets.

Both outputs are 5,333,185 bytes with SHA-256
`58bbb819ffd77a1a07d83ae34741809543dd2a6f4ead07ceeb46cefa0ce1fd4a`.

`audit.episodes` retains the Secrets of Alpha Centauri award, the sole
Biomachinery choice, and all 524 typed item changes from the earlier
Market-to-Riot comparison. The asteroid episode holds all 599 changed
tile records and the measured notice. `audit.original_asteroid_supplement`
contains the four signed phases, 29 source receipts, adjacent control
frames by digest, and the sampled dust sequence 0, unavailable, 10, 10.
The two original asteroid frame sources differ in full-file digest, so
the acknowledgment and panel measurements retain separate provenance.
The ten-year dust forecast remains original paint alongside the actual
native dust readings in this window.

The location index exposes 54 actual pointer inputs and 403 measured rectangles
in the original 1024×768 viewport. The geometry companion includes the
breakthrough panel, the single Biomachinery card, the asteroid notice, and
the measured Turn Complete and civil disorder controls. Four controls have
an independently measured reference frame and an exact matching RGB region
in the frame before the recorded input. The original source frames stay in
the owner-only seal.

Map-tile locations include the last sampled Morgan Antimatter city at `[4,76]`,
the two Gaian city sites across four phases, the 599 changed asteroid-adjacent
tiles and the earlier 524 raw item-word changes. Each change references its
own sampled worlds. The 524 changes precede the breakthrough, and their
relationship to its painted map message remains unobserved.

```sh
python3 -B original_locations.py --campaigns --case citizen-gaian-my3741 --kind all --match 'Morgan Antimatter'
```
