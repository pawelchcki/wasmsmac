# Original Alien Crossfire compact Politics and next-turn activation

Two independent original Alien Crossfire sessions record the Gaian Social
Engineering panel at 800×600. The private faction source uses the same
Doctrine: Loyalty token and 100-credit addition as the
[original 1024×768 activation route](../state_trace/social-politics-activation.md).
The recorder guards the source hashes and verifies native technology ID 43
and the original 111-credit opening.

The Politics row offers Frontier and Police State. Police State occupies
[177, 62, 322, 82]. Clicking it selects the draft and paints a three-line
tooltip at [126, 20, 373, 62]. The tooltip covers the Politics heading.
The trace stores the tooltip's measured frame, line rectangles and
text fingerprints. The Efficiency value changes from +2 to red 0.
Support changes from 0 to green +2, and Police changes from -1 to green +1.

Reset and Cancel each restore the Frontier draft. Choosing Police State and
clicking OK keeps 111 credits and places Police State in the original pending
native model. Frontier stays active for MY2101. Holding the only ready human
unit advances the turn. In MY2102 Police State is active
at 112 credits and zero observed upheaval cost. Reopening the panel paints the
same rating values in the regular dark ink. Closing retains the active model.

The 13 checkpoints record 981 painted rectangles, 464 registered client and
local rectangles, and 182 base and unit points. All seven factions' world,
Social Engineering and allocation fields are sampled at each checkpoint.
The human keeps 50/0/50, and several rivals adjust their allocations during
ordinary turn advancement. Rectangles use a top-left origin with exclusive
right and bottom edges. The case covers the declared funded opening and
one turn. Raw screenshots and original faction bytes stay private.

[Case](cases/crossfire-social-politics-viewport.json) ·
[Original observations](observations/smacx-gog-2.0-crossfire-social-politics-viewport.json)

## Re-record

Use the private original assets and pinned Wine setup from
[compact Social Engineering](crossfire-social-viewport.md).

```sh
PYTHONPATH=tools/behavior-tests python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/ui/cases/crossfire-social-politics-viewport.json \
  --command 'python3 tools/behavior-tests/ui/crossfire_social_politics_viewport_original.py --assets /path/to/original --wine /path/to/wine --artifacts /tmp/smac-crossfire-compact-politics-raw' \
  --output /tmp/smac-crossfire-compact-politics.json --repeat 2 --jobs 1 --timeout 600
python3 -m unittest discover -s tools/behavior-tests -p 'test_crossfire_social_politics_viewport.py'
```
