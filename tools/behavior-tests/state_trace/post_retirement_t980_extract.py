"""Project and validate the owner-sealed original Crossfire T970–T980 continuation."""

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

from state_trace.post_retirement_t970_extract import notice_paint

MANIFEST_SHA = '68f6b166fd80160f3fab2e4b38eab8a471ef386563ac4d3a2429280ebed727c6'
FOLLOW_ON_SHA = '42e3186f37f02b2881682521be7d4ca50313e9b97c70ab4cafb7bf09fbc89b8e'
TAR_SHA = 'dd5d5d6fd7f7fba302c7d4f4e7071c77250dc759f3c76cab1e4aee0042eae3d4'
RESEARCH_AUDIT = 'campaign-my3075-original-probability-and-nanometallurgy-t980-audit.private.json'
RESEARCH_AUDIT_SHA = 'b64702953acbfa2f5a63771e40d23f26f5e0d247d78f33309936d1b4fb997bab'
MARKET_AUDIT = 'campaign-my3081-hive-market-original-t980-audit.private.json'
MARKET_AUDIT_SHA = '1364d2dc65840debfe850d0e530ffc3f12d16eac5db1de02206563b51bd29211'
FACILITIES = 'campaign-my3081-original-gaian-t980-facility-stability.private.json'
FACILITIES_SHA = '54b43223b78922bfcac22d55135fa91b66f01d8c6d4b381636f433ffc7b4813f'
BASE_FACILITIES = 'campaign-my3071-original-facility-bits-t970-live.private.json'
BASE_FACILITIES_SHA = '4d14abc6b62bf4947155881da9b48e1132a9c901fca2926126b3f2a5994186c9'
NAMED = {'campaign-my3071-t970-verified-map': (971, 0, 40, 513),
 'campaign-my3072-gaian-children-riots-proceed-selected-t980': (972, 1, 40, 521),
 'campaign-my3072-gaian-children-riots-t980': (972, 1, 40, 521),
 'campaign-my3072-hive-orbital-drone-mound-geosync-t980': (971, 1, 40, 520),
 'campaign-my3072-hive-orbital-society-grid-food-event-3193-t970': (971, 1, 40, 521),
 'campaign-my3073-gaian-children-riots-proceed-selected-t980': (973, 1, 40, 534),
 'campaign-my3073-gaian-children-riots-t980': (973, 1, 40, 534),
 'campaign-my3073-hive-market-initiative-notice-t980': (972, 1, 40, 534),
 'campaign-my3073-hive-orbital-society-grid-nessus-t980': (972, 1, 40, 531),
 'campaign-my3074-gaian-children-riots-proceed-selected-t980': (974, 1, 40, 546),
 'campaign-my3074-gaian-children-riots-t980': (974, 1, 40, 546),
 'campaign-my3074-hive-market-initiative-notice-t980': (973, 1, 40, 547),
 'campaign-my3074-hive-orbital-society-grid-food-event-3208-t970': (973, 1, 40, 544),
 'campaign-my3075-gaian-children-riots-proceed-selected-t980': (975, 1, 40, 560),
 'campaign-my3075-gaian-children-riots-t980': (975, 1, 40, 560),
 'campaign-my3075-hive-market-initiative-notice-t980': (974, 1, 40, 560),
 'campaign-my3075-hive-orbital-society-grid-nessus-t980': (974, 1, 40, 556),
 'campaign-my3075-original-nanometallurgy-selected-t980': (975, 0, 40, 560),
 'campaign-my3075-original-post-probability-research-route-t980': (975, 1, 40, 560),
 'campaign-my3075-original-probability-mechanics-award-t980': (975, 1, 40, 560),
 'campaign-my3076-gaian-children-riots-proceed-selected-t980': (976, 1, 40, 566),
 'campaign-my3076-gaian-children-riots-t980': (976, 1, 40, 566),
 'campaign-my3076-hive-market-initiative-notice-t980': (975, 1, 40, 566),
 'campaign-my3076-hive-orbital-society-grid-power-event-3228-t970': (975, 1, 40, 566),
 'campaign-my3077-gaian-children-riots-proceed-selected-t980': (977, 1, 40, 566),
 'campaign-my3077-gaian-children-riots-t980': (977, 1, 40, 566),
 'campaign-my3077-hive-market-initiative-notice-t980': (976, 1, 40, 566),
 'campaign-my3077-hive-orbital-paradise-swarming-geosync-t980': (976, 1, 40, 566),
 'campaign-my3077-hive-orbital-proletarian-knot-geosync-t980': (976, 1, 40, 566),
 'campaign-my3077-hive-orbital-workers-nest-geosync-t980': (976, 1, 40, 566),
 'campaign-my3078-gaian-children-riots-proceed-selected-t980': (978, 1, 40, 566),
 'campaign-my3078-gaian-children-riots-t980': (978, 1, 40, 566),
 'campaign-my3078-hive-market-initiative-notice-t980': (977, 1, 40, 566),
 'campaign-my3078-hive-orbital-paradise-swarming-hydroponics-t980': (977, 1, 40, 566),
 'campaign-my3078-hive-orbital-uhq-hydroponics-t980': (977, 1, 40, 566),
 'campaign-my3078-hive-orbital-workers-nest-hydroponics-t980': (977, 1, 40, 566),
 'campaign-my3079-gaian-children-riots-proceed-selected-t980': (979, 1, 40, 585),
 'campaign-my3079-gaian-children-riots-t980': (979, 1, 40, 585),
 'campaign-my3079-hive-market-initiative-notice-t980': (978, 1, 40, 587),
 'campaign-my3079-hive-orbital-fecundity-tower-geosync-t980': (978, 1, 40, 587),
 'campaign-my3079-hive-orbital-paradise-swarming-hydroponics-t980': (978, 1, 40, 587),
 'campaign-my3079-hive-orbital-social-artery-geosync-t980': (978, 1, 40, 587),
 'campaign-my3079-hive-orbital-socialism-tunnels-geosync-t980': (978, 1, 40, 587),
 'campaign-my3079-hive-orbital-workers-nest-nessus-t980': (978, 1, 40, 587),
 'campaign-my3080-gaian-children-riots-proceed-selected-t980': (980, 1, 40, 585),
 'campaign-my3080-gaian-children-riots-t980': (980, 1, 40, 585),
 'campaign-my3080-hive-market-initiative-notice-t980': (979, 1, 40, 585),
 'campaign-my3080-hive-orbital-fecundity-tower-hydroponics-t980': (979, 1, 40, 585),
 'campaign-my3080-hive-orbital-new-jerusalem-geosync-t980': (979, 1, 40, 585),
 'campaign-my3080-hive-orbital-paradise-swarming-hydroponics-t980': (979, 1, 40, 585),
 'campaign-my3080-hive-orbital-proletarian-knot-power-t980': (979, 1, 40, 585),
 'campaign-my3080-hive-orbital-society-grid-power-event-3287-t970': (979, 1, 40, 585),
 'campaign-my3080-hive-orbital-uhq-nessus-t980': (979, 1, 40, 585),
 'campaign-my3080-hive-orbital-workers-nest-power-t980': (979, 1, 40, 585),
 'campaign-my3081-gaian-children-riots-proceed-selected-t980': (981, 1, 40, 571),
 'campaign-my3081-gaian-children-riots-t980': (981, 1, 40, 571),
 'campaign-my3081-hive-market-initiative-notice-t980': (980, 1, 40, 585),
 'campaign-my3081-hive-orbital-fecundity-tower-nessus-t980': (980, 1, 40, 585),
 'campaign-my3081-hive-orbital-morgan-antimatter-geosync-t980': (980, 1, 40, 585),
 'campaign-my3081-hive-orbital-morgan-collections-geosync-t980': (980, 1, 40, 585),
 'campaign-my3081-hive-orbital-new-jerusalem-nessus-t980': (980, 1, 40, 585),
 'campaign-my3081-hive-orbital-paradise-swarming-hydroponics-t980': (980, 1, 40, 585),
 'campaign-my3081-hive-orbital-society-grid-food-event-3309-t970': (980, 1, 40, 585),
 'campaign-my3081-hive-orbital-uhq-hydroponics-t980': (980, 1, 40, 585),
 'campaign-my3081-t980-verified-map': (981, 0, 40, 571)}
SETTLED_COUNTS = ((40, 513),
 (40, 521),
 (40, 534),
 (40, 546),
 (40, 560),
 (40, 566),
 (40, 566),
 (40, 566),
 (40, 585),
 (40, 585),
 (40, 571))
INPUTS = [{'index': 3184, 'action': 'click', 'point': [437, 512], 'native_year': 3071},
 {'index': 3185, 'action': 'click', 'point': [60, 539], 'native_year': 3071},
 {'index': 3186, 'action': 'click', 'point': [27, 375], 'native_year': 3071},
 {'index': 3187, 'action': 'click', 'point': [260, 530], 'native_year': 3071},
 {'index': 3188, 'action': 'click', 'point': [124, 622], 'native_year': 3071},
 {'index': 3189, 'action': 'click', 'point': [636, 520], 'native_year': 3071},
 {'index': 3190, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3071},
 {'index': 3192, 'action': 'click', 'point': [511, 432], 'native_year': 3071},
 {'index': 3193, 'action': 'click', 'point': [511, 432], 'native_year': 3072},
 {'index': 3195, 'action': 'click', 'point': [511, 452], 'native_year': 3072},
 {'index': 3196, 'action': 'click', 'point': [675, 482], 'native_year': 3072},
 {'index': 3198, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3072},
 {'index': 3200, 'action': 'click', 'point': [511, 432], 'native_year': 3072},
 {'index': 3202, 'action': 'click', 'point': [511, 432], 'native_year': 3073},
 {'index': 3204, 'action': 'click', 'point': [511, 452], 'native_year': 3073},
 {'index': 3205, 'action': 'click', 'point': [675, 482], 'native_year': 3073},
 {'index': 3207, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3073},
 {'index': 3208, 'action': 'click', 'point': [511, 432], 'native_year': 3073},
 {'index': 3210, 'action': 'click', 'point': [511, 432], 'native_year': 3074},
 {'index': 3212, 'action': 'click', 'point': [511, 452], 'native_year': 3074},
 {'index': 3213, 'action': 'click', 'point': [675, 482], 'native_year': 3074},
 {'index': 3215, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3074},
 {'index': 3217, 'action': 'click', 'point': [511, 432], 'native_year': 3074},
 {'index': 3219, 'action': 'click', 'point': [511, 432], 'native_year': 3075},
 {'index': 3221, 'action': 'click', 'point': [511, 452], 'native_year': 3075},
 {'index': 3222, 'action': 'click', 'point': [675, 482], 'native_year': 3075},
 {'index': 3224, 'action': 'click', 'point': [512, 658], 'native_year': 3075},
 {'index': 3225, 'action': 'click', 'point': [153, 312], 'native_year': 3075},
 {'index': 3227, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3075},
 {'index': 3228, 'action': 'click', 'point': [511, 432], 'native_year': 3075},
 {'index': 3230, 'action': 'click', 'point': [511, 432], 'native_year': 3076},
 {'index': 3232, 'action': 'click', 'point': [511, 452], 'native_year': 3076},
 {'index': 3233, 'action': 'click', 'point': [675, 482], 'native_year': 3076},
 {'index': 3235, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3076},
 {'index': 3237, 'action': 'click', 'point': [511, 432], 'native_year': 3076},
 {'index': 3239, 'action': 'click', 'point': [511, 432], 'native_year': 3076},
 {'index': 3241, 'action': 'click', 'point': [511, 432], 'native_year': 3076},
 {'index': 3243, 'action': 'click', 'point': [511, 432], 'native_year': 3077},
 {'index': 3245, 'action': 'click', 'point': [511, 452], 'native_year': 3077},
 {'index': 3246, 'action': 'click', 'point': [675, 482], 'native_year': 3077},
 {'index': 3248, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3077},
 {'index': 3250, 'action': 'click', 'point': [511, 432], 'native_year': 3077},
 {'index': 3252, 'action': 'click', 'point': [511, 432], 'native_year': 3077},
 {'index': 3254, 'action': 'click', 'point': [511, 432], 'native_year': 3077},
 {'index': 3256, 'action': 'click', 'point': [511, 432], 'native_year': 3078},
 {'index': 3258, 'action': 'click', 'point': [511, 452], 'native_year': 3078},
 {'index': 3259, 'action': 'click', 'point': [675, 482], 'native_year': 3078},
 {'index': 3261, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3078},
 {'index': 3263, 'action': 'click', 'point': [511, 432], 'native_year': 3078},
 {'index': 3265, 'action': 'click', 'point': [511, 432], 'native_year': 3078},
 {'index': 3267, 'action': 'click', 'point': [511, 432], 'native_year': 3078},
 {'index': 3269, 'action': 'click', 'point': [511, 432], 'native_year': 3078},
 {'index': 3271, 'action': 'click', 'point': [511, 432], 'native_year': 3078},
 {'index': 3273, 'action': 'click', 'point': [511, 432], 'native_year': 3079},
 {'index': 3275, 'action': 'click', 'point': [511, 452], 'native_year': 3079},
 {'index': 3276, 'action': 'click', 'point': [675, 482], 'native_year': 3079},
 {'index': 3278, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3079},
 {'index': 3280, 'action': 'click', 'point': [511, 432], 'native_year': 3079},
 {'index': 3282, 'action': 'click', 'point': [511, 432], 'native_year': 3079},
 {'index': 3284, 'action': 'click', 'point': [511, 432], 'native_year': 3079},
 {'index': 3286, 'action': 'click', 'point': [511, 432], 'native_year': 3079},
 {'index': 3287, 'action': 'click', 'point': [511, 432], 'native_year': 3079},
 {'index': 3289, 'action': 'click', 'point': [511, 432], 'native_year': 3079},
 {'index': 3291, 'action': 'click', 'point': [511, 432], 'native_year': 3079},
 {'index': 3293, 'action': 'click', 'point': [511, 432], 'native_year': 3080},
 {'index': 3295, 'action': 'click', 'point': [511, 452], 'native_year': 3080},
 {'index': 3296, 'action': 'click', 'point': [675, 482], 'native_year': 3080},
 {'index': 3298, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3080},
 {'index': 3300, 'action': 'click', 'point': [511, 432], 'native_year': 3080},
 {'index': 3302, 'action': 'click', 'point': [511, 432], 'native_year': 3080},
 {'index': 3304, 'action': 'click', 'point': [511, 432], 'native_year': 3080},
 {'index': 3306, 'action': 'click', 'point': [511, 432], 'native_year': 3080},
 {'index': 3308, 'action': 'click', 'point': [511, 432], 'native_year': 3080},
 {'index': 3309, 'action': 'click', 'point': [511, 432], 'native_year': 3080},
 {'index': 3311, 'action': 'click', 'point': [511, 432], 'native_year': 3080},
 {'index': 3313, 'action': 'click', 'point': [511, 432], 'native_year': 3081},
 {'index': 3315, 'action': 'click', 'point': [511, 452], 'native_year': 3081},
 {'index': 3316, 'action': 'click', 'point': [675, 482], 'native_year': 3081}]
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]}
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
SAVES = ((970, 971, 3071, 254680, '6c15250e1faad34aa7ddecdefea7e537fa54a15e263199f1de3e8d166748745e'),
 (980, 981, 3081, 257696, '811f2dda21e1a34015d33cb79517dbf749af77fa8fcd99d721cf3695f9c87002'))
SAVE_HASHES = {970: '4dcc9ac1bda492376a8cee1bdb4bce6625f42f8015a5b188b4588d381a20f941',
 980: '5dc23de5c756505df00466aa233f22b34f611cc0a8396d328451bfe2f025ad19'}
TERMINAL_HASH = '5706f842fe61544ecee3624c8fa5c968336f2f8dbfb99c020ba29bd4333169fa'
LABELS = {'15': 'Nanometallurgy', '29': 'Probability Mechanics', '88': 'Transcendent Thought'}
LABS = (((29, 193), (88, 4695)),
 ((29, 202), (88, 2579)),
 ((29, 211), (88, 625)),
 ((29, 220), (88, 5000)),
 ((15, 5), (88, 3273)),
 ((15, 14), (88, 1741)),
 ((15, 23), (88, 395)),
 ((15, 33), (88, 5644)),
 ((15, 43), (88, 4589)),
 ((15, 53), (88, 3841)),
 ((15, 63), (88, 3236)))

START = 'campaign-my3071-t970-verified-map'
FINAL = 'campaign-my3081-t980-verified-map'
AWARD = 'campaign-my3075-original-probability-mechanics-award-t980'
CHOOSER = 'campaign-my3075-original-post-probability-research-route-t980'
SELECTED = 'campaign-my3075-original-nanometallurgy-selected-t980'
MARKETS = tuple(f'campaign-my{year}-hive-market-initiative-notice-t980' for year in range(3073, 3082))
MARKET_ACKS = (3202, 3210, 3219, 3230, 3243, 3256, 3273, 3293, 3313)
MARKET_TREASURIES = (679, 440, 283, 195, 67, 33, 258, 647, 1219)
SETTLED_MARKETS = (START, *(f'MY{y}' for y in range(3072, 3082)))
MARKET_READS = (*SETTLED_MARKETS, *MARKETS, FINAL)
NOTICE_OK = [182, 422, 840, 442]
AWARD_OK = [252, 649, 772, 669]
CHOOSER_FOCUS = [40, 206, 271, 587]
EVENTS = {int(key.rsplit('-', 2)[-2]): key for key in NAMED if '-event-' in key}
LINKS = (
    (3224, AWARD, 'ok'), (3225, CHOOSER, 'focused-card'),
    *((i, stage, 'ok') for i, stage in zip(MARKET_ACKS, MARKETS, strict=True)),
    *((i, stage, 'ok') for i, stage in EVENTS.items()),
)
HISTORICAL_ORBITAL = {
    'campaign-my3063-original-hive-society-grid-hydroponics-notice-t970.png':
        ('Sky Hydroponics Lab', 'e68540bca0ab8d24eec5ba23ddaf44ea3df8b799ca7f727bd2207728227b779c'),
    'campaign-my3062-original-pending-second-t970.png': ('Orbital Power Transmitter', '72b60cf5f83e5c0dc139f8802b7d30ccf125068d7a1b34632041444c236c5717'),
}
# Some same-year orbital states have named source frames but lack a measured
# link to a particular journal entry. Sort those frames by source name only.
ORBITAL_BY_YEAR = {
    year: tuple(sorted(key for key in NAMED if key.startswith(f'campaign-my{year}-hive-orbital-')))
    for year in range(3072, 3082)
}
ORDER = ('MY3071', START, *(key for year in range(3072, 3082) for key in (
    *ORBITAL_BY_YEAR[year],
    *(key for key in MARKETS if key.startswith(f'campaign-my{year}-')),
    f'campaign-my{year}-gaian-children-riots-t980',
    f'campaign-my{year}-gaian-children-riots-proceed-selected-t980',
    *((AWARD, CHOOSER, SELECTED) if year == 3075 else ()),
    f'MY{year}',
)), FINAL)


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
            'Expected an owner-only T980 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']
    require(isinstance(files, dict) and len(files) == 199
            and all(name not in ('', '.', '..') and Path(name).name == name and isinstance(entry, dict)
                    and type(entry.get('bytes')) is int and entry['bytes'] > 0
                    and isinstance(entry.get('sha256'), str) and SHA256.fullmatch(entry['sha256'])
                    for name, entry in files.items()), 'Invalid T980 sealed source inventory')

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        path = root / name
        require(path.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(path, entry['sha256'], binary=binary)

    proof_name = 'post-retirement-follow-on-980.private.json'
    require(files[proof_name]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T980 follow-on receipt')
    proof = sealed(proof_name)
    require(files['session.private.json']['sha256'] == SESSION_SHA, 'Original session digest differs')
    session = sealed('session.private.json')
    require(all(session[key] == value for key, value in CAMPAIGN_PROVENANCE.items()), 'Original session differs')
    worlds, stages, raw = {}, {}, {}

    def stage(identity, state_name, frame_name, state, paint):
        sealed(frame_name, binary=True)
        source = {'checkpoint_sha256': files[state_name]['sha256'], 'frame_sha256': files[frame_name]['sha256']}
        current = {'id': identity, 'year': 2100 + state['native']['turn'],
                   'source_label_year': source_label_year(identity),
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
    require(stages.keys() == {f'MY{y}' for y in range(3071, 3082)}, 'Unexpected T980 settlement range')
    for stem in NAMED:
        name = stem + '.private.json'
        stage(stem, name, frame_name(stem), sealed(name), [])


    executable = CAMPAIGN_PROVENANCE['executable_sha256']

    def pinned(name, digest):
        require(files[name]['sha256'] == digest, f'Original receipt digest differs: {name}')
        return sealed(name)

    science = pinned(RESEARCH_AUDIT, RESEARCH_AUDIT_SHA)
    for identity, source in zip(RESEARCH_PHASES, science['all_original_worlds'], strict=True):
        require(source == {'name': source_stem(identity) + '.private.json',
                           'sha256': stages[identity]['source']['checkpoint_sha256']}, 'Original research world reference differs')
        stages[identity]['source']['research_audit_sha256'] = RESEARCH_AUDIT_SHA
    for identity, audited in ((AWARD, science['award']), (CHOOSER, science['chooser'])):
        require(audited['frame'] == {'name': frame_name(identity), 'sha256': stages[identity]['source']['frame_sha256']},
                'Original research paint frame differs')
    journal = {entry['index']: entry for entry in INPUTS}
    require(normalize_action(science['award']['ack']) == journal[3224]
            and normalize_action(science['chooser']['actual_input']) == journal[3225]
            and science['new_owned_technology_id'] == 29 and science['chooser']['next_native_technology'] == 15
            and science['target_and_labs_by_stage'] == [list(pair) for pair in RESEARCH_VALUES],
            'Original research selection or native readback differs')
    stages[AWARD]['paint'] = research_award(science['award'])
    stages[CHOOSER]['paint'] = research_chooser(science['chooser'])

    market = pinned(MARKET_AUDIT, MARKET_AUDIT_SHA)
    require(market['unmeasured_native_turns'] == []
            and market['actual_team_slots'] == [f'player:{i}' for i in range(1, 8)]
            and len(market['points']) == 11 and len(market['market_notice_stages']) == 9,
            'Original Market observation coverage differs')
    points = {p['original_world']['name']: p for p in (*market['points'], *market['market_notice_stages'])}
    market_raw = {}
    for identity in MARKET_READS:
        current = stages[identity]
        stem = source_stem(identity)
        data = witness(identity, 'market-campaign', stem=stem)
        market_raw[identity] = data
        require(data['checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and (data['native_turn'], data['year']) == (current['native']['turn'], current['year'])
                and data['original_executable_sha256'] == executable and data['session_sha256'] == SESSION_SHA,
                'Original Market source or clock differs')
        current['market_witness'] = {key: data[key] for key in (
            'faction_market_native_fields', 'faction_energy', 'original_installed_headquarters', 'actual_diplomacy_context')}
        if identity == FINAL:
            continue
        point = points[stem + '.private.json']
        require(point['measured_market'] == {'name': stem + '.market-campaign.private.json',
                                            'sha256': current['source']['market-campaign_sha256']}
                and point['original_world']['sha256'] == current['source']['checkpoint_sha256']
                and point['original_frame'] == {'name': frame_name(identity), 'sha256': current['source']['frame_sha256']}
                and (point['all_faction_market'], point['all_faction_treasury'], point['installed_headquarters'])
                    == (data['faction_market_native_fields'], data['faction_energy'], data['original_installed_headquarters']),
                'Original Market audit point differs from native witness')
        if identity in MARKETS:
            ack = point['original_acknowledgment']
            index = MARKET_ACKS[MARKETS.index(identity)]
            input_frame = ack['original_before_frame']
            require(point['painted_OK'] == NOTICE_OK and ack['point'] == journal[index]['point'] == [511, 432]
                    and ack['input_index'] == index and input_frame['name'] == f'action-{index}-before.png'
                    and SHA256.fullmatch(input_frame['sha256']), 'Original Market acknowledgment differs')
            if input_frame['name'] in files:
                sealed(input_frame['name'], binary=True)
                require(files[input_frame['name']]['sha256'] == input_frame['sha256'], 'Original Market input frame differs')
            current['source'].update(market_notice_audit_sha256=MARKET_AUDIT_SHA,
                                     ack_before_frame_sha256=input_frame['sha256'])
            current['displayed_market_deadline_year'] = point['painted_deadline']
            current['paint'] = notice_paint(point['painted_headlines'], NOTICE_OK)

    facility = pinned(FACILITIES, FACILITIES_SHA)
    baseline = pinned(BASE_FACILITIES, BASE_FACILITIES_SHA)
    require(facility['prior_live_facility_source'] == {'name': BASE_FACILITIES, 'sha256': BASE_FACILITIES_SHA}
            and facility['market_audit'] == {'name': MARKET_AUDIT, 'sha256': MARKET_AUDIT_SHA}
            and facility['native_turns'] == list(range(971, 982)) and facility['gaian_credits'] == [0] * 11
            and baseline['native_turn'] == 971 and baseline['original_executable_sha256'] == executable,
            'Original facility stability provenance differs')
    endpoints = baseline['original_native_gaian_cities']
    bits = [{'tile': c['tile'], 'slot': c['native_city']['runtime_id'], 'bits_hex': c['facility_bits_hex']}
            for c in endpoints]
    require(bits == facility['same_native_gaian_installed_facility_bits']
            and [c['native_city'] for c in endpoints] ==
                [native_city(raw[START]['native'], 1, [0, 38]), native_city(raw[START]['native'], 1, [4, 38])],
            'Original baseline facility rows differ')
    for identity in SETTLED_MARKETS:
        current = stages[identity]
        if identity != START:
            require(market_raw[identity]['original_gaian_installed_bits'] == bits,
                    'Original installed facility bits differ at settlement')
        current['source']['facility_stability_sha256'] = FACILITIES_SHA
        current['city_facility_witnesses'] = [
            {'city_name': c['label'], 'base': native_city(raw[identity]['native'], 1, c['tile']),
             'installed_facility_ids': sorted(map(int, c['selected_facilities'])), 'labels': c['selected_facilities']}
            for c in endpoints]

    orbital = {}
    for index, identity in EVENTS.items():
        name = identity + '.receipt.private.json'
        data = sealed(name)
        current = stages[identity]
        building, known_digest = HISTORICAL_ORBITAL[data['known_measured_frame']]
        site = native_city(raw[identity]['native'], 2, [17, 13])
        require(data['original_frame'] == frame_name(identity)
                and data['original_frame_sha256'] == current['source']['frame_sha256']
                and data['original_world_sha256'] == current['source']['checkpoint_sha256']
                and data['known_measured_frame_sha256'] == known_digest
                and (data['native_turn'], data['pending']) == (current['native']['turn'], current['native']['turn'] + 1)
                and data['original_control'] == NOTICE_OK and data['original_click'] == journal[index]['point']
                and data['exact_city'] == site and MATCHED_OK in data['original_matching_regions'],
                'Original orbital notice or matched control differs')
        current['source']['receipt_sha256'] = files[name]['sha256']
        current['paint'] = [row('ok', 'OK', data['original_control'])]
        current['original_builders'] = {'current_original_cities': [{'city_name': 'Society Grid', 'city': site}]}
        current['reported_building'] = building
        orbital[str(index)] = {k: data[k] for k in (
            'original_frame_sha256', 'original_world_sha256', 'known_measured_frame', 'known_measured_frame_sha256',
            'original_matching_regions', 'original_control', 'original_click', 'exact_city')}
        orbital[str(index)]['source_sha256'] = files[name]['sha256']
    for group in ORBITAL_BY_YEAR.values():
        for identity in group:
            if identity not in EVENTS.values():
                stages[identity]['input_link_status'] = 'no measured pre-input control binding'
    for year in range(3072, 3082):
        for suffix in ('riots', 'riots-proceed-selected'):
            identity = f'campaign-my{year}-gaian-children-{suffix}-t980'
            stages[identity]['city_witness'] = {'base': native_city(raw[identity]['native'], 1, [0, 38])}

    current = stages['MY3081']
    data = witness('MY3081', 'dust-cloud', stem='my3081')
    require(data['checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and (data['native_turn'], data['year']) == (981, 3081), 'Original terminal intake source differs')
    current['intake_witness'] = dust_fields(data)
    data = witness('MY3081', 'living-refinery-and-aerospace', stem='my3081', frame_key='source_frame_sha256')
    require(data['source_checkpoint'] == 'my3081.private.json' and data['source_frame'] == 'my3081-map.png'
            and data['source_checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and data['source_original_session_sha256'] == SESSION_SHA
            and (data['native_turn'], data['actual_year']) == (981, 3081), 'Original final queue source differs')
    current['project_readback'] = {key: data[key] for key in (
        'original_catalogue_labels', 'project_id', 'project_location_slot', 'city_queues_and_names')}
    result = {'market': {'source_sha256': MARKET_AUDIT_SHA, 'settled_stages': list(SETTLED_MARKETS)},
              'facilities': {'source_sha256': FACILITIES_SHA, 'baseline_sha256': BASE_FACILITIES_SHA,
                             'native_turns': facility['native_turns'], 'gaian_credits': facility['gaian_credits']},
              'research': {'source_sha256': RESEARCH_AUDIT_SHA, 'technology_awarded': 29, 'technology_selected': 15},
              'orbital': orbital}

    research_name = 'research-observed-my3071-my3081.private.json'
    research = sealed(research_name)
    require((research['first_year'], research['last_year']) == (3071, 3081)
            and research['executable_sha256'] == executable and research['definitions_name_by_observed_id'] == LABELS
            and [p['year'] for p in research['points']] == list(range(3071, 3082)), 'Original annual research differs')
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
        if turn == 980:
            image = 'save-980-named.png'
            sealed(image, binary=True)
            stages[FINAL]['paint_witnesses'] = [{
                'id': 'save-980-named', 'source': {'frame_sha256': files[image]['sha256'],
                                                 'save_receipt_sha256': SAVE_HASHES[turn]},
                'viewport_size': COORDINATES['viewport_size'], 'coordinate_space': COORDINATES['paint'],
                'paint': receipt['viewport_controls'] + [
                    row('filename-field', 'Save filename field', receipt['filename_field_bounds']),
                    row('filename-ink', 'Painted filename', receipt['painted_filename_ink_bounds'])],
            }]
    doc = {'version': 1, 'mode': 'one consecutive original campaign', 'coordinates': COORDINATES,
           'provenance': CAMPAIGN_PROVENANCE | {'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA,
                                               'owner_reported_tar_sha256': TAR_SHA},
           'route': [stages[key] for key in ORDER], 'worlds': worlds, 'original_inputs': actions,
           'input_control_links': action_links(stages, actions),
           'save_receipts': saves, 'audit': result,
           'research_source': {'source_sha256': files[research_name]['sha256'], 'definition_labels': LABELS}}
    validate(doc)
    return doc


def validate(doc):
    """Check normalized T980 evidence without opening owner-private inputs."""
    require(doc.keys() == {'version', 'mode', 'coordinates', 'provenance', 'route', 'worlds', 'original_inputs',
                           'input_control_links', 'save_receipts', 'audit', 'research_source'}
            and doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['coordinates'] == COORDINATES and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA,
                'owner_reported_tar_sha256': TAR_SHA}, 'T980 scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(s['id'] for s in route) == ORDER and {s['world'] for s in route} == worlds.keys(),
            'Unexpected T980 route or world inventory')
    stages = {s['id']: s for s in route}
    require(doc['original_inputs'] == INPUTS
            and doc['input_control_links'] == action_links(stages, doc['original_inputs'])
            and doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) | {'receipt_sha256': SAVE_HASHES[values[0]]}
                                        for values in SAVES],
            'T980 input, measured control or save receipts differ')
    previous = None
    for stage in route:
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        settled = identity.startswith('MY')
        turn, modal, cities, count = ((int(identity[2:]) - 2100, 0, *SETTLED_COUNTS[int(identity[2:]) - 3071])
                              if settled else NAMED[identity])
        display_year = source_label_year(identity)
        require(stage['source_label_year'] == display_year and stage['year'] == 2100 + turn and native['turn'] == turn
                and stage['native'] == {'turn': turn, 'modal': modal, 'base_count': cities, 'unit_count': count}
                and (len(native['bases']), len(native['units'])) == (cities, count)
                and [p['id'] for p in native['players'] if p['alive']] == [1, 2]
                and {'checkpoint_sha256', 'frame_sha256'} <= source.keys()
                and all(key.endswith('_sha256') and SHA256.fullmatch(value) for key, value in source.items())
                and (not settled or source.get('paint_source_sha256') == FOLLOW_ON_SHA),
                'Invalid T980 stage, native clock or source')
        validate_workers(native)
        paint = stage['paint']
        require(len({p['id'] for p in paint}) == len(paint), 'Duplicate measured T980 element')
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
    require(audits.keys() == {'market', 'facilities', 'research', 'orbital'}, 'Original T980 audit inventory differs')
    validate_research(stages, worlds, audits['research'])
    validate_markets(stages, worlds, audits['market'], audits['facilities'])
    validate_orbital(stages, worlds, audits['orbital'])
    require(stages[FINAL]['source']['terminal_source_sha256'] == TERMINAL_HASH
            and stages[START]['world'] == stages['MY3071']['world']
            and stages[FINAL]['world'] == stages['MY3081']['world'], 'Original continuation seam differs')
    save_view, = stages[FINAL]['paint_witnesses']
    require(save_view['id'] == 'save-980-named'
            and save_view['source']['save_receipt_sha256'] == SAVE_HASHES[980]
            and SHA256.fullmatch(save_view['source']['frame_sha256'])
            and save_view['coordinate_space'] == COORDINATES['paint']
            and save_view['viewport_size'] == COORDINATES['viewport_size']
            and [p['bounds'] for p in save_view['paint'] if p['id'] == 'ok'] == [[364, 502, 510, 522]],
            'Original Save Game paint witness differs')
    for p in save_view['paint']:
        row(p['id'], p['label'], p['bounds'])
    validate_intakes(stages['MY3081']['intake_witness'], worlds[stages[FINAL]['world']])
    project = stages['MY3081']['project_readback']
    require(project['project_id'] == 93
            and all(queue_fields(q) in worlds[stages[FINAL]['world']]['queues'] for q in project['city_queues_and_names']),
            'Original final queue and named project differ')
    research = doc['research_source']
    require(research.keys() == {'source_sha256', 'definition_labels'}
            and SHA256.fullmatch(research['source_sha256']) and research['definition_labels'] == LABELS,
            'Original annual research receipt differs')
    for offset, labs in enumerate(LABS):
        stage = stages[f'MY{3071 + offset}']
        gaia, hive = worlds[stage['world']]['native']['players'][:2]
        require(tuple((p['research_target'], p['research_accumulated']) for p in (gaia, hive)) == labs
                and {owner: changes['acquired'] for owner, changes in stage['research_changes'].items()}
                    == {str(o): [29] if o == 1 and offset == 4 else [] for o in range(1, 8)},
                'Original annual research differs')


RESEARCH_PHASES = ('MY3074', AWARD, CHOOSER, SELECTED, 'MY3075')
RESEARCH_VALUES = ((29, 220), (-1, 224), (-1, 224), (15, 5), (15, 5))
MATCHED_OK = [NOTICE_OK, '3829b29dd7580f147a74bd272c7a7bd34658bbeba6a29f7c602764700e1d440b']
OFFER_GLYPHS = (
    ('NANOMETALLURGY', [91, 216, 218, 235]),
    ('PLANETARY ECONOMICS', [305, 216, 476, 235]),
    ('UNIFIED FIELD THEORY', [544, 216, 707, 235]),
    ('FIELD MODULATION', [796, 216, 929, 231]),
)
AWARD_UNLOCKS = (
    ('TACHYON FIELD', [256, 372, 340, 386]),
    ('PROBABILITY SHEATH (6)', [256, 474, 386, 488]),
    ('NANOMETALLURGY', [517, 372, 610, 386]),
)


def source_label_year(identity):
    return int(identity[11:15] if identity.startswith('campaign-my') else identity[2:])


def validate_workers(native):
    require(all(type(c['workers']) is int and c['workers'] >= 0
                and c['workers'] == c['population'] - c['specialists'] for c in native['bases']),
            'Original T980 requires strict workforce rows')


def research_award(data):
    title = data['title']
    return [row('title', title['text'], title['bounds']), row('ok', 'OK', data['original_OK'])] + [
        row(f'unlock-{i}', p['text'], p['bounds']) for i, p in enumerate(data['unlocks'])]


def research_chooser(data):
    title = data['title']
    offers = data['four_offers']
    return [row('title', title['text'], title['bounds']),
            row('focused-card', offers[0]['text'], data['original_visible_focus']) | {'focused': True}] + [
        row(f'offer-{i}-title', p['text'], p['bounds']) for i, p in enumerate(offers)]


def validate_research(stages, worlds, audit):
    require(audit == {'source_sha256': RESEARCH_AUDIT_SHA, 'technology_awarded': 29, 'technology_selected': 15},
            'Original award audit differs')
    for key, expected in zip(RESEARCH_PHASES, RESEARCH_VALUES, strict=True):
        stage = stages[key]
        gaia = worlds[stage['world']]['native']['players'][0]
        require((gaia['research_target'], gaia['research_accumulated']) == expected
                and (29 in gaia['owned_tech_ids']) == (key != 'MY3074')
                and stage['source']['research_audit_sha256'] == RESEARCH_AUDIT_SHA,
                'Original Probability Mechanics award or Nanometallurgy selection phase differs')
    require(stages[AWARD]['native']['modal'] == stages[CHOOSER]['native']['modal'] == 1
            and stages[AWARD]['native']['turn'] == stages[CHOOSER]['native']['turn']
                == stages[SELECTED]['native']['turn'] == 975
            and stages[SELECTED]['native']['modal'] == 0
            and stages[AWARD]['world'] == stages[CHOOSER]['world'],
            'Original award, chooser or selection native boundaries differ')
    require(stages[AWARD]['paint'] == [
                row('title', 'PROBABILITY MECHANICS', [346, 136, 679, 175]), row('ok', 'OK', AWARD_OK),
                *(row(f'unlock-{i}', text, bounds) for i, (text, bounds) in enumerate(AWARD_UNLOCKS))]
            and stages[CHOOSER]['paint'] == [
                row('title', 'SELECT RESEARCH GOAL', [407, 175, 615, 197]),
                row('focused-card', 'NANOMETALLURGY', CHOOSER_FOCUS) | {'focused': True},
                *(row(f'offer-{i}-title', text, bounds) for i, (text, bounds) in enumerate(OFFER_GLYPHS))],
            'Original research effects or four measured chooser offers differ')


def validate_markets(stages, worlds, audit, facilities):
    require(audit == {'source_sha256': MARKET_AUDIT_SHA, 'settled_stages': list(SETTLED_MARKETS)}
            and {key for key, stage in stages.items() if 'market_witness' in stage} == set(MARKET_READS),
            'Original Market endpoint inventory differs')
    for key in MARKET_READS:
        stage = stages[key]
        data = stage['market_witness']
        world = worlds[stage['world']]
        fields = data['faction_market_native_fields']
        require(fields.keys() == {f'player:{i}' for i in range(1, 8)}
                and all(v.keys() == {'deadline_turn', 'stake'} and all(type(n) is int for n in v.values())
                        for v in fields.values()) and data['faction_energy'] == energies(world)
                and data['faction_energy']['player:1'] == 0
                and data['actual_diplomacy_context']['modal'] == stage['native']['modal'],
                'Original Market channels, treasury or modality differ')
        hqs = data['original_installed_headquarters']
        require(len(hqs) == 2 and {(h['owner'], h['native_base_slot'], tuple(h['tile']), h['name']) for h in hqs}
                == {(1, 38, (0, 38), 'Children of Earth'), (2, 0, (1, 3), 'The Hive')}
                and all(h['native_base'] == native_city(world['native'], h['owner'], h['tile']) for h in hqs),
                'Original Market headquarters differ')
    for key, year, treasury in zip(MARKETS, range(3092, 3101), MARKET_TREASURIES, strict=True):
        stage = stages[key]
        data = stage['market_witness']
        require(stage['displayed_market_deadline_year'] == year
                and data['faction_market_native_fields']['player:2'] == {'deadline_turn': year - 2100, 'stake': 1000}
                and data['faction_energy']['player:2'] == treasury
                and stage['source']['market_notice_audit_sha256'] == MARKET_AUDIT_SHA
                and SHA256.fullmatch(stage['source']['ack_before_frame_sha256'])
                and row('ok', 'OK', NOTICE_OK) in stage['paint']
                and any(str(year) in p['label'] and p['bounds'] == [389, 333, 718, 348] for p in stage['paint']),
                'Original Market notice paint or due date differs')
    require(stages['MY3081']['market_witness']['faction_energy']['player:2'] == 2199
            and stages[FINAL]['market_witness']['faction_market_native_fields']['player:2']
                == {'deadline_turn': 1000, 'stake': 1000},
            'Original terminal Market readback differs')
    require(facilities == {'source_sha256': FACILITIES_SHA, 'baseline_sha256': BASE_FACILITIES_SHA,
                           'native_turns': list(range(971, 982)), 'gaian_credits': [0] * 11},
            'Original facility stability provenance differs')
    for key in SETTLED_MARKETS:
        stage = stages[key]
        world = worlds[stage['world']]
        cities = stage['city_facility_witnesses']
        require(len(cities) == 2 and stage['source']['facility_stability_sha256'] == FACILITIES_SHA,
                'Original facility census differs')
        for witness, tile, slot, known in zip(
                cities, ([0, 38], [4, 38]), (38, 39), ([1, 3, 4, 6, 7, 24, 29], [3, 6, 11, 19, 24]), strict=True):
            require(witness['base'] == native_city(world['native'], 1, tile) and witness['base']['runtime_id'] == slot
                    and witness['installed_facility_ids'] == sorted(map(int, witness['labels'])) == known,
                    'Original at-site facility readback differs')


def validate_orbital(stages, worlds, audit):
    require(audit.keys() == {str(index) for index in EVENTS}, 'Original orbital receipt inventory differs')
    for index, key in EVENTS.items():
        data = audit[str(index)]
        stage = stages[key]
        city = native_city(worlds[stage['world']]['native'], 2, [17, 13])
        building, known_digest = HISTORICAL_ORBITAL[data['known_measured_frame']]
        require(data['exact_city'] == city
                and stage['original_builders']['current_original_cities'] == [{'city_name': 'Society Grid', 'city': city}]
                and stage['reported_building'] == building
                and data['original_frame_sha256'] == stage['source']['frame_sha256']
                and data['original_world_sha256'] == stage['source']['checkpoint_sha256']
                and data['known_measured_frame_sha256'] == known_digest
                and data['source_sha256'] == stage['source']['receipt_sha256']
                and data['original_click'] == [511, 432]
                and data['original_control'] == NOTICE_OK and MATCHED_OK in data['original_matching_regions']
                and stage['paint'] == [row('ok', 'OK', NOTICE_OK)],
                'Original orbital matched frame, builder or control differs')
    for group in ORBITAL_BY_YEAR.values():
        for key in group:
            if key not in EVENTS.values():
                require(not stages[key]['paint']
                        and stages[key]['input_link_status'] == 'no measured pre-input control binding',
                        'Unmatched orbital notice contains inferred geometry')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T980 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    parser.add_argument('--expected-sha256', help='Accepted normalized archive digest, once independently pinned')
    args = parser.parse_args()
    require(not args.out.resolve().is_relative_to(args.root.resolve()), 'Output must be outside the owner seal')
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(args.expected_sha256 is None or args.expected_sha256 == digest, 'Projected T980 digest differs')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
