# Original Crossfire T1320–T1330

The authenticated recovery epoch overlaps the frozen MY3421 settlement and
Save 947. The archive retains 11 strict settlements through MY3431 with all
seven factions, 37 cities and 2,048 actors each. Journal entries 948–1030
include ten ordinary turns.

The MY3429 Socialism Tunnels notice identifies Hive slot 18 at [5,3].
The sampled map Solar Collector count changes from seven to five. Both
[3,3] and [4,2] are inside the independently calibrated city radius,
lose only item bit 64 in the compared rows, and retain the new values in
the two later strict samples. The separate MY3430 Oak notice accompanies
an observed change at [4,38] from 537957379 to 537956355, clearing bit 1024.
The paired receipt records persistence at settlement. The archive emits
the scoped tile rows and the count of other item and flag comparisons.
It preserves the original notice and action frame digests separately for
actions 1007 and 1016. Three Morgan Collections orbital notices match
their actual pre-click frames.

The final map records Oak queue 74 with nine minerals, Gaian target 41 with
264 labs, and Hive reserves 104,825 with stake 1,701 and deadline 1350.
Save 1030 at [437,512] verifies 138 earlier files unchanged.

From `tools/behavior-tests`, use either pinned typed projection with the
exact frozen T1320 archive.

```sh
python -m state_trace.post_retirement_t1330_extract \
  --typed "$T1330_TYPED_FACTS" --prior-archive "$T1330_PRIOR_ARCHIVE" \
  --out /tmp/citizen-gaian-my3431.json
```

The command creates a new file and validates its stored read-back. Both
typed inputs produce 5,150,764 bytes with SHA-256
`024644754d127408ad2da38e85b426363efee9f4fbb8cd0ed71aa2e0614a5d70`.
With those variables and `T1330_RECOVERY_FACTS` set, run
`python -m unittest -v test_post_retirement_t1330`.
