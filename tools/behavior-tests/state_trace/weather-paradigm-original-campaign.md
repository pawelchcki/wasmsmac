# Original Peacekeeper Weather Paradigm project

The original Alien Crossfire campaign records the Peacekeeper capital U.N.
Headquarters at native city slot 6, owner 7, tile `[14, 60]`. Its ordinary
MY2456 map starts with Colony Pod project 0 and 29 minerals. While the
following turn is pending, the original NETFLASH! reports Lal's Weather
Paradigm authorization. The native clock is still 356/MY2456 and the city
already shows Weather Paradigm project −72 and seven minerals.

The city keeps project −72 over successive ordinary turns. The original
Security Chief message on the pending MY2472 turn describes it as nearing
breakthrough. Native clock 371/MY2471 still holds, the city's stock is 210,
and project-location index 2 is −1. The independent location readbacks agree
with that value through the MY2472 settled map.

The next ordinary turn opens the original Operations Director message naming
U.N. Headquarters as the builder. The observed message is still on native
clock 372/MY2472. The city has six minerals and project −72 as native project
index 2 changes to city slot 6. The genuine OK is at `[182, 488, 840, 508]`.
The next visible NETFLASH! authorizes The Merchant Exchange during the same
pending turn. The city queue becomes −73 and the Weather installation remains
at slot 6. Closing the second message settles MY2473, with −73/6 retained.
MY2474 still has Weather installed at slot 6, while the separate new project
holds 22 minerals.

The observation has seven complete original worlds, including all seven
participant slots, unit and city owners and coordinates, queues, designs and
relationships. Nineteen ordinary settled years bind queue stock to source
hashes. The early project-location field remains unmeasured. Later readbacks
preserve the actual original 64 signed location slots where measured. The
record includes real announcement headings, selected text and OK buttons at
pinned native boundaries, plus map Mission Year and Turn Complete glyphs.
Physical bounds are top-left half-open pixels in the original 1024×768 client.
City and unit locations use the staggered native tile grid. AI scoring and
the project's later mechanical effects remain unobserved. Raw original
source artifacts stay owner-only.

```sh
python3 tools/behavior-tests/state_trace/weather_paradigm_campaign_record.py validate \
  tools/behavior-tests/state_trace/weather-paradigm-campaign-observations/citizen-gaian-weather-paradigm.json
python3 -m unittest discover -s tools/behavior-tests -p test_weather_paradigm_campaign_record.py -q
```
