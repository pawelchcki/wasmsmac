# Five original rival capitals recruit in one coastal round

The pinned GOG Alien Crossfire game replays the accepted Pirates coastal, offshore delivery, and sea-port Rover route. Its original map, faction source, declared opening inputs and 133 native events through MY2107 match the accepted records. Two more ordinary original turns use the Gaian Hold and Turn Complete controls. The continuation introduces no new fixture writes. [Port Svensgaard reference](ai-pirate-seaport-rover-contract.md)

The earlier original MY2102 Morgan selector in this coastal world enters at Morgan Industries `[8,10]` with Colony Pod 0 and seven minerals. It selects Synthmetal Sentinels 256. The original queue call returns with design 256 current and six minerals. A second selector and queue call retain 256 at eight minerals. The independently read local design stays active and prototyped at both new checkpoints, with chassis 0, weapon 0, armor 1, reactor 1 and stored cost 2. A separate arid run already observes original startup proposal and activation of the design. [Earlier design creation](ai-original-unit-design-contract.md)

During original MY2108, five rivals reselect their current project, compare accrued with required minerals, execute the debit, and place a new defender at the capital. Each original allocator appends the observed actor with the corresponding home base. The original selector then queues Colony Pod 0 and returns from production before that owner’s dispatch.

| Faction | Design | Birth tile | Unit slot | Accrued / required / remaining minerals |
| --- | ---: | --- | ---: | --- |
| Hive | Scout Patrol 2 | `[4,68]` | 11 | 12 / 9 / 3 |
| University | Scout Patrol 2 | `[11,29]` | 12 | 13 / 10 / 3 |
| Morgan | Synthmetal Sentinels 256 | `[8,10]` | 13 | 20 / 20 / 0 |
| Spartans | Scout Patrol 2 | `[13,41]` | 14 | 12 / 11 / 1 |
| Believers | Scout Patrol 2 | `[10,20]` | 15 | 13 / 10 / 3 |

All five actors enter their first verified original action with zero movement spent. Morgan enters with order 0 and the four Scouts enter with order 24. Each paired action returns 1 at its birth tile with order 2 and three movement thirds spent. The action-scoped watches record zero coordinate writes. The higher Spartan cost and lower Hive cost are direct original comparison operands for the same stock design. Their derivation and hidden project scoring remain unobserved.

Two fresh original runs capture 96 new native events and two full world checkpoints. Both contain all seven factions, eight bases, each actor, research, treasuries and directed relationships, named capital terrain, and the 1,600-tile digest defined by the accepted coastal case. The Gaian map supplies four measured glyph rectangles in 1024×768 top-left viewport coordinates. The rival recruits are located by original native map tiles. Later background worlds diverged in private exploratory runs after the published MY2109 boundary.

```sh
python tools/behavior-tests/compare.py record \
  --cases tools/behavior-tests/state_trace/cases/ai-coastal-recruitment.json \
  --command "python tools/behavior-tests/state_trace/ai_coastal_recruitment_original.py --assets $SMAC_ORIGINAL_ASSETS --wine $SMAC_WINE --artifacts $SMAC_PRIVATE_ARTIFACTS" \
  --output tools/behavior-tests/state_trace/observations/smacx-gog-2.0-ai-coastal-recruitment.json \
  --repeat 2 --jobs 1 --timeout 600
```
