# Original Crossfire T1310–T1320

This tranche overlaps the frozen MY3411 map and Save 867 in the same recovery
epoch. It retains 11 strict settlements through MY3421 with all seven factions,
37 cities and 2,048 actors each. Journal entries 875–947 include ten ordinary
turns.

The separate same-year journal retains actions 868–874 at Children of Earth
[0,38]. Network Node (8) was focused at picker index 13, with painted labels
“-No Minerals-” and “Labs Bonus”. The picker Cancel and subsequent city OK
returned to the same persistent world according to the typed witness.
Measured picker geometry and stage frame receipts are retained separately
from action points. Installation and its effects were outside this scope.

The Oak audit retains 81 source-pinned worlds and ten observed mineral
rollovers from 15 to 1, with queue 74 and zero observed Gaian design-74 actors
in those samples. This is a sampled census and queue history. The final map
records Oak queue 74 with five minerals, Gaian target 41 with 154 labs, and
Hive reserves 80,134 with stake 1,701 and deadline 1340.

Save 947 at [437,512] verifies 137 earlier files unchanged. The typed input
pins the Save transport receipt by digest and omits the transport ACK ordinal.

From `tools/behavior-tests`, use either pinned typed projection with the
exact frozen T1310 archive.

```sh
python -m state_trace.post_retirement_t1320_extract \
  --typed "$T1320_TYPED_FACTS" --prior-archive "$T1320_PRIOR_ARCHIVE" \
  --out /tmp/citizen-gaian-my3421.json
```

The command creates a new file and validates its stored read-back. Both
typed inputs produce 5,171,845 bytes with SHA-256
`a7ce03e86fe8efb4fd3e5830bc21e458b2867cc656f2489430378a41024101dd`.
With those variables and `T1320_RECOVERY_FACTS` set, run
`python -m unittest -v test_post_retirement_t1320`.
