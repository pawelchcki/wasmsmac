"""Project and validate the owner-sealed original Crossfire T1000–T1010 continuation."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import stat

from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, SHA256, world_hash
from state_trace.original_campaign_grid import TILE_COLUMNS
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
from state_trace.post_retirement_t980_extract import validate_workers

MANIFEST_SHA = 'b5285b82b87c8dd4ed070dab589de2849b3ee43729028db11e09c27e7f7726d4'
FOLLOW_ON_SHA = 'b1fe4c09c2c126edfa1cf4a911e1a9c52011caa812c7572bf138ae6c01279c26'
TAR_SHA = '6289200b92eae2e5479fbd4433376f5b69f00ab06a12ceb428e4ad9196976a56'
HAIL_AUDIT = 'campaign-my3110-original-uhq-six-solar-loss-t1010-audit.private.json'
HAIL_AUDIT_SHA = 'e4a0c1a5bb4d0d7f42d1f32df6cc782e5950aec540795eef9da35b7b79672bd7'
MARKET_AUDIT = 'campaign-my3111-hive-market-original-t1010-audit.private.json'
MARKET_AUDIT_SHA = 'f60e4acd57aa5e400aed2802bebfc09d8daca94906b0673d42a90ffa03d7f941'
HAZE_AUDIT = 'campaign-my3111-original-oak-haze-countdown-expiry-t1010-audit.private.json'
HAZE_AUDIT_SHA = '4288da72f46f8def4560ff6cfe5939f9202e4964df4d0df441166f3e0dd3d0c4'
HAZE_ONSET = 'campaign-my3101-original-oak-haze-onset-t1000-audit.private.json'
HAZE_ONSET_SHA = '082dc25f15c736bec57053b5efed44acee301ef8bb9c232265f625d86ecd78df'
HAZE_PENDING = 'campaign-my3111-original-pending-haze-zero-boundary-t1010.private.json'
HAZE_PENDING_SHA = '54353ceaa08e73eced80e4336181c822c296d3353f7e1319b4cf563bfd8daa64'
SAVE_NAMED = 'campaign-my3111-original-four-digit-save-named.private.json'
SAVE_NAMED_SHA = 'ed57756a5eec51ba5cd7a1846d77375edf7fedeb1d64fb36850b0f78dc35e109'
SAVE_BEFORE = 'campaign-my3111-original-four-digit-save-before.private.json'
SAVE_BEFORE_SHA = '62532e419d51fd09af6abedda5e9a501b62be21318c188e69a1f16c0a3b8023a'
SAVE_HANDOFF = 'campaign-my3101-original-t1010-save-handoff.private.json'
SAVE_HANDOFF_SHA = 'efeefb2ed1fc92e547045cf787619c2320fe080fd52b31fae65073b0969413ed'
NAMED = {'campaign-my3101-t1000-verified-map': (1001, 0, 40, 633),
 'campaign-my3102-gaian-children-riots-proceed-selected-t1010': (1002, 1, 40, 646),
 'campaign-my3102-gaian-children-riots-t1010': (1002, 1, 40, 646),
 'campaign-my3102-hive-market-initiative-notice-t1010': (1001, 1, 40, 647),
 'campaign-my3103-gaian-children-riots-proceed-selected-t1010': (1003, 1, 40, 660),
 'campaign-my3103-gaian-children-riots-t1010': (1003, 1, 40, 660),
 'campaign-my3103-hive-market-initiative-notice-t1010': (1002, 1, 40, 660),
 'campaign-my3104-gaian-children-riots-proceed-selected-t1010': (1004, 1, 40, 674),
 'campaign-my3104-gaian-children-riots-t1010': (1004, 1, 40, 674),
 'campaign-my3104-hive-market-initiative-notice-t1010': (1003, 1, 40, 674),
 'campaign-my3105-gaian-children-riots-proceed-selected-t1010': (1005, 1, 40, 688),
 'campaign-my3105-gaian-children-riots-t1010': (1005, 1, 40, 688),
 'campaign-my3105-hive-market-initiative-notice-t1010': (1004, 1, 40, 688),
 'campaign-my3106-gaian-children-riots-proceed-selected-t1010': (1006, 1, 40, 702),
 'campaign-my3106-gaian-children-riots-t1010': (1006, 1, 40, 702),
 'campaign-my3106-hive-market-initiative-notice-t1010': (1005, 1, 40, 702),
 'campaign-my3107-gaian-children-riots-proceed-selected-t1010': (1007, 1, 40, 715),
 'campaign-my3107-gaian-children-riots-t1010': (1007, 1, 40, 715),
 'campaign-my3107-hive-market-initiative-notice-t1010': (1006, 1, 40, 715),
 'campaign-my3108-gaian-children-riots-proceed-selected-t1010': (1008, 1, 40, 730),
 'campaign-my3108-gaian-children-riots-t1010': (1008, 1, 40, 730),
 'campaign-my3108-hive-market-initiative-notice-t1010': (1007, 1, 40, 730),
 'campaign-my3109-gaian-children-riots-proceed-selected-t1010': (1009, 1, 40, 743),
 'campaign-my3109-gaian-children-riots-t1010': (1009, 1, 40, 743),
 'campaign-my3109-hive-market-initiative-notice-t1010': (1008, 1, 40, 776),
 'campaign-my3110-gaian-children-riots-proceed-selected-t1010': (1010, 1, 40, 759),
 'campaign-my3110-gaian-children-riots-t1010': (1010, 1, 40, 759),
 'campaign-my3110-hive-market-initiative-notice-t1010': (1009, 1, 40, 759),
 'campaign-my3110-hive-orbital-manufacturing-warrens-geosync-t1010': (1009, 1, 40, 758),
 'campaign-my3110-original-uhq-severe-hail-t1010': (1010, 1, 40, 763),
 'campaign-my3111-gaian-children-riots-proceed-selected-t1010': (1011, 1, 40, 772),
 'campaign-my3111-gaian-children-riots-t1010': (1011, 1, 40, 772),
 'campaign-my3111-hive-market-initiative-notice-t1010': (1010, 1, 40, 774),
 'campaign-my3111-t1010-verified-map': (1011, 0, 40, 772),
 'save-1010-confirmed': (1011, 0, 40, 772),
 'save-1010-named-second': (1011, 1, 40, 772),
 'save-1010-named': (1011, 1, 40, 772)}
SETTLED_COUNTS = ((40, 633),
 (40, 646),
 (40, 660),
 (40, 674),
 (40, 688),
 (40, 702),
 (40, 715),
 (40, 730),
 (40, 743),
 (40, 759),
 (40, 772))
INPUTS = [{'index': 3581, 'action': 'click', 'point': [437, 512], 'native_year': 3101},
 {'index': 3582, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3101},
 {'index': 3584, 'action': 'click', 'point': [511, 432], 'native_year': 3102},
 {'index': 3586, 'action': 'click', 'point': [511, 452], 'native_year': 3102},
 {'index': 3587, 'action': 'click', 'point': [675, 482], 'native_year': 3102},
 {'index': 3589, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3102},
 {'index': 3591, 'action': 'click', 'point': [511, 432], 'native_year': 3103},
 {'index': 3593, 'action': 'click', 'point': [511, 452], 'native_year': 3103},
 {'index': 3594, 'action': 'click', 'point': [675, 482], 'native_year': 3103},
 {'index': 3596, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3103},
 {'index': 3598, 'action': 'click', 'point': [511, 432], 'native_year': 3104},
 {'index': 3600, 'action': 'click', 'point': [511, 452], 'native_year': 3104},
 {'index': 3601, 'action': 'click', 'point': [675, 482], 'native_year': 3104},
 {'index': 3603, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3104},
 {'index': 3605, 'action': 'click', 'point': [511, 432], 'native_year': 3105},
 {'index': 3607, 'action': 'click', 'point': [511, 452], 'native_year': 3105},
 {'index': 3608, 'action': 'click', 'point': [675, 482], 'native_year': 3105},
 {'index': 3610, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3105},
 {'index': 3612, 'action': 'click', 'point': [511, 432], 'native_year': 3106},
 {'index': 3614, 'action': 'click', 'point': [511, 452], 'native_year': 3106},
 {'index': 3615, 'action': 'click', 'point': [675, 482], 'native_year': 3106},
 {'index': 3617, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3106},
 {'index': 3619, 'action': 'click', 'point': [511, 432], 'native_year': 3107},
 {'index': 3621, 'action': 'click', 'point': [511, 452], 'native_year': 3107},
 {'index': 3622, 'action': 'click', 'point': [675, 482], 'native_year': 3107},
 {'index': 3624, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3107},
 {'index': 3626, 'action': 'click', 'point': [511, 432], 'native_year': 3108},
 {'index': 3628, 'action': 'click', 'point': [511, 452], 'native_year': 3108},
 {'index': 3629, 'action': 'click', 'point': [675, 482], 'native_year': 3108},
 {'index': 3631, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3108},
 {'index': 3633, 'action': 'click', 'point': [511, 432], 'native_year': 3109},
 {'index': 3635, 'action': 'click', 'point': [511, 452], 'native_year': 3109},
 {'index': 3636, 'action': 'click', 'point': [675, 482], 'native_year': 3109},
 {'index': 3638, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3109},
 {'index': 3640, 'action': 'click', 'point': [511, 432], 'native_year': 3109},
 {'index': 3642, 'action': 'click', 'point': [511, 432], 'native_year': 3110},
 {'index': 3644, 'action': 'click', 'point': [511, 432], 'native_year': 3110},
 {'index': 3646, 'action': 'click', 'point': [511, 452], 'native_year': 3110},
 {'index': 3647, 'action': 'click', 'point': [675, 482], 'native_year': 3110},
 {'index': 3649, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3110},
 {'index': 3651, 'action': 'click', 'point': [511, 432], 'native_year': 3111},
 {'index': 3653, 'action': 'click', 'point': [511, 452], 'native_year': 3111},
 {'index': 3654, 'action': 'click', 'point': [675, 482], 'native_year': 3111}]
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]}
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
SAVES = ((1000, 1001, 3101, 260920, '17b39df1944e51055f5c2034c7b3741a54df04e8fa1ca453d580cbe269433e9f'),
 (1010, 1011, 3111, 268148, 'b93b80c1ea3c1b2077551e5bb7fa88eb42bf3b4ebc22c8122bdcc4d9d6ff9bef'))
SAVE_HASHES = {1000: 'fc06a6568d3afae17ce884dd9029138520bbf51563dc2ff7049b4422795b76c3',
 1010: '09ed55a820c9dd48f08b05a477401e16b4a648adbb3d18bc927dc5dd454903fb'}
TERMINAL_HASH = '5b551844b1d12b02a9df8f18dd5c713ce5525c4ed8ec70f5635c556781279ab1'
LABELS = {'19': 'Matter Compression', '88': 'Transcendent Thought'}
LABS = (((19, 29), (88, 435)),
 ((19, 38), (88, 797)),
 ((19, 48), (88, 1105)),
 ((19, 58), (88, 1415)),
 ((19, 68), (88, 1791)),
 ((19, 78), (88, 1834)),
 ((19, 88), (88, 1834)),
 ((19, 98), (88, 1844)),
 ((19, 107), (88, 1844)),
 ((19, 117), (88, 1844)),
 ((19, 128), (88, 1866)))
MARKET_ACKS = (3584, 3591, 3598, 3605, 3612, 3619, 3626, 3633, 3642, 3651)
MARKET_TREASURIES = (10167, 11357, 12372, 14287, 15793, 17680, 19367, 20663, 24172, 25694)
MARKET_SETTLED_VALUES = ((1020, 1000, 8452),
 (1021, 1000, 10167),
 (1022, 1000, 11357),
 (1023, 1000, 12372),
 (1024, 1000, 14287),
 (1025, 1000, 15793),
 (1026, 1000, 17680),
 (1027, 1000, 19367),
 (1028, 1000, 22903),
 (1029, 1000, 24172),
 (1030, 1000, 25764))

START = 'campaign-my3101-t1000-verified-map'
FINAL = 'campaign-my3111-t1010-verified-map'
HAIL = 'campaign-my3110-original-uhq-severe-hail-t1010'
PENDING_STAGE = 'campaign-my3111-gaian-children-riots-t1010'
ORBITAL = 'campaign-my3110-hive-orbital-manufacturing-warrens-geosync-t1010'
FIRST_NAMED = 'save-1010-named'
NAMED_SAVE_STAGE = 'save-1010-named-second'
CONFIRMED_SAVE_STAGE = 'save-1010-confirmed'
MARKETS = tuple(f'campaign-my{year}-hive-market-initiative-notice-t1010' for year in range(3102, 3112))
SETTLED_MARKETS = (START, *(f'MY{y}' for y in range(3102, 3112)))
MARKET_READS = (*SETTLED_MARKETS, *MARKETS, FINAL)
NOTICE_OK = [182, 422, 840, 442]
LINKS = (
    (3644, HAIL, 'ok'),
    *((i, stage, 'ok') for i, stage in zip(MARKET_ACKS, MARKETS, strict=True)),
)
HAIL_STAGES = ('MY3109', MARKETS[-2], HAIL, 'MY3110', 'MY3111')
SOLAR_TILES = ((12, 62), (13, 59), (13, 61), (15, 61), (16, 58), (16, 60))
SOLAR_COUNTS = (17, 17, 11, 11, 11)
HAIL_LINES = [
    {'text': 'SEVERE HAIL STORMS DESTROY ALL SOLAR COLLECTORS NEAR U.N.', 'bounds': [389, 293, 776, 308]},
    {'text': 'HEADQUARTERS!', 'bounds': [389, 313, 483, 328]},
]
SEAM_FRAME_SHA = '5414802854d79ac03a62239571513dbb32240db486fdb0be761e870e02545203'
ORDER = ('MY3101', START, *(key for year in range(3102, 3112) for key in (
    *((ORBITAL,) if year == 3110 else ()),
    MARKETS[year - 3102],
    *((HAIL,) if year == 3110 else ()),
    f'campaign-my{year}-gaian-children-riots-t1010',
    f'campaign-my{year}-gaian-children-riots-proceed-selected-t1010',
    f'MY{year}',
)), FIRST_NAMED, NAMED_SAVE_STAGE, CONFIRMED_SAVE_STAGE, FINAL)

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
            'Expected an owner-only T1010 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']
    require(isinstance(files, dict) and len(files) == 161
            and all(name not in ('', '.', '..') and Path(name).name == name and isinstance(entry, dict)
                    and type(entry.get('bytes')) is int and entry['bytes'] > 0
                    and isinstance(entry.get('sha256'), str) and SHA256.fullmatch(entry['sha256'])
                    for name, entry in files.items()), 'Invalid T1010 sealed source inventory')

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        path = root / name
        require(path.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(path, entry['sha256'], binary=binary)

    proof_name = 'post-retirement-follow-on-1010.private.json'
    require(files[proof_name]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T1010 follow-on receipt')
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
    require(stages.keys() == {f'MY{y}' for y in range(3101, 3112)}, 'Unexpected T1010 settlement range')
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

    hail = pinned(HAIL_AUDIT, HAIL_AUDIT_SHA)
    require((hail['site_label'], hail['site_owner'], hail['site_native_id'], hail['site_tile'])
            == ('U.N. Headquarters', 2, 3, [14, 60])
            and normalize_action(hail['original_ack']) == journal[3644]
            and hail['original_confirm_control'] == NOTICE_OK, 'Original hail acknowledgment differs')
    ack_frame = hail['original_ack_before_frame']
    require(ack_frame['name'] == 'action-3644-before.png'
            and files[ack_frame['name']]['sha256'] == ack_frame['sha256'], 'Original hail pre-input source differs')
    sealed(ack_frame['name'], binary=True)
    stage = stages[HAIL]
    stage['source'].update(hail_audit_sha256=HAIL_AUDIT_SHA, ack_before_frame_sha256=ack_frame['sha256'])
    stage['paint'] = notice_paint(hail['original_hail_headline'], NOTICE_OK)
    name = HAIL + '.original-builders.private.json'
    require(hail['original_native_site'] == {'name': name, 'sha256': files[name]['sha256']},
            'Original hail builder witness differs')
    builder = sealed(name)
    require(builder['source'] == HAIL + '.private.json' and builder['source_sha256'] == stage['source']['checkpoint_sha256']
            and builder['native_turn'] == 1010 and builder['previous_settled_source'] == 'my3109.private.json'
            and builder['previous_settled_sha256'] == stages['MY3109']['source']['checkpoint_sha256']
            and builder['previous_queue'] in raw['MY3109']['queues'], 'Original hail builder source differs')
    stage['source']['original-builders_sha256'] = files[name]['sha256']
    stage['original_builders'] = {'current_original_cities': builder['current_original_cities']}
    hail_fields = verify_solar_worlds([raw[i]['world_tiles'] for i in HAIL_STAGES], hail)
    stage['scoped_tiles'] = [dict(zip(TILE_COLUMNS, entry['observed_full_native_tile_rows'][2], strict=True))
                             for entry in hail['exact_removed_solar_rows']]

    haze = pinned(HAZE_AUDIT, HAZE_AUDIT_SHA)
    require(haze['original_onset_audit'] == {'name': HAZE_ONSET, 'sha256': HAZE_ONSET_SHA}
            and haze['original_final_pending_witness'] == {'name': HAZE_PENDING, 'sha256': HAZE_PENDING_SHA},
            'Original haze onset or pending source differs')
    onset = pinned(HAZE_ONSET, HAZE_ONSET_SHA)
    require(onset['observed_city_tile'] == [4, 38] and onset['original_native_notice'] == 1001,
            'Original historical Oak haze notice differs')
    require(hail['native_radius_source'] == {'name': 'my3110.oak-haze-native.private.json',
                                            'sha256': files['my3110.oak-haze-native.private.json']['sha256']},
            'Original inspected radius source differs')
    normalized_haze = []
    radius = None
    for annual, year in zip(haze['recorded_turns'], range(3101, 3112), strict=True):
        identity = f'MY{year}'
        current = stages[identity]
        data = witness(identity, 'oak-haze-native', stem=source_stem(identity))
        require(data['checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and (data['native_turn'], data['year']) == (year - 2100, year)
                and data['session_sha256'] == SESSION_SHA and data['original_executable_sha256'] == executable
                and data['observed_only'] is True, 'Original annual haze witness differs')
        result, signatures = annual_haze(data, annual, current, raw[identity])
        require(radius is None or radius == signatures, 'Original recorded radius terrain differs across years')
        radius = signatures
        normalized_haze.append(result)
    pending = pinned(HAZE_PENDING, HAZE_PENDING_SHA)
    current = stages[PENDING_STAGE]
    require(pending['checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and pending['frame_sha256'] == current['source']['frame_sha256']
            and (pending['native_turn'], pending['modal']) == (1011, 1),
            'Original pending zero-byte witness differs')
    pending = {key: pending[key] for key in ('native_turn', 'modal', 'checkpoint_sha256', 'frame_sha256', 'global_stored_dust')} | {
        'original_cities': [{key: city[key] for key in
            ('name', 'tile', 'slot', 'raw_sha256', 'byte_292', 'stored_intakes')} for city in pending['original_cities']]}
    current['source']['pending_haze_sha256'] = HAZE_PENDING_SHA
    for year in range(3102, 3112):
        for suffix in ('riots', 'riots-proceed-selected'):
            identity = f'campaign-my{year}-gaian-children-{suffix}-t1010'
            stages[identity]['city_witness'] = {'base': native_city(raw[identity]['native'], 1, [0, 38])}

    for identity in (HAIL, 'MY3111'):
        data = witness(identity, 'dust-cloud', stem=source_stem(identity))
        stage = stages[identity]
        require(data['checkpoint_sha256'] == stage['source']['checkpoint_sha256']
                and (data['native_turn'], data['year']) == (stage['native']['turn'], stage['year']),
                'Original intake source differs')
        stage['intake_witness'] = dust_fields(data)
    current = stages['MY3111']
    data = witness('MY3111', 'living-refinery-and-aerospace', stem='my3111', frame_key='source_frame_sha256')
    require(data['source_checkpoint'] == 'my3111.private.json' and data['source_frame'] == 'my3111-map.png'
            and data['source_checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and data['source_original_session_sha256'] == SESSION_SHA
            and (data['native_turn'], data['actual_year']) == (1011, 3111), 'Original final queue source differs')
    current['project_readback'] = {key: data[key] for key in (
        'original_catalogue_labels', 'project_id', 'project_location_slot', 'city_queues_and_names')}
    result = {
        'market': {'source_sha256': MARKET_AUDIT_SHA, 'settled_stages': list(SETTLED_MARKETS)},
        'hail': {'source_sha256': HAIL_AUDIT_SHA, 'ordered_sources': hail['ordered_sources'],
                 'original_item': hail['original_item'], 'original_ack_before_frame': ack_frame,
                 'native_radius_source': hail['native_radius_source'], **hail_fields},
        'haze': {'source_sha256': HAZE_AUDIT_SHA, 'onset_source': haze['original_onset_audit'],
                 'onset_paint': notice_paint(onset['original_text_lines'], onset['actual_original_ok']),
                 'annual': normalized_haze, 'tile_columns': TILE_COLUMNS, 'radius_tiles': radius, 'pending': pending,
                 'pending_stage': PENDING_STAGE, 'visible_expiry_notice_observed': haze['visible_expiry_notice_observed'],
                 'regional_original_terrain_signature_constant': haze['regional_original_terrain_signature_constant']},
    }
    research_name = 'research-observed-my3101-my3111.private.json'
    research = sealed(research_name)
    require((research['first_year'], research['last_year']) == (3101, 3111)
            and research['executable_sha256'] == executable and research['definitions_name_by_observed_id'] == LABELS
            and [p['year'] for p in research['points']] == list(range(3101, 3112)), 'Original annual research differs')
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
            stages[START]['paint_witnesses'] = [seam_frame(receipt, files, sealed, journal[3581])]
            result['seam_input'] = {'index': 3581, 'stage': START, 'paint_witness': 'save-1000-named', 'element': 'ok'}
        if turn == 1010:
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
    """Check normalized T1010 evidence without opening owner-private inputs."""
    require(doc.keys() == {'version', 'mode', 'coordinates', 'provenance', 'route', 'worlds', 'original_inputs',
                           'input_control_links', 'save_receipts', 'audit', 'research_source'}
            and doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['coordinates'] == COORDINATES and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA,
                'owner_reported_tar_sha256': TAR_SHA}, 'T1010 scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(s['id'] for s in route) == ORDER and {s['world'] for s in route} == worlds.keys(),
            'Unexpected T1010 route or world inventory')
    stages = {s['id']: s for s in route}
    require(doc['original_inputs'] == INPUTS
            and doc['input_control_links'] == action_links(stages, doc['original_inputs'])
            and doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) | {'receipt_sha256': SAVE_HASHES[values[0]]}
                                        for values in SAVES],
            'T1010 input, measured control or save receipts differ')
    previous = None
    for stage in route:
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        settled = identity.startswith('MY')
        turn, modal, cities, count = ((int(identity[2:]) - 2100, 0, *SETTLED_COUNTS[int(identity[2:]) - 3101])
                              if settled else NAMED[identity])
        display_year = source_label_year(identity)
        require(stage['source_label_year'] == display_year and stage['year'] == 2100 + turn and native['turn'] == turn
                and stage['native'] == {'turn': turn, 'modal': modal, 'base_count': cities, 'unit_count': count}
                and (len(native['bases']), len(native['units'])) == (cities, count)
                and [p['id'] for p in native['players'] if p['alive']] == [1, 2]
                and {'checkpoint_sha256', 'frame_sha256'} <= source.keys()
                and all(key.endswith('_sha256') and SHA256.fullmatch(value) for key, value in source.items())
                and (not settled or source.get('paint_source_sha256') == FOLLOW_ON_SHA),
                f'Invalid T1010 stage, native clock or source at {identity}')
        validate_workers(native)
        paint = stage['paint']
        require(len({p['id'] for p in paint}) == len(paint), 'Duplicate measured T1010 element')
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
    require(audits.keys() == {'market', 'hail', 'haze', 'seam_input', 'save_game'},
            'Original T1010 audit inventory differs')
    validate_markets(stages, worlds, audits['market'])
    validate_hail(stages, worlds, audits['hail'])
    validate_haze(stages, worlds, audits['haze'])
    validate_seam(stages, audits['seam_input'], doc['original_inputs'])
    validate_save(stages, audits['save_game'], doc['original_inputs'])
    require(stages[FINAL]['source']['terminal_source_sha256'] == TERMINAL_HASH
            and stages[START]['world'] == stages['MY3101']['world']
            and stages[FINAL]['world'] == stages['MY3111']['world'], 'Original continuation seam differs')
    validate_intakes(stages['MY3111']['intake_witness'], worlds[stages[FINAL]['world']])
    project = stages['MY3111']['project_readback']
    require(project['project_id'] == 93
            and all(queue_fields(q) in worlds[stages[FINAL]['world']]['queues'] for q in project['city_queues_and_names']),
            'Original final queue and named project differ')
    research = doc['research_source']
    require(research.keys() == {'source_sha256', 'definition_labels'}
            and SHA256.fullmatch(research['source_sha256']) and research['definition_labels'] == LABELS,
            'Original annual research receipt differs')
    for offset, labs in enumerate(LABS):
        stage = stages[f'MY{3101 + offset}']
        gaia, hive = worlds[stage['world']]['native']['players'][:2]
        require(tuple((p['research_target'], p['research_accumulated']) for p in (gaia, hive)) == labs
                and {owner: changes['acquired'] for owner, changes in stage['research_changes'].items()}
                    == {str(o): [] for o in range(1, 8)},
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
    for key, year, treasury in zip(MARKETS, range(3121, 3131), MARKET_TREASURIES, strict=True):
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
    for key in ('MY3111', FINAL):
        readback = stages[key]['market_witness']
        require(readback['faction_energy']['player:2'] == 25764
                and readback['faction_market_native_fields']['player:2'] == {'deadline_turn': 1030, 'stake': 1000},
                'Original terminal Market readback differs')



def scoped_actions(original_actions):
    wanted = {row['index'] for row in INPUTS}
    actions = [normalize_action(entry) for entry in original_actions if entry['index'] in wanted]
    require(actions == INPUTS, 'Original scoped input journal differs')
    return actions

def source_label_year(identity):
    if identity in (FIRST_NAMED, NAMED_SAVE_STAGE, CONFIRMED_SAVE_STAGE):
        return 3111
    return int(identity[11:15] if identity.startswith('campaign-my') else identity[2:])

def save_paint(named):
    glyph = named['rendered_filename']
    return named['viewport_controls'] + [
        row('filename-field', 'Save filename field', named['field_bounds']),
        row('filename-ink', glyph['text'], glyph['bounds']) | {'measurement': glyph['measurement']},
        row('filename-caret', 'Filename caret', glyph['observed_separate_caret']),
    ]

def save_refs(before, named, receipt):
    inventory = before['original_preexisting_saves']
    require((before['native_turn'], before['completed'], before['source']) == (1011, 1010, 'my3111.private.json')
            and len(inventory) == before['original_preexisting_count'] == receipt['number_of_preexisting_native_saves'] == 104
            and all(type(v['bytes']) is int and v['bytes'] > 0 and SHA256.fullmatch(v['sha256'])
                    for v in inventory.values())
            and before['directory_collision_absent'] is True and named['name_available_in_both_dirs'] is True
            and receipt['all_preexisting_native_saves_byte_exact'] is True
            and named['name'] == receipt['original_rendered_exact_filename'] == 'TRACE1010.SAV'
            and named['name'] in before['proposed_unique_names']
            and named['name'] not in {k.upper() for k in inventory}
            and before['protected_existing_name'] == 'TRACE100.SAV'
            and inventory['TRACE100.SAV']['sha256'] == before['protected_existing_sha256']
            and named['field_bounds'] == receipt['filename_field_bounds'] == [362, 476, 662, 496]
            and named['rendered_filename']['text'] == 'TRACE1010.SAV'
            and named['rendered_filename']['bounds'] == receipt['painted_filename_ink_bounds'] == [366, 482, 459, 491]
            and named['rendered_filename']['observed_separate_caret'] == [462, 481, 463, 492]
            and named['viewport_controls'] == receipt['viewport_controls']
            and receipt['actual_original_confirm_action_index'] == 3657,
            'Original unique four-digit filename, control or inventory proof differs')

def read_save_geometry(stages, raw, receipt, files, sealed, pinned, actions, executable):
    before = pinned(SAVE_BEFORE, SAVE_BEFORE_SHA)
    named = pinned(SAVE_NAMED, SAVE_NAMED_SHA)
    handoff = pinned(SAVE_HANDOFF, SAVE_HANDOFF_SHA)
    save_refs(before, named, receipt)
    require((handoff['native_turn'], handoff['completed'], handoff['same_original_executable_sha256'])
            == (1001, 1000, executable)
            and handoff['exact_primary_world_sha256'] == stages['MY3101']['source']['checkpoint_sha256']
            and handoff['original_frame_sha256'] == files[SAVE_HANDOFF.removesuffix('.private.json') + '.png']['sha256'],
            'Original four-digit controller handoff differs')
    current = stages[NAMED_SAVE_STAGE]
    settled = stages['MY3111']
    confirmed = stages[CONFIRMED_SAVE_STAGE]
    require(receipt['original_named_proof'] == {'name': SAVE_NAMED, 'sha256': SAVE_NAMED_SHA}
            and named['original_before'] == receipt['original_before_inventory'] == {'name': SAVE_BEFORE, 'sha256': SAVE_BEFORE_SHA}
            and receipt['original_settled_checkpoint'] == {'name': 'my3111.private.json',
                                                           'sha256': settled['source']['checkpoint_sha256']}
            and receipt['original_confirmed_world'] == {'name': CONFIRMED_SAVE_STAGE + '.private.json',
                                                        'sha256': confirmed['source']['checkpoint_sha256']}
            and named['original_source_world'] == {'name': NAMED_SAVE_STAGE + '.private.json',
                                                   'sha256': current['source']['checkpoint_sha256']}
            and named['native_turn'] == 1011
            and named['frame'] == {'name': frame_name(NAMED_SAVE_STAGE), 'sha256': current['source']['frame_sha256']}
            and raw[CONFIRMED_SAVE_STAGE] == raw[FINAL]
            and 3657 not in {entry['index'] for entry in actions}, 'Original named and confirmed save sources differ')
    for name, digest in (('save-1010-before.png', before['original_before_sha256']),
                         ('save-1010-opened.png', before['original_opened_sha256'])):
        require(files[name]['sha256'] == digest, 'Original Save Game pre-confirmation frame differs')
        sealed(name, binary=True)
    for key in ('prior_original_filename_glyph_source', 'prior_original_save_receipt'):
        ref = named['rendered_filename'][key]
        require(files[ref['name']]['sha256'] == ref['sha256'], 'Original earlier filename reference differs')
        sealed(ref['name'], binary=ref['name'].endswith('.png'))
    current['source']['save_named_proof_sha256'] = SAVE_NAMED_SHA
    return save_paint(named), {
        'named_stage': NAMED_SAVE_STAGE, 'confirmed_stage': CONFIRMED_SAVE_STAGE,
        'save_receipt_sha256': SAVE_HASHES[1010], 'named_proof_sha256': SAVE_NAMED_SHA,
        'inventory_sha256': SAVE_BEFORE_SHA, 'handoff_sha256': SAVE_HANDOFF_SHA,
        'preexisting_save_count': before['original_preexisting_count'],
        'preexisting_files_byte_exact_as_recorded': receipt['all_preexisting_native_saves_byte_exact'],
        'original_confirm_action_index': receipt['actual_original_confirm_action_index'],
    }

def validate_save(stages, audit, actions):
    require(audit == {
        'named_stage': NAMED_SAVE_STAGE, 'confirmed_stage': CONFIRMED_SAVE_STAGE,
        'save_receipt_sha256': SAVE_HASHES[1010], 'named_proof_sha256': SAVE_NAMED_SHA,
        'inventory_sha256': SAVE_BEFORE_SHA, 'handoff_sha256': SAVE_HANDOFF_SHA,
        'preexisting_save_count': 104, 'preexisting_files_byte_exact_as_recorded': True,
        'original_confirm_action_index': 3657,
    } and 3657 not in {entry['index'] for entry in actions}, 'Original one-time save confirmation receipt differs')
    stage = stages[NAMED_SAVE_STAGE]
    require(stage['source']['save_named_proof_sha256'] == SAVE_NAMED_SHA
            and [(p['label'], p['bounds']) for p in stage['paint'] if p['id'] == 'filename-ink']
                == [('TRACE1010.SAV', [366, 482, 459, 491])]
            and [p['bounds'] for p in stage['paint'] if p['id'] == 'filename-caret'] == [[462, 481, 463, 492]]
            and [p['bounds'] for p in stage['paint'] if p['id'] == 'filename-field'] == [[362, 476, 662, 496]]
            and [p['bounds'] for p in stage['paint'] if p['id'] == 'ok'] == [[364, 502, 510, 522]]
            and stages[FIRST_NAMED]['world'] == stage['world']
            and not stages[FIRST_NAMED]['paint']
            and stages[CONFIRMED_SAVE_STAGE]['world'] == stages[FINAL]['world'],
            'Original Save Game filename glyph, field or confirmed world differs')


def seam_frame(receipt, files, sealed, action):
    image = 'save-1000-named.png'
    require(files[image]['sha256'] == SEAM_FRAME_SHA
            and files['save-1000.private.json']['sha256'] == SAVE_HASHES[1000]
            and action == INPUTS[0] and receipt['actual_original_confirm_action_index'] == action['index'] == 3581
            and receipt['original_rendered_exact_filename'] == 'TRACE1000.SAV'
            and [p['bounds'] for p in receipt['viewport_controls'] if p['id'] == 'ok'] == [[364, 502, 510, 522]],
            'Original prior Save Game input or named frame differs')
    sealed(image, binary=True)
    return {
        'id': 'save-1000-named',
        'source': {'frame_sha256': SEAM_FRAME_SHA, 'save_receipt_sha256': SAVE_HASHES[1000]},
        'paint': receipt['viewport_controls'] + [
            row('filename-field', 'Save filename field', receipt['filename_field_bounds']),
            row('filename-ink', receipt['original_rendered_exact_filename'], receipt['painted_filename_ink_bounds'])],
        'viewport_size': COORDINATES['viewport_size'], 'coordinate_space': COORDINATES['paint'],
    }

def validate_seam(stages, seam, actions):
    require(seam == {'index': 3581, 'stage': START, 'paint_witness': 'save-1000-named', 'element': 'ok'}
            and actions[:2] == INPUTS[:2] and all(i != 3581 for i, _, _ in LINKS),
            'Original seam action was duplicated or changed')
    witness, = stages[START]['paint_witnesses']
    require(witness['id'] == seam['paint_witness']
            and witness['source'] == {'frame_sha256': SEAM_FRAME_SHA, 'save_receipt_sha256': SAVE_HASHES[1000]}
            and witness['viewport_size'] == [1024, 768] and witness['coordinate_space'] == COORDINATES['paint']
            and [p['bounds'] for p in witness['paint'] if p['id'] == 'ok'] == [[364, 502, 510, 522]],
            'Original seam paint witness differs')
    (bounds,) = [p['bounds'] for p in witness['paint'] if p['id'] == 'ok']
    x, y = actions[0]['point']
    require(bounds[0] <= x < bounds[2] and bounds[1] <= y < bounds[3], 'Original seam click misses measured OK')
    for p in witness['paint']:
        row(p['id'], p['label'], p['bounds'])

def original_grid(world_tiles):
    rows = world_tiles['tiles']
    index = {tuple(r[1:3]): r for r in rows}
    require(world_tiles['tile_columns'] == TILE_COLUMNS and len(rows) == len(index) == 1600
            and all(len(r) == len(TILE_COLUMNS) and all(type(v) is int for v in r)
                    and native_tile(r[1], r[2]) for r in rows),
            'Original full tile grid shape differs')
    return index

def verify_solar_worlds(world_tiles, audit):
    grids = [original_grid(w) for w in world_tiles]
    items = TILE_COLUMNS.index('items')
    sets = [{site for site, data in g.items() if data[items] & 64} for g in grids]
    require(tuple(map(len, sets)) == SOLAR_COUNTS
            and sets[0] == sets[1] and sets[2] == sets[3] == sets[4]
            and sets[1] - sets[2] == set(SOLAR_TILES) and not sets[2] - sets[1]
            and audit['whole_map_solar_presence_count'] == list(SOLAR_COUNTS)
            and audit['all_other_original_solar_bits_equal_before_to_hail'] is True,
            'Original whole-map Solar census or changed site set differs')
    rows = audit['exact_removed_solar_rows']
    validate_solar_rows(rows)
    require(all(entry['observed_full_native_tile_rows'] == [g[tuple(entry['tile'])] for g in grids] for entry in rows),
            'Original six Solar tile witnesses differ from full grids')
    return {'tile_columns': TILE_COLUMNS, 'whole_map_solar_presence_count': list(SOLAR_COUNTS),
            'exact_removed_solar_rows': rows, 'all_other_original_solar_bits_equal_before_to_hail': True}

def validate_solar_rows(rows):
    require(tuple(tuple(r['tile']) for r in rows) == SOLAR_TILES, 'Original Solar tile locations differ')
    items = TILE_COLUMNS.index('items')
    for entry in rows:
        tile, snapshots = entry['tile'], entry['observed_full_native_tile_rows']
        presence = [bool(r[items] & 64) for r in snapshots]
        extra = 2 if tile == [13, 59] else 0
        require(len(snapshots) == 5 and all(len(r) == len(TILE_COLUMNS) and r[1:3] == tile for r in snapshots)
                and presence == entry['solar_present'] == [True, True, False, False, False]
                and ((snapshots[1][items] ^ snapshots[2][items]) & ~64)
                    == entry['simultaneously_changed_other_item_bits'] == extra,
                'Original observed Solar and simultaneous item-bit changes differ')

def validate_hail(stages, worlds, hail):
    stage = stages[HAIL]
    require(hail['source_sha256'] == stage['source']['hail_audit_sha256'] == HAIL_AUDIT_SHA
            and hail['original_item'] == {'id': 3, 'name': 'Solar Collector', 'item_bit': 64}
            and hail['whole_map_solar_presence_count'] == list(SOLAR_COUNTS)
            and hail['tile_columns'] == TILE_COLUMNS
            and hail['all_other_original_solar_bits_equal_before_to_hail'] is True
            and hail['original_ack_before_frame']['name'] == 'action-3644-before.png'
            and hail['original_ack_before_frame']['sha256'] == stage['source']['ack_before_frame_sha256']
            and stage['paint'] == notice_paint(HAIL_LINES, NOTICE_OK),
            'Original severe hail paint or census differs')
    for identity, entry in zip(HAIL_STAGES, hail['ordered_sources'], strict=True):
        current = stages[identity]
        require(entry == {'native_turn': current['native']['turn'],
                          'world': {'name': source_stem(identity) + '.private.json',
                                    'sha256': current['source']['checkpoint_sha256']},
                          'frame': {'name': frame_name(identity), 'sha256': current['source']['frame_sha256']}},
                'Original hail boundary source differs')
    require(hail['native_radius_source'] == {'name': 'my3110.oak-haze-native.private.json',
                                            'sha256': stages['MY3110']['source']['oak-haze-native_sha256']},
            'Original inspected radius source differs')
    (builder,) = stage['original_builders']['current_original_cities']
    city = native_city(worlds[stage['world']]['native'], 2, [14, 60])
    require(builder['city'] == city and city['runtime_id'] == 3 and builder['city_name'] == 'U.N. Headquarters',
            'Original severe hail native site differs')
    validate_solar_rows(hail['exact_removed_solar_rows'])
    require(stage['scoped_tiles'] == [dict(zip(TILE_COLUMNS, entry['observed_full_native_tile_rows'][2], strict=True))
                                     for entry in hail['exact_removed_solar_rows']],
            'Original affected map tile witness differs')
    validate_intakes(stage['intake_witness'], worlds[stage['world']])

def checked_city_byte(city):
    """Authenticate the omitted original 308-byte field before reading offset 292."""
    digest = city['raw_native_row_sha256']
    require(SHA256.fullmatch(digest), 'Original city row digest differs')
    payload = bytes.fromhex(city['raw_native_row_hex'])
    require(len(payload) == 308 and sha256(payload).hexdigest() == digest,
            'Original city receipt does not contain its authenticated 308-byte record')
    return payload[292]

def annual_haze(data, audit, stage, raw):
    """Cross-check a typed annual receipt with its original native world and city row."""
    require(audit['original_checkpoint'] == {'name': source_stem(stage['id']) + '.private.json',
                                             'sha256': stage['source']['checkpoint_sha256']}
            and audit['original_haze_observation'] == {'name': source_stem(stage['id']) + '.oak-haze-native.private.json',
                                                        'sha256': stage['source']['oak-haze-native_sha256']}
            and data['global_stored_dust_word'] == audit['original_global_dust_word'] == 0,
            'Original annual haze audit source differs')
    grid = original_grid(raw['world_tiles'])
    cities, radius = [], []
    for city, seen in zip(data['original_gaian_cities'], audit['gaian_cities'], strict=True):
        raw_city = city['native_city']
        site = city['tile']
        value = checked_city_byte(city)
        require(raw_city == native_city(raw['native'], 1, site)
                and city['native_radius_tile_columns'] == TILE_COLUMNS,
                'Original local haze byte or native city row differs')
        census = city['original_radius_tiles']
        require([entry['bit'] for entry in census] == list(range(21))
                and len({tuple(entry['row'][1:3]) for entry in census}) == 21
                and all(len(e['row']) == len(TILE_COLUMNS) and native_tile(*e['row'][1:3])
                        and e['worked'] is bool(raw_city['worked_mask'] & (1 << e['bit']))
                        and grid[tuple(e['row'][1:3])] == e['row'] for e in census),
                'Original observed 21-tile radius or worked flag differs')
        summary = {'name': city['city_name'], 'tile': site, 'native_slot': raw_city['runtime_id'],
                   'population': raw_city['population'], 'worked_mask': raw_city['worked_mask'],
                   'raw_byte_292': value, 'stored_intakes': city['stored_intakes'],
                   'raw_row_sha256': city['raw_native_row_sha256']}
        require(summary == seen, 'Original annual city readback does not match the audit')
        cities.append(summary)
        radius.append({'name': city['city_name'], 'tile': site, 'tiles': [e['row'] for e in census]})
    return ({key: audit[key] for key in ('native_turn', 'original_checkpoint', 'original_haze_observation',
                                        'original_global_dust_word')} | {'gaian_cities': cities}), radius

def validate_haze(stages, worlds, haze):
    require(haze['source_sha256'] == HAZE_AUDIT_SHA
            and haze['onset_source'] == {'name': HAZE_ONSET, 'sha256': HAZE_ONSET_SHA}
            and haze['visible_expiry_notice_observed'] is False
            and haze['regional_original_terrain_signature_constant'] is True
            and haze['pending_stage'] == PENDING_STAGE
            and haze['onset_paint'] == notice_paint([
                {'text': 'SEVERE HAZE AND CLOUDS AT RESPLENDENT OAK! -1 ENERGY IN EVERY', 'bounds': [389, 293, 851, 308]},
                {'text': 'SQUARE FOR NEXT 10 YEARS!', 'bounds': [389, 313, 559, 328]},
            ], NOTICE_OK), 'Original haze chronology or historical notice paint differs')
    require(haze['tile_columns'] == TILE_COLUMNS and len(haze['radius_tiles']) == 2,
            'Original city radius inventory differs')
    for radius, site in zip(haze['radius_tiles'], ([0, 38], [4, 38]), strict=True):
        require(radius['tile'] == site and len(radius['tiles']) == 21
                and len({tuple(tile[1:3]) for tile in radius['tiles']}) == 21
                and all(len(tile) == len(TILE_COLUMNS) and native_tile(*tile[1:3]) for tile in radius['tiles']),
                'Original city radius coordinates differ')
    for seen, year in zip(haze['annual'], range(3101, 3112), strict=True):
        stage = stages[f'MY{year}']
        native = worlds[stage['world']]['native']
        require(seen['native_turn'] == year - 2100 and seen['original_global_dust_word'] == 0
                and seen['original_checkpoint']['sha256'] == stage['source']['checkpoint_sha256']
                and seen['original_haze_observation']['sha256'] == stage['source']['oak-haze-native_sha256'],
                'Original annual haze source differs')
        for record, (label, site, raw_byte, intake) in zip(seen['gaian_cities'], (
            ('Children of Earth', [0, 38], 0, [42, 2, 4]),
            ('Resplendent Oak', [4, 38], 3111 - year, [24, 2, 3 if year == 3111 else 2]),
        ), strict=True):
            city = native_city(native, 1, site)
            require((record['name'], record['tile'], record['native_slot'], record['population'], record['worked_mask'],
                     record['raw_byte_292'], record['stored_intakes']) ==
                    (label, site, city['runtime_id'], city['population'], city['worked_mask'], raw_byte, intake)
                    and SHA256.fullmatch(record['raw_row_sha256']), 'Original annual haze field or city differs')
    pending = haze['pending']
    stage = stages[PENDING_STAGE]
    require(pending['native_turn'] == 1011 and pending['modal'] == 1 and pending['global_stored_dust'] == 0
            and pending['frame_sha256'] == stage['source']['frame_sha256']
            and pending['checkpoint_sha256'] == stage['source']['checkpoint_sha256']
            and stage['source']['pending_haze_sha256'] == HAZE_PENDING_SHA,
            'Original zero-byte pending witness differs')
    for record, (site, slot, intake) in zip(pending['original_cities'],
                                           (([0, 38], 38, [42, 2, 4]), ([4, 38], 39, [24, 2, 2])), strict=True):
        city = native_city(worlds[stage['world']]['native'], 1, site)
        require((record['tile'], record['slot'], record['byte_292'], record['stored_intakes']) == (site, slot, 0, intake)
                and city['runtime_id'] == slot and SHA256.fullmatch(record['raw_sha256']),
                'Original pending zero-byte city or recorded intake differs')

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T1010 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    parser.add_argument('--expected-sha256', help='Accepted normalized archive digest, once independently pinned')
    args = parser.parse_args()
    require(not args.out.resolve().is_relative_to(args.root.resolve()), 'Output must be outside the owner seal')
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(args.expected_sha256 is None or args.expected_sha256 == digest, 'Projected T1010 digest differs')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
