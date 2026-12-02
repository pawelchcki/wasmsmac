# Original TRACE930 Colony Pod joins at population seven

The case reloads the same sealed original TRACE930.SAV as the
[Hab Complex growth test](t930-children-of-earth-hab-complex-contract.md).
Both fresh originals start at MY3031. Children of Earth is the Gaian
capital at `[0,38]`, native city slot 39. The starting population is seven
with five workers and two Doctors. The city has no Hab Complex. This route
uses the native stock Colony Pod already held in the existing city.

The original World Map click `[800,657]` shows the capital at the native
camera projection `[384,288]`. The measured capital label is
`[339,307,429,316]`. Right-clicking the capital opens its menu.
Activate Units Here receives `[459,320]` in the painted row
`[385,309,638,329]`. The eight-choice picker focuses the Colony Pod. Its
OK receives `[359,569]`. Native slot 12 is an independent, undamaged
Colony Pod with zero movement spent.

The ordinary `B` command consumes the Pod, leaves the city at its existing
site, and changes population from seven to eight and workers from five
to six. The selected unit clears. The other 312 actor records match after
original slot compaction. City membership, the five worked tiles, both
Doctors, 35 nutrients, one mineral, project 71, every other queue,
all seven faction records and the full 1,600 tiles remain unchanged.
Hab Complex stays absent, with the same installed facilities before and
after. The original population 7 and 8 glyphs have separate measured
pixel-mask digests. This case shows an actual join at
the ordinary growth boundary documented by the prior fixture.

The original displays a four-line Colony expansion tip after this action.
Its Close button at `[24,725,474,745]` receives `[249,735]`. The resulting
map has the same settled native world and population eight. The tip’s
text and geometry are preserved as presentation observations.

Configure the original runtime as for the prior sealed Hab Complex test and
point the recorder at its owner-only inputs directory. Raw frames, saves,
and private Wine data stay outside the repository. The focused tests read the
recorded observations without original assets.

```sh
python3 tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/colony-t930-capped-join.json \
  --command 'python3 tools/behavior-tests/state_trace/colony_t930_capped_join_original.py --assets /path/to/game --wine /path/to/wine --inputs /private/trace930-fixture --artifacts /private/raw' \
  --output /private/capped-colony-join.json --repeat 2 --jobs 1 --timeout 400
python3 -B -m unittest discover -s tools/behavior-tests -p test_colony_t930_capped_join_reference.py
```
