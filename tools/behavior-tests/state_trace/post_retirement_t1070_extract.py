"""Project and validate the owner-sealed original Crossfire T1060–T1070 continuation."""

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

MANIFEST_SHA = 'b92ef686b304189f85b9ac672bcf49dd518025a864b61165f6796e505c4feee9'
FOLLOW_ON_SHA = '09208dfb163112b73e751af8a5575959fca7ad518b3ee7560b089dbde723a0d0'
TAR_SHA = '2b70ad8b283a5ef2bfb882b9caf25d894d9a2b3f061ee1236005d7c1c4f50ce3'
MARKET_AUDIT = 'campaign-my3171-hive-market-original-t1070-audit.private.json'
MARKET_AUDIT_SHA = '43a2f3db21d9007d26811504485d3afb74f17c6fa2b16b74243b5ddd193a6270'
SAVE_NAMED = 'campaign-my3171-original-four-digit-save-named.private.json'
SAVE_NAMED_SHA = '0adc9017449a952e016361170919171438ccdebe33df1ad6b7e88e9dd5c41951'
SAVE_BEFORE = 'campaign-my3171-original-four-digit-save-before.private.json'
SAVE_BEFORE_SHA = 'cf041c6b4f471b534e0403f95b3e97ad5b8b195b61c54246ae560761566c143b'
SAVE_HANDOFF = 'campaign-my3161-original-t1070-save-handoff.private.json'
SAVE_HANDOFF_SHA = '76cd1d019b56aaaf3a727eb1e1c2554b2460d41631b626d4dccbc9644ce941de'
NAMED = {'campaign-my3161-t1060-verified-map': (1061, 0, 40, 1521),
 'campaign-my3162-capital-riot-proceed-offer-t1070': (1062, 1, 40, 1544),
 'campaign-my3162-capital-riot-proceed-selected-t1070': (1062, 1, 40, 1544),
 'campaign-my3162-hive-market-initiative-notice-t1070': (1061, 1, 40, 1544),
 'campaign-my3163-capital-riot-proceed-offer-t1070': (1063, 1, 40, 1566),
 'campaign-my3163-capital-riot-proceed-selected-t1070': (1063, 1, 40, 1566),
 'campaign-my3163-hive-market-initiative-notice-t1070': (1062, 1, 40, 1566),
 'campaign-my3164-capital-riot-proceed-offer-t1070': (1064, 1, 40, 1590),
 'campaign-my3164-capital-riot-proceed-selected-t1070': (1064, 1, 40, 1590),
 'campaign-my3164-hive-discipline-tubes-geosynchronous-survey-pod-t1070': (1063, 1, 40, 1590),
 'campaign-my3164-hive-market-initiative-notice-t1070': (1063, 1, 40, 1590),
 'campaign-my3165-capital-riot-proceed-offer-t1070': (1065, 1, 40, 1616),
 'campaign-my3165-capital-riot-proceed-selected-t1070': (1065, 1, 40, 1616),
 'campaign-my3165-hive-market-initiative-notice-t1070': (1064, 1, 40, 1616),
 'campaign-my3166-capital-riot-proceed-offer-t1070': (1066, 1, 40, 1644),
 'campaign-my3166-capital-riot-proceed-selected-t1070': (1066, 1, 40, 1644),
 'campaign-my3166-hive-market-initiative-notice-t1070': (1065, 1, 40, 1644),
 'campaign-my3167-capital-riot-proceed-offer-t1070': (1067, 1, 40, 1644),
 'campaign-my3167-capital-riot-proceed-selected-t1070': (1067, 1, 40, 1644),
 'campaign-my3167-hive-market-initiative-notice-t1070': (1066, 1, 40, 1645),
 'campaign-my3167-hive-society-grid-sky-hydroponics-lab-t1070': (1066, 1, 40, 1645),
 'campaign-my3168-capital-riot-proceed-offer-t1070': (1068, 1, 40, 1646),
 'campaign-my3168-capital-riot-proceed-selected-t1070': (1068, 1, 40, 1646),
 'campaign-my3168-hive-market-initiative-notice-t1070': (1067, 1, 40, 1646),
 'campaign-my3168-hive-society-grid-nessus-mining-station-t1070': (1067, 1, 40, 1646),
 'campaign-my3169-capital-riot-proceed-offer-t1070': (1069, 1, 40, 1650),
 'campaign-my3169-capital-riot-proceed-selected-t1070': (1069, 1, 40, 1650),
 'campaign-my3169-hive-market-initiative-notice-t1070': (1068, 1, 40, 1650),
 'campaign-my3169-hive-society-grid-orbital-power-transmitter-t1070': (1068, 1, 40, 1650),
 'campaign-my3170-capital-riot-proceed-offer-t1070': (1070, 1, 40, 1655),
 'campaign-my3170-capital-riot-proceed-selected-t1070': (1070, 1, 40, 1655),
 'campaign-my3170-hive-market-initiative-notice-t1070': (1069, 1, 40, 1655),
 'campaign-my3170-original-frictionless-surfaces-selected-t1070': (1070, 0, 40, 1655),
 'campaign-my3170-original-hercules-perihelion-recession-t1070': (1070, 1, 40, 1657),
 'campaign-my3170-original-post-super-tensile-solids-research-route-t1070': (1070, 1, 40, 1655),
 'campaign-my3170-original-super-tensile-solids-award-t1070': (1070, 1, 40, 1655),
 'campaign-my3171-capital-riot-proceed-offer-t1070': (1071, 1, 40, 1661),
 'campaign-my3171-capital-riot-proceed-selected-t1070': (1071, 1, 40, 1661),
 'campaign-my3171-hive-market-initiative-notice-t1070': (1070, 1, 40, 1662),
 'campaign-my3171-original-hive-space-elevator-authorization-t1070': (1070, 1, 40, 1659),
 'campaign-my3171-t1070-verified-map': (1071, 0, 40, 1661),
 'save-1070-confirmed': (1071, 0, 40, 1661),
 'save-1070-named': (1071, 1, 40, 1661)}
SETTLED_COUNTS = ((40, 1521),
 (40, 1544),
 (40, 1566),
 (40, 1590),
 (40, 1616),
 (40, 1644),
 (40, 1644),
 (40, 1646),
 (40, 1650),
 (40, 1655),
 (40, 1661))
INPUTS = [{'index': 4047, 'action': 'click', 'point': [437, 512], 'native_year': 3161},
 {'index': 4048, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3161},
 {'index': 4050, 'action': 'click', 'point': [511, 432], 'native_year': 3162},
 {'index': 4052, 'action': 'click', 'point': [511, 452], 'native_year': 3162},
 {'index': 4053, 'action': 'click', 'point': [675, 482], 'native_year': 3162},
 {'index': 4055, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3162},
 {'index': 4057, 'action': 'click', 'point': [511, 432], 'native_year': 3163},
 {'index': 4059, 'action': 'click', 'point': [511, 452], 'native_year': 3163},
 {'index': 4060, 'action': 'click', 'point': [675, 482], 'native_year': 3163},
 {'index': 4062, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3163},
 {'index': 4064, 'action': 'click', 'point': [511, 432], 'native_year': 3163},
 {'index': 4066, 'action': 'click', 'point': [511, 432], 'native_year': 3164},
 {'index': 4068, 'action': 'click', 'point': [511, 452], 'native_year': 3164},
 {'index': 4069, 'action': 'click', 'point': [675, 482], 'native_year': 3164},
 {'index': 4071, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3164},
 {'index': 4073, 'action': 'click', 'point': [511, 432], 'native_year': 3165},
 {'index': 4075, 'action': 'click', 'point': [511, 452], 'native_year': 3165},
 {'index': 4076, 'action': 'click', 'point': [675, 482], 'native_year': 3165},
 {'index': 4078, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3165},
 {'index': 4080, 'action': 'click', 'point': [511, 432], 'native_year': 3166},
 {'index': 4082, 'action': 'click', 'point': [511, 452], 'native_year': 3166},
 {'index': 4083, 'action': 'click', 'point': [675, 482], 'native_year': 3166},
 {'index': 4085, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3166},
 {'index': 4087, 'action': 'click', 'point': [511, 432], 'native_year': 3166},
 {'index': 4089, 'action': 'click', 'point': [511, 432], 'native_year': 3167},
 {'index': 4091, 'action': 'click', 'point': [511, 452], 'native_year': 3167},
 {'index': 4092, 'action': 'click', 'point': [675, 482], 'native_year': 3167},
 {'index': 4094, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3167},
 {'index': 4096, 'action': 'click', 'point': [511, 432], 'native_year': 3167},
 {'index': 4098, 'action': 'click', 'point': [511, 432], 'native_year': 3168},
 {'index': 4100, 'action': 'click', 'point': [511, 452], 'native_year': 3168},
 {'index': 4101, 'action': 'click', 'point': [675, 482], 'native_year': 3168},
 {'index': 4103, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3168},
 {'index': 4105, 'action': 'click', 'point': [511, 432], 'native_year': 3168},
 {'index': 4107, 'action': 'click', 'point': [511, 432], 'native_year': 3169},
 {'index': 4109, 'action': 'click', 'point': [511, 452], 'native_year': 3169},
 {'index': 4110, 'action': 'click', 'point': [675, 482], 'native_year': 3169},
 {'index': 4112, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3169},
 {'index': 4114, 'action': 'click', 'point': [511, 432], 'native_year': 3170},
 {'index': 4116, 'action': 'click', 'point': [511, 432], 'native_year': 3170},
 {'index': 4118, 'action': 'click', 'point': [511, 452], 'native_year': 3170},
 {'index': 4119, 'action': 'click', 'point': [675, 482], 'native_year': 3170},
 {'index': 4121, 'action': 'click', 'point': [512, 658], 'native_year': 3170},
 {'index': 4122, 'action': 'click', 'point': [153, 312], 'native_year': 3170},
 {'index': 4124, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3170},
 {'index': 4126, 'action': 'click', 'point': [511, 432], 'native_year': 3170},
 {'index': 4128, 'action': 'click', 'point': [511, 432], 'native_year': 3171},
 {'index': 4130, 'action': 'click', 'point': [511, 452], 'native_year': 3171},
 {'index': 4131, 'action': 'click', 'point': [675, 482], 'native_year': 3171}]
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': CAMPAIGN_PROVENANCE['viewport']}
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
SAVES = ((1060, 1061, 3161, 307096, 'cd6f04b955ba0ac023e2ab771a90a343aea9100d1926dec4b0e680533bf354d3'),
 (1070, 1071, 3171, 314376, '07ff465c4084edf60dedcbf4a61ed81af21b5ce9e4af9c47693746d335f51615'))
SAVE_HASHES = {1060: 'd5793a4682fc751d0efcea9fa262c1cdabd1923bb9a7d980120e6d6126f63e92',
 1070: '2363beddec98ec7666f2a6b9d0be5d5fe71eba6133cd4038a488284341ad3634'}
TERMINAL_HASH = '2e14104e5d91ae2a59d5a3c9c59e43dece0e028944a64a532cc21356588a10d5'
LABELS = {'14': 'Frictionless Surfaces', '31': 'Super Tensile Solids', '88': 'Transcendent Thought'}
LABS = (((31, 171), (88, 2151)),
 ((31, 182), (88, 1731)),
 ((31, 193), (88, 1352)),
 ((31, 204), (88, 886)),
 ((31, 215), (88, 329)),
 ((31, 226), (88, 9470)),
 ((31, 237), (88, 8797)),
 ((31, 248), (88, 8110)),
 ((31, 259), (88, 7416)),
 ((14, 0), (88, 6862)),
 ((14, 11), (88, 6109)))
MARKET_ACKS = (4050, 4057, 4066, 4073, 4080, 4089, 4098, 4107, 4114, 4128)
MARKET_TREASURIES = (35040, 38209, 41239, 44204, 47247, 50351, 53479, 56789, 60087, 63392)
MARKET_SETTLED_VALUES = ((1080, 1033, 31785),
 (1081, 1033, 35040),
 (1082, 1033, 38209),
 (1083, 1033, 41239),
 (1084, 1033, 44204),
 (1085, 1033, 47247),
 (1086, 1033, 50421),
 (1087, 1033, 53479),
 (1088, 1033, 56789),
 (1089, 1033, 60087),
 (1090, 1033, 63462))
START = 'campaign-my3161-t1060-verified-map'
FINAL = 'campaign-my3171-t1070-verified-map'
NAMED_SAVE_STAGE = 'save-1070-named'
CONFIRMED_SAVE_STAGE = 'save-1070-confirmed'
PRIOR_PATH = Path(__file__).with_name('post-retirement-campaign-observations') / 'citizen-gaian-my3161.json'
PRIOR_ARCHIVE_SHA = 'dddb18fbdc71188e03fdc51e468cadd0e49c0006254af531f4fd488aba171d46'
PRIOR_NAMED = 'save-1060-named'
PRIOR_FRAME_SHA = '08d2cd44df4d508286881af33f3f14e6d36b65d58d73f9652e6956259601cffe'
PRIOR_NAMED_PROOF = {'name': 'campaign-my3161-original-four-digit-save-named.private.json',
 'sha256': '998c83bbb52b8f96d541e69df693b007bdf5a8c493cd044a18bf5663390b1cb1'}
CURRENT_FRAME_SHA = '6543b79176a297008afcc2f6cbfb74907355d9f08b465d45b592d0f8505fbed8'
CONFIRM_FRAME_SHA = '7a5348f1ef0961a44234b6d8aec9e0188788754c8ac938eb389b65df6ead17fc'
MARKETS = tuple(f'campaign-my{year}-hive-market-initiative-notice-t1070' for year in range(3162, 3172))
SETTLED_MARKETS = (START, *(f'MY{y}' for y in range(3162, 3172)))
MARKET_READS = (*SETTLED_MARKETS, *MARKETS, FINAL)
NOTICE_OK = [182, 422, 840, 442]
SCIENCE = 'campaign-my3170-original-super-tensile-solids-and-frictionless-surfaces-t1070-audit.private.json'
SCIENCE_SHA = 'c1e753f514b5fed5db44251dc0deb75d80b46d9e132e50992940c21de2650938'
EVENTS = 'campaign-my3171-original-society-grid-orbits-hercules-and-space-elevator-t1070-audit.private.json'
EVENTS_SHA = '36df60df19a7612a85b9e5705405d513e899758ea5b96d6d404432a611559e52'
ONSET = 'campaign-my3151-original-market-stake-and-hercules-t1050-audit.private.json'
ONSET_SHA = 'e81f43c082961a5e9615feeb0ef134f3362f1bec5e379d3cdb28effcfc2c1256'
SCIENCE_STAGES = {'before': 'MY3169',
 'award': 'campaign-my3170-original-super-tensile-solids-award-t1070',
 'actual_chooser': 'campaign-my3170-original-post-super-tensile-solids-research-route-t1070',
 'selected': 'campaign-my3170-original-frictionless-surfaces-selected-t1070',
 'settled': 'MY3170',
 'following_settled': 'MY3171'}
SOCIETY = ('campaign-my3167-hive-society-grid-sky-hydroponics-lab-t1070',
 'campaign-my3168-hive-society-grid-nessus-mining-station-t1070',
 'campaign-my3169-hive-society-grid-orbital-power-transmitter-t1070')

DISCIPLINE = 'campaign-my3164-hive-discipline-tubes-geosynchronous-survey-pod-t1070'
RECESSION = 'campaign-my3170-original-hercules-perihelion-recession-t1070'
ELEVATOR = 'campaign-my3171-original-hive-space-elevator-authorization-t1070'
LINKS = (*zip(MARKET_ACKS, MARKETS, ('ok',) * 10, strict=True),
         *zip((4087, 4096, 4105), SOCIETY, ('ok',) * 3, strict=True),
         (4064, DISCIPLINE, 'ok'), (4116, RECESSION, 'ok'), (4126, ELEVATOR, 'ok'),
         (4121, SCIENCE_STAGES['award'], 'ok'), (4122, SCIENCE_STAGES['actual_chooser'], 'offer-0'))
BEFORE_MARKET = dict(zip((3164, 3167, 3168, 3169, 3171), (DISCIPLINE, *SOCIETY, ELEVATOR), strict=True))
ORDER = ('MY3161', START, *(key for year in range(3162, 3172) for key in (
    *((BEFORE_MARKET[year],) if year in BEFORE_MARKET else ()),
    MARKETS[year - 3162], *((RECESSION,) if year == 3170 else ()),
    f'campaign-my{year}-capital-riot-proceed-offer-t1070',
    f'campaign-my{year}-capital-riot-proceed-selected-t1070',
    *((SCIENCE_STAGES[k] for k in ('award', 'actual_chooser', 'selected')) if year == 3170 else ()),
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

def project(root, prior_archive=PRIOR_PATH):
    mode = root.lstat()
    require(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.geteuid() and not mode.st_mode & 0o077,
            'Expected an owner-only T1070 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']
    require(isinstance(files, dict) and len(files) == 188
            and all(name not in ('', '.', '..') and Path(name).name == name and isinstance(entry, dict)
                    and type(entry.get('bytes')) is int and entry['bytes'] > 0
                    and isinstance(entry.get('sha256'), str) and SHA256.fullmatch(entry['sha256'])
                    for name, entry in files.items()), 'Invalid T1070 sealed source inventory')

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        path = root / name
        require(path.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(path, entry['sha256'], binary=binary)

    proof_name = 'post-retirement-follow-on-1070.private.json'
    require(files[proof_name]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T1070 follow-on receipt')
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
    require(stages.keys() == {f'MY{y}' for y in range(3161, 3172)}, 'Unexpected T1070 settlement range')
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


    result = {
        'market': {'source_sha256': MARKET_AUDIT_SHA, 'settled_stages': list(SETTLED_MARKETS)},
        'science': project_science(pinned(SCIENCE, SCIENCE_SHA), stages, worlds, files, sealed, journal),
        'events': project_events(pinned(EVENTS, EVENTS_SHA), stages, worlds, files, sealed, journal),
    }
    for year in range(3162, 3172):
        for suffix in ('offer', 'selected'):
            identity = f'campaign-my{year}-capital-riot-proceed-{suffix}-t1070'
            stages[identity]['city_witness'] = {'base': native_city(raw[identity]['native'], 1, [0, 38])}

    current = stages['MY3171']
    data = witness('MY3171', 'dust-cloud', stem='my3171')
    require(data['checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and (data['native_turn'], data['year']) == (1071, 3171), 'Original intake source differs')
    current['intake_witness'] = dust_fields(data)
    data = witness('MY3171', 'living-refinery-and-aerospace', stem='my3171', frame_key='source_frame_sha256')
    require(data['source_checkpoint'] == 'my3171.private.json' and data['source_frame'] == 'my3171-map.png'
            and data['source_checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and data['source_original_session_sha256'] == SESSION_SHA
            and (data['native_turn'], data['actual_year']) == (1071, 3171), 'Original final queue source differs')
    current['project_readback'] = {key: data[key] for key in (
        'original_catalogue_labels', 'project_id', 'project_location_slot', 'city_queues_and_names')}
    research_name = 'research-observed-my3161-my3171.private.json'
    research = sealed(research_name)
    require((research['first_year'], research['last_year']) == (3161, 3171)
            and research['executable_sha256'] == executable and research['definitions_name_by_observed_id'] == LABELS
            and [p['year'] for p in research['points']] == list(range(3161, 3172)), 'Original annual research differs')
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
        if turn == 1070:
            require(stat.S_IMODE((root / edge['save']['source']).lstat().st_mode) == 0o600,
                    'Original TRACE1070 save mode differs')
        data = sealed(edge['save']['source'], binary=True)
        receipt = sealed(edge['receipt']['source'])
        require(edge['receipt']['sha256'] == SAVE_HASHES[turn]
                and sha256(data).hexdigest() == receipt['sha256'] and len(data) == receipt['byte_count'],
                'Sealed original Save Game differs')
        saves.append({key: receipt[key] for key in SAVE_FIELDS} | {'receipt_sha256': SAVE_HASHES[turn]})
        if turn == 1060:
            stages[START]['paint_witnesses'] = [seam_frame(prior_archive, receipt, stages[START], journal[4047])]
            result['seam_input'] = seam_input()
        if turn == 1070:
            stages[NAMED_SAVE_STAGE]['paint'], save_audit = read_save_geometry(
                stages, raw, receipt, files, sealed, pinned, actions, executable)
            result['save_game'] = save_audit
            result['save_cadence'] = project_cadence(sealed(SAVE_BEFORE), receipt, files)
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
    """Check normalized T1070 evidence without opening owner-private inputs."""
    require(doc.keys() == {'version', 'mode', 'coordinates', 'provenance', 'route', 'worlds', 'original_inputs',
                           'input_control_links', 'save_receipts', 'audit', 'research_source'}
            and doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['coordinates'] == COORDINATES and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA,
                'owner_reported_tar_sha256': TAR_SHA}, 'T1070 scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(s['id'] for s in route) == ORDER and {s['world'] for s in route} == worlds.keys(),
            'Unexpected T1070 route or world inventory')
    stages = {s['id']: s for s in route}
    require(doc['original_inputs'] == INPUTS
            and doc['input_control_links'] == action_links(stages, doc['original_inputs'])
            and doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) | {'receipt_sha256': SAVE_HASHES[values[0]]}
                                        for values in SAVES],
            'T1070 input, measured control or save receipts differ')
    previous = None
    for stage in route:
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        settled = identity.startswith('MY')
        turn, modal, cities, count = ((int(identity[2:]) - 2100, 0, *SETTLED_COUNTS[int(identity[2:]) - 3161])
                              if settled else NAMED[identity])
        display_year = source_label_year(identity)
        require(stage['source_label_year'] == display_year and stage['year'] == 2100 + turn and native['turn'] == turn
                and stage['native'] == {'turn': turn, 'modal': modal, 'base_count': cities, 'unit_count': count}
                and (len(native['bases']), len(native['units'])) == (cities, count)
                and [p['id'] for p in native['players'] if p['alive']] == [1, 2]
                and {'checkpoint_sha256', 'frame_sha256'} <= source.keys()
                and all(key.endswith('_sha256') and SHA256.fullmatch(value) for key, value in source.items())
                and (not settled or source.get('paint_source_sha256') == FOLLOW_ON_SHA),
                f'Invalid T1070 stage, native clock or source at {identity}')
        validate_workers(native)
        paint = stage['paint']
        require(len({p['id'] for p in paint}) == len(paint), 'Duplicate measured T1070 element')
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
    require(audits.keys() == {'market', 'science', 'events', 'save_cadence', 'seam_input', 'save_game'},
            'Original T1070 audit inventory differs')
    validate_markets(stages, worlds, audits['market'])
    validate_science(audits['science'], stages, worlds)
    validate_events(audits['events'], stages, worlds)
    validate_cadence(audits['save_cadence'])
    validate_seam(stages, audits['seam_input'], doc['original_inputs'])
    validate_save(stages, audits['save_game'], doc['original_inputs'])
    require(stages[FINAL]['source']['terminal_source_sha256'] == TERMINAL_HASH
            and stages[START]['world'] == stages['MY3161']['world']
            and stages[FINAL]['world'] == stages['MY3171']['world'], 'Original continuation seam differs')
    validate_intakes(stages['MY3171']['intake_witness'], worlds[stages[FINAL]['world']])
    project = stages['MY3171']['project_readback']
    require(project['project_id'] == 93
            and all(queue_fields(q) in worlds[stages[FINAL]['world']]['queues'] for q in project['city_queues_and_names']),
            'Original final queue and named project differ')
    research = doc['research_source']
    require(research.keys() == {'source_sha256', 'definition_labels'}
            and SHA256.fullmatch(research['source_sha256']) and research['definition_labels'] == LABELS,
            'Original annual research receipt differs')
    for offset, labs in enumerate(LABS):
        stage = stages[f'MY{3161 + offset}']
        gaia, hive = worlds[stage['world']]['native']['players'][:2]
        require(tuple((p['research_target'], p['research_accumulated']) for p in (gaia, hive)) == labs
                and {owner: changes['acquired'] for owner, changes in stage['research_changes'].items()}
                    == {str(o): [31] if o == 1 and offset == 9 else [] for o in range(1, 8)},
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
    for key, year, treasury in zip(MARKETS, range(3181, 3191), MARKET_TREASURIES, strict=True):
        stage = stages[key]
        data = stage['market_witness']
        require(stage['displayed_market_deadline_year'] == year
                and data['faction_market_native_fields']['player:2'] == {'deadline_turn': year - 2100, 'stake': 1033}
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
    for key in ('MY3171', FINAL):
        readback = stages[key]['market_witness']
        require(readback['faction_energy']['player:2'] == 63462
                and readback['faction_market_native_fields']['player:2'] == {'deadline_turn': 1090, 'stake': 1033},
                'Original terminal Market readback differs')


def scoped_actions(original_actions):
    wanted = {row['index'] for row in INPUTS}
    actions = [normalize_action(entry) for entry in original_actions if entry['index'] in wanted]
    require(actions == INPUTS, 'Original scoped input journal differs')
    return actions

def source_label_year(identity):
    if identity in (NAMED_SAVE_STAGE, CONFIRMED_SAVE_STAGE):
        return 3171
    return int(identity[11:15] if identity.startswith('campaign-my') else identity[2:])

def save_paint(named):
    glyph = named['rendered_filename']
    return named['viewport_controls'] + [
        row('filename-field', 'Save filename field', named['field_bounds']),
        row('filename-ink', glyph['text'], glyph['bounds']) | {'measurement': glyph['measurement']},
    ]

def save_refs(before, named, receipt):
    inventory = before['original_preexisting_saves']
    require((before['native_turn'], before['completed'], before['source']) == (1071, 1070, 'my3171.private.json')
            and len(inventory) == before['original_preexisting_count'] == receipt['number_of_preexisting_native_saves'] == 111
            and all(type(v['bytes']) is int and v['bytes'] > 0 and SHA256.fullmatch(v['sha256'])
                    for v in inventory.values())
            and before['directory_collision_absent'] is True and named['name_available_in_both_dirs'] is True
            and receipt['all_preexisting_native_saves_byte_exact'] is True
            and named['name'] == receipt['original_rendered_exact_filename'] == 'TRACE1070.SAV'
            and named['name'] in before['proposed_unique_names']
            and named['name'] not in {k.upper() for k in inventory}
            and before['protected_existing_name'] == 'TRACE100.SAV'
            and inventory['TRACE100.SAV']['sha256'] == before['protected_existing_sha256']
            and named['field_bounds'] == receipt['filename_field_bounds'] == [362, 476, 662, 496]
            and named['rendered_filename']['text'] == 'TRACE1070.SAV'
            and named['rendered_filename']['bounds'] == receipt['painted_filename_ink_bounds'] == [366, 482, 459, 491]
            and named['rendered_filename']['observed_separate_caret'] is None
            and named['viewport_controls'] == receipt['viewport_controls']
            and receipt['actual_original_confirm_action_index'] == 4134,
            'Original unique four-digit filename, control or inventory proof differs')

def read_save_geometry(stages, raw, receipt, files, sealed, pinned, actions, executable):
    before = pinned(SAVE_BEFORE, SAVE_BEFORE_SHA)
    named = pinned(SAVE_NAMED, SAVE_NAMED_SHA)
    handoff = pinned(SAVE_HANDOFF, SAVE_HANDOFF_SHA)
    save_refs(before, named, receipt)
    require((handoff['native_turn'], handoff['completed'], handoff['same_original_executable_sha256'])
            == (1061, 1060, executable)
            and handoff['exact_primary_world_sha256'] == stages['MY3161']['source']['checkpoint_sha256']
            and handoff['original_frame_sha256'] == files[SAVE_HANDOFF.removesuffix('.private.json') + '.png']['sha256'],
            'Original four-digit controller handoff differs')
    current = stages[NAMED_SAVE_STAGE]
    settled = stages['MY3171']
    confirmed = stages[CONFIRMED_SAVE_STAGE]
    require(receipt['original_named_proof'] == {'name': SAVE_NAMED, 'sha256': SAVE_NAMED_SHA}
            and named['original_before'] == receipt['original_before_inventory'] == {'name': SAVE_BEFORE, 'sha256': SAVE_BEFORE_SHA}
            and receipt['original_settled_checkpoint'] == {'name': 'my3171.private.json',
                                                           'sha256': settled['source']['checkpoint_sha256']}
            and receipt['original_confirmed_world'] == {'name': CONFIRMED_SAVE_STAGE + '.private.json',
                                                        'sha256': confirmed['source']['checkpoint_sha256']}
            and named['original_source_world'] == {'name': NAMED_SAVE_STAGE + '.private.json',
                                                   'sha256': current['source']['checkpoint_sha256']}
            and named['native_turn'] == 1071
            and named['frame'] == {'name': frame_name(NAMED_SAVE_STAGE), 'sha256': CURRENT_FRAME_SHA}
            and current['source']['frame_sha256'] == CURRENT_FRAME_SHA
            and raw[CONFIRMED_SAVE_STAGE] == raw[FINAL]
            and 4134 not in {entry['index'] for entry in actions}, 'Original named and confirmed save sources differ')
    for name, digest in (('save-1070-before.png', before['original_before_sha256']),
                         ('save-1070-opened.png', before['original_opened_sha256'])):
        require(files[name]['sha256'] == digest, 'Original Save Game pre-confirmation frame differs')
        sealed(name, binary=True)
    for key in ('prior_original_filename_glyph_source', 'prior_original_save_receipt',
                'original_digit_hash', 'original_digit_save_receipt'):
        ref = named['rendered_filename'][key]
        require(files[ref['name']]['sha256'] == ref['sha256'], 'Original earlier filename reference differs')
        sealed(ref['name'], binary=ref['name'].endswith('.png'))
    before_click = 'action-4134-before.png'
    sealed(before_click, binary=True)
    current['source'].update(save_named_proof_sha256=SAVE_NAMED_SHA,
                             confirm_before_frame_sha256=files[before_click]['sha256'])
    return save_paint(named), {
        'named_stage': NAMED_SAVE_STAGE, 'confirmed_stage': CONFIRMED_SAVE_STAGE,
        'save_receipt_sha256': SAVE_HASHES[1070], 'named_proof_sha256': SAVE_NAMED_SHA,
        'inventory_sha256': SAVE_BEFORE_SHA, 'handoff_sha256': SAVE_HANDOFF_SHA,
        'preexisting_save_count': before['original_preexisting_count'],
        'preexisting_files_byte_exact_as_recorded': receipt['all_preexisting_native_saves_byte_exact'],
        'original_confirm_action_index': receipt['actual_original_confirm_action_index'],
        'original_confirm_before_frame': {'name': before_click, 'sha256': files[before_click]['sha256']},
    }

def validate_save(stages, audit, actions):
    require(audit == {
        'named_stage': NAMED_SAVE_STAGE, 'confirmed_stage': CONFIRMED_SAVE_STAGE,
        'save_receipt_sha256': SAVE_HASHES[1070], 'named_proof_sha256': SAVE_NAMED_SHA,
        'inventory_sha256': SAVE_BEFORE_SHA, 'handoff_sha256': SAVE_HANDOFF_SHA,
        'preexisting_save_count': 111, 'preexisting_files_byte_exact_as_recorded': True,
        'original_confirm_action_index': 4134,
        'original_confirm_before_frame': {'name': 'action-4134-before.png', 'sha256': CONFIRM_FRAME_SHA},
    } and 4134 not in {entry['index'] for entry in actions}, 'Original one-time save confirmation receipt differs')
    stage = stages[NAMED_SAVE_STAGE]
    require(stage['source']['save_named_proof_sha256'] == SAVE_NAMED_SHA
            and stage['source']['confirm_before_frame_sha256'] == CONFIRM_FRAME_SHA
            and [(p['label'], p['bounds']) for p in stage['paint'] if p['id'] == 'filename-ink']
                == [('TRACE1070.SAV', [366, 482, 459, 491])]
            and not any(p['id'] == 'filename-caret' for p in stage['paint'])
            and [p['bounds'] for p in stage['paint'] if p['id'] == 'filename-field'] == [[362, 476, 662, 496]]
            and [p['bounds'] for p in stage['paint'] if p['id'] == 'ok'] == [[364, 502, 510, 522]]
            and stages[CONFIRMED_SAVE_STAGE]['world'] == stages[FINAL]['world'],
            'Original Save Game filename glyph, field or confirmed world differs')


def seam_input():
    return {'index': 4047, 'stage': START, 'paint_witness': PRIOR_NAMED, 'element': 'ok'}

def seam_frame(prior_archive, receipt, current, action):
    content = prior_archive.read_bytes()
    require(sha256(content).hexdigest() == PRIOR_ARCHIVE_SHA, 'Frozen T1060 archive digest differs')
    prior = json.loads(content)
    named, = [s for s in prior['route'] if s['id'] == PRIOR_NAMED]
    start, = [s for s in prior['route'] if s['id'] == START]
    old = prior['audit']['save_game']
    require(start['world'] == current['world']
            and all(start['source'][key] == current['source'][key] for key in ('checkpoint_sha256', 'frame_sha256'))
            and named['source']['frame_sha256'] == PRIOR_FRAME_SHA
            and named['source']['save_named_proof_sha256'] == PRIOR_NAMED_PROOF['sha256']
            and old['named_stage'] == PRIOR_NAMED and old['save_receipt_sha256'] == SAVE_HASHES[1060]
            and old['original_confirm_action_index'] == receipt['actual_original_confirm_action_index'] == action['index']
            and receipt['original_named_proof'] == PRIOR_NAMED_PROOF
            and receipt['original_rendered_exact_filename'] == 'TRACE1060.SAV'
            and action == INPUTS[0]
            and receipt['viewport_controls'] == named['paint'][:len(receipt['viewport_controls'])],
            'Original T1060 Save Game seam differs')
    witness = {'id': PRIOR_NAMED, 'paint': named['paint'],
               'source': {'prior_archive_sha256': PRIOR_ARCHIVE_SHA, 'frame_sha256': PRIOR_FRAME_SHA,
                          'save_named_proof_sha256': PRIOR_NAMED_PROOF['sha256'],
                          'save_receipt_sha256': SAVE_HASHES[1060]},
               'viewport_size': COORDINATES['viewport_size'], 'coordinate_space': COORDINATES['paint']}
    validate_seam({START: {'paint_witnesses': [witness]}}, seam_input(), INPUTS)
    return witness

def validate_seam(stages, seam, actions):
    require(seam == seam_input() and actions[:2] == INPUTS[:2] and all(i != 4047 for i, _, _ in LINKS),
            'Original seam action was duplicated or changed')
    witness, = stages[START]['paint_witnesses']
    require(witness['id'] == PRIOR_NAMED and witness['source'] == {
                'prior_archive_sha256': PRIOR_ARCHIVE_SHA, 'frame_sha256': PRIOR_FRAME_SHA,
                'save_named_proof_sha256': PRIOR_NAMED_PROOF['sha256'], 'save_receipt_sha256': SAVE_HASHES[1060],
            } and witness['coordinate_space'] == COORDINATES['paint']
            and witness['viewport_size'] == COORDINATES['viewport_size']
            and [(p['label'], p['bounds']) for p in witness['paint'] if p['id'] == 'ok']
                == [('OK', [364, 502, 510, 522])]
            and [(p['label'], p['bounds']) for p in witness['paint'] if p['id'] == 'filename-ink']
                == [('TRACE1060.SAV', [366, 482, 459, 491])], 'Original seam paint differs')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T1070 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    parser.add_argument('--prior-archive', type=Path, default=PRIOR_PATH, help='Exact public normalized T1060 archive')
    parser.add_argument('--expected-sha256', help='Accepted normalized archive digest, once independently pinned')
    args = parser.parse_args()
    require(not args.out.resolve().is_relative_to(args.root.resolve()), 'Output must be outside the owner seal')
    require(not args.prior_archive.resolve().is_relative_to(args.root.resolve()),
            'The public prior archive must be outside the owner seal')
    data = (json.dumps(project(args.root, args.prior_archive), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(args.expected_sha256 is None or args.expected_sha256 == digest, 'Projected T1070 digest differs')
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


def science_paint(audit):
    receipt = audit['award']['paint']
    award = [measured('heading', receipt['heading']), measured('technology', receipt['technology']),
             *(measured(f'project-{i}', p) for i, p in enumerate(receipt['facilities_or_projects'])),
             measured('advance', receipt['unit_advance']), measured('linked-technology', receipt['linked_technology']),
             row('ok', 'OK', receipt['OK_bounds'])]
    receipt = audit['actual_chooser']['paint']
    chooser = [measured('heading', receipt['heading'])]
    for i, offer in enumerate(receipt['actual_offers']):
        label = ' '.join(line['text'] for line in offer['title'])
        chooser.append(row(f'offer-{i}', label, offer['card_border_bounds'])
                       | {'visually_focused': offer['visually_focused']})
        chooser.extend(measured(f'offer-title-{i}-{j}', p) for j, p in enumerate(offer['title']))
    return award, chooser


def research_rows(players):
    fields = ('id', 'alive', 'owned_tech_ids', 'research_target', 'research_accumulated')
    return [{key: player[key] for key in fields} for player in players]



def project_science(audit, stages, worlds, files, sealed, journal):
    for phase, identity in SCIENCE_STAGES.items():
        entry, stage = audit[phase], stages[identity]
        match_boundary(files, identity, stage, entry['checkpoint'], entry['frame'])
        native = stage['native']
        players = worlds[stage['world']]['native']['players']
        human = players[0]
        require(research_rows(entry['all_faction_research']) == research_rows(players)
                and (entry['human_owned_technologies'], entry['human_research_target'], entry['human_accumulated_labs'])
                    == (human['owned_tech_ids'], human['research_target'], human['research_accumulated'])
                and (entry['native_turn'], entry['original_modal'], entry['total_bases'], entry['total_actors'])
                    == tuple(native[k] for k in ('turn', 'modal', 'base_count', 'unit_count')),
                'Original research event native boundary differs')
        stage['source']['research_event_sha256'] = SCIENCE_SHA
    for phase, key, index in (('award', 'original_acknowledgement', 4121),
                              ('actual_chooser', 'original_selection', 4122)):
        entry = audit[phase][key]
        frame = source_ref(files, entry['before_frame'])
        require(entry['action_index'] == index and entry['point'] == journal[index]['point']
                and frame['name'] == f'action-{index}-before.png'
                and frame['sha256'] == audit[phase]['frame']['sha256'], 'Original research input frame differs')
        sealed(frame['name'], binary=True)
        stages[SCIENCE_STAGES[phase]]['source']['ack_before_frame_sha256'] = frame['sha256']
    for phase, paint in zip(('award', 'actual_chooser'), science_paint(audit), strict=True):
        stages[SCIENCE_STAGES[phase]]['paint'] = paint
    result = {'source_sha256': SCIENCE_SHA, 'stages': SCIENCE_STAGES,
              'original_sources': {phase: {k: audit[phase][k] for k in ('checkpoint', 'frame')}
                                   for phase in SCIENCE_STAGES},
              'original_inputs': {'award': audit['award']['original_acknowledgement'],
                                  'actual_chooser': audit['actual_chooser']['original_selection']}}
    validate_science(result, stages, worlds)
    return result


def validate_science(audit, stages, worlds):
    require(audit['source_sha256'] == SCIENCE_SHA and audit['stages'] == SCIENCE_STAGES
            and audit['original_sources'].keys() == SCIENCE_STAGES.keys()
            and set(audit['original_inputs']) == {'award', 'actual_chooser'},
            'Original research event inventory differs')
    initial = None
    for (phase, identity), (turn, modal, target, labs) in zip(SCIENCE_STAGES.items(), (
        (1069, 0, 31, 259), (1070, 1, -1, 270), (1070, 1, -1, 270),
        (1070, 0, 14, 0), (1070, 0, 14, 0), (1071, 0, 14, 11),
    ), strict=True):
        stage = stages[identity]
        players = worlds[stage['world']]['native']['players']
        human = players[0]
        ownership = set(human['owned_tech_ids'])
        if phase == 'before':
            initial = ownership
        refs = audit['original_sources'][phase]
        require(refs['checkpoint']['name'] == source_stem(identity) + '.private.json'
                and refs['frame']['name'] == frame_name(identity)
                and refs['checkpoint']['sha256'] == stage['source']['checkpoint_sha256']
                and refs['frame']['sha256'] == stage['source']['frame_sha256'], 'Original research source differs')
        require((stage['native']['turn'], stage['native']['modal'], human['research_target'],
                 human['research_accumulated']) == (turn, modal, target, labs)
                and 31 not in initial and ownership == (initial if phase == 'before' else initial | {31})
                and stage['source']['research_event_sha256'] == SCIENCE_SHA, 'Original research phase differs')
    award = stages[SCIENCE_STAGES['award']]
    chooser = stages[SCIENCE_STAGES['actual_chooser']]
    require(award['world'] == chooser['world'] and award['source']['frame_sha256'] != chooser['source']['frame_sha256']
            and all(s['source']['ack_before_frame_sha256'] == s['source']['frame_sha256'] for s in (award, chooser)),
            'Original award and chooser sources differ')
    for phase, index, point, stage in (('award', 4121, [512, 658], award),
                                        ('actual_chooser', 4122, [153, 312], chooser)):
        entry = audit['original_inputs'][phase]
        require((entry['action_index'], entry['point'], entry['before_frame']['name'],
                 entry['before_frame']['sha256']) ==
                (index, point, f'action-{index}-before.png', stage['source']['frame_sha256']),
                'Original research input differs')
    require([(p['label'], p['bounds']) for p in award['paint']] == [
        ('OUR RESEARCHERS HAVE MADE A BREAKTHROUGH!', [321, 104, 701, 116]),
        ('SUPER TENSILE SOLIDS', [355, 136, 670, 175]), ('HABITATION DOME', [256, 372, 354, 385]),
        ('THE SPACE ELEVATOR', [256, 389, 373, 403]), ('PULSE 8 ARMOR (8)', [256, 474, 362, 488]),
        ('MATTER EDITATION', [517, 372, 612, 385]), ('OK', [252, 649, 772, 669])],
        'Original research award paint differs')
    require([(p['label'], p['bounds'], p['visually_focused']) for p in chooser['paint'] if 'visually_focused' in p]
            == [('FRICTIONLESS SURFACES', [40, 206, 271, 587], True),
                ('SECRETS OF THE HUMAN BRAIN', [275, 206, 508, 587], False),
                ('PLANETARY ECONOMICS', [512, 206, 745, 587], False),
                ('FIELD MODULATION', [749, 206, 982, 587], False)]
            and [p for p in chooser['paint'] if p['id'].startswith('offer-title-1-')]
                == [row('offer-title-1-0', 'SECRETS OF THE HUMAN', [298, 216, 477, 231]),
                    row('offer-title-1-1', 'BRAIN', [370, 240, 410, 255])],
            'Original research chooser paint differs')


SOCIETY_QUEUES = (((131, 6492), (-65, 6543), (-66, 6543)),
                  ((-66, 6543), (-66, 6594), (-67, 6594)),
                  ((-67, 6594), (-67, 6648), (131, 6648)))
LIFE_STAGES = ('MY3169', RECESSION, 'MY3170', 'MY3171')
FOREIGN_SAVE = {'name': 'OAK010.SAV', 'bytes': 296696,
                'sha256': 'a4b993106496d65bb477295844569eaaf6024ab55bd988cef2d4788fc986c859'}


def project_notice(identity, event, index, stages, files, sealed, journal):
    stage = stages[identity]
    match_boundary(files, identity, stage, event['world'], event['frame'])
    before = source_ref(files, event['exact_original_clicked_frame'])
    require(normalize_action(event['actual_click']) == journal[index]
            and event['original_OK_bounds'] == NOTICE_OK, 'Original event input differs')
    sealed(before['name'], binary=True)
    stage['paint'] = [measured(f'headline-{i}', line) | {
        key: line[key] for key in ('original_visually_transcribed',) if key in line
    } for i, line in enumerate(event['glyphs'])] + [row('ok', 'OK', NOTICE_OK)]
    stage['source'].update(original_events_audit_sha256=EVENTS_SHA, ack_before_frame_sha256=before['sha256'])
    return {'stage': identity, 'world': event['world'], 'frame': event['frame'],
            'acknowledgement': {'index': index, 'point': journal[index]['point'], 'before_frame': before}}


def project_events(audit, stages, worlds, files, sealed, journal):
    require(audit['viewport']['size'] == COORDINATES['viewport_size'], 'Original events viewport differs')
    society = []
    for year, identity, index, entry in zip(range(3167, 3170), SOCIETY, (4087, 4096, 4105), audit['society_grid'], strict=True):
        reading = project_notice(identity, entry['painted_event'], index, stages, files, sealed, journal)
        phases = [f'MY{year-1}', identity, f'MY{year}']
        for key, checkpoint in zip(phases, entry['prior_pending_and_settled'], strict=True):
            match_boundary(files, key, stages[key], checkpoint)
        stages[identity]['original_builders'] = builder(worlds[stages[identity]['world']], 'Society Grid', [17, 13])
        society.append(reading | {'stages': phases, 'original_checkpoints': entry['prior_pending_and_settled'],
                                  'native_queues': entry['native_queues']})

    life = audit['hercules']
    onset = source_ref(files, life['actual_onset_record'])
    require((onset['name'], onset['sha256']) == (ONSET, ONSET_SHA), 'Original perihelion onset source differs')
    onset_rows = sealed(ONSET)['native_life']['native_stages']
    require(onset_rows[1]['native_turn'] == 1050, 'Original perihelion onset clock differs')
    recession = project_notice(RECESSION, life['recession_notice'], 4116, stages, files, sealed, journal)
    for identity, entry in zip(LIFE_STAGES, life['actor_native_samples'], strict=True):
        match_boundary(files, identity, stages[identity], entry['world'])
    recession.update(actual_onset_record=onset, onset_native_turn=onset_rows[1]['native_turn'],
                     elapsed_native_clocks=life['elapsed_native_clocks'], actor_native_samples=life['actor_native_samples'])

    space = audit['space_elevator']
    elevator = project_notice(ELEVATOR, space['authorization'], 4126, stages, files, sealed, journal)
    readings = []
    for identity, ref, observation in zip((ELEVATOR, FINAL), space['native_sources'], space['observed'], strict=True):
        stage = stages[identity]
        source_ref(files, ref)
        require(ref['name'] == identity + '.space-elevator-project.private.json'
                and sealed(ref['name']) == observation
                and (observation['source'], observation['source_sha256'], observation['frame_sha256'], observation['session_sha256'])
                    == (identity + '.private.json', stage['source']['checkpoint_sha256'],
                        stage['source']['frame_sha256'], SESSION_SHA), 'Original Space Elevator source differs')
        stage['source']['space_elevator_project_sha256'] = ref['sha256']
        stage['named_project_readback'] = elevator_readback(worlds[stage['world']])
        readings.append({'stage': identity, 'native_source': ref, **{k: observation[k] for k in (
            'status', 'native_turn', 'original_view_modal', 'source_sha256', 'frame_sha256')}})
    elevator['native_readbacks'] = readings

    discipline = project_notice(DISCIPLINE, audit['discipline_tubes'], 4064, stages, files, sealed, journal)
    stage = stages[DISCIPLINE]
    stage['original_builders'] = builder(worlds[stage['world']], 'Discipline Tubes', [9, 1])
    stages_at_site = ('MY3163', DISCIPLINE, 'MY3164')
    discipline['native_queue_samples'] = [
        {'stage': key, 'checkpoint_sha256': stages[key]['source']['checkpoint_sha256'],
         'queue': next(q for q in worlds[stages[key]['world']]['queues'] if q['base_slot'] == 32)}
        for key in stages_at_site]
    result = {'source_sha256': EVENTS_SHA, 'society_grid': society, 'hercules': recession,
              'space_elevator': elevator, 'discipline_tubes': discipline}
    validate_events(result, stages, worlds)
    return result


def builder(world, name, tile):
    return {'current_original_cities': [{'city_name': name, 'city': native_city(world['native'], 2, tile)}]}


def elevator_readback(world):
    return {'original_catalogue_id': 97, 'original_catalogue_label': 'The Space Elevator', 'installed_at': None,
            'all_queued_sites': [c for c in world['native']['bases'] if c['project_id'] == -97]}


def validate_notice(reading, identity, index, stages, paint):
    stage = stages[identity]
    ack = reading['acknowledgement']
    require(reading['stage'] == identity and reading['world']['name'] == identity + '.private.json'
            and reading['world']['sha256'] == stage['source']['checkpoint_sha256']
            and reading['frame']['name'] == frame_name(identity)
            and reading['frame']['sha256'] == stage['source']['frame_sha256']
            and stage['source']['original_events_audit_sha256'] == EVENTS_SHA
            and (ack['index'], ack['point'], ack['before_frame']['name']) == (index, [511, 432], f'action-{index}-before.png')
            and ack['before_frame']['sha256'] == stage['source']['ack_before_frame_sha256'] == reading['frame']['sha256']
            and [(p['label'], p['bounds']) for p in stage['paint']] == [*paint, ('OK', NOTICE_OK)],
            'Original named event paint, world or input differs')


def validate_events(audit, stages, worlds):
    require(audit['source_sha256'] == EVENTS_SHA, 'Original combined events audit differs')
    for year, identity, index, entry, queues, (label, right) in zip(
        range(3167, 3170), SOCIETY, (4087, 4096, 4105), audit['society_grid'], SOCIETY_QUEUES,
        (('SKY HYDROPONICS LAB', 723), ('NESSUS MINING STATION', 728), ('ORBITAL POWER TRANSMITTER', 748)), strict=True,
    ):
        validate_notice(entry, identity, index, stages, [(f'SOCIETY GRID (HIVE) BUILDS {label}.', [389, 293, right, 308])])
        require(entry['stages'] == [f'MY{year-1}', identity, f'MY{year}']
                and stages[identity]['original_builders'] == builder(worlds[stages[identity]['world']], 'Society Grid', [17, 13]),
                'Original Society Grid source chronology differs')
        for key, ref, queue, (project, stock) in zip(
            entry['stages'], entry['original_checkpoints'], entry['native_queues'], queues, strict=True,
        ):
            stage = stages[key]
            require(ref['name'] == source_stem(key) + '.private.json' and ref['sha256'] == stage['source']['checkpoint_sha256']
                    and queue in worlds[stage['world']]['queues']
                    and tuple(queue[k] for k in ('owner', 'base_slot', 'tile', 'project', 'minerals'))
                        == (2, 26, [17, 13], project, stock), 'Original Society Grid queue differs')

    life = audit['hercules']
    validate_notice(life, RECESSION, 4116, stages, [
        ('HERCULES HAS RECEDED FROM PERIHELION. NATIVE LIFE ACTIVITY SHOULD', [389, 293, 832, 308]),
        ('RETURN TO NORMAL LEVELS.', [389, 313, 546, 325])])
    require((life['actual_onset_record']['name'], life['actual_onset_record']['sha256']) == (ONSET, ONSET_SHA)
            and life['onset_native_turn'] == 1050
            and stages[RECESSION]['native']['turn'] - life['onset_native_turn'] == life['elapsed_native_clocks'] == 20,
            'Original perihelion interval differs')
    for identity, sample, count in zip(LIFE_STAGES, life['actor_native_samples'], (2, 4, 3, 2), strict=True):
        stage = stages[identity]
        units = worlds[stage['world']]['native']['units']
        actors = [u for u in units if u['owner'] == 0]
        require(sample['world']['name'] == source_stem(identity) + '.private.json'
                and sample['world']['sha256'] == stage['source']['checkpoint_sha256']
                and sample['native_turn'] == stage['native']['turn']
                and sample['neutral_actors'] == actors and len(actors) == count,
                'Original perihelion neutral actor sample differs')

    elevator = audit['space_elevator']
    validate_notice(elevator, ELEVATOR, 4126, stages, [
        ('CHAIRMAN YANG OF THE HIVE HAS AUTHORIZED A SECRET PROJECT,', [389, 293, 794, 308]),
        ('CODENAMED "THE SPACE ELEVATOR”.', [389, 313, 625, 328])])
    for identity, entry, (turn, modal) in zip((ELEVATOR, FINAL), elevator['native_readbacks'], ((1070, 1), (1071, 0)), strict=True):
        stage = stages[identity]
        world = worlds[stage['world']]
        status = entry['status']
        queue = status['actual_queue']
        require(entry['stage'] == identity and entry['native_source']['name'] == identity + '.space-elevator-project.private.json'
                and entry['native_source']['sha256'] == stage['source']['space_elevator_project_sha256']
                and entry['source_sha256'] == stage['source']['checkpoint_sha256'] and entry['frame_sha256'] == stage['source']['frame_sha256']
                and entry['native_turn'] == stage['native']['turn'] == turn
                and entry['original_view_modal'] == stage['native']['modal'] == modal
                and tuple(status[k] for k in ('project_catalogue_id', 'actual_catalogue_label', 'project_location_slot', 'named_queue_site'))
                    == (97, 'The Space Elevator', -1, 'U.N. Headquarters')
                and status['actual_original_city'] == native_city(world['native'], 2, [14, 60])
                and tuple(queue[k] for k in ('owner', 'base_slot', 'tile', 'project', 'minerals'))
                    == (2, 3, [14, 60], -97, 4946) and queue in world['queues']
                and stage['named_project_readback'] == elevator_readback(world),
                'Original Space Elevator project readback differs')

    discipline = audit['discipline_tubes']
    validate_notice(discipline, DISCIPLINE, 4064, stages, [
        ('DISCIPLINE TUBES (HIVE} BUILDS GEOSYNCHRONOUS SURVEY POD.', [389, 293, 806, 308])])
    require(stages[DISCIPLINE]['original_builders'] == builder(worlds[stages[DISCIPLINE]['world']], 'Discipline Tubes', [9, 1])
            and stages[DISCIPLINE]['paint'][0]['original_visually_transcribed']
                == 'DISCIPLINE TUBES (HIVE) BUILDS GEOSYNCHRONOUS SURVEY POD.', 'Original Discipline Tubes site differs')
    for key, entry, (project, stock) in zip(
        ('MY3163', DISCIPLINE, 'MY3164'), discipline['native_queue_samples'], ((-41, 158), (-41, 5), (-30, 19)), strict=True,
    ):
        stage = stages[key]
        queue = entry['queue']
        require(entry['stage'] == key and entry['checkpoint_sha256'] == stage['source']['checkpoint_sha256']
                and tuple(queue[k] for k in ('owner', 'base_slot', 'tile', 'project', 'minerals'))
                    == (2, 32, [9, 1], project, stock) and queue in worlds[stage['world']]['queues'],
                'Original Discipline Tubes queue differs')


def project_cadence(before, receipt, files):
    inventory = before['original_preexisting_saves']
    scheduled = {'TRACE.SAV', *(f'TRACE{turn:03}.SAV' for turn in range(10, 1070, 10))}
    require(scheduled <= inventory.keys() and set(inventory) - scheduled == {'BR636.SAV', 'BR641.SAV', 'BR644.SAV', 'OAK010.SAV'}
            and inventory['OAK010.SAV'] == {key: FOREIGN_SAVE[key] for key in ('bytes', 'sha256')}
            and 'OAK010.SAV' not in files and 'TRACE1070.SAV' not in inventory
            and inventory['TRACE1060.SAV'] == files['TRACE1060.SAV'], 'Original cadence inventory differs')
    result = {'source_sha256': SAVE_BEFORE_SHA, 'receipt_sha256': SAVE_HASHES[1070],
              'observed_preexisting_count': len(inventory), 'scheduled_primary_entries_through_confirmation': len(scheduled) + 1,
              'native_save_cadence': {'first_completed_turn': 0, 'last_completed_turn': 1070, 'step': 10},
              'previous_files_byte_exact': receipt['all_preexisting_native_saves_byte_exact'],
              'foreign_member': FOREIGN_SAVE, 'foreign_member_scope': 'separate player fork', 'foreign_member_in_seal': False}
    validate_cadence(result)
    return result


def validate_cadence(audit):
    require(audit == {'source_sha256': SAVE_BEFORE_SHA, 'receipt_sha256': SAVE_HASHES[1070],
                      'observed_preexisting_count': 111, 'scheduled_primary_entries_through_confirmation': 108,
                      'native_save_cadence': {'first_completed_turn': 0, 'last_completed_turn': 1070, 'step': 10},
                      'previous_files_byte_exact': True, 'foreign_member': FOREIGN_SAVE,
                      'foreign_member_scope': 'separate player fork', 'foreign_member_in_seal': False},
            'Original primary cadence or external-member scope differs')


if __name__ == '__main__':
    main()
