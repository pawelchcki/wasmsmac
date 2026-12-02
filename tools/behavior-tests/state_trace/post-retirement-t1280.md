# Original Crossfire T1270–T1280

The authenticated recovery epoch overlaps the frozen MY3371 settlement and
original Save 540. The tranche preserves 11 strict settlements through
MY3381 with seven factions, 37 cities and 2,048 actors each, plus journal
entries 541–619 and ten ordinary Turn Complete actions.

Ten Market and nine routine Civil Disorder records retain their measured
frame receipts. The MY3375 special episode retains Chief Economist action
564, Sunspot OK action 566, and the two distinct Civil Disorder phases linked
to actions 568 and 569. The Sunspot measurement and actual pre-click frame
have different hashes. The archive keeps the original painted notice and the
journaled click without a same-frame control link. Market actions 603 and
612 retain their actual journal years separately from the notice scope.
Hive reserve was 53,089 at MY3374 settlement and 57,352 at each of the next
five sampled phases. The visible notice records the reported communications
disruption. Its effect on diplomacy was unmeasured.

The last map records Oak design 74 with five minerals, Gaian Bio-Engineering
(50) with 220 labs, and Hive reserves 73,280 with stake 1,701 and deadline
1300. Original Save action 619 at [437,512] records TRACE1280.SAV with
133 existing files verified unchanged. Named and actual pre-click Save
frames keep distinct receipts and the supplied matched control-region hashes.

Run from `tools/behavior-tests` using either pinned typed projection and the
exact frozen T1270 archive.

```sh
python -m state_trace.post_retirement_t1280_extract \
  --typed "$T1280_TYPED_FACTS" --prior-archive "$T1280_PRIOR_ARCHIVE" \
  --out /tmp/citizen-gaian-my3381.json
```

The command creates a new file and validates its stored read-back. Both
typed inputs produce 5,144,078 bytes with SHA-256
`c02bb7c9e867796277204848adb6eff7e7d9513dd00b190dcce04f62f5d36170`.
With the source and prior variables above and `T1280_RECOVERY_FACTS` set,
run `python -m unittest -v test_post_retirement_t1280`.
