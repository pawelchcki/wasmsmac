"""Project and validate the owner-sealed original Crossfire T960–T970 continuation."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import stat

from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, SHA256, world_hash
from state_trace.original_campaign_verify import require
from state_trace.post_retirement_t510_extract import native_tile, read, row, state_reference
from state_trace.post_retirement_t710_extract import SESSION_SHA
from state_trace.post_retirement_t770_extract import validate_research_point
from state_trace.post_retirement_t840_extract import frame_name, queue_fields, source_stem
from state_trace.post_retirement_t850_extract import dust_fields
from state_trace.post_retirement_t890_extract import normalize_action, reject_glyph_matrices
from state_trace.post_retirement_t940_extract import energies, native_city
from state_trace.post_retirement_t960_extract import validate_intakes

MANIFEST_SHA = '58a07e5a060186a4e20fc5af8ffa1f29ad8242c2190cd97e61b31dd65a7f782b'
FOLLOW_ON_SHA = '045e970b19449de1c409336e51b38c9ce8c8075764a6e615dcd96592f440f392'
TAR_SHA = '7296e62b183ed58565011d7a91329a7ecc288209f68b7588a14d72ab1cf63a8f'
EPIDEMIC_AUDIT = 'campaign-my3068-original-epidemic-riot-t970-audit.private.json'
EPIDEMIC_AUDIT_SHA = 'b899a44b6ce77d5b367f42fd6f8d890277658be779b7a1a06592ae4b20b51126'
WITNESS = 'campaign-my3067-live-raw-population-t970-witness.raw-population.private.json'
WITNESS_SHA = '5261a514a8fbcdefbe76c82f865f2ad80ab70db1bcf72b35fa20e7649eb41f74'
TABLES = 'campaign-my3067-live-raw-population-t970-witness.raw-tables.private.json'
TABLES_SHA = '418078fc79cf93d218002a93eecd3b0c58c6e1a638b31abf2dcda27dff98eba2'
REFUSAL = 'campaign-my3067-after-epidemic-ack-original-strict-t970.raw-population.private.json'
REFUSAL_SHA = 'e3a9621a9f9244dd7e09458e8baca6c963efcf35418c45d2e387c2ce1a891b32'
HANDOFF = 'campaign-my3067-t970-population-sidecar-handoff.private.json'
HANDOFF_SHA = '1551543a8aeee70bd0f1b1055fa879dee6f3dbdbf56a10e92a0041f6ef4b17a4'
SIDECAR = 'my3067.private.population-sidecar.private.json'
SIDECAR_SHA = 'b67cf9ef73309d568d46aa63443cf518766cbf07f4658bcef75d88c5a720cf91'
RECOVERY = 'my3068.private.strict-recovery.private.json'
RECOVERY_SHA = 'f35790b71eb3196a2a98ff9026fd6db9bc7b1efafb7d723fb56a6a56da06ebae'
MARKET_AUDIT = 'campaign-my3071-hive-market-original-t970-audit.private.json'
MARKET_AUDIT_SHA = 'cf5a29cd5f1a97beaa61b247ea20b53e03187673fa0f254a21d032f59196c704'
BUDGET_PRE = 'campaign-my3061-original-energy-banks-t970-prefix-audit.private.json'
BUDGET_PRE_SHA = '430add596d1ab5cfb32292ac5d4ccba9a686f0703ed48512253194ee60099f0c'
BUDGET_FINAL = 'campaign-my3071-original-energy-banks-t970-audit.private.json'
BUDGET_FINAL_SHA = '0632d8e4dedfb7e56f8ff823c6de46983361df331e06223716f7c7f5ff5b7a79'
FACILITIES = 'campaign-my3071-original-gaian-facility-bit-comparison-t970.private.json'
FACILITIES_SHA = '98b369f3a2d947940ff13199d26aa6552b87358fd05cd33d304aeea632e30865'
MANUAL_SAVE = 'campaign-my3071-original-t970-manual-save-verified-journal.private.json'
MANUAL_SAVE_SHA = '30289b43d989f18a0f2d542255c07fae90e9e85a629c83483f0f862e231e16d4'
CONTROLLER = 'campaign-my3063-t970-measured-controller-handoff.private.json'
CONTROLLER_SHA = 'b029bc48a521826ece1733b2e65a85cc7d8897c71a8d5e3519c349955c3a27df'
NAMED = {'campaign-my3061-actual-energy-banks-closed-t970-prefix': (961, 0, 40, 428),
 'campaign-my3061-actual-energy-banks-oak-t970-prefix': (961, 1, 40, 428),
 'campaign-my3061-actual-energy-banks-t970-prefix': (961, 1, 40, 428),
 'campaign-my3061-t960-verified-map': (961, 0, 40, 428),
 'campaign-my3062-original-pending-first-t970': (961, 1, 40, 428),
 'campaign-my3062-original-pending-second-t970': (961, 1, 40, 435),
 'campaign-my3063-hive-market-initiative-notice-t970': (962, 1, 40, 444),
 'campaign-my3063-original-hive-society-grid-hydroponics-notice-t970': (962, 1, 40, 442),
 'campaign-my3063-original-hive-uhq-defense-pod-notice-t970': (962, 1, 40, 437),
 'campaign-my3064-original-pending-first-t970': (963, 1, 40, 449),
 'campaign-my3065-hive-market-initiative-notice-t970': (964, 1, 40, 463),
 'campaign-my3065-hive-orbital-uhq-defense-event-3129-t970': (964, 1, 40, 454),
 'campaign-my3066-hive-orbital-society-grid-power-event-3135-t970': (965, 1, 40, 470),
 'campaign-my3066-hive-orbital-uhq-defense-event-3134-t970': (965, 1, 40, 463),
 'campaign-my3067-gaian-children-riots-proceed-selected-t970': (967, 1, 40, 484),
 'campaign-my3067-gaian-children-riots-t970': (967, 1, 40, 484),
 'campaign-my3067-hive-orbital-drone-mound-defense-t970': (966, 1, 40, 481),
 'campaign-my3067-hive-orbital-society-grid-food-event-3140-t970': (966, 1, 40, 482),
 'campaign-my3067-t970-population-sidecar-handoff.world': (967, 1, 40, 484),
 'campaign-my3068-gaian-children-riots-proceed-selected-t970': (968, 1, 40, 492),
 'campaign-my3068-gaian-children-riots-t970': (968, 1, 40, 492),
 'campaign-my3068-hive-market-initiative-notice-t970': (967, 1, 40, 493),
 'campaign-my3068-hive-orbital-society-grid-nessus-t970': (967, 1, 40, 491),
 'campaign-my3068-hive-orbital-uhq-geosync-t970': (967, 1, 40, 485),
 'campaign-my3069-gaian-children-riots-proceed-selected-t970': (969, 1, 40, 497),
 'campaign-my3069-gaian-children-riots-t970': (969, 1, 40, 497),
 'campaign-my3069-hive-market-initiative-notice-t970': (968, 1, 40, 501),
 'campaign-my3069-hive-orbital-society-grid-power-event-3158-t970': (968, 1, 40, 499),
 'campaign-my3070-gaian-children-riots-proceed-selected-t970': (970, 1, 40, 507),
 'campaign-my3070-gaian-children-riots-t970': (970, 1, 40, 507),
 'campaign-my3070-hive-market-initiative-notice-t970': (969, 1, 40, 507),
 'campaign-my3070-hive-orbital-society-grid-geosync-t970': (969, 1, 40, 506),
 'campaign-my3070-hive-orbital-uhq-power-event-3166-t970': (969, 1, 40, 499),
 'campaign-my3070-original-hercules-perihelion-t970': (970, 1, 40, 511),
 'campaign-my3071-actual-energy-banks-closed-t970': (971, 0, 40, 513),
 'campaign-my3071-actual-energy-banks-oak-t970': (971, 1, 40, 513),
 'campaign-my3071-actual-energy-banks-t970': (971, 1, 40, 513),
 'campaign-my3071-gaian-children-riots-proceed-selected-t970': (971, 1, 40, 513),
 'campaign-my3071-gaian-children-riots-t970': (971, 1, 40, 513),
 'campaign-my3071-hive-market-initiative-notice-t970': (970, 1, 40, 516),
 'campaign-my3071-t970-verified-map': (971, 0, 40, 513),
 'save-970-confirmed': (971, 0, 40, 513),
 'save-970-named': (971, 1, 40, 513)}
SETTLED_COUNTS = ((40, 428),
 (40, 437),
 (40, 444),
 (40, 452),
 (40, 463),
 (40, 474),
 (40, 484),
 (40, 492),
 (40, 497),
 (40, 507),
 (40, 513))
INPUTS = [{'index': 3101, 'action': 'click', 'point': [60, 539], 'native_year': 3061},
 {'index': 3102, 'action': 'click', 'point': [27, 375], 'native_year': 3061},
 {'index': 3103, 'action': 'click', 'point': [260, 610], 'native_year': 3061},
 {'index': 3104, 'action': 'click', 'point': [636, 520], 'native_year': 3061},
 {'index': 3105, 'action': 'click', 'point': [60, 539], 'native_year': 3061},
 {'index': 3106, 'action': 'click', 'point': [27, 375], 'native_year': 3061},
 {'index': 3107, 'action': 'click', 'point': [260, 530], 'native_year': 3061},
 {'index': 3108, 'action': 'click', 'point': [124, 622], 'native_year': 3061},
 {'index': 3109, 'action': 'click', 'point': [636, 520], 'native_year': 3061},
 {'index': 3110, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3061},
 {'index': 3112, 'action': 'click', 'point': [511, 432], 'native_year': 3061},
 {'index': 3114, 'action': 'click', 'point': [511, 432], 'native_year': 3062},
 {'index': 3116, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3062},
 {'index': 3118, 'action': 'click', 'point': [511, 432], 'native_year': 3062},
 {'index': 3120, 'action': 'click', 'point': [511, 432], 'native_year': 3062},
 {'index': 3122, 'action': 'click', 'point': [511, 432], 'native_year': 3063},
 {'index': 3124, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3063},
 {'index': 3126, 'action': 'click', 'point': [511, 432], 'native_year': 3064},
 {'index': 3128, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3064},
 {'index': 3129, 'action': 'click', 'point': [511, 432], 'native_year': 3064},
 {'index': 3131, 'action': 'click', 'point': [511, 432], 'native_year': 3065},
 {'index': 3133, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3065},
 {'index': 3134, 'action': 'click', 'point': [511, 432], 'native_year': 3065},
 {'index': 3135, 'action': 'click', 'point': [511, 432], 'native_year': 3066},
 {'index': 3137, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3066},
 {'index': 3139, 'action': 'click', 'point': [511, 432], 'native_year': 3066},
 {'index': 3141, 'action': 'click', 'point': [511, 432], 'native_year': 3067},
 {'index': 3142, 'action': 'click', 'point': [511, 452], 'native_year': 3067},
 {'index': 3144, 'action': 'click', 'point': [675, 482], 'native_year': 3067},
 {'index': 3146, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3067},
 {'index': 3148, 'action': 'click', 'point': [511, 432], 'native_year': 3067},
 {'index': 3150, 'action': 'click', 'point': [511, 432], 'native_year': 3067},
 {'index': 3152, 'action': 'click', 'point': [511, 432], 'native_year': 3068},
 {'index': 3154, 'action': 'click', 'point': [511, 452], 'native_year': 3068},
 {'index': 3155, 'action': 'click', 'point': [675, 482], 'native_year': 3068},
 {'index': 3157, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3068},
 {'index': 3158, 'action': 'click', 'point': [511, 432], 'native_year': 3068},
 {'index': 3160, 'action': 'click', 'point': [511, 432], 'native_year': 3069},
 {'index': 3162, 'action': 'click', 'point': [511, 452], 'native_year': 3069},
 {'index': 3163, 'action': 'click', 'point': [675, 482], 'native_year': 3069},
 {'index': 3165, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3069},
 {'index': 3166, 'action': 'click', 'point': [511, 432], 'native_year': 3069},
 {'index': 3168, 'action': 'click', 'point': [511, 432], 'native_year': 3069},
 {'index': 3170, 'action': 'click', 'point': [511, 432], 'native_year': 3070},
 {'index': 3172, 'action': 'click', 'point': [511, 432], 'native_year': 3070},
 {'index': 3174, 'action': 'click', 'point': [511, 452], 'native_year': 3070},
 {'index': 3175, 'action': 'click', 'point': [675, 482], 'native_year': 3070},
 {'index': 3177, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3070},
 {'index': 3179, 'action': 'click', 'point': [511, 432], 'native_year': 3071},
 {'index': 3181, 'action': 'click', 'point': [511, 452], 'native_year': 3071},
 {'index': 3182, 'action': 'click', 'point': [675, 482], 'native_year': 3071}]
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]}
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
SAVES = ((960, 961, 3061, 250260, 'd1e2247f0df7f24c7cd77e472170edd3cf010225646bd4f5d4b1619cf5497315'),
 (970, 971, 3071, 254680, '6c15250e1faad34aa7ddecdefea7e537fa54a15e263199f1de3e8d166748745e'))
SAVE_HASHES = {960: '10dcb6eb1d33d05b39b63548b0ae25e3cfd2bb9609754abd0fa1af10d6348bbf',
 970: '4dcc9ac1bda492376a8cee1bdb4bce6625f42f8015a5b188b4588d381a20f941'}
TERMINAL_HASH = 'f3b4817625b7afb4245617f5c99e43450dd14cd6fc96306a460f6105ccc689fd'
LABELS = {'29': 'Probability Mechanics', '88': 'Transcendent Thought'}
LABS = (((29, 103), (88, 3600)),
 ((29, 112), (88, 1154)),
 ((29, 121), (88, 4691)),
 ((29, 130), (88, 2242)),
 ((29, 139), (88, 5917)),
 ((29, 148), (88, 3627)),
 ((29, 157), (88, 1240)),
 ((29, 166), (88, 5131)),
 ((29, 175), (88, 2829)),
 ((29, 184), (88, 624)),
 ((29, 193), (88, 4695)))
EXCEPTION_SOURCES = {'MY3067': ('d0e7b0913b8c5137de02622ba1c649704211c3b49e7bf6586cd64cbb7739a5c4', (14, 20, 27)),
 'campaign-my3067-gaian-children-riots-proceed-selected-t970': ('1a179b03ccebe6e9bb133003a6470402b8ef8f1f3242f5a917651183670a9540',
                                                                (14, 20, 27)),
 'campaign-my3067-gaian-children-riots-t970': ('1a179b03ccebe6e9bb133003a6470402b8ef8f1f3242f5a917651183670a9540',
                                               (14, 20, 27)),
 'campaign-my3067-t970-population-sidecar-handoff.world': ('345bf9b7568479a3181b33fe8ad450525b81f846a09b34943d94fd82692cffe2',
                                                           (14, 20, 27)),
 'campaign-my3068-hive-orbital-society-grid-nessus-t970': ('a9f1b84760cc13971799fabe90bc5f0cf9cb316d1ccca9c1fb5e7690d8834097',
                                                           (27,)),
 'campaign-my3068-hive-orbital-uhq-geosync-t970': ('5f3bb070b1a7a305a7dd697d4eb53c5f9d2a7ff90199206f5e09c3997f8f7b59',
                                                   (14, 20, 27))}

START = 'campaign-my3061-t960-verified-map'
FINAL = 'campaign-my3071-t970-verified-map'
BUDGETS = tuple(tuple(f'campaign-my{year}-actual-energy-banks{view}-t970{suffix}'
                      for view in ('', '-oak', '-closed'))
                for year, suffix in ((3061, '-prefix'), (3071, '')))
MARKETS = tuple(f'campaign-my{y}-hive-market-initiative-notice-t970' for y in (3063, 3065, 3068, 3069, 3070, 3071))
MARKET_READS = (START, *(f'MY{y}' for y in range(3062, 3072) if y != 3067), *MARKETS, FINAL)
MARKET_VALUES = ((3082, 1358), (3084, 1342), (3087, 1000), (3088, 1000), (3089, 1000), (3090, 1000))
RIOTS = {y: (f'campaign-my{y}-gaian-children-riots-t970', f'campaign-my{y}-gaian-children-riots-proceed-selected-t970')
         for y in range(3067, 3072)}
OUTBREAK = 'campaign-my3067-t970-population-sidecar-handoff.world'
OUTBREAK_FRAME = 'campaign-my3067-live-raw-population-t970-witness.png'
GEO_3068 = 'campaign-my3068-hive-orbital-uhq-geosync-t970'
NESSUS_3068 = 'campaign-my3068-hive-orbital-society-grid-nessus-t970'
PERIHELION = 'campaign-my3070-original-hercules-perihelion-t970'
EVENTS = {
    3129: 'campaign-my3065-hive-orbital-uhq-defense-event-3129-t970',
    3134: 'campaign-my3066-hive-orbital-uhq-defense-event-3134-t970',
    3135: 'campaign-my3066-hive-orbital-society-grid-power-event-3135-t970',
    3140: 'campaign-my3067-hive-orbital-society-grid-food-event-3140-t970',
    3158: 'campaign-my3069-hive-orbital-society-grid-power-event-3158-t970',
    3166: 'campaign-my3070-hive-orbital-uhq-power-event-3166-t970',
}
BUILD_TEMPLATES = {
    'campaign-my3062-original-pending-first-t970': ('U.N. Headquarters', [14, 60], 'Orbital Power Transmitter'),
    'campaign-my3062-original-pending-second-t970': ('Society Grid', [17, 13], 'Orbital Power Transmitter'),
    'campaign-my3063-original-hive-uhq-defense-pod-notice-t970': ('U.N. Headquarters', [14, 60], 'Orbital Defense Pod'),
    'campaign-my3063-original-hive-society-grid-hydroponics-notice-t970': ('Society Grid', [17, 13], 'Sky Hydroponics Lab'),
}
OTHER_BUILDS = {
    'campaign-my3067-hive-orbital-drone-mound-defense-t970': ('Drone Mound', [23, 5], 'Orbital Defense Pod'),
    GEO_3068: ('U.N. Headquarters', [14, 60], 'Geosynchronous Survey Pod'),
    NESSUS_3068: ('Society Grid', [17, 13], 'Nessus Mining Station'),
    'campaign-my3070-hive-orbital-society-grid-geosync-t970': ('Society Grid', [17, 13], 'Geosynchronous Survey Pod'),
}
ORDER = ('MY3061', START, *BUDGETS[0], *list(BUILD_TEMPLATES)[:2], 'MY3062',
         *list(BUILD_TEMPLATES)[2:], MARKETS[0], 'MY3063', 'campaign-my3064-original-pending-first-t970',
         'MY3064', EVENTS[3129], MARKETS[1], 'MY3065', EVENTS[3134], EVENTS[3135], 'MY3066',
         next(iter(OTHER_BUILDS)), EVENTS[3140], OUTBREAK, *RIOTS[3067], 'MY3067', GEO_3068, NESSUS_3068,
         MARKETS[2], *RIOTS[3068], 'MY3068', EVENTS[3158], MARKETS[3], *RIOTS[3069], 'MY3069',
         EVENTS[3166], 'campaign-my3070-hive-orbital-society-grid-geosync-t970', MARKETS[4], PERIHELION,
         *RIOTS[3070], 'MY3070', MARKETS[5], *RIOTS[3071], 'MY3071', 'save-970-named', 'save-970-confirmed',
         FINAL, *BUDGETS[1])
NOTICE_OK = [182, 422, 840, 442]
STRICT_SOURCE = '655765074dd13a99634d4f1ca9b2130dff0743e4eea558cbf5c8ca07b349f955'
TRANSPORT_SHA = {'orbital-ack': 'cf1a16dbb84ac96da4a57c4f919543b67acd38a62d4a9281500ec69bbc243bdf', 'epidemic-ack': 'cf1a16dbb84ac96da4a57c4f919543b67acd38a62d4a9281500ec69bbc243bdf', 'riot-proceed': '1346b53c642ee8cea504cb8d874379d4ade03cfb430b80eb941ef047a97c3f16', 'riot-confirm': '3a3c9a1681cd0f6694a12f7973aff4da18898a4507e59858547f7b8bbca1c74a'}
RAW_ROW_HASHES = {'14': '7f87251155b7073f592898fac3044e73a7171577a621760753a97472b78d7a69', '20': '8bc541589cce745b4dae9a2968aec0c330590fc82ed9d2de7d080a4d3e056c34', '27': '429f704a6763d229de3487de7932e7130b962cf1bcce4d52334c210e4f64f6ee'}
MARKET_ACKS = (3122, 3131, 3152, 3160, 3170, 3179)
TRANSPORT_ACTIONS = (
    ('orbital-ack', EVENTS[3140], OUTBREAK, [511, 432], 'ok'),
    ('epidemic-ack', OUTBREAK, RIOTS[3067][0], [511, 432], 'ok'),
    ('riot-proceed', *RIOTS[3067], [511, 452], 'proceed'),
    ('riot-confirm', RIOTS[3067][1], 'MY3067', [675, 482], 'ok'),
)
LINKS = (
    (3109, BUDGETS[0][1], 'close'),
    (3112, tuple(BUILD_TEMPLATES)[0], 'ok'), (3114, tuple(BUILD_TEMPLATES)[1], 'ok'),
    (3118, tuple(BUILD_TEMPLATES)[2], 'ok'), (3120, tuple(BUILD_TEMPLATES)[3], 'ok'),
    *((i, EVENTS[i], 'ok') for i in EVENTS if i != 3140),
    *((i, stage, 'ok') for i, stage in zip((3122, 3131, 3152, 3160, 3170, 3179), MARKETS, strict=True)),
    (3141, OUTBREAK, 'ok'), (3142, RIOTS[3067][0], 'proceed'), (3144, RIOTS[3067][1], 'ok'),
)
FRAME_OVERRIDES = {OUTBREAK: OUTBREAK_FRAME, 'save-970-named': 'save-970-named.png',
                   'save-970-confirmed': 'save-970-confirmed.png'}
EXCEPTION_TUPLES = {14: (23, 1, 7, 8, 2291), 20: (19, 5, 6, 7, 536583), 27: (13, 1, 6, 8, 1163)}


def action_links(stages, actions):
    journal = {entry['index']: entry for entry in actions}
    links = sorted(LINKS)
    for index, identity, element in links:
        paint, = [p for p in stages[identity]['paint'] if p['id'] == element]
        x, y = journal[index]['point']
        x0, y0, x1, y1 = paint['bounds']
        require(x0 <= x < x1 and y0 <= y < y1, 'Original click misses measured control')
    return [{'index': index, 'stage': identity, 'element': element} for index, identity, element in links]


def project(root):
    mode = root.lstat()
    require(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.geteuid() and not mode.st_mode & 0o077,
            'Expected an owner-only T970 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']
    require(isinstance(files, dict) and len(files) == 182
            and all(name not in ('', '.', '..') and Path(name).name == name and isinstance(entry, dict)
                    and type(entry.get('bytes')) is int and entry['bytes'] > 0
                    and isinstance(entry.get('sha256'), str) and SHA256.fullmatch(entry['sha256'])
                    for name, entry in files.items()), 'Invalid T970 sealed source inventory')

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        path = root / name
        require(path.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(path, entry['sha256'], binary=binary)

    proof_name = 'post-retirement-follow-on-970.private.json'
    require(files[proof_name]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T970 follow-on receipt')
    proof = sealed(proof_name)
    require(files['session.private.json']['sha256'] == SESSION_SHA, 'Original session digest differs')
    session = sealed('session.private.json')
    require(all(session[key] == value for key, value in CAMPAIGN_PROVENANCE.items()), 'Original session differs')
    worlds, stages, raw = {}, {}, {}

    def stage(identity, state_name, frame_name, state, paint):
        sealed(frame_name, binary=True)
        source = {'checkpoint_sha256': files[state_name]['sha256'], 'frame_sha256': files[frame_name]['sha256']}
        current = {'id': identity, 'year': 2100 + state['native']['turn'],
                   'source_label_year': label_year(identity),
                   'source': source, 'paint': paint,
                   **state_reference(state, worlds)}
        raw[identity], stages[identity] = state, current
        return current

    def witness(identity, suffix, *, stem=None, frame_key='frame_sha256'):
        name = f'{stem or identity}.{suffix}.private.json'
        data = sealed(name)
        current = stages[identity]
        require(data[frame_key] == current['source']['frame_sha256'], f'Original {suffix} frame differs')
        current['source'][f'{suffix}_sha256'] = files[name]['sha256']
        return data

    for fact in proof['all_worlds']:
        year = fact['calendar']['year']
        native, frame = fact['native_world'], fact['map_frame']
        require(all(files[item['source']]['sha256'] == item['sha256'] for item in (native, frame)),
                'Sealed settled stage references differ')
        record = sealed(native['source'])
        identity = f'MY{year}'
        require(identity not in stages and (record['year'], record['native_turn'], record['completed_turns'])
                == (year, year - 2100, year - 2101), 'Duplicate or mismatched settled calendar')
        require(record['research_changes'] == fact['research_changes'], 'Sealed original research rows differ')
        paint = [row(obj['id'], obj['painted_label'], obj['bounds']) for obj in fact['original_hud']
                 if obj['agrees_with_expected']]
        current = stage(identity, native['source'], frame['source'], record['state'], paint)
        current['source']['paint_source_sha256'] = FOLLOW_ON_SHA
        current['research_changes'] = record['research_changes']
    require(stages.keys() == {f'MY{y}' for y in range(3061, 3072)}, 'Unexpected T970 settlement range')
    for stem in NAMED:
        name = stem + '.private.json'
        stage(stem, name, FRAME_OVERRIDES.get(stem, frame_name(stem)), sealed(name), [])


    executable = CAMPAIGN_PROVENANCE['executable_sha256']

    def pinned(name, digest):
        require(files[name]['sha256'] == digest, f'Original receipt digest differs: {name}')
        return sealed(name)

    def verify_ref(ref, binary=False):
        name = ref['name']
        require(Path(name).name == name and files[name]['sha256'] == ref['sha256'], 'Original source reference differs')
        return sealed(name, binary=binary)

    market = pinned(MARKET_AUDIT, MARKET_AUDIT_SHA)
    market_points = {p['original_world']['name']: p
                     for p in (*market['points'], *market['market_notice_stages'])}
    require(market['unmeasured_native_turns'] == [967]
            and market['actual_team_slots'] == [f'player:{i}' for i in range(1, 8)],
            'Original Market observation coverage differs')
    for identity in MARKET_READS:
        current = stages[identity]
        stem = source_stem(identity)
        data = witness(identity, 'market-campaign', stem=stem)
        require(data['checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and (data['native_turn'], data['year']) == (current['native']['turn'], current['year'])
                and data['original_executable_sha256'] == executable and data['session_sha256'] == SESSION_SHA,
                'Original Market source or clock differs')
        current['market_witness'] = {key: data[key] for key in (
            'faction_market_native_fields', 'faction_energy', 'original_installed_headquarters', 'actual_diplomacy_context')}
        point = market_points.get(stem + '.private.json')
        if identity != FINAL:
            require(point is not None, 'Original Market audit is missing a measured stage')
        if point is None:
            continue
        require(point['measured_market'] == {'name': stem + '.market-campaign.private.json',
                                            'sha256': current['source']['market-campaign_sha256']}
                and point['original_world']['sha256'] == current['source']['checkpoint_sha256']
                and point['original_frame'] == {'name': frame_name(identity), 'sha256': current['source']['frame_sha256']}
                and (point['all_faction_market'], point['all_faction_treasury'], point['installed_headquarters'])
                    == (data['faction_market_native_fields'], data['faction_energy'], data['original_installed_headquarters']),
                'Original Market audit point differs from direct native witness')
        if identity in MARKETS:
            ack = point['original_acknowledgment']
            index = MARKET_ACKS[MARKETS.index(identity)]
            input_frame = ack['original_before_frame']
            require(point['painted_OK'] == NOTICE_OK and ack['point'] == [511, 432]
                    and ack['input_index'] == index and input_frame['name'] == f'action-{index}-before.png'
                    and SHA256.fullmatch(input_frame['sha256']), 'Original Market acknowledgment differs')
            if input_frame['name'] in files:
                verify_ref(input_frame, binary=True)
            current['source']['ack_before_frame_sha256'] = input_frame['sha256']
            current['source']['market_notice_audit_sha256'] = MARKET_AUDIT_SHA
            current['displayed_market_deadline_year'] = point['painted_deadline']
            current['paint'] = notice_paint(point['painted_headlines'], NOTICE_OK)

    orbital_receipts = {}
    for index, identity in EVENTS.items():
        name = identity + '.receipt.private.json'
        data = sealed(name)
        current = stages[identity]
        baseline = data['known_measured_frame'].removesuffix('.png')
        base = stages[baseline]
        city_name, tile, building = BUILD_TEMPLATES[baseline]
        require(data['original_frame'] == frame_name(identity)
                and data['original_frame_sha256'] == current['source']['frame_sha256']
                and data['original_world_sha256'] == current['source']['checkpoint_sha256']
                and data['known_measured_frame_sha256'] == base['source']['frame_sha256']
                and (data['native_turn'], data['pending']) == (current['native']['turn'], current['native']['turn'] + 1)
                and data['original_control'] == NOTICE_OK and data['original_click'] == [511, 432]
                and data['exact_city'] == native_city(raw[identity]['native'], 2, tile)
                and [NOTICE_OK, '3829b29dd7580f147a74bd272c7a7bd34658bbeba6a29f7c602764700e1d440b']
                    in data['original_matching_regions'],
                'Original repeated orbital notice or matched control differs')
        current['source']['receipt_sha256'] = files[name]['sha256']
        current['paint'] = [row('ok', 'OK', data['original_control'])]
        base['paint'] = [row('ok', 'OK', data['original_control'])]
        for target in (current, base):
            target['original_builders'] = {'current_original_cities': [
                {'city_name': city_name, 'city': native_city(raw[target['id']]['native'], 2, tile)}]}
            target['reported_building'] = building
        orbital_receipts[str(index)] = {k: data[k] for k in (
            'original_frame_sha256', 'original_world_sha256', 'known_measured_frame', 'known_measured_frame_sha256',
            'original_matching_regions', 'original_control', 'original_click', 'exact_city')}
        orbital_receipts[str(index)]['source_sha256'] = files[name]['sha256']
        base['source'].setdefault('control_match_receipt_sha256', files[name]['sha256'])
    for identity, (city_name, tile, building) in OTHER_BUILDS.items():
        stages[identity]['original_builders'] = {'current_original_cities': [
            {'city_name': city_name, 'city': native_city(raw[identity]['native'], 2, tile)}]}
        stages[identity]['reported_building'] = building

    epidemic = pinned(EPIDEMIC_AUDIT, EPIDEMIC_AUDIT_SHA)
    epi_stages = ('MY3066', EVENTS[3140], OUTBREAK, *RIOTS[3067], 'MY3067', 'MY3068')
    for identity, ref in zip(epi_stages, epidemic['checkpoint_sources'], strict=True):
        current = stages[identity]
        require(ref == {'name': source_stem(identity) + '.private.json',
                        'sha256': current['source']['checkpoint_sha256']}, 'Original epidemic state reference differs')
    require(epidemic['native_clock'] == [stages[i]['native']['turn'] for i in epi_stages]
            and epidemic['original_epidemic_frame'] == {'name': OUTBREAK_FRAME,
                                         'sha256': stages[OUTBREAK]['source']['frame_sha256']},
            'Original epidemic frame or clocks differ')
    stages[OUTBREAK]['source']['epidemic_audit_sha256'] = EPIDEMIC_AUDIT_SHA
    ocr = witness(OUTBREAK, 'ocr', stem=OUTBREAK_FRAME.removesuffix('.png'))
    require([NOTICE_OK, 'OK'] in ocr['measured_controls'] and epidemic['original_epidemic_ok'] == NOTICE_OK,
            'Original epidemic acknowledgment measurement differs')
    stages[OUTBREAK]['paint'] = notice_paint(epidemic['original_epidemic_headline'], NOTICE_OK)
    for identity, focus, data in zip(RIOTS[3067], ('zoom', 'proceed'), epidemic['original_riot_choice'], strict=True):
        stage_data = stages[identity]
        require(data['frame'] == {'name': frame_name(identity), 'sha256': stage_data['source']['frame_sha256']},
                'Original riot focus frame differs')
        stage_data['source']['epidemic_audit_sha256'] = EPIDEMIC_AUDIT_SHA
        stage_data['paint'] = riot_paint(data, focus)
        stage_data['riot_focus_rgb'] = data['zoom_proceed_sample_rgb']
    for initial, selected in RIOTS.values():
        for identity in (initial, selected):
            stages[identity]['city_witness'] = {'base': native_city(raw[identity]['native'], 1, [0, 38])}

    handoff = pinned(HANDOFF, HANDOFF_SHA)
    sidecar = pinned(SIDECAR, SIDECAR_SHA)
    recovery = pinned(RECOVERY, RECOVERY_SHA)
    tables = pinned(TABLES, TABLES_SHA)
    require(handoff['full_original_world'] == OUTBREAK + '.private.json'
            and handoff['full_original_world_sha256'] == stages[OUTBREAK]['source']['checkpoint_sha256']
            and handoff['exact_raw_witness'] == WITNESS and handoff['exact_raw_witness_sha256'] == WITNESS_SHA
            and handoff['previous_frame_sha256'] == stages[OUTBREAK]['source']['frame_sha256']
            and handoff['actual_already_sent_notice'] == EVENTS[3140] + '.receipt.private.json'
            and handoff['actual_already_sent_frame_sha256'] == stages[EVENTS[3140]]['source']['frame_sha256']
            and handoff['exact_standard_except_documented_derived_workers'] is True
            and handoff['observer_source_sha256'] == STRICT_SOURCE, 'Original sidecar handoff differs')
    require(sidecar['affected_original_rows'] == handoff['affected_rows']
            and sidecar['raw_row_sha256'] == handoff['raw_row_sha256'] == RAW_ROW_HASHES
            and recovery['exact_strict_match'] is True, 'Original worker row sidecar or restored reader differs')
    for identity, data in (('MY3067', sidecar), ('MY3068', recovery)):
        stage_data = stages[identity]
        require(data['canonical_world'] == source_stem(identity) + '.private.json'
                and data['canonical_world_sha256'] == stage_data['source']['checkpoint_sha256']
                and data['native_turn'] == stage_data['native']['turn']
                and data['allowed_witness'] == WITNESS and data['allowed_witness_sha256'] == WITNESS_SHA
                and data['original_executable_sha256'] == executable and data['strict_source_sha256'] == STRICT_SOURCE,
                'Original worker recovery or sidecar proof differs')
    stages['MY3067']['source']['population_sidecar_sha256'] = SIDECAR_SHA
    stages['MY3068']['source']['strict_recovery_sha256'] = RECOVERY_SHA
    stages[OUTBREAK]['source']['sidecar_handoff_sha256'] = HANDOFF_SHA
    stages[OUTBREAK]['source']['sidecar_reattached_frame_sha256'] = handoff['reattached_frame_sha256']
    require(tables['native_turn'] == 967 and tables['all_original_city_rows'] == 40 and tables['original_witness_sha256'] == WITNESS_SHA
            and tables['original_executable_sha256'] == executable
            and tables['original_frame_sha256'] == stages[OUTBREAK]['source']['frame_sha256'],
            'Original repeated city table source differs')
    table_refs = tables['identical_original_tables']
    require(len(table_refs) == 3 and len({t['source'] for t in table_refs}) == 3
            and {t['bytes'] for t in table_refs} == {12320}
            and len({t['sha256'] for t in table_refs}) == 1, 'Original repeated city tables differ')
    for entry in table_refs:
        require(files[entry['source']] == {key: entry[key] for key in ('sha256', 'bytes')},
                'Original byte-table manifest entry differs')
        sealed(entry['source'], binary=True)

    refusals = []
    for name, digest in ((WITNESS, WITNESS_SHA), (REFUSAL, REFUSAL_SHA)):
        data = pinned(name, digest)
        image = data['source_frame']
        require(image == name.removesuffix('.raw-population.private.json') + '.png'
                and data['frame_sha256'] == files[image]['sha256']
                and data['original_executable_sha256'] == executable
                and data['original_strict_reader_sha256'] == STRICT_SOURCE and data['projection_error'] == 'unknown base population'
                and len(data['samples']) == 3 and data['samples'] == [data['samples'][0]] * 3,
                'Original strict refusal or repeated witness differs')
        sealed(image, binary=True)
        snapshots = []
        for sample in data['samples']:
            require((sample['turn'], sample['city_count'], sample['actor_count'], sample['diplomacy']['modal'])
                    == (967, 40, 484, 1), 'Original strict refusal sample scope differs')
            snapshots.append([{key: c[key] for key in (
                'slot', 'owner', 'tile', 'native_label', 'population', 'specialists', 'worked_mask', 'raw_record_sha256')}
                for c in sample['cities'] if c['violates']])
        refusals.append({'source_sha256': digest, 'projection_error': data['projection_error'],
                         'frame_sha256': data['frame_sha256'], 'samples': snapshots})

    transports = []
    for (action, before, after, point, element), item in zip(TRANSPORT_ACTIONS, epidemic['original_inputs'], strict=True):
        data = verify_ref(item['source'])
        require(item['action'] == action and item['point'] == data['point'] == point and data['ok'] is True
                and data['messages'] == [512, 513, 514], 'Original delivered transport differs')
        transports.append({'action': action, 'before': before, 'after': after, 'point': point,
                           'source': item['source'], 'control_bounds': element_bounds(stages[before], element)})
    require(handoff['actual_already_sent_transport_sha256'] == transports[0]['source']['sha256'],
            'Original already-sent orbital acknowledgment source differs')
    controller = pinned(CONTROLLER, CONTROLLER_SHA)
    require(controller['exact_native_reattached'] is True and controller['strict_original_reader'] is True
            and controller['observer_source_sha256'] == STRICT_SOURCE
            and controller['previous_world_sha256'] == stages[MARKETS[0]]['source']['checkpoint_sha256']
            and controller['previous_frame_sha256'] == stages[MARKETS[0]]['source']['frame_sha256'],
            'Original measured controller handoff differs')

    budget_before = pinned(BUDGET_PRE, BUDGET_PRE_SHA)
    budget_final = pinned(BUDGET_FINAL, BUDGET_FINAL_SHA)
    for name, digest in budget_before['sources'].items():
        require(files[name]['sha256'] == digest, 'Original initial budget source differs')
    for ref in budget_final['original_worlds']:
        verify_ref(ref)
    verify_ref(budget_final['previous_original_report'])
    verify_ref(budget_final['market_source'])
    require(budget_before['exact_same_year_world_across_report'] is True
            and budget_final['exact_same_native_and_world_excluding_report_modal'] is True,
            'Original budget report state-equivalence witness differs')
    budget_audits = []
    fields = ('reserves', 'total_income', 'maintenance', 'loans', 'net_income')
    for number, (identities, report, snapshots) in enumerate(zip(
            BUDGETS, (budget_before, budget_final), (budget_before['painted'], budget_final['measured_budget']),
            strict=True)):
        start = START if number == 0 else FINAL
        rows = report['city_budget' if number == 0 else 'cities_displayed']
        treasury = report['treasury_original' if number == 0 else 'native_treasury']
        digest = (BUDGET_PRE_SHA, BUDGET_FINAL_SHA)[number]
        for identity, data, city in zip(identities[:2], snapshots, rows, strict=True):
            current = stages[identity]
            require(data.get('original_frame', data.get('frame')) == frame_name(identity)
                    and data.get('frame_sha', data.get('frame_sha256')) == current['source']['frame_sha256'],
                    'Original budget painted frame differs')
            title = data.get('city_title', data.get('title'))
            controls = data.get('controls') if number else {key: data[key] for key in ('close', 'datalinks')}
            current['paint'] = [row('title', title['text'], title['bounds'])]
            current['paint'].extend(row(key, key.title(), bounds) for key, bounds in controls.items())
            current['paint'].append(row('selected-city-ink', title['text'],
                                        data['selected_city' if number else 'selected_city_row_ink']))
            for key in fields:
                value = data['summary'][key]
                current['paint'].extend([row(key + '-label', key.replace('_', ' ').title(), value['label_bounds']),
                                         row(key + '-figure', value['visible_value'], value['figure_bounds'])])
            current['budget_witness'] = {'native_city': native_city(raw[start]['native'], 1, city['tile']),
                                         'city_budget': city, 'all_faction_treasury': treasury,
                                         'visible_summary': {key: data['summary'][key]['visible_value'] for key in fields}}
            current['source']['budget_audit_sha256'] = digest
        budget_audits.append({'source_sha256': digest, 'stages': list(identities)})
    budget_audits[1]['original_actions'] = [normalize_action(a) for a in budget_final['actual_actions']]
    budget_audits[1]['input_control_links'] = [{'index': 3189, 'stage': BUDGETS[1][1], 'element': 'close'}]

    facilities = pinned(FACILITIES, FACILITIES_SHA)
    prior_facilities, live_facilities, reload_receipt, reload_frame = facilities['sources']
    old_data, live_data = verify_ref(prior_facilities), verify_ref(live_facilities)
    reload = verify_ref(reload_receipt)
    verify_ref(reload_frame, binary=True)
    require(facilities['native_turns'] == [961, 971] and facilities['original_reload_exact_native_world'] is True
            and facilities['bounded_endpoint_match'] is True
            and reload['save_sha256'] == old_data['save_sha256'] == SAVES[0][-1]
            and reload['fresh_process'] is True and reload['executable_sha256'] == executable
            and old_data['original_executable_sha256'] == live_data['original_executable_sha256'] == executable
            and all(value is True for value in old_data['exact_primary_native_fields'].values())
            and old_data['original_reload_receipt_sha256'] == reload_receipt['sha256']
            and old_data['original_reloaded_frame_sha256'] == reload_frame['sha256']
            and live_data['source_world'] == BUDGETS[1][2] + '.private.json'
            and live_data['source_world_sha256'] == stages[BUDGETS[1][2]]['source']['checkpoint_sha256']
            and live_data['source_frame_sha256'] == stages[BUDGETS[1][2]]['source']['frame_sha256'],
            'Original independent facility comparison linkage differs')
    for old_city, new_city, audited in zip(old_data['original_native_gaian_cities'],
                                           live_data['original_native_gaian_cities'],
                                           facilities['measured_cities'], strict=True):
        require(old_city['facility_bits_hex'] == new_city['facility_bits_hex'] == audited['identical_installed_bits_hex']
                and old_city['selected_facilities'] == new_city['selected_facilities'] == audited['facility_names'],
                'Original independent facility bits or decoded labels differ')
    for identity, data in ((START, old_data), (FINAL, live_data)):
        current = stages[identity]
        normalized = []
        for city in data['original_native_gaian_cities']:
            native = native_city(raw[identity]['native'], 1, city['tile'])
            require(city['native_city'] == native, 'Original facility city location differs')
            normalized.append({'city_name': city['label'], 'base': native,
                               'installed_facility_ids': sorted(map(int, city['selected_facilities'])),
                               'labels': city['selected_facilities']})
        current['city_facility_witnesses'] = normalized
        current['source']['facility_comparison_sha256'] = FACILITIES_SHA

    manual = pinned(MANUAL_SAVE, MANUAL_SAVE_SHA)
    for ref in manual['all_stage_sources']:
        verify_ref(ref, binary=True)
    save_970 = sealed('save-970.private.json')
    named = stages['save-970-named']
    require(manual['save_sha256'] == SAVES[1][-1] and manual['save_receipt_sha256'] == SAVE_HASHES[970]
            and manual['original_settle'] == {'index': 3183, 'action': 'settled', 'year': 3071, 'completed': 970}
            and save_970['recovery_original_confirm_action_index'] == manual['original_confirm']['index'] == 3184
            and save_970['recovery_named_frame_sha256'] == named['source']['frame_sha256'],
            'Original manual Save Game binding differs')
    named['source']['save_receipt_sha256'] = SAVE_HASHES[970]
    named['paint'] = save_970['viewport_controls'] + [
        row('filename-field', 'Save filename field', save_970['filename_field_bounds']),
        row('filename-ink', 'Painted filename', save_970['painted_filename_ink_bounds'])]
    save_input = normalize_action(manual['original_confirm'])
    save_input.update(stage='save-970-named', element='ok', source_sha256=MANUAL_SAVE_SHA)

    final = stages['MY3071']
    data = witness('MY3071', 'dust-cloud', stem='my3071')
    require(data['checkpoint_sha256'] == final['source']['checkpoint_sha256']
            and (data['native_turn'], data['year']) == (971, 3071), 'Original terminal intake source differs')
    final['intake_witness'] = dust_fields(data)
    data = witness('MY3071', 'living-refinery-and-aerospace', stem='my3071', frame_key='source_frame_sha256')
    require(data['source_checkpoint'] == 'my3071.private.json' and data['source_frame'] == 'my3071-map.png'
            and data['source_checkpoint_sha256'] == final['source']['checkpoint_sha256']
            and data['source_original_session_sha256'] == SESSION_SHA
            and (data['native_turn'], data['actual_year']) == (971, 3071), 'Original final queue source differs')
    final['project_readback'] = {key: data[key] for key in (
        'original_catalogue_labels', 'project_id', 'project_location_slot', 'city_queues_and_names')}

    result = {
        'market': {'source_sha256': MARKET_AUDIT_SHA, 'unmeasured_settled_native_turns': [967]},
        'orbital': orbital_receipts,
        'epidemic': {'source_sha256': EPIDEMIC_AUDIT_SHA, 'strict_source_sha256': STRICT_SOURCE,
                     'table_manifest_sha256': TABLES_SHA, 'byte_table_receipts': table_refs,
                     'strict_refusals': refusals, 'recovery_sha256': RECOVERY_SHA,
                     'exact_affected_native_rows': epidemic['exact_affected_native_rows'],
                     'observed_population_deltas': epidemic['same_location_population_changes_between_prior_settled_and_epidemic']},
        'budget': budget_audits,
        'facility_comparison': {'source_sha256': FACILITIES_SHA, 'sources': facilities['sources'],
                                'measured_cities': [{key: city[key] for key in ('tile', 'native_slots', 'name', 'facility_names')}
                                                    for city in facilities['measured_cities']]},
        'controller_handoff_sha256': CONTROLLER_SHA,
    }

    research_name = 'research-observed-my3061-my3071.private.json'
    research = sealed(research_name)
    require((research['first_year'], research['last_year']) == (3061, 3071)
            and research['executable_sha256'] == executable and research['definitions_name_by_observed_id'] == LABELS
            and [p['year'] for p in research['points']] == list(range(3061, 3072)), 'Original annual research differs')
    for point in research['points']:
        year = point['year']
        require(point['checkpoint'] == f'my{year}.private.json'
                and files[point['checkpoint']]['sha256'] == point['sha256'], 'Annual research checkpoint differs')
        validate_research_point(point, stages[f'MY{year}'], raw[f'MY{year}']['native'])
    for identity in (START, FINAL):
        name = identity + '.terminal.private.json'
        require(identity != FINAL or files[name]['sha256'] == TERMINAL_HASH, 'Original final terminal digest differs')
        terminal, source = sealed(name), stages[identity]['source']
        turn, modal, cities, units = NAMED[identity]
        require(terminal['world'] == raw[identity]
                and all(terminal['context'][k] == v for k, v in
                        {'turn': turn, 'modal_flag': modal, 'human_mask': 2, 'alive_mask': 7,
                         'base_count': cities, 'unit_count': units}.items())
                and terminal['native_checkpoint_sha256'] == source['checkpoint_sha256']
                and terminal['frame_sha256'] == source['frame_sha256']
                and terminal['original_executable_sha256'] == executable, 'Original terminal witness differs')
        source['terminal_source_sha256'] = files[name]['sha256']

    wanted = {a['index'] for a in INPUTS}
    actions = [normalize_action(entry) for entry in proof['original_actions'] if entry['index'] in wanted]
    saves = []
    for turn, *_ in SAVES:
        edge = proof['sources_saves'][str(turn)]
        require(edge['save']['source'] == f'TRACE{turn}.SAV'
                and edge['receipt']['source'] == f'save-{turn}.private.json', 'Original save names differ')
        for kind in ('save', 'receipt'):
            ref = edge[kind]
            require(all(ref[key] == files[ref['source']][key] for key in ('sha256', 'bytes')),
                    'Save Game manifest reference differs')
        data = sealed(edge['save']['source'], binary=True)
        receipt = sealed(edge['receipt']['source'])
        require(edge['receipt']['sha256'] == SAVE_HASHES[turn]
                and sha256(data).hexdigest() == receipt['sha256'] and len(data) == receipt['byte_count'],
                'Sealed original Save Game differs')
        saves.append({key: receipt[key] for key in SAVE_FIELDS} | {'receipt_sha256': SAVE_HASHES[turn]})
    doc = {'version': 1, 'mode': 'one consecutive original campaign', 'coordinates': COORDINATES,
           'provenance': CAMPAIGN_PROVENANCE | {'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA,
                                               'owner_reported_tar_sha256': TAR_SHA},
           'route': [stages[key] for key in ORDER], 'worlds': worlds, 'original_inputs': actions,
           'input_control_links': action_links(stages, actions),
           'save_receipts': saves, 'audit': result,
           'recovered_input': transports[0], 'journal_transport_witnesses': transports[1:],
           'manual_save_input': save_input,
           'research_source': {'source_sha256': files[research_name]['sha256'], 'definition_labels': LABELS}}
    validate(doc)
    return doc


def validate(doc):
    """Check normalized T970 evidence without opening owner-private inputs."""
    require(doc.keys() == {'version', 'mode', 'coordinates', 'provenance', 'route', 'worlds', 'original_inputs',
                           'input_control_links', 'save_receipts', 'audit', 'research_source',
                           'recovered_input', 'journal_transport_witnesses', 'manual_save_input'}
            and doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['coordinates'] == COORDINATES and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA,
                'owner_reported_tar_sha256': TAR_SHA}, 'T970 scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(s['id'] for s in route) == ORDER and {s['world'] for s in route} == worlds.keys(),
            'Unexpected T970 route or world inventory')
    stages = {s['id']: s for s in route}
    require(doc['original_inputs'] == INPUTS
            and doc['input_control_links'] == action_links(stages, doc['original_inputs'])
            and doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) | {'receipt_sha256': SAVE_HASHES[values[0]]}
                                        for values in SAVES],
            'T970 input, measured control or save receipts differ')
    previous = None
    for stage in route:
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        settled = identity.startswith('MY')
        turn, modal, cities, count = ((int(identity[2:]) - 2100, 0, *SETTLED_COUNTS[int(identity[2:]) - 3061])
                              if settled else NAMED[identity])
        display_year = label_year(identity)
        require(stage['source_label_year'] == display_year and stage['year'] == 2100 + turn and native['turn'] == turn
                and stage['native'] == {'turn': turn, 'modal': modal, 'base_count': cities, 'unit_count': count}
                and (len(native['bases']), len(native['units'])) == (cities, count)
                and [p['id'] for p in native['players'] if p['alive']] == [1, 2]
                and {'checkpoint_sha256', 'frame_sha256'} <= source.keys()
                and all(key.endswith('_sha256') and SHA256.fullmatch(value) for key, value in source.items())
                and (not settled or source.get('paint_source_sha256') == FOLLOW_ON_SHA),
                'Invalid T970 stage, native clock or source')
        validate_workers(identity, source['checkpoint_sha256'], native)
        paint = stage['paint']
        require(len({p['id'] for p in paint}) == len(paint), 'Duplicate measured T970 element')
        for p in paint:
            row(p['id'], p['label'], p['bounds'])
        if settled:
            require({(p['id'], p['label']) for p in paint if p['id'] in ('mission-year', 'turn-complete')} == {
                ('mission-year', f"MISSION YEAR {stage['year']}"), ('turn-complete', 'TURN COMPLETE')},
                'Original settled HUD differs')
            players = native['players']
            changes = stage['research_changes']
            require(changes.keys() == {str(p['id']) for p in players}, 'Incomplete settled research')
            if previous is not None:
                expected = {str(p['id']): {
                    'acquired': sorted(set(p['owned_tech_ids']) - set(prior['owned_tech_ids'])),
                    'target_before': prior['research_target'], 'target_after': p['research_target'],
                } for p, prior in zip(players, previous, strict=True)}
                require(changes == expected, 'Settled research differs from native player state')
            previous = players

    for identity, world in worlds.items():
        native = world['native']
        require(world_hash(world) == identity and SHA256.fullmatch(world['tile_grid_sha256'])
                and native['map'] == {'width': 40, 'height': 80}
                and [p['id'] for p in native['players']] == list(range(1, 8))
                and [p['id'] for p in native['players'] if p['is_human']] == [1]
                and world['relationships'].keys() == {f'player:{i}' for i in range(1, 8)},
                'Invalid native world, grid digest or faction roster')
        registry = {entry['slot'] for entry in world['prototype_registry']}
        require(len(registry) == len(world['prototype_registry'])
                and all(unit['prototype_id'] in registry for unit in native['units']), 'Invalid prototype references')
        for domain in ('bases', 'units'):
            actors, locations = native[domain], world['entity_locations'][domain]
            require(len(actors) == len(locations) == len({actor['runtime_id'] for actor in actors}),
                    f'Invalid native {domain} roster')
            for actor, location in zip(actors, locations, strict=True):
                x, y, owner = actor['x'], actor['y'], actor['owner']
                require(native_tile(x, y) and owner in range(8)
                        and (actor['runtime_id'], owner, [x, y])
                        == (location['native_slot'], location['owner'], location['tile'])
                        and 0 <= location['tile_visibility_mask'] <= 255, 'Native actor location differs')
        require(len(world['queues']) == len(native['bases']), 'Incomplete native city queues')
        for queue, city in zip(world['queues'], native['bases'], strict=True):
            require((queue['base_slot'], queue['owner'], queue['tile'], queue['project'], queue['minerals'])
                    == (city['runtime_id'], city['owner'], [city['x'], city['y']], city['project_id'],
                        city['raw_minerals']) and isinstance(queue['waiting'], list), 'Native city queue differs')

    reject_glyph_matrices(doc)
    audits = doc['audit']
    require(audits.keys() == {'market', 'orbital', 'epidemic', 'budget', 'facility_comparison', 'controller_handoff_sha256'}
            and audits['controller_handoff_sha256'] == CONTROLLER_SHA, 'Original T970 audit inventory differs')
    validate_market(stages, worlds, audits['market'])
    validate_orbital(stages, worlds, audits['orbital'])
    validate_epidemic(stages, worlds, audits['epidemic'],
                      [doc['recovered_input'], *doc['journal_transport_witnesses']], doc['original_inputs'])
    validate_budget(stages, worlds, audits['budget'], audits['facility_comparison'])
    validate_save(stages, doc['manual_save_input'], doc['original_inputs'])
    require(stages[FINAL]['source']['terminal_source_sha256'] == TERMINAL_HASH
            and stages[START]['world'] == stages['MY3061']['world']
            and stages[FINAL]['world'] == stages['MY3071']['world'], 'Original continuation seam differs')
    validate_intakes(stages['MY3071']['intake_witness'], worlds[stages[FINAL]['world']])
    project = stages['MY3071']['project_readback']
    require(project['project_id'] == 93
            and all(queue_fields(q) in worlds[stages[FINAL]['world']]['queues'] for q in project['city_queues_and_names']),
            'Original final queue and named project differ')
    research = doc['research_source']
    require(research.keys() == {'source_sha256', 'definition_labels'}
            and SHA256.fullmatch(research['source_sha256']) and research['definition_labels'] == LABELS,
            'Original annual research receipt differs')
    for offset, labs in enumerate(LABS):
        stage = stages[f'MY{3061 + offset}']
        gaia, hive = worlds[stage['world']]['native']['players'][:2]
        require(tuple((p['research_target'], p['research_accumulated']) for p in (gaia, hive)) == labs
                and labs[0] == (29, 103 + 9 * offset)
                and all(not change['acquired'] for change in stage['research_changes'].values()),
                'Original annual research differs')


def label_year(identity):
    if identity.startswith('campaign-my'):
        return int(identity[11:15])
    if identity.startswith('save-970-'):
        return 3071
    return int(identity[2:])


def validate_workers(identity, digest, native):
    """Allow unavailable workers only for the exact sealed original stage and city tuples."""
    source = EXCEPTION_SOURCES.get(identity)
    if source is not None:
        require(digest == source[0] and native['turn'] == 967, 'Original worker exception source differs')
    unavailable = []
    for city in native['bases']:
        workers = city['workers']
        if workers is None:
            slot = city['runtime_id']
            observed = tuple(city[k] for k in ('x', 'y', 'population', 'specialists', 'worked_mask'))
            require(source is not None and city['owner'] == 2 and observed == EXCEPTION_TUPLES.get(slot),
                    'Original worker exception row differs')
            unavailable.append(slot)
        else:
            require(type(workers) is int and workers >= 0 and workers == city['population'] - city['specialists'],
                    'Unexpected native workers projection')
    require(tuple(unavailable) == (source[1] if source else ()), 'Original worker exception roster differs')


def notice_paint(lines, ok):
    return [row('ok', 'OK', ok)] + [row(f'line-{i}', p['text'], p['bounds']) for i, p in enumerate(lines)]


def riot_paint(data, focus):
    paint = [row(f'line-{i}', p['text'], p['bounds']) for i, p in enumerate(data['lines'])]
    roles = (('zoom', 'Zoom to Base Control'), ('proceed', 'Proceed'),
             ('suppress', "Don't Show As Popup"), ('ok', 'OK'))
    return paint + [row(key, label, bounds) | {'selected': key == focus}
                    for (key, label), bounds in zip(roles, data['zoom_proceed_suppress_ok'], strict=True)]


def element_bounds(stage, element):
    matches = [p['bounds'] for p in stage['paint'] if p['id'] == element]
    require(len(matches) == 1, 'Expected one measured original control')
    return matches[0]


def inside(point, bounds):
    x, y = point
    left, top, right, bottom = bounds
    return left <= x < right and top <= y < bottom


def validate_market(stages, worlds, audit):
    require(audit == {'source_sha256': MARKET_AUDIT_SHA, 'unmeasured_settled_native_turns': [967]}
            and {key for key, s in stages.items() if 'market_witness' in s} == set(MARKET_READS),
            'Original market sample scope differs')
    for key in MARKET_READS:
        stage = stages[key]
        data = stage['market_witness']
        world = worlds[stage['world']]
        fields = data['faction_market_native_fields']
        require(fields.keys() == {f'player:{i}' for i in range(1, 8)}
                and all(f.keys() == {'deadline_turn', 'stake'} and all(type(v) is int for v in f.values())
                        for f in fields.values()) and data['faction_energy'] == energies(world)
                and data['actual_diplomacy_context']['modal'] == stage['native']['modal'],
                'Original Market channels, native treasury or modality differ')
        hqs = data['original_installed_headquarters']
        require(len(hqs) == 2 and {(h['owner'], h['native_base_slot'], tuple(h['tile']), h['name']) for h in hqs}
                == {(1, 38, (0, 38), 'Children of Earth'), (2, 0, (1, 3), 'The Hive')}
                and all(h['native_base'] == native_city(world['native'], h['owner'], h['tile']) for h in hqs),
                'Original Market headquarters differ')
    for key, (year, stake) in zip(MARKETS, MARKET_VALUES, strict=True):
        stage = stages[key]
        fields = stage['market_witness']['faction_market_native_fields']
        require(stage['displayed_market_deadline_year'] == year
                and fields['player:2'] == {'deadline_turn': year - 2100, 'stake': stake}
                and all(v == {'deadline_turn': 0, 'stake': 0} for owner, v in fields.items() if owner != 'player:2')
                and stage['source']['market_notice_audit_sha256'] == MARKET_AUDIT_SHA
                and SHA256.fullmatch(stage['source']['ack_before_frame_sha256'])
                and row('ok', 'OK', NOTICE_OK) in stage['paint']
                and any(str(year) in p['label'] and p['bounds'] == [389, 333, 718, 348] for p in stage['paint']),
                'Original Market notice paint or due date differs')


def validate_orbital(stages, worlds, receipts):
    require(receipts.keys() == {str(i) for i in EVENTS}, 'Original orbital receipt scope differs')
    for index, key in EVENTS.items():
        data = receipts[str(index)]
        stage = stages[key]
        baseline = data['known_measured_frame'].removesuffix('.png')
        base = stages[baseline]
        city_name, tile, building = BUILD_TEMPLATES[baseline]
        city = native_city(worlds[stage['world']]['native'], 2, tile)
        require(data['exact_city'] == city
                and stage['original_builders']['current_original_cities'] == [{'city_name': city_name, 'city': city}]
                and stage['reported_building'] == building
                and data['original_frame_sha256'] == stage['source']['frame_sha256']
                and data['original_world_sha256'] == stage['source']['checkpoint_sha256']
                and data['known_measured_frame_sha256'] == base['source']['frame_sha256']
                and data['source_sha256'] == stage['source']['receipt_sha256']
                and data['original_click'] == [511, 432]
                and data['original_control'] == element_bounds(stage, 'ok') == element_bounds(base, 'ok') == NOTICE_OK
                and [NOTICE_OK, '3829b29dd7580f147a74bd272c7a7bd34658bbeba6a29f7c602764700e1d440b']
                    in data['original_matching_regions'],
                'Original orbital matched frame, builder or control differs')
    for key, (city_name, tile, building) in OTHER_BUILDS.items():
        stage = stages[key]
        require(stage['reported_building'] == building
                and stage['original_builders']['current_original_cities'] == [
                    {'city_name': city_name, 'city': native_city(worlds[stage['world']]['native'], 2, tile)}]
                and not stage['paint'], 'Original named orbital stage has unsupported paint or site')


def validate_epidemic(stages, worlds, audit, transports, actions):
    require(audit['source_sha256'] == EPIDEMIC_AUDIT_SHA and audit['strict_source_sha256'] == STRICT_SOURCE
            and audit['table_manifest_sha256'] == TABLES_SHA and audit['recovery_sha256'] == RECOVERY_SHA
            and stages[OUTBREAK]['source']['sidecar_handoff_sha256'] == HANDOFF_SHA
            and stages['MY3067']['source']['population_sidecar_sha256'] == SIDECAR_SHA
            and stages['MY3068']['source']['strict_recovery_sha256'] == RECOVERY_SHA,
            'Original epidemic/strict source differs')
    tables = audit['byte_table_receipts']
    require(len(tables) == 3 and {t['bytes'] for t in tables} == {12320}
            and len({t['source'] for t in tables}) == 3
            and {t['sha256'] for t in tables} == {'2c0407aceeab4ed125fd3d6a9da8263f752197447551baf29a938feccfec6907'},
            'Original repeated byte-table manifests differ')
    expected = []
    for (slot, (x, y, population, specialists, mask)), name in zip(
            EXCEPTION_TUPLES.items(), ("Chairman's Burrow", "The Leader's Horde", 'Huddling of the People'), strict=True):
        expected.append({'slot': slot, 'owner': 2, 'tile': [x, y], 'native_label': name,
                         'population': population, 'specialists': specialists, 'worked_mask': mask,
                         'raw_record_sha256': RAW_ROW_HASHES[str(slot)]})
    for refusal, digest in zip(audit['strict_refusals'], (WITNESS_SHA, REFUSAL_SHA), strict=True):
        require(refusal['source_sha256'] == digest and refusal['projection_error'] == 'unknown base population'
                and SHA256.fullmatch(refusal['frame_sha256']) and refusal['samples'] == [expected] * 3,
                'Original strict refusal and repeated affected rows differ')
    epi = ('MY3066', EVENTS[3140], OUTBREAK, *RIOTS[3067], 'MY3067', 'MY3068')
    require(len(audit['exact_affected_native_rows']) == 3, 'Original epidemic city count differs')
    for item, city in zip(audit['exact_affected_native_rows'], expected, strict=True):
        require(item['tile'] == city['tile'] and item['owner'] == 2
                and item['stages'] == [native_city(worlds[stages[i]['world']]['native'], 2, city['tile']) for i in epi],
                'Original affected city stages differ')
    before, during = (worlds[stages[k]['world']]['native']['bases'] for k in ('MY3066', OUTBREAK))
    previous = {(c['owner'], c['x'], c['y']): c['population'] for c in before}
    deltas = [{'owner': c['owner'], 'tile': [c['x'], c['y']], 'before': previous[(c['owner'], c['x'], c['y'])],
               'pending': c['population']} for c in during if (c['owner'], c['x'], c['y']) in previous
              and previous[(c['owner'], c['x'], c['y'])] != c['population']]
    require(sorted(deltas, key=lambda x: (x['owner'], x['tile'])) == audit['observed_population_deltas'],
            'Original same-location population samples differ')
    require(any('WITHIN 6 SQUARES' in p['label'] for p in stages[OUTBREAK]['paint'])
            and any('HOSPITALS OR OTHER ADVANCED MEDICAL FACILITIES' in p['label']
                    for p in stages[OUTBREAK]['paint'])
            and stages[OUTBREAK]['native']['modal'] == 1 and stages['MY3067']['native']['modal'] == 0
            and stages[MARKETS[2]]['native']['turn'] == 967,
            'Original painted epidemic report or first strict pending boundary differs')
    require([stages[i]['riot_focus_rgb'] for i in RIOTS[3067]]
            == [[[120, 164, 212], [103, 91, 181]], [[103, 91, 181], [120, 164, 212]]]
            and [p['id'] for p in stages[RIOTS[3067][1]]['paint'] if p.get('selected')] == ['proceed'],
            'Original riot focus paint differs')
    for (action, before, after, point, element), evidence in zip(TRANSPORT_ACTIONS, transports, strict=True):
        bounds = element_bounds(stages[before], element)
        require(evidence['action'] == action and evidence['before'] == before and evidence['after'] == after
                and evidence['point'] == point and evidence['control_bounds'] == bounds and inside(point, bounds)
                and evidence['source'] == {'name': f'campaign-my3067-original-{action}-transport.private.json',
                                            'sha256': TRANSPORT_SHA[action]}, 'Original transport or control differs')
    journal = {entry['index']: entry for entry in actions}
    require(3140 not in journal and [journal[i]['point'] for i in (3141, 3142, 3144)]
            == [t['point'] for t in transports[1:]], 'Original recovered transport was merged into the journal')


def validate_budget(stages, worlds, audits, facilities):
    for (anchor, ids, digest, reserve), evidence in zip(
            ((START, BUDGETS[0], BUDGET_PRE_SHA, '49'), (FINAL, BUDGETS[1], BUDGET_FINAL_SHA, '0')),
            audits, strict=True):
        require(evidence['source_sha256'] == digest and evidence['stages'] == list(ids)
                and all(stages[id]['world'] == stages[anchor]['world'] for id in ids), 'Original budget route differs')
        for identity, tile, budget in zip(ids[:2], ([0, 38], [4, 38]), ((3, 6, -3), (6, 10, -4)), strict=True):
            stage = stages[identity]
            data = stage['budget_witness']
            world = worlds[stage['world']]
            require(data['all_faction_treasury'] == energies(world)
                    and data['all_faction_treasury']['player:1'] == int(reserve)
                    and data['native_city'] == native_city(world['native'], 1, tile)
                    and data['city_budget']['tile'] == tile
                    and tuple(data['city_budget'][k] for k in ('income', 'cost', 'net')) == budget
                    and data['visible_summary'] == {'reserves': reserve, 'total_income': '9', 'maintenance': '-16',
                                                   'loans': '0', 'net_income': '-7/year'}
                    and row('close', 'Close', [513, 510, 759, 530]) in stage['paint'],
                    'Original budget city or measured figures differ')
    original = audits[1]['original_actions']
    require(audits[1]['input_control_links'] == [{'index': 3189, 'stage': BUDGETS[1][1], 'element': 'close'}]
            and [a['index'] for a in original] == list(range(3185, 3190))
            and original[-1]['point'] == [636, 520]
            and inside(original[-1]['point'], element_bounds(stages[BUDGETS[1][1]], 'close')),
            'Original final budget actions differ')
    require(facilities['source_sha256'] == FACILITIES_SHA and len(facilities['sources']) == 4,
            'Original independent facility comparison differs')
    for index, data in enumerate(facilities['measured_cities']):
        before, final = (stages[k]['city_facility_witnesses'][index] for k in (START, FINAL))
        require(before['labels'] == final['labels'] == data['facility_names']
                and before['installed_facility_ids'] == final['installed_facility_ids'] == sorted(map(int, data['facility_names']))
                and before['city_name'] == final['city_name'] == data['name']
                and [before['base']['runtime_id'], final['base']['runtime_id']] == data['native_slots']
                and all([c['base']['x'], c['base']['y']] == data['tile'] for c in (before, final)),
                'Original facility endpoint city or installed set differs')


def validate_save(stages, save, actions):
    require(save == {'index': 3184, 'action': 'click', 'point': [437, 512], 'native_year': 3071,
                     'stage': 'save-970-named', 'element': 'ok', 'source_sha256': MANUAL_SAVE_SHA}
            and save['index'] not in {a['index'] for a in actions}
            and inside(save['point'], element_bounds(stages[save['stage']], save['element']))
            and stages['save-970-named']['source']['save_receipt_sha256'] == SAVE_HASHES[970]
            and stages['save-970-confirmed']['world'] == stages[FINAL]['world'],
            'Original manual save and measured confirmation differ')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T970 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    parser.add_argument('--expected-sha256', help='Accepted normalized archive digest, once independently pinned')
    args = parser.parse_args()
    require(not args.out.resolve().is_relative_to(args.root.resolve()), 'Output must be outside the owner seal')
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(args.expected_sha256 is None or args.expected_sha256 == digest, 'Projected T970 digest differs')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
