# Original Crossfire T1600–T1610

The archive covers MY3701–3711 in the authenticated recovery epoch and
overlaps the frozen MY3701 settlement and Save anchor. It retains 11 strict
settlements, ten ordinary turns, 220 journal rows, seven faction slots,
37 cities and 2,048 actors per settlement.

From `tools/behavior-tests`, set `typed_dir` to the owner-projected fixture
directory, `prior` to the frozen MY3701 archive, and `output_dir` to an
existing scratch directory with unused output paths.

```sh
for scope in live mirror; do
  python -B -m state_trace.post_retirement_t1610_extract \
    --typed "$typed_dir/$scope-1610.json" --prior-archive "$prior" \
    --out "$output_dir/$scope-my3711.json" || break
done
```

Set `CROSSFIRE_T1610_TYPED_DIR` and `CROSSFIRE_T1610_PRIOR` to run the private
fixture checks with `python -B -m unittest -v test_post_retirement_t1610`.
The calendar check runs without either variable.

The two outputs match at 5,466,155 bytes and SHA-256
`9974df5857fca482a0bf992d6e67c7771c3a280193fb3e51ff042f9bfd16306a`.

The Storm episode retains the measured notice and actual acknowledgment.
The same-year report retains 35 cells, corrected and preliminary OCR,
digit bounds, and the original project and return receipt hashes.
The separately encoded report and return each have their own digest.
The typed proof provides the paired native Pholus receipt references.
It exposes no independently re-readable pending project registry in this
archive. The five settlement energy readings cross-check the typed city
receipts and strict worlds. The 68 build observations preserve each site,
queue, measurement and acknowledgment as announcements within this window.

An `input` link requires the measured paint digest to match the actual
pre-click frame digest. The Storm and other differing sources preserve
their separate hashes for the owner’s regional geometry pass.
