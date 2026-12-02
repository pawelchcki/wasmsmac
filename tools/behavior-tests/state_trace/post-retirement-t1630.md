# Original Crossfire T1620–T1630

MY3721–3731 retains 11 strict settlements, ten ordinary turns, 231 journal
rows, seven faction slots, 37 cities and 2,048 actors per settlement.
The opening four journal actions share the exact report route already
recorded in the T1620 supplement. The archive verifies the prior report
and return receipts and each actual before and after frame digest.

From `tools/behavior-tests`, set `typed_dir` to the owner-projected fixture
directory, `prior` to the frozen MY3721 archive, and `output_dir` to an
existing scratch directory with unused output paths.

```sh
for scope in live mirror; do
  python -B -m state_trace.post_retirement_t1630_extract \
    --typed "$typed_dir/$scope-1630.json" --prior-archive "$prior" \
    --out "$output_dir/$scope-my3731.json" || break
done
```

Set `CROSSFIRE_T1630_TYPED_DIR` and `CROSSFIRE_T1630_PRIOR` to run the private
fixture checks with `python -B -m unittest -v test_post_retirement_t1630`.
The calendar check runs without either variable.

Both outputs are 5,480,418 bytes with SHA-256
`29862179a30a95e83b2d13d27e7f47355ac80cdadf727b01b81a8b9d604222b1`.

`audit.shared_prior_post_save_satellite` supplies location pointers to the
same four actions in the prior archive. The repeat Storm and MY3725 report
have independent acknowledgments, measured paint, 35 counter cells and
paired native Pholus readings at The Hive, slot 0. Digit rectangles and
hashes retain measurement provenance. Each hash covers the UTF-8 compact
JSON array of the measured mask rows. The normalized archive contains no
literal pixel masks.

The eight settled energy receipts cover MY3724–3731. The 73 measured
build announcements preserve the actual action, native site and queue
samples, alongside the separate Satellite Summary readings. The first
post-Storm turn has no named build notice in the recorded sequence.
The Hercules recession preserves its earlier forecast receipt and the
20 observed years between notices. Exact pre-click frame equality is
required for an `input` link.
