# Original campaign expansion from Turn 680 through Turn 690

The uninterrupted Alien Crossfire campaign starts at the real Turn 680
save and ends at the original Turn 690 save. The archive covers 30 stages,
16 distinct native worlds, 11 settled years, 70 measured paint or control
rectangles, and all seven faction slots. The original verified save maps
retain the receipt hashes and native actor, city and queue coordinates.
[Normalized continuation](post-retirement-campaign-observations/citizen-gaian-my2791.json)

The original World Map click at (800,657) moves the native camera target
from (14,58) to (3,39). The painted Children of Earth label is measured
separately from the projected map click at (384,288). After city control
returns to the map, the native camera centers at (0,38). The original
secondary click at (528,312) opens the menu. The trace measures its
Activate Units Here row [529,333,782,353], all eight original stack
labels, focus paint, and the original confirmation.

The same moving Colony Pod appears under per-checkpoint native slots 85,
84 and 83. Two ordinary keypad east inputs move from (0,38) to (2,38)
and then (4,38), each using three native movement units and clearing
selection. The next ordinary turns restore the selected Pod with zero
movement spent before each next action. Both target tile item changes
are measured. Slots may be compacted by the original runtime.

At native 683, the real Construct Base input opens naming. The original
name is verified by native readback and later city-title paint. Confirming
it consumes the Pod at (4,38) and creates city 46, Resplendent Oak, with
population one, one worker, project 65 and no mineral stock. The
Chief Librarian notice, its real original OK, and the new city control
each have distinct checkpoints. The pre-founding MY2783 frame yielded no
recognized mission-year glyph at the expected location. Its same-year
post-founding return has a measured year glyph, with its own frame hash.

The first next turn awards Pre-Sentient Algorithms and offers three
measured research cards. The campaign selects Fusion Power through the
middle card [352,158,668,636] and records research target 10. Hive gains
technology 34 in MY2784 and 71 in MY2790. At Turn 690 Children of Earth
has population seven, Resplendent Oak has population three and eight
minerals, and human Fusion Power research has 22 accumulated labs.

From the behavior-tests directory, owner reproduction opens only the
sealed private original files. The normalized archive is verified at
SHA-256 `0ae9d673fe6fc854800bf7dd15d5a3dab76009d5a9cd12d1963919d88caeac37`.

```sh
python3 -B -m state_trace.post_retirement_t690_extract \
  --root /owner/local/retirement-continuation-690-seal --out /owner/local/t690.json
python3 -B -m unittest test_post_retirement_t690 test_post_retirement_t680
```
