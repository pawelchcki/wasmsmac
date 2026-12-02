# Original Alien Crossfire T1240–T1250

The continuing recovery epoch contains 11 strict settlements from MY3341
through MY3351. The frozen T1240 endpoint and Save action 277 establish the
strict MY3341 anchor at Oak queue 72 and stock 5. The distinct frozen
Workshop endpoint follows its own 24 actions (278–301) at the same native
turn. That endpoint has Oak queue 74 and stock 5. The typed post-queue
native rows and receipt match the frozen Workshop artifact. Ordinary
action 302 starts from the post-queue boundary. The milestone Save bytes
remain anchored to the earlier strict stage.

The location index contains 22,962 native positions, 41 viewport pointer
inputs and 297 measured rectangles. The separate geometry archive pins
260 Civil Disorder rectangles directly to their 20 original pre-input
frames. Oak's five sampled map positions are indexed with the original
frame, production and modal fields. The MY3342 Market bounds retain
their separate measured source.


The current journal retains 73 rows (302–374), including ten ordinary
turns. Ten Market and ten Civil Disorder receipts preserve their native
sources and measured viewport geometry. The MY3342 Market frame differs
from its action pre-frame and remains unlinked. The other 29 notice inputs
have exact matching frame digests.

The five MY3347 Oak stages preserve the original frame and checkpoint
hashes, native clocks and modal fields. Queue 74 holds at stock 15
through the selected Civil Disorder stage, then has stock 1 at settlement.
All five samples count 2048 actors and zero Gaian design-74 actors.
The trace records these samples without inferring a birth or allocation
mechanism. At MY3351 Oak queue 74 has stock 9, Gaian Field Modulation is
target 79 with 198 labs, and Hive has reserve 63569, stake 1701 and
deadline 1270. Save action 374 has separate named and actual frame
receipts and records 130 unchanged preceding files.

From tools/behavior-tests, run once per typed bundle with the same frozen
T1240 and Workshop archives. Write to new output paths.

```sh
python -m state_trace.post_retirement_t1250_extract \
  --typed "$T1250_TYPED_FACTS" --prior-archive "$T1250_PRIOR_ARCHIVE" \
  --workshop-archive "$T1250_WORKSHOP_ARCHIVE" --out "$OUTPUT"
python -m state_trace.post_retirement_t1250_extract \
  --typed "$T1250_RECOVERY_FACTS" --prior-archive "$T1250_PRIOR_ARCHIVE" \
  --workshop-archive "$T1250_WORKSHOP_ARCHIVE" --out "$MIRROR_OUTPUT"
cmp "$OUTPUT" "$MIRROR_OUTPUT"
python -m unittest -v test_post_retirement_t1250
```

Export the four input variables for the focused tests. Both typed inputs
produce 5,597,175 bytes, SHA-256
56f8d9f0775f6b43391cd23dd039e55ee2a57ea8ea40aa27077bfa39fe421201.
