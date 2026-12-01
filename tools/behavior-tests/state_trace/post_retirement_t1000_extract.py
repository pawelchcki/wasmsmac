"""Project and validate the owner-sealed original Crossfire T990–T1000 continuation."""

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
from state_trace.post_retirement_t940_extract import energies, intake, native_city
from state_trace.post_retirement_t960_extract import validate_intakes
from state_trace.post_retirement_t970_extract import notice_paint
from state_trace.post_retirement_t980_extract import research_award, validate_workers

MANIFEST_SHA = '931d3e7d20a91588f773913ad42241f2a45b3187e462df33888d4e2b8e3cd4b2'
FOLLOW_ON_SHA = 'af936b0a52c8bef4e5c49b4dcff7590944063332622987ce779864e3766453b5'
TAR_SHA = '6688de6311ecf72298daba8dc2af96a077ee676553e926400f87f3d6b9cdd692'
RESEARCH_AUDIT = 'campaign-my3098-original-nanometallurgy-and-matter-compression-t1000-audit.private.json'
RESEARCH_AUDIT_SHA = '16632bb40068e93a9ae9a32c314a9b224eaf410c7a9da01e1cdda7cae93ea151'
MARKET_AUDIT = 'campaign-my3101-hive-market-original-t1000-audit.private.json'
MARKET_AUDIT_SHA = '8cb14c5e0078a996b3661c5f72e0acd77c8c8ef433c94db6276fd12f0b2bdb74'
HAZE_AUDIT = 'campaign-my3101-original-oak-haze-onset-t1000-audit.private.json'
HAZE_AUDIT_SHA = '082dc25f15c736bec57053b5efed44acee301ef8bb9c232265f625d86ecd78df'
SAVE_NAMED = 'campaign-my3101-original-four-digit-save-named.private.json'
SAVE_NAMED_SHA = '36cb38f3a7d87652f927ff4dd635f6b1b6360a424b35d40c402f1d1b54023f8c'
SAVE_BEFORE = 'campaign-my3101-original-four-digit-save-before.private.json'
SAVE_BEFORE_SHA = '2d1deeb015b5aee2804d3aafb6f1bf777b948dd4bfea317e9f38ef7e0f0279c4'
SAVE_HANDOFF = 'campaign-my3100-original-four-digit-save-handoff.private.json'
SAVE_HANDOFF_SHA = '4d815b6ec057959ab129c9f0df535f5da7257247b846e3b2c6dca7b195eb5fdd'
NAMED = {'campaign-my3091-t990-verified-map': (991, 0, 40, 593),
 'campaign-my3092-gaian-children-riots-proceed-selected-t1000': (992, 1, 40, 598),
 'campaign-my3092-gaian-children-riots-t1000': (992, 1, 40, 598),
 'campaign-my3092-hive-market-initiative-notice-t1000': (991, 1, 40, 628),
 'campaign-my3092-hive-orbital-society-grid-nessus-t1000': (991, 1, 40, 628),
 'campaign-my3092-hive-orbital-uhq-power-event-3495-t970': (991, 1, 40, 626),
 'campaign-my3093-gaian-children-riots-proceed-selected-t1000': (993, 1, 40, 601),
 'campaign-my3093-gaian-children-riots-t1000': (993, 1, 40, 601),
 'campaign-my3093-hive-market-initiative-notice-t1000': (992, 1, 40, 602),
 'campaign-my3093-hive-orbital-society-grid-power-event-3506-t970': (992, 1, 40, 602),
 'campaign-my3093-hive-orbital-uhq-power-event-3505-t970': (992, 1, 40, 599),
 'campaign-my3094-gaian-children-riots-proceed-selected-t1000': (994, 1, 40, 605),
 'campaign-my3094-gaian-children-riots-t1000': (994, 1, 40, 605),
 'campaign-my3094-hive-market-initiative-notice-t1000': (993, 1, 40, 606),
 'campaign-my3094-hive-orbital-society-grid-power-event-3515-t970': (993, 1, 40, 606),
 'campaign-my3094-hive-orbital-uhq-power-event-3514-t970': (993, 1, 40, 603),
 'campaign-my3095-gaian-children-riots-proceed-selected-t1000': (995, 1, 40, 607),
 'campaign-my3095-gaian-children-riots-t1000': (995, 1, 40, 607),
 'campaign-my3095-hive-market-initiative-notice-t1000': (994, 1, 40, 608),
 'campaign-my3095-hive-orbital-society-grid-power-event-3523-t970': (994, 1, 40, 608),
 'campaign-my3096-gaian-children-riots-proceed-selected-t1000': (996, 1, 40, 612),
 'campaign-my3096-gaian-children-riots-t1000': (996, 1, 40, 612),
 'campaign-my3096-hive-market-initiative-notice-t1000': (995, 1, 40, 612),
 'campaign-my3096-hive-orbital-society-grid-power-event-3531-t970': (995, 1, 40, 612),
 'campaign-my3097-gaian-children-riots-proceed-selected-t1000': (997, 1, 40, 615),
 'campaign-my3097-gaian-children-riots-t1000': (997, 1, 40, 615),
 'campaign-my3097-hive-market-initiative-notice-t1000': (996, 1, 40, 615),
 'campaign-my3097-hive-orbital-working-man-hold-geosync-t1000': (996, 1, 40, 615),
 'campaign-my3098-gaian-children-riots-proceed-selected-t1000': (998, 1, 40, 616),
 'campaign-my3098-gaian-children-riots-t1000': (998, 1, 40, 616),
 'campaign-my3098-hive-market-initiative-notice-t1000': (997, 1, 40, 648),
 'campaign-my3098-original-matter-compression-selected-t1000': (998, 0, 40, 616),
 'campaign-my3098-original-nanometallurgy-award-t1000': (998, 1, 40, 616),
 'campaign-my3098-original-post-nanometallurgy-research-route-t1000': (998, 1, 40, 616),
 'campaign-my3099-gaian-children-riots-proceed-selected-t1000': (999, 1, 40, 616),
 'campaign-my3099-gaian-children-riots-t1000': (999, 1, 40, 616),
 'campaign-my3099-hive-market-initiative-notice-t1000': (998, 1, 40, 617),
 'campaign-my3100-gaian-children-riots-proceed-selected-t1000': (1000, 1, 40, 616),
 'campaign-my3100-gaian-children-riots-t1000': (1000, 1, 40, 616),
 'campaign-my3100-hive-market-initiative-notice-t1000': (999, 1, 40, 617),
 'campaign-my3101-gaian-children-riots-proceed-selected-t1000': (1001, 1, 40, 633),
 'campaign-my3101-gaian-children-riots-t1000': (1001, 1, 40, 633),
 'campaign-my3101-hive-market-initiative-notice-t1000': (1000, 1, 40, 635),
 'campaign-my3101-original-resplendent-oak-severe-haze-t1000': (1001, 1, 40, 634),
 'campaign-my3101-t1000-verified-map': (1001, 0, 40, 633),
 'save-1000-confirmed': (1001, 0, 40, 633),
 'save-1000-named': (1001, 1, 40, 633)}
SETTLED_COUNTS = ((40, 593),
 (40, 598),
 (40, 601),
 (40, 605),
 (40, 607),
 (40, 612),
 (40, 615),
 (40, 616),
 (40, 616),
 (40, 616),
 (40, 633))
INPUTS = [{'index': 3494, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3091},
 {'index': 3495, 'action': 'click', 'point': [511, 432], 'native_year': 3091},
 {'index': 3497, 'action': 'click', 'point': [511, 432], 'native_year': 3091},
 {'index': 3499, 'action': 'click', 'point': [511, 432], 'native_year': 3092},
 {'index': 3501, 'action': 'click', 'point': [511, 452], 'native_year': 3092},
 {'index': 3502, 'action': 'click', 'point': [675, 482], 'native_year': 3092},
 {'index': 3504, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3092},
 {'index': 3505, 'action': 'click', 'point': [511, 432], 'native_year': 3092},
 {'index': 3506, 'action': 'click', 'point': [511, 432], 'native_year': 3092},
 {'index': 3508, 'action': 'click', 'point': [511, 432], 'native_year': 3093},
 {'index': 3510, 'action': 'click', 'point': [511, 452], 'native_year': 3093},
 {'index': 3511, 'action': 'click', 'point': [675, 482], 'native_year': 3093},
 {'index': 3513, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3093},
 {'index': 3514, 'action': 'click', 'point': [511, 432], 'native_year': 3093},
 {'index': 3515, 'action': 'click', 'point': [511, 432], 'native_year': 3093},
 {'index': 3517, 'action': 'click', 'point': [511, 432], 'native_year': 3094},
 {'index': 3519, 'action': 'click', 'point': [511, 452], 'native_year': 3094},
 {'index': 3520, 'action': 'click', 'point': [675, 482], 'native_year': 3094},
 {'index': 3522, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3094},
 {'index': 3523, 'action': 'click', 'point': [511, 432], 'native_year': 3094},
 {'index': 3525, 'action': 'click', 'point': [511, 432], 'native_year': 3095},
 {'index': 3527, 'action': 'click', 'point': [511, 452], 'native_year': 3095},
 {'index': 3528, 'action': 'click', 'point': [675, 482], 'native_year': 3095},
 {'index': 3530, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3095},
 {'index': 3531, 'action': 'click', 'point': [511, 432], 'native_year': 3095},
 {'index': 3533, 'action': 'click', 'point': [511, 432], 'native_year': 3096},
 {'index': 3535, 'action': 'click', 'point': [511, 452], 'native_year': 3096},
 {'index': 3536, 'action': 'click', 'point': [675, 482], 'native_year': 3096},
 {'index': 3538, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3096},
 {'index': 3540, 'action': 'click', 'point': [511, 432], 'native_year': 3096},
 {'index': 3542, 'action': 'click', 'point': [511, 432], 'native_year': 3097},
 {'index': 3544, 'action': 'click', 'point': [511, 452], 'native_year': 3097},
 {'index': 3545, 'action': 'click', 'point': [675, 482], 'native_year': 3097},
 {'index': 3547, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3097},
 {'index': 3549, 'action': 'click', 'point': [511, 432], 'native_year': 3098},
 {'index': 3551, 'action': 'click', 'point': [511, 452], 'native_year': 3098},
 {'index': 3552, 'action': 'click', 'point': [675, 482], 'native_year': 3098},
 {'index': 3554, 'action': 'click', 'point': [512, 658], 'native_year': 3098},
 {'index': 3555, 'action': 'click', 'point': [628, 313], 'native_year': 3098},
 {'index': 3557, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3098},
 {'index': 3559, 'action': 'click', 'point': [511, 432], 'native_year': 3099},
 {'index': 3561, 'action': 'click', 'point': [511, 452], 'native_year': 3099},
 {'index': 3562, 'action': 'click', 'point': [675, 482], 'native_year': 3099},
 {'index': 3564, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3099},
 {'index': 3566, 'action': 'click', 'point': [511, 432], 'native_year': 3100},
 {'index': 3568, 'action': 'click', 'point': [511, 452], 'native_year': 3100},
 {'index': 3569, 'action': 'click', 'point': [675, 482], 'native_year': 3100},
 {'index': 3571, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3100},
 {'index': 3573, 'action': 'click', 'point': [511, 432], 'native_year': 3101},
 {'index': 3575, 'action': 'click', 'point': [511, 432], 'native_year': 3101},
 {'index': 3577, 'action': 'click', 'point': [511, 452], 'native_year': 3101},
 {'index': 3578, 'action': 'click', 'point': [675, 482], 'native_year': 3101}]
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]}
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
SAVES = ((990, 991, 3091, 258840, '4a50dca36a388d4f5d3cda3632533e785a7f7f657d1f4d6a9d8c0fc04ca73a30'),
 (1000, 1001, 3101, 260920, '17b39df1944e51055f5c2034c7b3741a54df04e8fa1ca453d580cbe269433e9f'))
SAVE_HASHES = {990: '7e847c450605ea161fb61d7699212a990ddd065e5f0e02ffc4daf1567940abb9',
 1000: 'fc06a6568d3afae17ce884dd9029138520bbf51563dc2ff7049b4422795b76c3'}
TERMINAL_HASH = '07478aa06322785c9c2ae64ab5105669a5019903246b187c36ea5b8b892c4a34'
LABELS = {'15': 'Nanometallurgy', '19': 'Matter Compression', '88': 'Transcendent Thought'}
LABS = (((15, 165), (88, 4776)),
 ((15, 175), (88, 5046)),
 ((15, 185), (88, 5054)),
 ((15, 195), (88, 5100)),
 ((15, 205), (88, 5155)),
 ((15, 215), (88, 5619)),
 ((15, 225), (88, 6073)),
 ((19, 0), (88, 6518)),
 ((19, 10), (88, 7131)),
 ((19, 20), (88, 0)),
 ((19, 29), (88, 435)))
MARKET_ACKS = (3499, 3508, 3517, 3525, 3533, 3542, 3549, 3559, 3566, 3573)
MARKET_TREASURIES = (10258, 13592, 14794, 15907, 17486, 19171, 21040, 24816, 26985, 8382)
MARKET_SETTLED_VALUES = ((1010, 1000, 8820),
 (1011, 1000, 12288),
 (1012, 1000, 13662),
 (1013, 1000, 14794),
 (1014, 1000, 15977),
 (1015, 1000, 17486),
 (1016, 1000, 19171),
 (1017, 1000, 23000),
 (1018, 1000, 24816),
 (1019, 1000, 6746),
 (1020, 1000, 8452))
HISTORICAL_ORBITAL = {'campaign-my3062-original-pending-first-t970.png': ('Orbital Power Transmitter',
                                                     'a80ba484bff02e1d93f4353ec630a8a635795d6d044893f8f88e5ed086675ae3'),
 'campaign-my3062-original-pending-second-t970.png': ('Orbital Power Transmitter',
                                                      '72b60cf5f83e5c0dc139f8802b7d30ccf125068d7a1b34632041444c236c5717')}

START = 'campaign-my3091-t990-verified-map'
FINAL = 'campaign-my3101-t1000-verified-map'
AWARD = 'campaign-my3098-original-nanometallurgy-award-t1000'
CHOOSER = 'campaign-my3098-original-post-nanometallurgy-research-route-t1000'
SELECTED = 'campaign-my3098-original-matter-compression-selected-t1000'
HAZE = 'campaign-my3101-original-resplendent-oak-severe-haze-t1000'
NAMED_SAVE_STAGE = 'save-1000-named'
CONFIRMED_SAVE_STAGE = 'save-1000-confirmed'
MARKETS = tuple(f'campaign-my{year}-hive-market-initiative-notice-t1000' for year in range(3092, 3102))
SETTLED_MARKETS = (START, *(f'MY{y}' for y in range(3092, 3102)))
MARKET_READS = (*SETTLED_MARKETS, *MARKETS, HAZE, FINAL)
NOTICE_OK = [182, 422, 840, 442]
AWARD_OK = [252, 649, 772, 669]
MATCHED_OK = [NOTICE_OK, '3829b29dd7580f147a74bd272c7a7bd34658bbeba6a29f7c602764700e1d440b']
EVENTS = {int(key.rsplit('-', 2)[-2]): key for key in NAMED if '-event-' in key}
LINKS = (
    (3554, AWARD, 'ok'), (3575, HAZE, 'ok'),
    *((i, stage, 'ok') for i, stage in zip(MARKET_ACKS, MARKETS, strict=True)),
    *((i, stage, 'ok') for i, stage in EVENTS.items()),
)
ORBITAL_BY_YEAR = {
    year: tuple(sorted((key for key in NAMED if key.startswith(f'campaign-my{year}-hive-orbital-')),
                       key=lambda key: (key not in EVENTS.values(), next((i for i, s in EVENTS.items() if s == key), 0), key)))
    for year in range(3092, 3102)
}
ORDER = ('MY3091', START, *(key for year in range(3092, 3102) for key in (
    *ORBITAL_BY_YEAR[year],
    MARKETS[year - 3092],
    *((HAZE,) if year == 3101 else ()),
    f'campaign-my{year}-gaian-children-riots-t1000',
    f'campaign-my{year}-gaian-children-riots-proceed-selected-t1000',
    *((AWARD, CHOOSER, SELECTED) if year == 3098 else ()),
    f'MY{year}',
)), NAMED_SAVE_STAGE, CONFIRMED_SAVE_STAGE, FINAL)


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
            'Expected an owner-only T1000 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']
    require(isinstance(files, dict) and len(files) == 173
            and all(name not in ('', '.', '..') and Path(name).name == name and isinstance(entry, dict)
                    and type(entry.get('bytes')) is int and entry['bytes'] > 0
                    and isinstance(entry.get('sha256'), str) and SHA256.fullmatch(entry['sha256'])
                    for name, entry in files.items()), 'Invalid T1000 sealed source inventory')

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        path = root / name
        require(path.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(path, entry['sha256'], binary=binary)

    proof_name = 'post-retirement-follow-on-1000.private.json'
    require(files[proof_name]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T1000 follow-on receipt')
    proof = sealed(proof_name)
    actions = scoped_actions(proof['original_actions'])
    journal = {entry['index']: entry for entry in actions}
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
    require(stages.keys() == {f'MY{y}' for y in range(3091, 3102)}, 'Unexpected T1000 settlement range')
    for stem in NAMED:
        name = stem + '.private.json'
        stage(stem, name, frame_name(stem), sealed(name), [])

    executable = CAMPAIGN_PROVENANCE['executable_sha256']

    def pinned(name, digest):
        require(files[name]['sha256'] == digest, f'Original receipt digest differs: {name}')
        return sealed(name)

    market = pinned(MARKET_AUDIT, MARKET_AUDIT_SHA)
    require(market['unmeasured_native_turns'] == []
            and market['actual_team_slots'] == [f'player:{i}' for i in range(1, 8)]
            and len(market['points']) == 11 and len(market['market_notice_stages']) == 10,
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
        if identity in (FINAL, HAZE):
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

    science = pinned(RESEARCH_AUDIT, RESEARCH_AUDIT_SHA)
    for identity, source in zip(RESEARCH_PHASES, science['all_original_worlds'], strict=True):
        require(source == {'name': source_stem(identity) + '.private.json',
                           'sha256': stages[identity]['source']['checkpoint_sha256']}, 'Original research world reference differs')
        stages[identity]['source']['research_audit_sha256'] = RESEARCH_AUDIT_SHA
    for identity, audited in ((AWARD, science['award']), (CHOOSER, science['chooser'])):
        require(audited['frame'] == {'name': frame_name(identity), 'sha256': stages[identity]['source']['frame_sha256']},
                'Original research paint frame differs')
    require(normalize_action(science['award']['ack']) == journal[3554]
            and normalize_action(science['chooser']['actual_input']) == journal[3555]
            and science['new_owned_technology_id'] == 15 and science['chooser']['next_native_technology'] == 19
            and science['target_and_labs_by_stage'] == [list(pair) for pair in RESEARCH_VALUES],
            'Original research selection or native readback differs')
    stages[AWARD]['paint'] = research_award(science['award'])
    stages[CHOOSER]['paint'] = research_chooser(science['chooser'])

    haze = pinned(HAZE_AUDIT, HAZE_AUDIT_SHA)
    current = stages[HAZE]
    require(haze['original_frame'] == {'name': frame_name(HAZE), 'sha256': current['source']['frame_sha256']}
            and haze['all_seven_world'] == {'name': HAZE + '.private.json',
                                          'sha256': current['source']['checkpoint_sha256']}
            and haze['original_native_notice'] == current['native']['turn'] == 1001
            and haze['observed_city_tile'] == [4, 38]
            and normalize_action(haze['actual_ack']) == journal[3575],
            'Original Oak haze notice provenance differs')
    current['source']['haze_audit_sha256'] = HAZE_AUDIT_SHA
    current['paint'] = notice_paint(haze['original_text_lines'], haze['actual_original_ok'])
    current['city_witness'] = {'base': native_city(raw[HAZE]['native'], 1, [4, 38])}
    for identity, expected in zip((None, HAZE, 'MY3101'), haze['read_only_native_reports'], strict=True):
        if identity is None:
            continue  # Historical receipt is pinned by the audit and outside this seal.
        stem = source_stem(identity)
        data = witness(identity, 'dust-cloud', stem=stem)
        stage = stages[identity]
        require(expected['name'] == stem + '.dust-cloud.private.json'
                and expected['sha256'] == stage['source']['dust-cloud_sha256']
                and (data['native_turn'], data['year'], data['checkpoint_sha256'])
                    == (1001, 3101, stage['source']['checkpoint_sha256'])
                and data['stored_dust_cloud_word'] == expected['global_dust_word'] == 0
                and expected['original_gaian_base_intakes'] == [r for r in data['city_stored_intakes'] if r['owner'] == 1],
                'Original haze native intake source differs')
        stage['intake_witness'] = dust_fields(data)

    orbital = {}
    for index, identity in EVENTS.items():
        name = identity + '.receipt.private.json'
        data = sealed(name)
        current = stages[identity]
        building, known_digest = HISTORICAL_ORBITAL[data['known_measured_frame']]
        city_name, tile = orbital_site(data['known_measured_frame'])
        site = native_city(raw[identity]['native'], 2, tile)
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
        current['original_builders'] = {'current_original_cities': [{'city_name': city_name, 'city': site}]}
        current['reported_building'] = building
        orbital[str(index)] = {k: data[k] for k in (
            'original_frame_sha256', 'original_world_sha256', 'known_measured_frame', 'known_measured_frame_sha256',
            'original_matching_regions', 'original_control', 'original_click', 'exact_city')}
        orbital[str(index)]['source_sha256'] = files[name]['sha256']
    for group in ORBITAL_BY_YEAR.values():
        for identity in group:
            if identity not in EVENTS.values():
                stages[identity]['input_link_status'] = 'no measured pre-input control binding'
    for year in range(3092, 3102):
        for suffix in ('riots', 'riots-proceed-selected'):
            identity = f'campaign-my{year}-gaian-children-{suffix}-t1000'
            stages[identity]['city_witness'] = {'base': native_city(raw[identity]['native'], 1, [0, 38])}

    current = stages['MY3101']
    data = witness('MY3101', 'living-refinery-and-aerospace', stem='my3101', frame_key='source_frame_sha256')
    require(data['source_checkpoint'] == 'my3101.private.json' and data['source_frame'] == 'my3101-map.png'
            and data['source_checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and data['source_original_session_sha256'] == SESSION_SHA
            and (data['native_turn'], data['actual_year']) == (1001, 3101), 'Original final queue source differs')
    current['project_readback'] = {key: data[key] for key in (
        'original_catalogue_labels', 'project_id', 'project_location_slot', 'city_queues_and_names')}

    result = {
        'market': {'source_sha256': MARKET_AUDIT_SHA, 'settled_stages': list(SETTLED_MARKETS)},
        'research': {'source_sha256': RESEARCH_AUDIT_SHA, 'technology_awarded': 15, 'technology_selected': 19,
                     'selection_input': journal[3555], 'selection_stage': CHOOSER},
        'haze': {'source_sha256': HAZE_AUDIT_SHA, 'notice_stage': HAZE, 'settled_stage': 'MY3101',
                 'read_only_native_reports': haze['read_only_native_reports']},
        'orbital': orbital,
    }
    research_name = 'research-observed-my3091-my3101.private.json'
    research = sealed(research_name)
    require((research['first_year'], research['last_year']) == (3091, 3101)
            and research['executable_sha256'] == executable and research['definitions_name_by_observed_id'] == LABELS
            and [p['year'] for p in research['points']] == list(range(3091, 3102)), 'Original annual research differs')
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
        if turn == 1000:
            stages[NAMED_SAVE_STAGE]['paint'], save_audit = read_save_geometry(
                stages, raw, receipt, files, sealed, pinned, actions, executable)
            result['save_game'] = save_audit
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
    """Check normalized T1000 evidence without opening owner-private inputs."""
    require(doc.keys() == {'version', 'mode', 'coordinates', 'provenance', 'route', 'worlds', 'original_inputs',
                           'input_control_links', 'save_receipts', 'audit', 'research_source'}
            and doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['coordinates'] == COORDINATES and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA,
                'owner_reported_tar_sha256': TAR_SHA}, 'T1000 scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(s['id'] for s in route) == ORDER and {s['world'] for s in route} == worlds.keys(),
            'Unexpected T1000 route or world inventory')
    stages = {s['id']: s for s in route}
    require(doc['original_inputs'] == INPUTS
            and doc['input_control_links'] == action_links(stages, doc['original_inputs'])
            and doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) | {'receipt_sha256': SAVE_HASHES[values[0]]}
                                        for values in SAVES],
            'T1000 input, measured control or save receipts differ')
    previous = None
    for stage in route:
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        settled = identity.startswith('MY')
        turn, modal, cities, count = ((int(identity[2:]) - 2100, 0, *SETTLED_COUNTS[int(identity[2:]) - 3091])
                              if settled else NAMED[identity])
        display_year = source_label_year(identity)
        require(stage['source_label_year'] == display_year and stage['year'] == 2100 + turn and native['turn'] == turn
                and stage['native'] == {'turn': turn, 'modal': modal, 'base_count': cities, 'unit_count': count}
                and (len(native['bases']), len(native['units'])) == (cities, count)
                and [p['id'] for p in native['players'] if p['alive']] == [1, 2]
                and {'checkpoint_sha256', 'frame_sha256'} <= source.keys()
                and all(key.endswith('_sha256') and SHA256.fullmatch(value) for key, value in source.items())
                and (not settled or source.get('paint_source_sha256') == FOLLOW_ON_SHA),
                f'Invalid T1000 stage, native clock or source at {identity}')
        validate_workers(native)
        paint = stage['paint']
        require(len({p['id'] for p in paint}) == len(paint), 'Duplicate measured T1000 element')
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
    require(audits.keys() == {'market', 'research', 'haze', 'orbital', 'save_game'},
            'Original T1000 audit inventory differs')
    validate_markets(stages, worlds, audits['market'])
    validate_research(stages, worlds, audits['research'])
    validate_haze(stages, worlds, audits['haze'])
    validate_orbital(stages, worlds, audits['orbital'])
    validate_save(stages, audits['save_game'], doc['original_inputs'])
    require(stages[FINAL]['source']['terminal_source_sha256'] == TERMINAL_HASH
            and stages[START]['world'] == stages['MY3091']['world']
            and stages[FINAL]['world'] == stages['MY3101']['world'], 'Original continuation seam differs')
    validate_intakes(stages['MY3101']['intake_witness'], worlds[stages[FINAL]['world']])
    project = stages['MY3101']['project_readback']
    require(project['project_id'] == 93
            and all(queue_fields(q) in worlds[stages[FINAL]['world']]['queues'] for q in project['city_queues_and_names']),
            'Original final queue and named project differ')
    research = doc['research_source']
    require(research.keys() == {'source_sha256', 'definition_labels'}
            and SHA256.fullmatch(research['source_sha256']) and research['definition_labels'] == LABELS,
            'Original annual research receipt differs')
    for offset, labs in enumerate(LABS):
        stage = stages[f'MY{3091 + offset}']
        gaia, hive = worlds[stage['world']]['native']['players'][:2]
        require(tuple((p['research_target'], p['research_accumulated']) for p in (gaia, hive)) == labs
                and {owner: changes['acquired'] for owner, changes in stage['research_changes'].items()}
                    == {str(o): [15] if o == 1 and offset == 7 else [] for o in range(1, 8)},
                'Original annual research differs')


def validate_markets(stages, worlds, audit):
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
    for key, year, treasury in zip(MARKETS, range(3111, 3121), MARKET_TREASURIES, strict=True):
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
    for key, (deadline, stake, treasury) in zip(SETTLED_MARKETS, MARKET_SETTLED_VALUES, strict=True):
        readback = stages[key]['market_witness']
        require(readback['faction_market_native_fields']['player:2'] == {'deadline_turn': deadline, 'stake': stake}
                and readback['faction_energy']['player:2'] == treasury, 'Original annual Market readback differs')
    for key in ('MY3101', HAZE, FINAL):
        readback = stages[key]['market_witness']
        require(readback['faction_energy']['player:2'] == 8452
                and readback['faction_market_native_fields']['player:2'] == {'deadline_turn': 1020, 'stake': 1000},
                'Original terminal Market readback differs')


def validate_orbital(stages, worlds, audit):
    require(audit.keys() == {str(index) for index in EVENTS}, 'Original orbital receipt inventory differs')
    for index, key in EVENTS.items():
        data = audit[str(index)]
        stage = stages[key]
        building, known_digest = HISTORICAL_ORBITAL[data['known_measured_frame']]
        city_name, tile = orbital_site(data['known_measured_frame'])
        city = native_city(worlds[stage['world']]['native'], 2, tile)
        require(data['exact_city'] == city
                and stage['original_builders']['current_original_cities'] == [{'city_name': city_name, 'city': city}]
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






def scoped_actions(original_actions):
    wanted = {row['index'] for row in INPUTS}
    actions = [normalize_action(entry) for entry in original_actions if entry['index'] in wanted]
    require(actions == INPUTS, 'Original scoped input journal differs')
    return actions


def source_label_year(identity):
    if identity in (NAMED_SAVE_STAGE, CONFIRMED_SAVE_STAGE):
        return 3101
    return int(identity[11:15] if identity.startswith('campaign-my') else identity[2:])


def orbital_site(template):
    if template == 'campaign-my3062-original-pending-first-t970.png':
        return 'U.N. Headquarters', [14, 60]
    require(template == 'campaign-my3062-original-pending-second-t970.png', 'Unknown original matched orbital site')
    return 'Society Grid', [17, 13]


RESEARCH_PHASES = ('MY3097', AWARD, CHOOSER, SELECTED, 'MY3098')
RESEARCH_VALUES = ((15, 225), (-1, 235), (-1, 235), (19, 0), (19, 0))
AWARD_FRAME = '26bdf064429c55a42d781815441863d7e7f00a49ee12c43bc2c6a5a51a774787'
CHOOSER_FRAME = '8528655207dc6af9b93d4f57f0f043fb497e3338d012450045be0c04281c68fc'
SELECTED_WORLD = '8e86607249481ea69fd1457a520f7e69efc7a9ebbea47fb52033b6ad070ddb68'
AWARD_UNLOCKS = (
    ('DEEP PRESSURE HULL', [256, 474, 372, 488]),
    ('CARRIER DECK', [256, 491, 332, 504]),
    ('REPAIR BAY', [256, 508, 322, 522]),
    ('MATTER COMPRESSION', [517, 372, 637, 386]),
    ('QUANTUM MACHINERY', [517, 389, 636, 403]),
)
OFFER_GLYPHS = (
    ('SECRETS OF THE HUMAN', [62, 216, 241, 231]),
    ('BRAIN', [134, 240, 174, 255]),
    ('PLANETARY ECONOMICS', [305, 216, 476, 235]),
    ('MATTER COMPRESSION', [546, 216, 710, 235]),
    ('FIELD MODULATION', [796, 216, 929, 231]),
)
HAZE_LINES = [
    {'text': 'SEVERE HAZE AND CLOUDS AT RESPLENDENT OAK! -1 ENERGY IN EVERY', 'bounds': [389, 293, 851, 308]},
    {'text': 'SQUARE FOR NEXT 10 YEARS!', 'bounds': [389, 313, 559, 328]},
]
HAZE_INTAKE_SHA = '626711792d67a72eaf7f9d623e87222006d48be4e372129c19be34461ce40598'


def research_chooser(data):
    title = data['title']
    return [row('title', title['text'], title['bounds']),
            row('focused-card', 'SECRETS OF THE HUMAN BRAIN', data['original_visible_focus']) | {'focused': True}] + [
        row(f'offer-glyph-{i}', p['text'], p['bounds']) for i, p in enumerate(data['offer_glyphs'])]


def validate_research(stages, worlds, audit):
    require(audit == {'source_sha256': RESEARCH_AUDIT_SHA, 'technology_awarded': 15, 'technology_selected': 19,
                      'selection_input': {'index': 3555, 'action': 'click', 'point': [628, 313], 'native_year': 3098},
                      'selection_stage': CHOOSER}, 'Original award audit differs')
    for key, expected in zip(RESEARCH_PHASES, RESEARCH_VALUES, strict=True):
        stage = stages[key]
        gaia = worlds[stage['world']]['native']['players'][0]
        require((gaia['research_target'], gaia['research_accumulated']) == expected
                and (15 in gaia['owned_tech_ids']) == (key != 'MY3097')
                and stage['source']['research_audit_sha256'] == RESEARCH_AUDIT_SHA,
                'Original Nanometallurgy award or Matter Compression selection phase differs')
    require(stages[AWARD]['native']['modal'] == stages[CHOOSER]['native']['modal'] == 1
            and stages[AWARD]['native']['turn'] == stages[CHOOSER]['native']['turn']
                == stages[SELECTED]['native']['turn'] == 998
            and stages[SELECTED]['native']['modal'] == 0
            and stages[AWARD]['world'] == stages[CHOOSER]['world']
            and stages[AWARD]['source']['frame_sha256'] == AWARD_FRAME
            and stages[CHOOSER]['source']['frame_sha256'] == CHOOSER_FRAME
            and stages[SELECTED]['source']['checkpoint_sha256'] == SELECTED_WORLD,
            'Original award, chooser or selection native boundaries differ')
    require(stages[AWARD]['paint'] == [
                row('title', 'NANOMETALLURGY', [394, 136, 632, 175]), row('ok', 'OK', AWARD_OK),
                *(row(f'unlock-{i}', text, bounds) for i, (text, bounds) in enumerate(AWARD_UNLOCKS))]
            and stages[CHOOSER]['paint'] == [
                row('title', 'SELECT RESEARCH GOAL', [407, 175, 615, 197]),
                row('focused-card', 'SECRETS OF THE HUMAN BRAIN', [40, 206, 271, 587]) | {'focused': True},
                *(row(f'offer-glyph-{i}', text, bounds) for i, (text, bounds) in enumerate(OFFER_GLYPHS))]
            and 3555 not in {index for index, _, _ in LINKS},
            'Original research effects or four measured chooser offers differ')


def validate_haze(stages, worlds, audit):
    require(audit['source_sha256'] == HAZE_AUDIT_SHA and audit['notice_stage'] == HAZE
            and audit['settled_stage'] == 'MY3101', 'Original haze audit differs')
    stage = stages[HAZE]
    native = worlds[stage['world']]['native']
    require(stage['native']['turn'] == 1001 and stage['native']['modal'] == 1
            and stage['source']['haze_audit_sha256'] == HAZE_AUDIT_SHA
            and stage['source']['dust-cloud_sha256'] == HAZE_INTAKE_SHA
            and stage['paint'] == notice_paint(HAZE_LINES, NOTICE_OK)
            and stage['city_witness'] == {'base': native_city(native, 1, [4, 38])},
            'Original Oak haze notice paint or site differs')
    for report, (name, turn, oak) in zip(audit['read_only_native_reports'], (
            ('my3091.dust-cloud.private.json', 991, [21, 2, 3]),
            (HAZE + '.dust-cloud.private.json', 1001, [24, 2, 3]),
            ('my3101.dust-cloud.private.json', 1001, [24, 2, 2])), strict=True):
        require((report['name'], report['native_turn'], report['global_dust_word']) == (name, turn, 0)
                and SHA256.fullmatch(report['sha256']), 'Original haze intake reference differs')
        for site, observed in (([0, 38], [42, 2, 4]), ([4, 38], oak)):
            values = intake(report['original_gaian_base_intakes'], 1, site)
            require([values[k] for k in ('nutrients', 'minerals', 'energy')] == observed,
                    'Original stored city intake differs')
    for key, report in zip((HAZE, 'MY3101'), audit['read_only_native_reports'][1:], strict=True):
        current = stages[key]
        fields = current['intake_witness']
        validate_intakes(fields, worlds[current['world']])
        require(current['source']['dust-cloud_sha256'] == report['sha256']
                and fields['stored_dust_cloud_word'] == 0
                and [r for r in fields['city_stored_intakes'] if r['owner'] == 1] == report['original_gaian_base_intakes'],
                'Original direct haze phase intake or dust differs')


def save_paint(named):
    filed = named['rendered_filename']
    return named['viewport_controls'] + [
        row('filename-field', 'Save filename field', named['field_bounds']),
        row('filename-ink', filed['text'], filed['bounds']) | {'measurement': filed['measurement']},
    ]


def save_refs(before, named, receipt):
    inventory = before['original_preexisting_saves']
    require((before['native_turn'], before['completed'], before['source']) == (1001, 1000, 'my3101.private.json')
            and len(inventory) == before['original_preexisting_count'] == receipt['number_of_preexisting_native_saves'] == 103
            and all(type(v['bytes']) is int and v['bytes'] > 0 and SHA256.fullmatch(v['sha256'])
                    for v in inventory.values())
            and before['directory_collision_absent'] is True and named['name_available_in_both_dirs'] is True
            and receipt['all_preexisting_native_saves_byte_exact'] is True
            and named['name'] == receipt['original_rendered_exact_filename'] == 'TRACE1000.SAV'
            and named['name'] in before['proposed_unique_names']
            and named['name'] not in {k.upper() for k in inventory}
            and before['protected_existing_name'] == 'TRACE100.SAV'
            and inventory['TRACE100.SAV']['sha256'] == before['protected_existing_sha256']
            and named['field_bounds'] == receipt['filename_field_bounds'] == [362, 476, 662, 496]
            and named['rendered_filename']['text'] == 'TRACE1000.SAV'
            and named['rendered_filename']['bounds'] == receipt['painted_filename_ink_bounds'] == [366, 482, 459, 491]
            and named['viewport_controls'] == receipt['viewport_controls']
            and receipt['actual_original_confirm_action_index'] == 3581,
            'Original unique four-digit filename, control or inventory proof differs')


def read_save_geometry(stages, raw, receipt, files, sealed, pinned, actions, executable):
    before = pinned(SAVE_BEFORE, SAVE_BEFORE_SHA)
    named = pinned(SAVE_NAMED, SAVE_NAMED_SHA)
    handoff = pinned(SAVE_HANDOFF, SAVE_HANDOFF_SHA)
    save_refs(before, named, receipt)
    require((handoff['native_turn'], handoff['completed'], handoff['same_original_executable_sha256'])
            == (1000, 999, executable)
            and handoff['exact_primary_world_sha256'] == stages['MY3100']['source']['checkpoint_sha256']
            and handoff['original_frame_sha256'] == files[SAVE_HANDOFF.removesuffix('.private.json') + '.png']['sha256'],
            'Original four-digit controller handoff differs')
    current = stages[NAMED_SAVE_STAGE]
    settled = stages['MY3101']
    confirmed = stages[CONFIRMED_SAVE_STAGE]
    require(receipt['original_named_proof'] == {'name': SAVE_NAMED, 'sha256': SAVE_NAMED_SHA}
            and named['original_before'] == receipt['original_before_inventory'] == {'name': SAVE_BEFORE, 'sha256': SAVE_BEFORE_SHA}
            and receipt['original_settled_checkpoint'] == {'name': 'my3101.private.json',
                                                           'sha256': settled['source']['checkpoint_sha256']}
            and receipt['original_confirmed_world'] == {'name': CONFIRMED_SAVE_STAGE + '.private.json',
                                                        'sha256': confirmed['source']['checkpoint_sha256']}
            and named['original_source_world'] == {'name': NAMED_SAVE_STAGE + '.private.json',
                                                   'sha256': current['source']['checkpoint_sha256']}
            and named['native_turn'] == 1001
            and named['frame'] == {'name': frame_name(NAMED_SAVE_STAGE), 'sha256': current['source']['frame_sha256']}
            and raw[CONFIRMED_SAVE_STAGE] == raw[FINAL]
            and 3581 not in {entry['index'] for entry in actions}, 'Original named and confirmed save sources differ')
    for name, digest in (('save-1000-before.png', before['original_before_sha256']),
                         ('save-1000-opened.png', before['original_opened_sha256'])):
        require(files[name]['sha256'] == digest, 'Original Save Game pre-confirmation frame differs')
        sealed(name, binary=True)
    for key in ('prior_original_filename_glyph_source', 'prior_original_save_receipt'):
        ref = named['rendered_filename'][key]
        require(files[ref['name']]['sha256'] == ref['sha256'], 'Original earlier filename reference differs')
        sealed(ref['name'], binary=ref['name'].endswith('.png'))
    current['source']['save_named_proof_sha256'] = SAVE_NAMED_SHA
    return save_paint(named), {
        'named_stage': NAMED_SAVE_STAGE, 'confirmed_stage': CONFIRMED_SAVE_STAGE,
        'save_receipt_sha256': SAVE_HASHES[1000], 'named_proof_sha256': SAVE_NAMED_SHA,
        'inventory_sha256': SAVE_BEFORE_SHA, 'handoff_sha256': SAVE_HANDOFF_SHA,
        'preexisting_save_count': before['original_preexisting_count'],
        'preexisting_files_byte_exact_as_recorded': receipt['all_preexisting_native_saves_byte_exact'],
        'original_confirm_action_index': receipt['actual_original_confirm_action_index'],
    }


def validate_save(stages, audit, actions):
    require(audit == {
        'named_stage': NAMED_SAVE_STAGE, 'confirmed_stage': CONFIRMED_SAVE_STAGE,
        'save_receipt_sha256': SAVE_HASHES[1000], 'named_proof_sha256': SAVE_NAMED_SHA,
        'inventory_sha256': SAVE_BEFORE_SHA, 'handoff_sha256': SAVE_HANDOFF_SHA,
        'preexisting_save_count': 103, 'preexisting_files_byte_exact_as_recorded': True,
        'original_confirm_action_index': 3581,
    } and 3581 not in {entry['index'] for entry in actions}, 'Original one-time save confirmation receipt differs')
    stage = stages[NAMED_SAVE_STAGE]
    require(stage['source']['save_named_proof_sha256'] == SAVE_NAMED_SHA
            and [(p['label'], p['bounds']) for p in stage['paint'] if p['id'] == 'filename-ink']
                == [('TRACE1000.SAV', [366, 482, 459, 491])]
            and [p['bounds'] for p in stage['paint'] if p['id'] == 'filename-field'] == [[362, 476, 662, 496]]
            and [p['bounds'] for p in stage['paint'] if p['id'] == 'ok'] == [[364, 502, 510, 522]]
            and stages[CONFIRMED_SAVE_STAGE]['world'] == stages[FINAL]['world'],
            'Original Save Game filename glyph, field or confirmed world differs')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T1000 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    parser.add_argument('--expected-sha256', help='Accepted normalized archive digest, once independently pinned')
    args = parser.parse_args()
    require(not args.out.resolve().is_relative_to(args.root.resolve()), 'Output must be outside the owner seal')
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(args.expected_sha256 is None or args.expected_sha256 == digest, 'Projected T1000 digest differs')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
