# Append-only original campaign continuation

The [tail tool](original_campaign_tail.py) anchors to the accepted
[T280 campaign](original-campaign-observations/citizen-gaian-farm-turn-280.json)
with canonical SHA-256
`20de042c37659c64308c31ba477256297474cc901aa280e9ea904dbba390459b`.
It compares every earlier turn, milestone save receipt, prototype
registry, and supplemental checkpoint using canonical JSON. The new
session and source provenance must match the earlier archive. The
full-scope HUD receipt digest is stored separately in the tail.

The append file contains settlements from T281 onward, new ten-turn
Save Game receipts, and only prototype registries absent from the base.
Any append-only additions to the shared extractor's declared human
geometry and native checkpoints use their existing schema. Each turn
keeps the existing all-faction research, queues, actors, city positions,
painted HUD, and source digests. The validator reconstructs the complete
normalized campaign and checks the boundary with the shared validator.

## Owner extraction

From `tools/behavior-tests`, pass the sealed owner-only source directories
and a new output file. T470 is MY2571.

```sh
python3 -B -m state_trace.original_campaign_tail extract \
  --campaign /owner/sealed/campaign --saves /owner/sealed/saves \
  --through 2571 --out /owner/output/citizen-gaian-farm-tail-470.json

python3 -B -m state_trace.original_campaign_tail validate \
  /owner/output/citizen-gaian-farm-tail-470.json
```

This offline command reuses `original_campaign_extract.extract` and its
Save Game verifier. It requires the complete receipt and frame timeline
through the requested year, the action journal, and a measured
`hud-through-2571.private.json` for that same scope. The existing
`state_trace/original_campaign_hud.py` is the owner-side HUD measurement
tool. Missing frames, HUD glyphs or bounds, receipts, and differences in
earlier normalized rows stop packing. The tail contains only normalized
data and hashes. The tool does not launch the original or alter its
source receipts. It refuses to overwrite an existing output.

If the owner already has a full normalized continuation, pack it
without accessing the source directories:

```sh
python3 -B -m state_trace.original_campaign_tail pack /owner/output/full-470.json \
  --out /owner/output/citizen-gaian-farm-tail-470.json
```

Use `materialize(base, tail)` from the module to reconstruct a validated
in-memory document for downstream tools. Asset-free checks:

```sh
python3 -B -m unittest test_original_campaign_tail test_original_campaign_extended test_original_campaign_verify
```
