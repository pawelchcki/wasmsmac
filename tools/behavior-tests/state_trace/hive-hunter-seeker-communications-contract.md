# Original TRACE690 Hunter-Seeker, Peacekeeper elimination and communications

[Case](cases/hive-hunter-seeker-communications.json) · [Observation](observations/smacx-gog-2.0-hive-hunter-seeker-communications.json)

The original Alien Crossfire save is `TRACE690.SAV`, a 238416-byte
save at native turn 691, MY2791. Its SHA-256 is
`858f9e5b86131cd09e8d0c55446095fc10f6200deddcbef02058e09e406c4970`.
The recording binds those bytes to the sealed original Save receipt
and native world. Both fresh Wine 11.20 sessions use the original
1024×768 Load selector and summary. The replay uses ten measured Turn
Complete clicks and acknowledges four original notices, then stops
on the settled MY2801 map.

## Observed notices and native states

| Original notice | Native turn | Pending calendar target | Measured OK |
| --- | ---: | ---: | --- |
| Prometheus outbreak at House of Martyrs | 692 | MY2792 | `[182,422,840,442]` |
| The Hive builds The Hunter-Seeker Algorithm | 694 | MY2795 | `[182,488,840,508]` |
| Security Chief reports Peacekeeper elimination | 694 | MY2795 | `[182,422,840,442]` |
| Operations Director reports communications restored | 701 | MY2801 | `[182,422,840,442]` |

At the first notice, the native Hive city House of Martyrs occupies
slot 7 at tile (14,24). Its population reads 10 on the saved map and
5 at the actual notice. The painted event radius is 5. The observed
records leave other effects and causal rules outside this trace.

At settled MY2794, Proletarian Knot at (31,1), owner 2 and native city
slot 9, is producing project −85 with 297 minerals. At the genuine
completion notice, the unchanged native facility definition identifies
The Hunter-Seeker Algorithm. Its registry index 15 is already assigned
to city slot 9. The city still shows project −85 and 9 minerals. After
acknowledgment, the following Security Chief notice still has native
clock 694. The city's current project is now 171.

Peacekeeper slot 7 remains alive during the project notice. At the
following Security Chief notice it is dead. Morgan Antimatter at
(4,76), native city slot 5, changes from owner 7, population 12, project
−11 and 64 minerals to owner 2, population 11, project 171 and zero
minerals. The native unit table has no actor on the tile at the first notice,
when its occupant and territory fields still read slot 7. A Hive
Tachyon Artillery is present at the Security Chief notice. The combat
sequence between those observations remains unobserved.

The Communications Restored notice appears at native 701 and has one
measured OK. Registry index 15 still points to city slot 9. Morgan
Antimatter remains Hive-owned with population 7, project −6, 31
minerals, and Hive Tachyon Artillery at the site. The uninterrupted
original instead put a Hive Tachyon Squad Mk2 there by settled MY2795.
This case captures the restoration notice and its acknowledgment.
A new commlink exchange remains outside this run.

## Evidence scope

Each published checkpoint carries all seven faction slots, their
city and unit counts, the native camera, tracked cities and the
Morgan Antimatter tile and occupants. The native territory and
occupant fields at (4,76) both change from slot 7 to slot 2.

The House of Martyrs projection retains its location, owner,
population and worker count throughout. Two initial fresh runs had
different late production at that city, projects 174 and 135 at
MY2801. The raw variants preserve both production outcomes. The
public repeat covers the outbreak, the project city, the last
Peacekeeper city and the four notice actions. Both new sessions match
across all 15 checkpoints, including their captured private worlds.
The location index yields 106 native tile points, 15 camera origins,
14 viewport input points and 64 viewport rectangles. The fresh
settled MY2801 has 47 cities and 160 units. The uninterrupted
MY2801 has 47 cities and 158 units, with 118 differing tile rows.
Full native world records, all seven treasuries, all actor positions
and original frames remain in the private evidence.

```sh
python3 tools/behavior-tests/original_locations.py --match hive-hunter-seeker-communications --kind all
```
