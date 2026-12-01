# Original Crossfire T860–T870

This continuation preserves eleven settled worlds from MY2961 through MY2971
and the separate original production and research checkpoints. The normalized
archive includes all seven faction slots, native actor and city locations,
named project and queue records, grid digests, original viewport controls,
and both numbered saves.

At Children of Earth (0,38), the prior settled queue is −29 with 63 minerals
and facility 29 absent. The native 866 original Aerospace Complex advisor
notice has facility 29 installed, queue −29 with zero minerals, and treasury
1219. The original Proceed [510,452] and OK [675,482] lead to the same-year
settled queue −69 with zero minerals.

The post-installation original picker shows Sky Hydroponics Lab 65 at index
20 and Orbital Power Transmitter 67 at index 21, both with a 96-turn estimate.
The actual Transmitter card click [377,445] and OK [561,515] lead to queue
−67 with zero minerals and treasury 1223. The audit and normalized native
comparison bound the sole project change to that apply, after the Proceed
transition. The subsequent settled stocks are 1 through 5. The earlier
MY2921 picker comes from a different campaign year and research state.
The comparison covers those measured catalogue conditions through the
initial queue and its first five ordinary production turns.

The original native 868 award adds Photon/Wave Mechanics 40 and shows
Photon Wall with the recorded imperfect closing glyph. The original award
OK [512,658] and Monopole Magnets card click [390,278] lead to native target
18. At native 871 the game has 41 cities and 224 units, with Gaian target
18 and 31 labs and Hive target 88 and 4063 labs. The Living Refinery remains
installed in Society Grid (17,13), registry slot 26.

Run from `tools/behavior-tests`. The output is a new normalized file outside
the owner seal. The extractor prints its SHA-256 and accepts
`--expected-sha256` after independent pinning.

```sh
python3 -m state_trace.post_retirement_t870_extract --root "$T870_SEAL" --out "$NORMALIZED_JSON"
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v test_post_retirement_t870
```

The expected public archive path is
`state_trace/post-retirement-campaign-observations/citizen-gaian-my2971.json`.
Save870 has 239952 bytes and SHA-256
`73c0150fcece33e1ec8369249d96940f9919f19af67c98a302a613d7aeba8e4e`.
The extractor pins the 93-entry inventory and full owner seal digest.
The independently verified normalized archive has SHA-256
`1139c0209c22ab512ad2a4213ecb072a4f3c7ad4ed227d3d45670d3fa4ecb9de`.
Production and installation records each link to their native city tile and
retain separate source pointers for the actual facility bit and queue name.
The archive includes all ten Turn Complete journal points. Nine link to
measured same-year controls. The MY2966 point follows a screen transition
and retains its journal coordinates without a control link.
