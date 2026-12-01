# Original New Jerusalem workforce and facility choices

In the original Alien Crossfire campaign, Believer city New Jerusalem remains
at native city slot 5, owner 6, tile `[9, 13]` across MY2372–2412. Between
MY2377 and MY2385, the settled project alternates between Research Hospital
and Hab Complex. Workers alternate between six and seven at population seven,
with one Doctor when six tiles are worked. The mineral store advances by
seven across each two-year pair. From MY2385 through MY2387 the original retains
Research Hospital while the workforce still changes six to seven to six.
Those snapshots establish separate observable project and worker transitions.

MY2396 shows Hab Complex with 77 minerals and population seven. On MY2397 the
selected project becomes Missile Infantry (native design 386) with four
minerals. The city grows to population eight on MY2400. Separate fresh original
loads of the actual T290 and T300 saves show facility 24 Hab Complex absent at
MY2391 and installed at MY2401. The installer call and its exact year remain
unobserved. The reloads match primary native factions, cities, units, queues,
terrain, designs and directed relationships. The last-dialog peer resets from
7 to 0 in both fresh processes.

Live read-only installed-facility measurements cover MY2404–2412. New
Jerusalem's Command Center (27) is already absent at the first one. Hologram
Theatre (11) is present through MY2409 and absent on MY2410. On that same
settled transition, the city changes from four workers and four Doctors to
eight workers. The cause of the removed facilities and the AI's scoring remain
unobserved. The actual recorded view never measured this foreign city panel.
The original Load selector and summary contribute measured viewport controls.

The 41 primary records keep the target city positions, projects, workforce,
research and proven source digests for every year. Eighteen checkpoints also
retain every native actor, city, queue, faction, relation and design with
complete owner and location association. The nine live facility measurements
and two fresh Load screens keep their own provenance. Tile coordinates are the
native staggered `(x, y)` grid. Observed viewport controls use half-open pixel
rectangles from the top left of the original 1024×768 client. The private
source material stays owner-only.

```sh
python3 tools/behavior-tests/state_trace/new_jerusalem_campaign_record.py validate \
  tools/behavior-tests/state_trace/new-jerusalem-campaign-observations/believer-new-jerusalem.json
python3 -m unittest discover -s tools/behavior-tests -p test_new_jerusalem_campaign_record.py -q
```
