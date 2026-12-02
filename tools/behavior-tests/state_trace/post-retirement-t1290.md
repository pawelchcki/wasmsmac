# Original Crossfire T1280–T1290

The authenticated recovery epoch overlaps the frozen MY3381 settlement and
original Save 619. This tranche retains 11 strict settlements through MY3391
with seven faction slots, 37 cities and 2,048 actors each. It preserves
journal entries 620–704, ten ordinary turns, and ten Market and Civil
Disorder pairs.

The MY3386 restoration notice follows the pinned MY3375 disruption notice
by eleven displayed mission years. The supplemental geometry archive
links the original restoration action 654 and Hercules forecast action
684 by exact measured RGB regions. Each retains separate named and
actual pre-click frame hashes. These notices establish the recorded
chronology and wording.

Bio-Engineering (50) was awarded at 319 labs after a prior settlement at
308. The award and chooser evidence retain the cleared target, measured
unlocks and all three cards. Actual action 691 chose Mind/Machine Interface
(41) and the original readback reports zero labs. The Hive authorized the
Longevity Vaccine at The Hive [1,3], slot 0, with its queue changing from
162/11222 to −84/11262. At authorization the installed registry was −1.
The notice scope is MY3391, while native turn 1290 and the actual action
695 journal year are retained independently.

The last map records Oak design 74 with nine minerals, Gaian target 41
with 11 labs, and Hive reserves 96,089 with stake 1,701 and deadline 1310.
Original Save 704 at [437,512] records TRACE1290.SAV and 134 existing files
verified unchanged.

From `tools/behavior-tests`, use either pinned typed projection and the exact
frozen T1280 archive.

```sh
python -m state_trace.post_retirement_t1290_extract \
  --typed "$T1290_TYPED_FACTS" --prior-archive "$T1290_PRIOR_ARCHIVE" \
  --out /tmp/citizen-gaian-my3391.json
```

The command creates a new file and validates its stored read-back. Both
typed inputs produce 5,150,225 bytes with SHA-256
`44dde9e3148fd926a4d6b6c2e7855f4cd766b5444294ed3a50a74344a18cf1d5`.
With those variables and `T1290_RECOVERY_FACTS` set, run
`python -m unittest -v test_post_retirement_t1290`.
