# Original Crossfire T1260–T1270

The authenticated recovery epoch spans MY3361–3371. The frozen T1260 archive
anchors the first strict map and Save action 457. This tranche retains eleven
strict maps with all seven factions, 37 cities and 2,048 actors per map.
The ordinary journal contains 73 entries (468–540), including ten Turn Complete
actions. Market and Civil Disorder measurements retain their own frame
receipts. A control link requires the matching actual pre-click frame.

The same-year Workshop check stays in `audit.same_year_armor_extension`.
It preserves actions 458–467, helper and seal receipts, and the typed
unchanged-world proof after Cancel. The original picker showed Resonance 3
Armor and the draft selected armor ID 11 at [403,405]. Cancel at [727,525]
left Oak on design 74 with 13 minerals. The extension records this scoped
draft observation. At MY3371 Oak still queues design 74 with one mineral,
Gaia has Bio-Engineering (50) with 110 labs, and Hive has 45,133 reserves
with stake 1,701 and deadline 1290.

Save action 540 at [437,512] records TRACE1270.SAV with 132 prior files
verified unchanged. The named measurement and actual pre-click frame
retain independent receipts and the supplied matched control-region hashes.

Run from `tools/behavior-tests` using either pinned owner typed projection
and the exact frozen T1260 normalized archive.

```sh
python -m state_trace.post_retirement_t1270_extract \
  --typed "$T1270_TYPED_FACTS" --prior-archive "$T1270_PRIOR_ARCHIVE" \
  --out /tmp/citizen-gaian-my3371.json
```

The command creates a new file, reads it back and validates the stored
archive. Both typed inputs produce 5,138,310 bytes with SHA-256
`762794f6ae0b062714687d8721dda08e42f9b892149b56d610b59397427fef00`.
With the source and prior variables above and `T1270_RECOVERY_FACTS` set,
run `python -m unittest -v test_post_retirement_t1270`.
