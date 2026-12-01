# Original TRACE640 Planetary Datalinks and Morgan Industries replay

[Case](cases/hive-datalinks-morgan-replay.json) · [Observation](observations/smacx-gog-2.0-hive-datalinks-morgan-replay.json)

Two fresh original Alien Crossfire sessions load the 237336-byte
`TRACE640.SAV`, SHA-256
`cf1283a4b4e22ae4d1084cdb4f356dd7ad2d3b2e0b519da952035fa05be4e1be`,
using Wine 11.20 at 1024×768. The pinned source restores native turn
641, MY2741. The recorder takes five ordinary Turn Complete inputs
and measures each settled year and the intervening notices. The
post-Load inputs are the five measured Turn Complete clicks and two
original notice acknowledgments.

## Project completion and city control

At settled MY2745, Hive city slot 0 at tile (1,3) is producing The
Planetary Datalinks, native project −81, with 293 minerals and an
unassigned registry entry 11. The Operations Director completion
notice is visible on the next transition while the native clock still
reads 645. Registry index 11 already points to city slot 0. The city
still has project −81 and one mineral. The original points available
for replay include the painted notice and the sole OK at
`[182,488,840,508]`. After the actual OK, the fresh world settles at
native 646. The registry remains assigned and the city's project and
stock are now 151 and 2.

Morgan Industries, city slot 1 at (37,53), had a Peacekeeper Shard
Squad on its tile at MY2743. The tile is empty by the original Solar
Flares notice on the following turn. At the Datalinks notice and at
settled MY2746, Morgan Industries remains Peacekeeper-owned, with
population 15 and current project 449. Its minerals go from 0 to 19
after the completion notice. Chiron Preserve also survives on its
native tile (5,29) through MY2746 in the two fresh sessions.

The independently sealed uninterrupted original pauses at the same
Datalinks milestone. It later paints a separate Netflash notice of Hive
seizure of Morgan Industries, still at native 645. In that run the
city changes to Hive owner 2, population 14 and project 148. Its tile
then holds a Hive Tachyon Squad. Both fresh runs retain the original
Peacekeeper owner through settled MY2746. The cause of the transfer
and the internal event order between sampled frames remain unknown.

## Location and state scope

The recorder also measures the Chief Planetologist Solar Flares
notice at native 644 and its OK at `[182,422,840,442]`. The six
settled map checkpoints carry the date, actual Turn Complete label,
and Chiron Preserve's label where measured. The native flare word
reads 1 at the notice, 2 at settled MY2745 and 0 at settled MY2746.
The full private worlds, all seven treasuries, complete project
registry and all city intake measurements agree at all eight
checkpoints. The location index yields 44 tile points, 8 camera
origins, 2 viewport input points and 48 viewport rectangles.

```sh
python3 tools/behavior-tests/original_locations.py --match hive-datalinks-morgan-replay --kind all
```
