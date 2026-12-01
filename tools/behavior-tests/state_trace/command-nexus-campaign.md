# Original Crossfire Command Nexus episode

The [normalized record](command-nexus-campaign-observations/citizen-gaian-command-nexus.json)
contains seven boundaries from one continuous original campaign. Five are
settled map checkpoints. The MY2694 authorization and MY2698 completion
are actual pending modals at native turns 593 and 597 respectively.
The subsequent settled maps read native turns 594 and 598.

| Observed boundary | Native turn | Morgan Industries project / minerals | New Jerusalem project / minerals | Registry entry 1 |
| --- | ---: | --- | --- | --- |
| MY2693 settled | 593 | 478 / 69 | −71 / 90 | Unmeasured |
| MY2694 Peacekeeper authorization | 593 | −71 / 9 | −71 / 132 | Unmeasured |
| MY2694 settled | 594 | −71 / 9 | −71 / 132 | Unmeasured |
| MY2697 settled | 597 | −71 / 38 | −71 / 197 | Unmeasured |
| MY2698 Hive completion | 597 | −71 / 38 | −71 / 8 | Slot 4 |
| MY2698 settled | 598 | 478 / 54 | 128 / 8 | Slot 4 |
| MY2701 settled | 601 | −22 / 24 | −17 / 45 | Slot 4 |

Morgan Industries is Peacekeeper owner 7, city slot 2, native tile
`[37, 53]`. New Jerusalem is Hive owner 2, city slot 4, native tile
`[9, 13]`. Three separate native registry receipts place The Command Nexus
at New Jerusalem, starting at the completion modal and including the
verified T600 map. The earlier checkpoints have no registry witness.
The snapshots do not establish which internal operations changed the
queues or mineral stocks.

The authorization OCR begins with `NEIFLAOH:`, preserved as measured.
Its OK bounds are `[182, 422, 840, 442]` and the actual click is
`[511, 432]`. The separate completion notice reads
`NEW JERUSALEM (HIVE) BUILDS THE COMMAND NEXUS.` Its OK bounds are
`[182, 488, 840, 508]` and the actual click is `[511, 498]`.
There are 14 measured rectangles across the seven stages.
Rectangles and input points use `viewport-pixels-top-left` in the
1024×768 frame. All seven faction slots and native actor, city and queue
positions use the recorded staggered 40×80 `original-map-tile` space.
The full terrain is represented by its digest.

The package retains the T590 / MY2691 and T600 / MY2701 Save Game
receipts, including their sizes of 233,880 and 234,876 bytes and full
digests. The bounded trace contains no fresh-load repeat.

## Owner reproduction

Run from `tools/behavior-tests`. Supply the owner-only T600 **seal
directory** containing the manifest, rather than the parent campaign
bundle. The extractor reads the pinned source receipts, checks the
sealed saved bytes and the resulting archive hash, then creates a new
normalized file without overwriting existing output.

```sh
python3 -B -m state_trace.command_nexus_campaign_extract \
  --root /owner/local/retirement-continuation-600-seal \
  --out /owner/local/command-nexus-normalized.json
```

Accepted SHA-256
`50adebcdaa3632f16935ec0b85a8711eafb16a1808a346780e82bbf39aac0b12`.

```sh
python3 -B -m unittest test_command_nexus_campaign test_original_campaign_verify
```
