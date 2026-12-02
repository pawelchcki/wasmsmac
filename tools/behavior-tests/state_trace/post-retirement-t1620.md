# Original Crossfire T1610–T1620

MY3711–3721 contains 11 strict settlements, ten ordinary turns, 95 journal
rows, seven faction slots, 37 cities and 2,048 actors per settlement.
The main journal ends at the original cadence Save action 3743.

From `tools/behavior-tests`, set `typed_dir` to the owner-projected fixture
directory, `prior` to the frozen MY3711 archive, and `output_dir` to an
existing scratch directory with unused output paths.

```sh
for scope in live mirror; do
  python -B -m state_trace.post_retirement_t1620_extract \
    --typed "$typed_dir/$scope-1620.json" --prior-archive "$prior" \
    --out "$output_dir/$scope-my3721.json" || break
done
```

Set `CROSSFIRE_T1620_TYPED_DIR` and `CROSSFIRE_T1620_PRIOR` to run the private
fixture checks with `python -B -m unittest -v test_post_retirement_t1620`.
The calendar check runs without either variable.

Both outputs are 5,266,466 bytes with SHA-256
`f7f51d6132ca92a3b4ebc5dfffa038c9cf09c5b32a14ddbcb7b039ca37b05749`.

`audit.post_save_original_satellite` holds the separately scoped actions
3744–3747, the 40-member typed receipt index, actual before and after frame
digests, both native project readings and the measured 35-cell report. The
five glyph rectangles for `18/18` retain the transcription and failed OCR
votes. Each glyph has a `mask_receipt` with its measured width, height and
SHA-256 of the UTF-8 compact JSON array of original mask rows. The two
observed eights have equal hashes. The archive omits all literal masks. The repeated render pair and repeated report-world pair each match by
size and digest. The owner-attested native return has its own receipt and
serialization digest. The report and return each place the Pholus Mutagen at
The Hive, slot 0, and preserve the matching city queue.

The earlier post-storm report is referenced by its frozen T1610 receipt.
The eleven Power Transmitter announcements retain individual site and queue
readings in the main window. An `input` link requires the measured paint
digest to match the actual pre-click frame digest.
