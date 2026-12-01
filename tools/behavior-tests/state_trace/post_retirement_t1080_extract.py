"""Project and validate the owner-sealed original Crossfire T1070–T1080 continuation."""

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
from state_trace.post_retirement_t980_extract import validate_workers

MANIFEST_SHA = 'a252ff4d732574affdce8e5524829bf5efab36d2252d12d7391e4c6d83990235'
FOLLOW_ON_SHA = 'dabdd269b08fbf981d2d57277282abf85dbc8ad65bbc476356e844ee80576dc6'
TAR_SHA = 'e045e59fb7d168c4c0d4794649df2788d5d55c90f9389ce39d03ce8f265842a6'
MARKET_AUDIT = 'campaign-my3181-hive-market-original-t1080-audit.private.json'
MARKET_AUDIT_SHA = 'ffff5c9f54f887b6f8cd745354250cf723ddec6df38efb106892f287a9b768d0'
SAVE_NAMED = 'campaign-my3181-original-four-digit-save-named.private.json'
SAVE_NAMED_SHA = '05a47763c02207d41d6eba7d5074dedbdd732d76527b11a697ee053db21cf494'
SAVE_BEFORE = 'campaign-my3181-original-four-digit-save-before.private.json'
SAVE_BEFORE_SHA = '63e2448cd885cb1e8b2cb06125f1198509d156cef2c4521d0fee3fed9a4f82ce'
SAVE_HANDOFF = 'campaign-my3171-original-t1080-save-handoff.private.json'
SAVE_HANDOFF_SHA = '49d09a0384b421a3af0771b9581ff3243174b34da14ede521c232ec0bd50cff6'
NAMED = {'campaign-my3171-t1070-verified-map': (1071, 0, 40, 1661),
 'campaign-my3172-capital-riot-proceed-offer-t1080': (1072, 1, 40, 1667),
 'campaign-my3172-capital-riot-proceed-selected-t1080': (1072, 1, 40, 1667),
 'campaign-my3172-hive-market-initiative-notice-t1080': (1071, 1, 40, 1667),
 'campaign-my3172-original-hive-space-elevator-completion-t1080': (1071, 1, 40, 1663),
 'campaign-my3172-original-hive-space-elevator-first-settled-t1080': (1072, 0, 40, 1667),
 'campaign-my3173-capital-riot-proceed-offer-t1080': (1073, 1, 40, 1679),
 'campaign-my3173-capital-riot-proceed-selected-t1080': (1073, 1, 40, 1679),
 'campaign-my3173-hive-market-initiative-notice-t1080': (1072, 1, 40, 1679),
 'campaign-my3174-capital-riot-proceed-offer-t1080': (1074, 1, 40, 1693),
 'campaign-my3174-capital-riot-proceed-selected-t1080': (1074, 1, 40, 1693),
 'campaign-my3174-hive-market-initiative-notice-t1080': (1073, 1, 40, 1693),
 'campaign-my3175-capital-riot-proceed-offer-t1080': (1075, 1, 40, 1707),
 'campaign-my3175-capital-riot-proceed-selected-t1080': (1075, 1, 40, 1707),
 'campaign-my3175-hive-market-initiative-notice-t1080': (1074, 1, 40, 1709),
 'campaign-my3176-capital-riot-proceed-offer-t1080': (1076, 1, 40, 1726),
 'campaign-my3176-capital-riot-proceed-selected-t1080': (1076, 1, 40, 1726),
 'campaign-my3176-hive-market-initiative-notice-t1080': (1075, 1, 40, 1726),
 'campaign-my3177-capital-riot-proceed-offer-t1080': (1077, 1, 40, 1753),
 'campaign-my3177-capital-riot-proceed-selected-t1080': (1077, 1, 40, 1753),
 'campaign-my3177-hive-market-initiative-notice-t1080': (1076, 1, 40, 1753),
 'campaign-my3178-capital-riot-proceed-offer-t1080': (1078, 1, 40, 1778),
 'campaign-my3178-capital-riot-proceed-selected-t1080': (1078, 1, 40, 1778),
 'campaign-my3178-hive-market-initiative-notice-t1080': (1077, 1, 40, 1778),
 'campaign-my3179-capital-riot-proceed-offer-t1080': (1079, 1, 40, 1808),
 'campaign-my3179-capital-riot-proceed-selected-t1080': (1079, 1, 40, 1808),
 'campaign-my3179-hive-market-initiative-notice-t1080': (1078, 1, 40, 1808),
 'campaign-my3180-capital-riot-proceed-offer-t1080': (1080, 1, 40, 1837),
 'campaign-my3180-capital-riot-proceed-selected-t1080': (1080, 1, 40, 1837),
 'campaign-my3180-hive-market-initiative-notice-t1080': (1079, 1, 40, 1873),
 'campaign-my3181-capital-riot-proceed-offer-t1080': (1081, 1, 40, 1838),
 'campaign-my3181-capital-riot-proceed-selected-t1080': (1081, 1, 40, 1838),
 'campaign-my3181-hive-market-initiative-notice-t1080': (1080, 1, 40, 1838),
 'campaign-my3181-t1080-verified-map': (1081, 0, 40, 1838),
 'save-1080-confirmed': (1081, 0, 40, 1838),
 'save-1080-named': (1081, 1, 40, 1838)}
SETTLED_COUNTS = ((40, 1661),
 (40, 1667),
 (40, 1679),
 (40, 1693),
 (40, 1707),
 (40, 1726),
 (40, 1753),
 (40, 1778),
 (40, 1808),
 (40, 1837),
 (40, 1838))
INPUTS = [{'index': 4134, 'action': 'click', 'point': [437, 512], 'native_year': 3171},
 {'index': 4135, 'action': 'click', 'point': [186, 228], 'native_year': 3171},
 {'index': 4136, 'action': 'click', 'point': [187, 724], 'native_year': 3171},
 {'index': 4137, 'action': 'click', 'point': [648, 338], 'native_year': 3171},
 {'index': 4138, 'action': 'click', 'point': [665, 515], 'native_year': 3171},
 {'index': 4139, 'action': 'click', 'point': [648, 524], 'native_year': 3171},
 {'index': 4140, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3171},
 {'index': 4142, 'action': 'click', 'point': [511, 472], 'native_year': 3171},
 {'index': 4144, 'action': 'click', 'point': [511, 432], 'native_year': 3172},
 {'index': 4146, 'action': 'click', 'point': [511, 452], 'native_year': 3172},
 {'index': 4147, 'action': 'click', 'point': [675, 482], 'native_year': 3172},
 {'index': 4149, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3172},
 {'index': 4151, 'action': 'click', 'point': [511, 432], 'native_year': 3173},
 {'index': 4153, 'action': 'click', 'point': [511, 452], 'native_year': 3173},
 {'index': 4154, 'action': 'click', 'point': [675, 482], 'native_year': 3173},
 {'index': 4156, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3173},
 {'index': 4158, 'action': 'click', 'point': [511, 432], 'native_year': 3174},
 {'index': 4160, 'action': 'click', 'point': [511, 452], 'native_year': 3174},
 {'index': 4161, 'action': 'click', 'point': [675, 482], 'native_year': 3174},
 {'index': 4163, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3174},
 {'index': 4165, 'action': 'click', 'point': [511, 432], 'native_year': 3175},
 {'index': 4167, 'action': 'click', 'point': [511, 452], 'native_year': 3175},
 {'index': 4168, 'action': 'click', 'point': [675, 482], 'native_year': 3175},
 {'index': 4170, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3175},
 {'index': 4172, 'action': 'click', 'point': [511, 432], 'native_year': 3176},
 {'index': 4174, 'action': 'click', 'point': [511, 452], 'native_year': 3176},
 {'index': 4175, 'action': 'click', 'point': [675, 482], 'native_year': 3176},
 {'index': 4177, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3176},
 {'index': 4179, 'action': 'click', 'point': [511, 432], 'native_year': 3177},
 {'index': 4181, 'action': 'click', 'point': [511, 452], 'native_year': 3177},
 {'index': 4182, 'action': 'click', 'point': [675, 482], 'native_year': 3177},
 {'index': 4184, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3177},
 {'index': 4186, 'action': 'click', 'point': [511, 432], 'native_year': 3178},
 {'index': 4188, 'action': 'click', 'point': [511, 452], 'native_year': 3178},
 {'index': 4189, 'action': 'click', 'point': [675, 482], 'native_year': 3178},
 {'index': 4191, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3178},
 {'index': 4193, 'action': 'click', 'point': [511, 432], 'native_year': 3179},
 {'index': 4195, 'action': 'click', 'point': [511, 452], 'native_year': 3179},
 {'index': 4196, 'action': 'click', 'point': [675, 482], 'native_year': 3179},
 {'index': 4198, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3179},
 {'index': 4200, 'action': 'click', 'point': [511, 432], 'native_year': 3180},
 {'index': 4202, 'action': 'click', 'point': [511, 452], 'native_year': 3180},
 {'index': 4203, 'action': 'click', 'point': [675, 482], 'native_year': 3180},
 {'index': 4205, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3180},
 {'index': 4207, 'action': 'click', 'point': [511, 432], 'native_year': 3181},
 {'index': 4209, 'action': 'click', 'point': [511, 452], 'native_year': 3181},
 {'index': 4210, 'action': 'click', 'point': [675, 482], 'native_year': 3181}]
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': CAMPAIGN_PROVENANCE['viewport']}
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
SAVES = ((1070, 1071, 3171, 314376, '07ff465c4084edf60dedcbf4a61ed81af21b5ce9e4af9c47693746d335f51615'),
 (1080, 1081, 3181, 323580, '912f470710476213094050ed93b436d5c8dfd513e5ada572dee91323bc9391d7'))
SAVE_HASHES = {1070: '2363beddec98ec7666f2a6b9d0be5d5fe71eba6133cd4038a488284341ad3634',
 1080: '560e8ba9354946d899717c38effd8754ff2208c2c1296e13a6e1fda4c324269b'}
TERMINAL_HASH = '937a7dda96cc54018bba5ad6627798ddbf20018c8310509878bc4e1ed358307b'
LABELS = {'14': 'Frictionless Surfaces', '88': 'Transcendent Thought'}
LABS = (((14, 11), (88, 6109)),
 ((14, 22), (88, 5532)),
 ((14, 33), (88, 4857)),
 ((14, 44), (88, 4120)),
 ((14, 55), (88, 3272)),
 ((14, 66), (88, 2151)),
 ((14, 77), (88, 1353)),
 ((14, 88), (88, 771)),
 ((14, 99), (88, 200)),
 ((14, 110), (88, 9681)),
 ((14, 121), (88, 8830)))
MARKET_ACKS = (4144, 4151, 4158, 4165, 4172, 4179, 4186, 4193, 4200, 4207)
MARKET_TREASURIES = (66843, 70402, 73909, 77459, 80927, 84535, 88129, 91800, 95451, 101725)
MARKET_SETTLED_VALUES = ((1090, 1033, 63462),
 (1091, 1033, 66843),
 (1092, 1072, 70402),
 (1093, 1072, 73909),
 (1094, 1072, 77529),
 (1095, 1072, 80927),
 (1096, 1072, 84535),
 (1097, 1072, 88129),
 (1098, 1072, 91800),
 (1099, 1072, 97861),
 (1100, 1072, 101725))
START = 'campaign-my3171-t1070-verified-map'
FINAL = 'campaign-my3181-t1080-verified-map'
NAMED_SAVE_STAGE = 'save-1080-named'
CONFIRMED_SAVE_STAGE = 'save-1080-confirmed'
PRIOR_PATH = Path(__file__).with_name('post-retirement-campaign-observations') / 'citizen-gaian-my3171.json'
PRIOR_ARCHIVE_SHA = 'd069452f86f5f5be37dec840add233d9431253be78e5d76c54e2fa844564ba1e'
PRIOR_NAMED = 'save-1070-named'
PRIOR_FRAME_SHA = '6543b79176a297008afcc2f6cbfb74907355d9f08b465d45b592d0f8505fbed8'
PRIOR_NAMED_PROOF = {'name': 'campaign-my3171-original-four-digit-save-named.private.json',
 'sha256': '0adc9017449a952e016361170919171438ccdebe33df1ad6b7e88e9dd5c41951'}
CURRENT_FRAME_SHA = 'c34d742c73b675ec8bff48459c0fbb70f18b047cb1547430f93476ff64440f7d'
CONFIRM_FRAME_SHA = '52c35120b486b67ee8c0e7432671ebe84d02e9c42c5a70698b91d3d82a9dedfd'
MARKETS = tuple(f'campaign-my{year}-hive-market-initiative-notice-t1080' for year in range(3172, 3182))
SETTLED_MARKETS = (START, *(f'MY{y}' for y in range(3172, 3182)))
MARKET_READS = (*SETTLED_MARKETS, *MARKETS, FINAL)
NOTICE_OK = [182, 422, 840, 442]
EVENTS = 'campaign-my3181-original-space-elevator-and-stake-transition-t1080-audit.private.json'
EVENTS_SHA = 'bbf966d5f8831017d0546b9607b57c77a4f2170922143d4a6600a3637729b114'
EXTENSION = 'campaign-my3171-habitation-dome-availability-original-extension.private.json'
EXTENSION_SHA = 'd83e4a62e7f02c579292227d7fd17cd9aa685c70f9b5cfba1ebb6d5272734013'

OLD_AUTH = 'campaign-my3171-original-hive-space-elevator-authorization-t1070'
COMPLETE = 'campaign-my3172-original-hive-space-elevator-completion-t1080'
FIRST_PROJECT = 'campaign-my3172-original-hive-space-elevator-first-settled-t1080'
ELEVATOR_OK = [182, 462, 840, 482]
LINKS = (*zip(MARKET_ACKS, MARKETS, ('ok',) * 10, strict=True), (4142, COMPLETE, 'ok'))
ORDER = ('MY3171', START, *(key for year in range(3172, 3182) for key in (
    *((COMPLETE,) if year == 3172 else ()),
    MARKETS[year - 3172],
    f'campaign-my{year}-capital-riot-proceed-offer-t1080',
    f'campaign-my{year}-capital-riot-proceed-selected-t1080',
    *((FIRST_PROJECT,) if year == 3172 else ()), f'MY{year}',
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

def project(root, prior_archive=PRIOR_PATH):
    mode = root.lstat()
    require(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.geteuid() and not mode.st_mode & 0o077,
            'Expected an owner-only T1080 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']
    require(isinstance(files, dict) and len(files) == 172
            and all(name not in ('', '.', '..') and Path(name).name == name and isinstance(entry, dict)
                    and type(entry.get('bytes')) is int and entry['bytes'] > 0
                    and isinstance(entry.get('sha256'), str) and SHA256.fullmatch(entry['sha256'])
                    for name, entry in files.items()), 'Invalid T1080 sealed source inventory')

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        path = root / name
        require(path.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(path, entry['sha256'], binary=binary)

    proof_name = 'post-retirement-follow-on-1080.private.json'
    require(files[proof_name]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T1080 follow-on receipt')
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
    require(stages.keys() == {f'MY{y}' for y in range(3171, 3182)}, 'Unexpected T1080 settlement range')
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


    audit = pinned(EVENTS, EVENTS_SHA)
    result = {
        'market': {'source_sha256': MARKET_AUDIT_SHA, 'settled_stages': list(SETTLED_MARKETS)},
        'events': project_events(audit, market, stages, worlds, files, sealed, journal),
        'same_year_extension': project_extension(audit['same_year_pre_interval_extension'],
                                                pinned(EXTENSION, EXTENSION_SHA), stages, worlds, files, journal),
    }
    for year in range(3172, 3182):
        for suffix in ('offer', 'selected'):
            identity = f'campaign-my{year}-capital-riot-proceed-{suffix}-t1080'
            stages[identity]['city_witness'] = {'base': native_city(raw[identity]['native'], 1, [0, 38])}

    current = stages['MY3181']
    data = witness('MY3181', 'dust-cloud', stem='my3181')
    require(data['checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and (data['native_turn'], data['year']) == (1081, 3181), 'Original intake source differs')
    current['intake_witness'] = dust_fields(data)
    data = witness('MY3181', 'living-refinery-and-aerospace', stem='my3181', frame_key='source_frame_sha256')
    require(data['source_checkpoint'] == 'my3181.private.json' and data['source_frame'] == 'my3181-map.png'
            and data['source_checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and data['source_original_session_sha256'] == SESSION_SHA
            and (data['native_turn'], data['actual_year']) == (1081, 3181), 'Original final queue source differs')
    current['project_readback'] = {key: data[key] for key in (
        'original_catalogue_labels', 'project_id', 'project_location_slot', 'city_queues_and_names')}
    research_name = 'research-observed-my3171-my3181.private.json'
    research = sealed(research_name)
    require((research['first_year'], research['last_year']) == (3171, 3181)
            and research['executable_sha256'] == executable and research['definitions_name_by_observed_id'] == LABELS
            and [p['year'] for p in research['points']] == list(range(3171, 3182)), 'Original annual research differs')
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
        if turn == 1080:
            require(stat.S_IMODE((root / edge['save']['source']).lstat().st_mode) == 0o600,
                    'Original TRACE1080 save mode differs')
        data = sealed(edge['save']['source'], binary=True)
        receipt = sealed(edge['receipt']['source'])
        require(edge['receipt']['sha256'] == SAVE_HASHES[turn]
                and sha256(data).hexdigest() == receipt['sha256'] and len(data) == receipt['byte_count'],
                'Sealed original Save Game differs')
        saves.append({key: receipt[key] for key in SAVE_FIELDS} | {'receipt_sha256': SAVE_HASHES[turn]})
        if turn == 1070:
            stages[START]['paint_witnesses'] = [seam_frame(prior_archive, receipt, stages[START], journal[4134])]
            result['seam_input'] = seam_input()
        if turn == 1080:
            stages[NAMED_SAVE_STAGE]['paint'], save_audit = read_save_geometry(
                stages, raw, receipt, files, sealed, pinned, actions, executable)
            result['save_game'] = save_audit
            result['save_cadence'] = project_cadence(audit['scheduled_save'], receipt, files, sealed)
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
    """Check normalized T1080 evidence without opening owner-private inputs."""
    require(doc.keys() == {'version', 'mode', 'coordinates', 'provenance', 'route', 'worlds', 'original_inputs',
                           'input_control_links', 'save_receipts', 'audit', 'research_source'}
            and doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['coordinates'] == COORDINATES and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA,
                'owner_reported_tar_sha256': TAR_SHA}, 'T1080 scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(s['id'] for s in route) == ORDER and {s['world'] for s in route} == worlds.keys(),
            'Unexpected T1080 route or world inventory')
    stages = {s['id']: s for s in route}
    require(doc['original_inputs'] == INPUTS
            and doc['input_control_links'] == action_links(stages, doc['original_inputs'])
            and doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) | {'receipt_sha256': SAVE_HASHES[values[0]]}
                                        for values in SAVES],
            'T1080 input, measured control or save receipts differ')
    previous = None
    for stage in route:
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        settled = identity.startswith('MY')
        turn, modal, cities, count = ((int(identity[2:]) - 2100, 0, *SETTLED_COUNTS[int(identity[2:]) - 3171])
                              if settled else NAMED[identity])
        display_year = source_label_year(identity)
        require(stage['source_label_year'] == display_year and stage['year'] == 2100 + turn and native['turn'] == turn
                and stage['native'] == {'turn': turn, 'modal': modal, 'base_count': cities, 'unit_count': count}
                and (len(native['bases']), len(native['units'])) == (cities, count)
                and [p['id'] for p in native['players'] if p['alive']] == [1, 2]
                and {'checkpoint_sha256', 'frame_sha256'} <= source.keys()
                and all(key.endswith('_sha256') and SHA256.fullmatch(value) for key, value in source.items())
                and (not settled or source.get('paint_source_sha256') == FOLLOW_ON_SHA),
                f'Invalid T1080 stage, native clock or source at {identity}')
        validate_workers(native)
        paint = stage['paint']
        require(len({p['id'] for p in paint}) == len(paint), 'Duplicate measured T1080 element')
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
    require(audits.keys() == {'market', 'events', 'same_year_extension', 'save_cadence', 'seam_input', 'save_game'},
            'Original T1080 audit inventory differs')
    validate_markets(stages, worlds, audits['market'])
    validate_events(audits['events'], stages, worlds)
    validate_extension(audits['same_year_extension'], stages, doc['original_inputs'])
    validate_cadence(audits['save_cadence'])
    validate_seam(stages, audits['seam_input'], doc['original_inputs'])
    validate_save(stages, audits['save_game'], doc['original_inputs'])
    require(stages[FINAL]['source']['terminal_source_sha256'] == TERMINAL_HASH
            and stages[START]['world'] == stages['MY3171']['world']
            and stages[FINAL]['world'] == stages['MY3181']['world'], 'Original continuation seam differs')
    validate_intakes(stages['MY3181']['intake_witness'], worlds[stages[FINAL]['world']])
    project = stages['MY3181']['project_readback']
    require(project['project_id'] == 93
            and all(queue_fields(q) in worlds[stages[FINAL]['world']]['queues'] for q in project['city_queues_and_names']),
            'Original final queue and named project differ')
    research = doc['research_source']
    require(research.keys() == {'source_sha256', 'definition_labels'}
            and SHA256.fullmatch(research['source_sha256']) and research['definition_labels'] == LABELS,
            'Original annual research receipt differs')
    for offset, labs in enumerate(LABS):
        stage = stages[f'MY{3171 + offset}']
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
    for key, year, treasury in zip(MARKETS, range(3191, 3201), MARKET_TREASURIES, strict=True):
        stage = stages[key]
        data = stage['market_witness']
        require(stage['displayed_market_deadline_year'] == year
                and data['faction_market_native_fields']['player:2'] == {'deadline_turn': year - 2100, 'stake': 1033 if year == 3191 else 1072}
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
    for key in ('MY3181', FINAL):
        readback = stages[key]['market_witness']
        require(readback['faction_energy']['player:2'] == 101725
                and readback['faction_market_native_fields']['player:2'] == {'deadline_turn': 1100, 'stake': 1072},
                'Original terminal Market readback differs')


def scoped_actions(original_actions):
    wanted = {row['index'] for row in INPUTS}
    actions = [normalize_action(entry) for entry in original_actions if entry['index'] in wanted]
    require(actions == INPUTS, 'Original scoped input journal differs')
    return actions

def source_label_year(identity):
    if identity in (NAMED_SAVE_STAGE, CONFIRMED_SAVE_STAGE):
        return 3181
    return int(identity[11:15] if identity.startswith('campaign-my') else identity[2:])

def save_paint(named):
    glyph = named['rendered_filename']
    return named['viewport_controls'] + [
        row('filename-field', 'Save filename field', named['field_bounds']),
        row('filename-ink', glyph['text'], glyph['bounds']) | {'measurement': glyph['measurement']},
    ]

def save_refs(before, named, receipt):
    inventory = before['original_preexisting_saves']
    require((before['native_turn'], before['completed'], before['source']) == (1081, 1080, 'my3181.private.json')
            and len(inventory) == before['original_preexisting_count'] == receipt['number_of_preexisting_native_saves'] == 112
            and all(type(v['bytes']) is int and v['bytes'] > 0 and SHA256.fullmatch(v['sha256'])
                    for v in inventory.values())
            and before['directory_collision_absent'] is True and named['name_available_in_both_dirs'] is True
            and receipt['all_preexisting_native_saves_byte_exact'] is True
            and named['name'] == receipt['original_rendered_exact_filename'] == 'TRACE1080.SAV'
            and named['name'] in before['proposed_unique_names']
            and named['name'] not in {k.upper() for k in inventory}
            and before['protected_existing_name'] == 'TRACE100.SAV'
            and inventory['TRACE100.SAV']['sha256'] == before['protected_existing_sha256']
            and named['field_bounds'] == receipt['filename_field_bounds'] == [362, 476, 662, 496]
            and named['rendered_filename']['text'] == 'TRACE1080.SAV'
            and named['rendered_filename']['bounds'] == receipt['painted_filename_ink_bounds'] == [366, 482, 459, 491]
            and named['rendered_filename']['observed_separate_caret'] is None
            and named['viewport_controls'] == receipt['viewport_controls']
            and receipt['actual_original_confirm_action_index'] == 4213,
            'Original unique four-digit filename, control or inventory proof differs')

def read_save_geometry(stages, raw, receipt, files, sealed, pinned, actions, executable):
    before = pinned(SAVE_BEFORE, SAVE_BEFORE_SHA)
    named = pinned(SAVE_NAMED, SAVE_NAMED_SHA)
    handoff = pinned(SAVE_HANDOFF, SAVE_HANDOFF_SHA)
    save_refs(before, named, receipt)
    require((handoff['native_turn'], handoff['completed'], handoff['same_original_executable_sha256'])
            == (1071, 1070, executable)
            and handoff['exact_primary_world_sha256'] == stages['MY3171']['source']['checkpoint_sha256']
            and handoff['original_frame_sha256'] == files[SAVE_HANDOFF.removesuffix('.private.json') + '.png']['sha256'],
            'Original four-digit controller handoff differs')
    current = stages[NAMED_SAVE_STAGE]
    settled = stages['MY3181']
    confirmed = stages[CONFIRMED_SAVE_STAGE]
    require(receipt['original_named_proof'] == {'name': SAVE_NAMED, 'sha256': SAVE_NAMED_SHA}
            and named['original_before'] == receipt['original_before_inventory'] == {'name': SAVE_BEFORE, 'sha256': SAVE_BEFORE_SHA}
            and receipt['original_settled_checkpoint'] == {'name': 'my3181.private.json',
                                                           'sha256': settled['source']['checkpoint_sha256']}
            and receipt['original_confirmed_world'] == {'name': CONFIRMED_SAVE_STAGE + '.private.json',
                                                        'sha256': confirmed['source']['checkpoint_sha256']}
            and named['original_source_world'] == {'name': NAMED_SAVE_STAGE + '.private.json',
                                                   'sha256': current['source']['checkpoint_sha256']}
            and named['native_turn'] == 1081
            and named['frame'] == {'name': frame_name(NAMED_SAVE_STAGE), 'sha256': CURRENT_FRAME_SHA}
            and current['source']['frame_sha256'] == CURRENT_FRAME_SHA
            and raw[CONFIRMED_SAVE_STAGE] == raw[FINAL]
            and 4213 not in {entry['index'] for entry in actions}, 'Original named and confirmed save sources differ')
    for name, digest in (('save-1080-before.png', before['original_before_sha256']),
                         ('save-1080-opened.png', before['original_opened_sha256'])):
        require(files[name]['sha256'] == digest, 'Original Save Game pre-confirmation frame differs')
        sealed(name, binary=True)
    for key in ('prior_original_filename_glyph_source', 'prior_original_save_receipt',
                'original_digit_hash', 'original_digit_save_receipt'):
        ref = named['rendered_filename'][key]
        require(files[ref['name']]['sha256'] == ref['sha256'], 'Original earlier filename reference differs')
        sealed(ref['name'], binary=ref['name'].endswith('.png'))
    before_click = 'action-4213-before.png'
    sealed(before_click, binary=True)
    current['source'].update(save_named_proof_sha256=SAVE_NAMED_SHA,
                             confirm_before_frame_sha256=files[before_click]['sha256'])
    return save_paint(named), {
        'named_stage': NAMED_SAVE_STAGE, 'confirmed_stage': CONFIRMED_SAVE_STAGE,
        'save_receipt_sha256': SAVE_HASHES[1080], 'named_proof_sha256': SAVE_NAMED_SHA,
        'inventory_sha256': SAVE_BEFORE_SHA, 'handoff_sha256': SAVE_HANDOFF_SHA,
        'preexisting_save_count': before['original_preexisting_count'],
        'preexisting_files_byte_exact_as_recorded': receipt['all_preexisting_native_saves_byte_exact'],
        'original_confirm_action_index': receipt['actual_original_confirm_action_index'],
        'original_confirm_before_frame': {'name': before_click, 'sha256': files[before_click]['sha256']},
    }

def validate_save(stages, audit, actions):
    require(audit == {
        'named_stage': NAMED_SAVE_STAGE, 'confirmed_stage': CONFIRMED_SAVE_STAGE,
        'save_receipt_sha256': SAVE_HASHES[1080], 'named_proof_sha256': SAVE_NAMED_SHA,
        'inventory_sha256': SAVE_BEFORE_SHA, 'handoff_sha256': SAVE_HANDOFF_SHA,
        'preexisting_save_count': 112, 'preexisting_files_byte_exact_as_recorded': True,
        'original_confirm_action_index': 4213,
        'original_confirm_before_frame': {'name': 'action-4213-before.png', 'sha256': CONFIRM_FRAME_SHA},
    } and 4213 not in {entry['index'] for entry in actions}, 'Original one-time save confirmation receipt differs')
    stage = stages[NAMED_SAVE_STAGE]
    require(stage['source']['save_named_proof_sha256'] == SAVE_NAMED_SHA
            and stage['source']['confirm_before_frame_sha256'] == CONFIRM_FRAME_SHA
            and [(p['label'], p['bounds']) for p in stage['paint'] if p['id'] == 'filename-ink']
                == [('TRACE1080.SAV', [366, 482, 459, 491])]
            and not any(p['id'] == 'filename-caret' for p in stage['paint'])
            and [p['bounds'] for p in stage['paint'] if p['id'] == 'filename-field'] == [[362, 476, 662, 496]]
            and [p['bounds'] for p in stage['paint'] if p['id'] == 'ok'] == [[364, 502, 510, 522]]
            and stages[CONFIRMED_SAVE_STAGE]['world'] == stages[FINAL]['world'],
            'Original Save Game filename glyph, field or confirmed world differs')


def seam_input():
    return {'index': 4134, 'stage': START, 'paint_witness': PRIOR_NAMED, 'element': 'ok'}

def seam_frame(prior_archive, receipt, current, action):
    content = prior_archive.read_bytes()
    require(sha256(content).hexdigest() == PRIOR_ARCHIVE_SHA, 'Frozen T1070 archive digest differs')
    prior = json.loads(content)
    named, = [s for s in prior['route'] if s['id'] == PRIOR_NAMED]
    start, = [s for s in prior['route'] if s['id'] == START]
    old = prior['audit']['save_game']
    require(start['world'] == current['world']
            and all(start['source'][key] == current['source'][key] for key in ('checkpoint_sha256', 'frame_sha256'))
            and named['source']['frame_sha256'] == PRIOR_FRAME_SHA
            and named['source']['save_named_proof_sha256'] == PRIOR_NAMED_PROOF['sha256']
            and old['named_stage'] == PRIOR_NAMED and old['save_receipt_sha256'] == SAVE_HASHES[1070]
            and old['original_confirm_action_index'] == receipt['actual_original_confirm_action_index'] == action['index']
            and receipt['original_named_proof'] == PRIOR_NAMED_PROOF
            and receipt['original_rendered_exact_filename'] == 'TRACE1070.SAV'
            and action == INPUTS[0]
            and receipt['viewport_controls'] == named['paint'][:len(receipt['viewport_controls'])],
            'Original T1070 Save Game seam differs')
    witness = {'id': PRIOR_NAMED, 'paint': named['paint'],
               'source': {'prior_archive_sha256': PRIOR_ARCHIVE_SHA, 'frame_sha256': PRIOR_FRAME_SHA,
                          'save_named_proof_sha256': PRIOR_NAMED_PROOF['sha256'],
                          'save_receipt_sha256': SAVE_HASHES[1070]},
               'viewport_size': COORDINATES['viewport_size'], 'coordinate_space': COORDINATES['paint']}
    validate_seam({START: {'paint_witnesses': [witness]}}, seam_input(), INPUTS)
    return witness

def validate_seam(stages, seam, actions):
    require(seam == seam_input() and actions[:2] == INPUTS[:2] and all(i != 4134 for i, _, _ in LINKS),
            'Original seam action was duplicated or changed')
    witness, = stages[START]['paint_witnesses']
    require(witness['id'] == PRIOR_NAMED and witness['source'] == {
                'prior_archive_sha256': PRIOR_ARCHIVE_SHA, 'frame_sha256': PRIOR_FRAME_SHA,
                'save_named_proof_sha256': PRIOR_NAMED_PROOF['sha256'], 'save_receipt_sha256': SAVE_HASHES[1070],
            } and witness['coordinate_space'] == COORDINATES['paint']
            and witness['viewport_size'] == COORDINATES['viewport_size']
            and [(p['label'], p['bounds']) for p in witness['paint'] if p['id'] == 'ok']
                == [('OK', [364, 502, 510, 522])]
            and [(p['label'], p['bounds']) for p in witness['paint'] if p['id'] == 'filename-ink']
                == [('TRACE1070.SAV', [366, 482, 459, 491])], 'Original seam paint differs')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T1080 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    parser.add_argument('--prior-archive', type=Path, default=PRIOR_PATH, help='Exact public normalized T1070 archive')
    parser.add_argument('--expected-sha256', help='Accepted normalized archive digest, once independently pinned')
    args = parser.parse_args()
    require(not args.out.resolve().is_relative_to(args.root.resolve()), 'Output must be outside the owner seal')
    require(not args.prior_archive.resolve().is_relative_to(args.root.resolve()),
            'The public prior archive must be outside the owner seal')
    data = (json.dumps(project(args.root, args.prior_archive), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(args.expected_sha256 is None or args.expected_sha256 == digest, 'Projected T1080 digest differs')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


def source_ref(files, ref):
    name = ref['name']
    require(Path(name).name == name and files[name]['sha256'] == ref['sha256']
            and ('bytes' not in ref or files[name]['bytes'] == ref['bytes']),
            f'Original source reference differs: {name}')
    return ref


def match_boundary(files, identity, stage, checkpoint, frame=None):
    require(source_ref(files, checkpoint)['name'] == source_stem(identity) + '.private.json'
            and checkpoint['sha256'] == stage['source']['checkpoint_sha256'],
            'Original stage checkpoint link differs')
    if frame is not None:
        require(source_ref(files, frame)['name'] == frame_name(identity)
                and frame['sha256'] == stage['source']['frame_sha256'], 'Original stage frame link differs')


def measured(identity, point):
    return row(identity, point['text'], point['bounds']) | {
        key: point[key] for key in ('raw_ocr', 'transcription') if key in point
    }


ELEVATOR_STAGES = (OLD_AUTH, START, COMPLETE, FIRST_PROJECT, FINAL)
ELEVATOR_VALUES = ((1070, 1, -1, -97, 4946), (1071, 0, -1, -97, 4946),
                   (1071, 1, 3, -97, 4582), (1072, 0, 3, 131, 4582), (1081, 0, 3, 131, 5166))
ELEVATOR_COMPLETION_RECEIPTS = {
    COMPLETE: '0216c90779a03053776f9a5aec1b1f05f42328298882fd2ac4236d3f342db784',
    FIRST_PROJECT: 'ee284b74cf1c955722d3add3da8d0584e5917a02548708933ca8ae246c2f1bb1',
}
STAKE_STAGES = ('MY3172', MARKETS[1], 'MY3173', 'MY3181')
STAKE_VALUES = ((1072, 1091, 1033, 66843), (1072, 1092, 1072, 70402),
                (1073, 1092, 1072, 70402), (1081, 1100, 1072, 101725))
FOREIGN_SAVE = {'name': 'OAK010.SAV', 'bytes': 296696,
                'sha256': 'a4b993106496d65bb477295844569eaaf6024ab55bd988cef2d4788fc986c859'}
EXTENSION_TYPED_SHA = '018ba5ad3729fb8a6f14c68658c6fbae37a8cf093954b6828ba124a328722e20'
EXTENSION_NORMALIZED_SHA = 'd5b677066ccaf2f85b58f8d7a8e615f19d18703b9a042d63062228a8f3c5fcac'
PRIOR_INVENTORY = {'name': 'campaign-my3171-original-four-digit-save-before.private.json',
                   'sha256': 'cf041c6b4f471b534e0403f95b3e97ad5b8b195b61c54246ae560761566c143b', 'bytes': 15583}


def elevator_readback(world, installed):
    return {'original_catalogue_id': 97, 'original_catalogue_label': 'The Space Elevator',
            'installed_at': {'name': 'U.N. Headquarters', 'state': native_city(world['native'], 2, [14, 60])}
            if installed else None,
            'all_queued_sites': [c for c in world['native']['bases'] if c['project_id'] == -97]}


def project_events(audit, market, stages, worlds, files, sealed, journal):
    require(audit['viewport']['size'] == COORDINATES['viewport_size'], 'Original events viewport differs')
    elevator = audit['space_elevator']
    readings = []
    for identity, item in zip(ELEVATOR_STAGES, elevator['native_stages'], strict=True):
        ref = source_ref(files, item['observed'])
        require(ref['name'] == identity + '.space-elevator-project.private.json', 'Original project receipt name differs')
        direct = sealed(ref['name'])
        require(direct == item['data'] and direct['session_sha256'] == SESSION_SHA,
                'Original direct project receipt differs')
        frame = source_ref(files, {'name': frame_name(identity), 'sha256': direct['frame_sha256']})
        world = source_ref(files, {'name': direct['source'], 'sha256': direct['source_sha256']})
        require(world['name'] == identity + '.private.json', 'Original project native world name differs')
        if identity == OLD_AUTH:
            old = sealed(world['name'])
            sealed(frame['name'], binary=True)
            require(old['native']['turn'] == direct['native_turn']
                    and old['all_faction_diplomacy']['modal'] == direct['original_view_modal']
                    and direct['status']['actual_original_city'] == native_city(old['native'], 2, [14, 60])
                    and direct['status']['actual_queue'] in old['queues'], 'Earlier original authorization queue differs')
        else:
            stage = stages[identity]
            match_boundary(files, identity, stage, world, frame)
            stage['source']['space_elevator_project_sha256'] = ref['sha256']
            stage['named_project_readback'] = elevator_readback(
                worlds[stage['world']], direct['status']['project_location_slot'] >= 0)
        readings.append({'stage': identity, 'receipt': ref, 'world': world, 'frame': frame,
                         **{key: direct[key] for key in ('status', 'native_turn', 'original_view_modal')}})

    notice, before, following = (source_ref(files, elevator[k]) for k in (
        'original_completion_frame', 'exact_clicked_frame', 'following_original_screen'))
    for frame in (before, following):
        sealed(frame['name'], binary=True)
    require(normalize_action(elevator['actual_OK']) == journal[4142]
            and elevator['original_OK_bounds'] == ELEVATOR_OK, 'Original Space Elevator click differs')
    stage = stages[COMPLETE]
    stage['paint'] = [measured('headline-0', elevator['painted_completion']), row('ok', 'OK', ELEVATOR_OK)]
    stage['source'].update(space_elevator_audit_sha256=EVENTS_SHA, ack_before_frame_sha256=before['sha256'],
                           following_frame_sha256=following['sha256'])
    stake = audit['market_stake']
    market_ref = source_ref(files, stake['market_audit'])
    phases = [*stake['first_observed_boundaries'], stake['terminal_settled']]
    fields = ('native_turn', 'measured_market', 'original_world', 'original_frame',
              'all_faction_market', 'all_faction_treasury', 'installed_headquarters')
    for phase in phases:
        require(phase in market['points'] or phase in market['market_notice_stages'],
                'Original stake phase differs from market audit')
    result = {'source_sha256': EVENTS_SHA, 'elevator_readings': readings,
              'elevator_notice': {'stage': COMPLETE, 'frame': notice, 'index': 4142, 'point': journal[4142]['point'],
                                  'before_frame': before, 'following_view': following},
              'market_audit': market_ref, 'stake_stages': list(STAKE_STAGES),
              'stake_phases': [{key: phase[key] for key in fields} for phase in phases]}
    validate_events(result, stages, worlds)
    return result


def validate_events(audit, stages, worlds):
    require(audit['source_sha256'] == EVENTS_SHA
            and (audit['market_audit']['name'], audit['market_audit']['sha256']) == (MARKET_AUDIT, MARKET_AUDIT_SHA)
            and audit['stake_stages'] == list(STAKE_STAGES), 'Original event scope differs')
    for identity, entry, (turn, modal, location, project, minerals) in zip(
        ELEVATOR_STAGES, audit['elevator_readings'], ELEVATOR_VALUES, strict=True,
    ):
        status = entry['status']
        queue = status['actual_queue']
        city = status['actual_original_city']
        require(entry['stage'] == identity and entry['native_turn'] == turn and entry['original_view_modal'] == modal
                and (entry['receipt']['name'], entry['world']['name'], entry['frame']['name'])
                    == (identity + '.space-elevator-project.private.json', identity + '.private.json', frame_name(identity))
                and all(SHA256.fullmatch(entry[k]['sha256']) for k in ('receipt', 'world', 'frame'))
                and (identity not in ELEVATOR_COMPLETION_RECEIPTS
                     or entry['receipt']['sha256'] == ELEVATOR_COMPLETION_RECEIPTS[identity])
                and tuple(status[k] for k in ('project_catalogue_id', 'actual_catalogue_label', 'project_location_slot', 'named_queue_site'))
                    == (97, 'The Space Elevator', location, 'U.N. Headquarters')
                and tuple(queue[k] for k in ('owner', 'base_slot', 'tile', 'project', 'minerals'))
                    == (2, 3, [14, 60], project, minerals)
                and tuple(city[k] for k in ('owner', 'runtime_id', 'x', 'y', 'project_id', 'raw_minerals'))
                    == (2, 3, 14, 60, project, minerals), 'Original Space Elevator native phase differs')
        if identity != OLD_AUTH:
            stage = stages[identity]
            world = worlds[stage['world']]
            require((stage['native']['turn'], stage['native']['modal']) == (turn, modal)
                    and stage['source']['space_elevator_project_sha256'] == entry['receipt']['sha256']
                    and stage['source']['checkpoint_sha256'] == entry['world']['sha256']
                    and stage['source']['frame_sha256'] == entry['frame']['sha256']
                    and city == native_city(world['native'], 2, [14, 60]) and queue in world['queues']
                    and stage['named_project_readback'] == elevator_readback(world, location >= 0),
                    'Original Space Elevator city, registry or source differs')
    stage, notice = stages[COMPLETE], audit['elevator_notice']
    require((notice['stage'], notice['index'], notice['point'], notice['frame']['name'],
             notice['before_frame']['name'], notice['following_view']['name']) ==
            (COMPLETE, 4142, [511, 472], frame_name(COMPLETE), 'action-4142-before.png', 'pending-4143.png')
            and notice['frame']['sha256'] == stage['source']['frame_sha256']
            and notice['before_frame']['sha256'] == stage['source']['ack_before_frame_sha256'] != notice['frame']['sha256']
            and notice['following_view']['sha256'] == stage['source']['following_frame_sha256']
            and stage['source']['space_elevator_audit_sha256'] == EVENTS_SHA
            and stage['paint'] == [
                row('headline-0', 'U.N. HEADQUARTERS (HIVE) BUILDS THE SPACE ELEVATOR.', [389, 433, 752, 448])
                | {'raw_ocr': 'U.N. HEADQUARTERS (HIVE} BUILDS THE SPACE ELEVATOR.'},
                row('ok', 'OK', ELEVATOR_OK)], 'Original Space Elevator completion geometry or sources differ')
    for identity, phase, (turn, deadline, stake, treasury) in zip(
        STAKE_STAGES, audit['stake_phases'], STAKE_VALUES, strict=True,
    ):
        stage = stages[identity]
        data = stage['market_witness']
        require(phase['native_turn'] == stage['native']['turn'] == turn
                and (phase['all_faction_market'], phase['all_faction_treasury'], phase['installed_headquarters'])
                    == (data['faction_market_native_fields'], data['faction_energy'], data['original_installed_headquarters'])
                and phase['all_faction_market']['player:2'] == {'deadline_turn': deadline, 'stake': stake}
                and phase['all_faction_treasury']['player:2'] == treasury, 'Original stake phase readback differs')
        for key, name, field in (
            ('measured_market', source_stem(identity) + '.market-campaign.private.json', 'market-campaign_sha256'),
            ('original_world', source_stem(identity) + '.private.json', 'checkpoint_sha256'),
            ('original_frame', frame_name(identity), 'frame_sha256'),
        ):
            require((phase[key]['name'], phase[key]['sha256']) == (name, stage['source'][field]),
                    'Original stake phase provenance differs')


def project_extension(ref, data, stages, worlds, files, journal):
    source_ref(files, ref)
    start = stages[START]
    world = worlds[start['world']]
    require(data['viewport']['size'] == COORDINATES['viewport_size']
            and (data['native_turn'], data['year'], data['completed_turns'], data['total_faction_slots'],
                 data['total_units'], data['total_tile_rows']) == (1071, 3171, 1070, 7, 1661, 1600)
            and source_ref(files, data['previous_save'])['sha256'] == SAVE_HASHES[1070]
            and source_ref(files, data['original_terminal'])['sha256'] == files[START + '.terminal.private.json']['sha256']
            and data['actual_original_city'] == native_city(world['native'], 1, [0, 38])
            and data['actual_original_city_queue'] in world['queues'], 'Original same-year extension seam differs')
    indices = list(range(4135, 4140))
    for index, entry in zip(indices, data['original_input_journal'], strict=True):
        require(normalize_action(entry['event']) == journal[index], 'Original extension journal differs')
    result = {'source': ref, 'typed_sidecar_sha256': EXTENSION_TYPED_SHA, 'normalized_sidecar_sha256': EXTENSION_NORMALIZED_SHA,
              'native_turn': data['native_turn'], 'first_ordinary_action': 4140, 'original_input_indices': indices,
              'source_stages': data['distinct_original_stages'],
              'native_world_unchanged': data['map_before_and_closed_complete_native_world_exact'],
              'picker_OK_pressed': False}
    require(data['original_picker_OK_not_pressed'] == [512, 505, 612, 525], 'Original availability Cancel scope differs')
    validate_extension(result, stages, list(journal.values()))
    return result


def validate_extension(audit, stages, actions):
    require((audit['source']['name'], audit['source']['sha256']) == (EXTENSION, EXTENSION_SHA)
            and (audit['typed_sidecar_sha256'], audit['normalized_sidecar_sha256']) == (EXTENSION_TYPED_SHA, EXTENSION_NORMALIZED_SHA)
            and audit['native_turn'] == stages[START]['native']['turn'] == 1071
            and audit['native_world_unchanged'] is True and audit['picker_OK_pressed'] is False
            and audit['original_input_indices'] == list(range(4135, 4140))
            and [a['index'] for a in actions[:7]] == [4134, *audit['original_input_indices'], audit['first_ordinary_action']]
            and actions[6]['action'] == 'turn-complete' and audit['first_ordinary_action'] == 4140,
            'Original same-year availability input scope differs')
    labels = ('map-before', 'capital-open', 'picker-open', 'picker-focused', 'picker-cancelled', 'map-after')
    for label, entry in zip(labels, audit['source_stages'], strict=True):
        stem = f'campaign-my3171-dome-availability-{label}'
        require(entry['label'] == label and entry['original_world']['name'] == stem + '.private.json'
                and entry['original_frame']['name'] == stem + '.png'
                and all(SHA256.fullmatch(entry[k]['sha256']) for k in ('original_world', 'original_frame')),
                'Original sidecar stage reference differs')
    expected = stages[START]['source']['checkpoint_sha256']
    require(all(audit['source_stages'][i]['original_world']['sha256'] == expected for i in (0, 1, 4, 5))
            and audit['source_stages'][2]['original_world']['sha256'] == audit['source_stages'][3]['original_world']['sha256'],
            'Original same-year sidecar world linkage differs')


def project_cadence(audit, receipt, files, sealed):
    prior, current, confirm = (source_ref(files, audit[key]) for key in ('previous_open', 'current_open', 'confirmed_save_receipt'))
    require(prior == PRIOR_INVENTORY and (current['name'], current['sha256']) == (SAVE_BEFORE, SAVE_BEFORE_SHA),
            'Original cadence inventory source differs')
    earlier, later = (sealed(ref['name'])['original_preexisting_saves'] for ref in (prior, current))
    scheduled = {'TRACE.SAV', *(f'TRACE{turn:03}.SAV' for turn in range(10, 1080, 10))}
    require(len(earlier) == 111 and len(later) == 112 and all(later[name] == value for name, value in earlier.items())
            and set(later) - set(earlier) == {'TRACE1070.SAV'}
            and later['TRACE1070.SAV'] == files['TRACE1070.SAV']
            and scheduled <= later.keys() and set(later) - scheduled == {'BR636.SAV', 'BR641.SAV', 'BR644.SAV', 'OAK010.SAV'}
            and audit['out_of_primary_cadence_name'] == 'OAK010.SAV' and 'OAK010.SAV' not in files
            and later['OAK010.SAV'] == audit['byte_exact_out_of_primary_cadence'] == {k: FOREIGN_SAVE[k] for k in ('bytes', 'sha256')},
            'Original cadence continuity or foreign member differs')
    result = {'source_sha256': EVENTS_SHA, 'previous_inventory': prior, 'current_inventory': current,
              'confirmed_receipt': confirm, 'observed_preexisting_count': len(later),
              'scheduled_primary_entries_through_confirmation': len(scheduled) + 1,
              'native_save_cadence': {'first_completed_turn': 0, 'last_completed_turn': 1080, 'step': 10},
              'previous_files_byte_exact': receipt['all_preexisting_native_saves_byte_exact'],
              'foreign_member': FOREIGN_SAVE, 'foreign_member_scope': 'separate Workshop fork', 'foreign_member_in_seal': False}
    validate_cadence(result)
    return result


def validate_cadence(audit):
    require(audit['source_sha256'] == EVENTS_SHA and audit['previous_inventory'] == PRIOR_INVENTORY
            and (audit['current_inventory']['name'], audit['current_inventory']['sha256']) == (SAVE_BEFORE, SAVE_BEFORE_SHA)
            and (audit['confirmed_receipt']['name'], audit['confirmed_receipt']['sha256']) == ('save-1080.private.json', SAVE_HASHES[1080])
            and (audit['observed_preexisting_count'], audit['scheduled_primary_entries_through_confirmation']) == (112, 109)
            and audit['native_save_cadence'] == {'first_completed_turn': 0, 'last_completed_turn': 1080, 'step': 10}
            and audit['previous_files_byte_exact'] is True and audit['foreign_member_in_seal'] is False
            and audit['foreign_member'] == FOREIGN_SAVE and audit['foreign_member_scope'] == 'separate Workshop fork',
            'Original primary cadence differs')


if __name__ == '__main__':
    main()
