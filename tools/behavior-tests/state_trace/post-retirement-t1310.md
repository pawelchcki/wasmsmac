# Original Crossfire T1300–T1310

This tranche overlaps the frozen MY3401 map and Save 779 in the same recovery
epoch. It retains 11 strict settlements through MY3411, all seven factions,
37 cities and 2,048 actors per map, and journal entries 785–867 including ten
ordinary turns. The five same-year Workshop actions 780–784 are recorded
separately. Clean Reactor preview quotes rose from 48 to 72, and Cancel
returned the same persistent world according to the typed witness.

At Children of Earth [0,38], native slot 35, the MY3408 Network Overload
notice records Mind/Machine Interface (41) still selected, with labs at 187
in three preceding samples, zero at the notice, and 11 at first settlement
after the acknowledgment and riot. Action 837 [511,352] and measured OK
[181,342,841,362] retain distinct frame receipts. The typed facility
readback shows Node 8 absent in both Gaian cities. This is a sampled facility
observation. The archive retains the typed flags without the facility bytes.

The archive also records three Morgan Collections orbital notices, the
MY3410 Hercules recession notice twenty mission years after the paired
approach, and the MY3402 reserve observations of 124,007 pending and 31,001
settled at the same stake and deadline. These are bounded observations.

The final map records Oak queue 74 with one mineral, Gaian target 41 with
44 labs, and Hive reserves 53,682 with stake 1,701 and deadline 1330.
Original Save 867 at [437,512] verifies 136 earlier files unchanged.

From `tools/behavior-tests`, use either pinned typed projection and the exact
frozen T1300 archive.

```sh
python -m state_trace.post_retirement_t1310_extract \
  --typed "$T1310_TYPED_FACTS" --prior-archive "$T1310_PRIOR_ARCHIVE" \
  --out /tmp/citizen-gaian-my3411.json
```

The command creates a new file and validates its stored read-back. Both
typed inputs produce 5,151,839 bytes with SHA-256
`4e83c9f076226265fb4b3aa7f5d54542ffc9a7b76e468083d1039cd1265591aa`.
With those variables and `T1310_RECOVERY_FACTS` set, run
`python -m unittest -v test_post_retirement_t1310`.
