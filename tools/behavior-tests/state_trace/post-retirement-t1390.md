# Original Crossfire T1380–T1390

The authenticated recovery epoch overlaps the frozen MY3481 map and Save
1446. Eleven strict settlements through MY3491 retain all seven faction
slots and 37 cities each. MY3487 has 2,047 observed actors, 13 Gaian and
2,034 Hive. The other ten maps have 2,048 each. Journal entries 1447–1527
include ten ordinary turns.

The Morgan Collections notices retain their prior and pending native queues,
measured paint, and exact acknowledgments for Sky Hydroponics Lab, Nessus
Mining Station and Orbital Power Transmitter. The raw native turn and
notice year are preserved separately. The MY3490 Hercules recession
receipt pins the MY3470 approach source by SHA-256, twenty observed mission
years earlier. Recession acknowledgment 1511 and measured paint retain
separate frame receipts because their hashes differ.

The final map records Oak queue 74 with 12 minerals, Graviton Theory (21)
with 275 labs, and Hive reserves 260,556 with stake 1,701 and deadline 1410.
Save 1527 at [437,512] verifies 144 earlier files unchanged.

From `tools/behavior-tests`, use either pinned typed projection with the
exact frozen T1380 archive.

```sh
python -m state_trace.post_retirement_t1390_extract \
  --typed "$T1390_TYPED_FACTS" --prior-archive "$T1390_PRIOR_ARCHIVE" \
  --out /tmp/citizen-gaian-my3491.json
```

The command creates a new file and validates its stored read-back. Both
typed inputs produce 5,143,486 bytes with SHA-256
`4c0fae3ef1551238bbd45f9921872ca31f201782652485e933c9804023310d56`.
With those variables and `T1390_RECOVERY_FACTS` set, run
`python -m unittest -v test_post_retirement_t1390`.

The adjacent original Market acknowledgment is action 1509. The original
pending frame at 1510 and the pre-click frame at 1511 both paint the separate
Chief Planetologist recession. Exact RGB regions tie its title, text and OK to
action 1511 while retaining the different whole-frame digests.
