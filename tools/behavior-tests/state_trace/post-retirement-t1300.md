# Original Crossfire T1290–T1300

The authenticated recovery epoch overlaps the frozen MY3391 settlement and
Save 704. Eleven strict settlements through MY3401 retain all seven factions,
37 cities and 2,048 actors each. Journal entries 705–779 include ten ordinary
turns.

The historical authorization is pinned to T1290. At the MY3392 completion
notice, native turn 1291, project 84 moves from registry location −1 to
The Hive, owner 2, slot 0, tile [1,3]. Pending queue −84 remains selected
as minerals drop by 120 from 11,262 to 11,142. The first strict MY3392 map
records queue 131 with 11,142 minerals and the installed project at slot 0.
The final strict map records queue 162 with 11,582 minerals at the same site.

Action 707 at [511,492] and the measured OK rectangle [182,482,840,502]
retain separate source receipts because their frames differ. The routine
MY3392 Market paint also has a different hash from action 709's frame,
so it has no control link. Other routine Market and Civil Disorder
measurements have matching pre-click frames.

The final settlement records Oak queue 74 with 13 minerals, Gaian
Mind/Machine Interface (41) with 121 labs, and Hive reserves 122,182 with
stake 1,701 and deadline 1320. Save 779 at [437,512] records TRACE1300.SAV
and verifies 135 earlier files unchanged.

From `tools/behavior-tests`, use either pinned typed projection with the
exact frozen T1290 archive.

```sh
python -m state_trace.post_retirement_t1300_extract \
  --typed "$T1300_TYPED_FACTS" --prior-archive "$T1300_PRIOR_ARCHIVE" \
  --out /tmp/citizen-gaian-my3401.json
```

The command creates a new file and validates its stored read-back. Both
typed inputs produce 5,145,424 bytes with SHA-256
`de726ebb441f5eb9306b105f24de9c0121518ae755a2be8954df9fe745a002a6`.
With those variables and `T1300_RECOVERY_FACTS` set, run
`python -m unittest -v test_post_retirement_t1300`.
