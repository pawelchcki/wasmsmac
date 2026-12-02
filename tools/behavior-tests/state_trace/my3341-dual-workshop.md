# Original MY3341 two-ability Workshop and Oak queue

This same-year operation starts at the frozen T1240 endpoint and ends on
the original return map at native turn 1241. The native draft has Infantry,
Hand Weapons, No Armor and Fission. The displayed quote reads 8 with no
abilities, 8 with Hypnotic Trance and 16 with High Morale also selected.
The visible order changes from Trance/Morale to Morale/Trance on Apply.
Apply adds native slot 74, Trained Scout Infantry, with stored cost 2,
zero capacity and prototyped status. The previous 185 designs match.

The Oak picker at [4,38] shows design 74 at catalogue index 2 with
“6 turns.” The original confirmation changes its queue from 72 to 74
with five minerals and an empty waiting queue throughout. The typed
native comparison shows only the new registry entry and the Oak project
change in the city and queue rows. The separate owner comparison attests
unchanged diplomacy, terrain, entity locations and selection. There is
no subsequent turn or unit birth in scope. Neural Grafting's unlock
text remains a prior observation.

There are 24 original inputs, including 22 pointer transports and two
key-only routes. The 18 measured stages preserve 278 viewport elements.
The 17 input-control links require the measured frame to match the
actual pre-click frame exactly. The final named map frame and the last
action's after-frame remain independent. Native tile coordinates and
local Workshop rectangles are separate from physical viewport bounds.

From tools/behavior-tests, use the same frozen T1240 archive for both
owner-projected typed inputs. Write to new output paths.

```sh
python -m state_trace.my3341_dual_workshop_extract \
  --typed "$MY3341_TYPED_FACTS" --prior-archive "$MY3341_PRIOR_ARCHIVE" --out "$OUTPUT"
python -m state_trace.my3341_dual_workshop_extract \
  --typed "$MY3341_RECOVERY_FACTS" --prior-archive "$MY3341_PRIOR_ARCHIVE" --out "$MIRROR_OUTPUT"
cmp "$OUTPUT" "$MIRROR_OUTPUT"
python -m unittest -v test_my3341_dual_workshop
```

Export the three input variables for the focused tests. Both inputs produce
1,565,782 bytes, SHA-256
fc885a45bad633337602fef0996494833b1c809c6c9b73c696de3203f8fa2c7c.

The [additional measured Workshop and city geometry](recovered-campaign-observations/citizen-gaian-my3341-dual-workshop-and-oak-geometry.json) retains exact pre-click control evidence for the Chassis button, Oak locator row, Zoom, Change, and the final city OK. Each has a named measurement source and an actual original input frame. The matched RGB regions bind all five controls across their respective verification frames. Independent owner copies produced `f6da866be00ca85c5a394001bf425f8834618a2caf89404b9647ee3ca56ae8fd`.
