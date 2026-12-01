# Original Crossfire T890–T900

This continuation preserves eleven settled worlds from MY2991 through
MY3001 and 17 named original stages. It retains all seven faction slots,
native actor and city locations, queue and research readbacks, both
numbered saves, scoped terrain, and measured original viewport geometry.
The eight-stage construction audit links directly to the native reads.

At native 891, the original Former at (0,32) is slot 92, home 39. The
original secondary mouse receipt records (384,144) before the measured
Activate [511,215] control. The location index preserves that point and its original
receipt as a separate input. The location index identifies all eight calculated canvas centers as
native map projections.

The complete unroaded Terraform menu includes BUILD ROAD (1 TURNS) and
CONSTRUCT TUBE TO. A direct BUILD MAG TUBE row appears in the roaded
menu. The actual Build Road click [315,131] immediately adds item bit
0x4, changing 0x20108402 to 0x20108406. Order and work read zero,
movement spent reads six, and the original HUD shows Farm, Road.

At native 892 and after movement reset, the actual direct Build Mag
Tube click [315,151] starts order 10 and work two. The next work sample
is four. The order and work clear at native 894, and the tile becomes
0x2010840E by adding bit 0x8. The Farm and Road bits remain. The
original HUD shows Farm, Mag Tube, followed by a separate movement
recovery sample.

All 24 scoped original journal points are retained, including ten Turn
Complete inputs. Six use matching settled map geometry. For the other
four, the extractor attaches a link to the named pre-input stage only
if its Turn Complete crop matches the corresponding measured canonical
crop in RGB. The road-completion frame matches its canonical HUD crop. The other three
named sources retain their original unlinked journal points.

At native 901 the target Former is slot 90 at (0,32), and the second
Former is slot 101 at (0,38), both with direct home 39. The final original
census is 41 cities and 280 actors. Gaians have two cities and 12 actors,
Hive has 39 cities and 257 actors, and the native neutral count is 11.
Final research is Gaian 42 with 123 labs and Hive 88 with 201.

Run from tools/behavior-tests. The output is a new normalized file outside
the owner seal. The extractor prints its SHA-256 and accepts
--expected-sha256 after independent pinning.

    python3 -m state_trace.post_retirement_t900_extract --root "$T900_SEAL" --out "$NORMALIZED_JSON"
    PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v test_post_retirement_t900

The expected public archive path is
state_trace/post-retirement-campaign-observations/citizen-gaian-my3001.json.
Save900 has 242864 bytes and SHA-256
56bf2214fa6537c006de81c631b76961a214996e685f944ab22d9cf3bc017f07.
Two independent owner extractions produced normalized SHA-256
cb732c008f8c8f3ccc7dca6a868cf367fd75af122d4a16cd54369495d74149bc.
