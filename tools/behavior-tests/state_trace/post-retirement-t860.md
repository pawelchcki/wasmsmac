# Original Alien Crossfire T850–T860 continuation

The owner-only extractor verifies the exact 49-file seal
`cfd1d3cf1fc9e35a2287b68b2847af421d06a1a5fcbdbbd49ce1f2ea8ee5f277`
and original follow-on proof
`910b72bf407cda528f3cbf4b96fa170f1a6a6c5ace9327139f640f52bb504346`.
It verifies individual sizes, checksums and ownership before projecting
the 11 settled native worlds at n851–861 and 11 direct named project
receipts. The named save-edge native and terminal witnesses are retained.
The extractor writes normalized JSON outside the owner seal.

Original Aerospace Complex remained queued as −29 in Children of Earth
(0,38), with mineral stock 49 through 59, rising by one at every sampled
year. The directly observed installed facility list was [1,3,4,6,7].
Facility 29 was absent. The Living Refinery remained installed at Society
Grid (17,13), registry base slot 26. The named records preserve the
actual queue, waiting list, stock and measured facility data for each
site. These readings describe original state without assigning an AI
cause to queue or stock changes.

The annual native research receipts had no new owned technology IDs.
At n861 Gaian target 40 was Photon/Wave Mechanics with 113 accumulated,
and Hive target 88 was Transcendent Thought with 2030 accumulated.
The final map was modal 0 with 41 cities, 211 units and all seven native
faction slots. The extractor preserves the native actor coordinates.
Both save receipts and their binary bytes are checked. TRACE860 was
239276 bytes with SHA-256
`2e46700a8ee4bcdb96cddf761db46fc15ef930d057679b6878c599c7e2727950`.

The sanitized summary includes settled HUD paint at physical 1024×768
and ten explicit Turn Complete journal clicks. The extractor binds each
recorded point to the matching pre-input year and checks containment
in the measured Turn Complete rectangle. A journal frame checksum, when present, stays
separate from the settled map checksum. A missing or incomplete series
yields no click links. HUD geometry alone supplies no inputs.

## Extract and validate

Run from the checkout root. The seal directory and files must be owned
by the runner and inaccessible to group or other users.

```sh
export PYTHONPATH=tools/behavior-tests
export PYTHONDONTWRITEBYTECODE=1
python3 -m state_trace.post_retirement_t860_extract \
  --root /owner-only/t860-seal --out /owner-only/t860-normalized.json
python3 -m state_trace.post_retirement_t860_extract \
  --validate /owner-only/t860-normalized.json
python3 -m unittest discover -s tools/behavior-tests -p 'test_post_retirement_t860.py'
```

The accepted normalized archive has SHA-256
`36f3590fd15215fc2262e51e78b5e16a9a275db27dbcf461caf378e8f7b9988a`.
Pass it as `--expected-sha256` to compare a fresh extraction.
