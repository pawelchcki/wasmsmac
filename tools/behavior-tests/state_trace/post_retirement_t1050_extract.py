"""Project and validate the owner-sealed original Crossfire T1040–T1050 continuation."""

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

MANIFEST_SHA = 'f5a5095584917d6a2b6ff59a80a83943db98f5c59b8d0691fee0039216027ca8'
FOLLOW_ON_SHA = 'd245915fa82bd0219cc59837a9ca0d06aecab4f98b117bdcdb84123f8af1d292'
TAR_SHA = '26c5121b8bb61b7ec12296bd57d4e881291baa658a083461da0f42e3a63cd364'
MARKET_AUDIT = 'campaign-my3151-hive-market-original-t1050-audit.private.json'
MARKET_AUDIT_SHA = 'b1016ee63c172cd882fe15c27b91a1d6bffaa02d17e448ea067cfb7b3ef94646'
SAVE_NAMED = 'campaign-my3151-original-four-digit-save-named.private.json'
SAVE_NAMED_SHA = '0ecc7211d8e40ca7a869053ea27a3dfaf69d7b04f20fccd18d5f33a2c2ef299d'
SAVE_BEFORE = 'campaign-my3151-original-four-digit-save-before.private.json'
SAVE_BEFORE_SHA = '803ba0dc9bf5b3fa4a736fe569c1f561ba78631761f9e10200d489a72e46626e'
SAVE_HANDOFF = 'campaign-my3141-original-t1050-save-handoff.private.json'
SAVE_HANDOFF_SHA = 'fbd85f2d5be3de7da2730f0519756f582d0b49e02fe971070e914dfe6bf0dd3c'
NAMED = {'campaign-my3141-t1040-verified-map': (1041, 0, 40, 1310),
 'campaign-my3142-capital-riot-proceed-offer-t1050': (1042, 1, 40, 1311),
 'campaign-my3142-capital-riot-proceed-selected-t1050': (1042, 1, 40, 1311),
 'campaign-my3142-hive-market-initiative-notice-t1050': (1041, 1, 40, 1311),
 'campaign-my3143-capital-riot-proceed-offer-t1050': (1043, 1, 40, 1313),
 'campaign-my3143-capital-riot-proceed-selected-t1050': (1043, 1, 40, 1313),
 'campaign-my3143-hive-market-initiative-notice-t1050': (1042, 1, 40, 1313),
 'campaign-my3144-capital-riot-proceed-offer-t1050': (1044, 1, 40, 1316),
 'campaign-my3144-capital-riot-proceed-selected-t1050': (1044, 1, 40, 1316),
 'campaign-my3144-hive-market-initiative-notice-t1050': (1043, 1, 40, 1316),
 'campaign-my3145-capital-riot-proceed-offer-t1050': (1045, 1, 40, 1319),
 'campaign-my3145-capital-riot-proceed-selected-t1050': (1045, 1, 40, 1319),
 'campaign-my3145-hive-market-initiative-notice-t1050': (1044, 1, 40, 1319),
 'campaign-my3146-capital-riot-proceed-offer-t1050': (1046, 1, 40, 1324),
 'campaign-my3146-capital-riot-proceed-selected-t1050': (1046, 1, 40, 1324),
 'campaign-my3146-hive-market-initiative-notice-t1050': (1045, 1, 40, 1325),
 'campaign-my3146-original-post-unified-field-theory-research-route-t1050': (1046, 1, 40, 1324),
 'campaign-my3146-original-super-tensile-solids-selected-t1050': (1046, 0, 40, 1324),
 'campaign-my3146-original-unified-field-theory-award-t1050': (1046, 1, 40, 1324),
 'campaign-my3147-capital-riot-proceed-offer-t1050': (1047, 1, 40, 1334),
 'campaign-my3147-capital-riot-proceed-selected-t1050': (1047, 1, 40, 1334),
 'campaign-my3147-hive-market-initiative-notice-t1050': (1046, 1, 40, 1334),
 'campaign-my3147-original-hive-theory-of-everything-authorization-t1050': (1046, 1, 40, 1328),
 'campaign-my3148-capital-riot-proceed-offer-t1050': (1048, 1, 40, 1341),
 'campaign-my3148-capital-riot-proceed-selected-t1050': (1048, 1, 40, 1341),
 'campaign-my3148-hive-market-initiative-notice-t1050': (1047, 1, 40, 1341),
 'campaign-my3148-original-hive-theory-of-everything-completion-t1050': (1047, 1, 40, 1336),
 'campaign-my3148-original-hive-theory-of-everything-first-settled-t1050': (1048, 0, 40, 1341),
 'campaign-my3149-capital-riot-proceed-offer-t1050': (1049, 1, 40, 1350),
 'campaign-my3149-capital-riot-proceed-selected-t1050': (1049, 1, 40, 1350),
 'campaign-my3149-hive-market-initiative-notice-t1050': (1048, 1, 40, 1350),
 'campaign-my3150-capital-riot-proceed-offer-t1050': (1050, 1, 40, 1357),
 'campaign-my3150-capital-riot-proceed-selected-t1050': (1050, 1, 40, 1357),
 'campaign-my3150-hive-market-initiative-notice-t1050': (1049, 1, 40, 1358),
 'campaign-my3150-original-hercules-perihelion-notice-t1050': (1050, 1, 40, 1360),
 'campaign-my3151-capital-riot-proceed-offer-t1050': (1051, 1, 40, 1365),
 'campaign-my3151-capital-riot-proceed-selected-t1050': (1051, 1, 40, 1365),
 'campaign-my3151-hive-market-initiative-notice-t1050': (1050, 1, 40, 1365),
 'campaign-my3151-t1050-verified-map': (1051, 0, 40, 1365),
 'save-1050-confirmed': (1051, 0, 40, 1365),
 'save-1050-named': (1051, 1, 40, 1365)}
SETTLED_COUNTS = ((40, 1310),
 (40, 1311),
 (40, 1313),
 (40, 1316),
 (40, 1319),
 (40, 1324),
 (40, 1334),
 (40, 1341),
 (40, 1350),
 (40, 1357),
 (40, 1365))
INPUTS = [{'index': 3892, 'action': 'click', 'point': [437, 512], 'native_year': 3141},
 {'index': 3893, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3141},
 {'index': 3895, 'action': 'click', 'point': [511, 432], 'native_year': 3142},
 {'index': 3897, 'action': 'click', 'point': [511, 452], 'native_year': 3142},
 {'index': 3898, 'action': 'click', 'point': [675, 482], 'native_year': 3142},
 {'index': 3900, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3142},
 {'index': 3902, 'action': 'click', 'point': [511, 432], 'native_year': 3143},
 {'index': 3904, 'action': 'click', 'point': [511, 452], 'native_year': 3143},
 {'index': 3905, 'action': 'click', 'point': [675, 482], 'native_year': 3143},
 {'index': 3907, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3143},
 {'index': 3909, 'action': 'click', 'point': [511, 432], 'native_year': 3144},
 {'index': 3911, 'action': 'click', 'point': [511, 452], 'native_year': 3144},
 {'index': 3912, 'action': 'click', 'point': [675, 482], 'native_year': 3144},
 {'index': 3914, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3144},
 {'index': 3916, 'action': 'click', 'point': [511, 432], 'native_year': 3145},
 {'index': 3918, 'action': 'click', 'point': [511, 452], 'native_year': 3145},
 {'index': 3919, 'action': 'click', 'point': [675, 482], 'native_year': 3145},
 {'index': 3921, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3145},
 {'index': 3923, 'action': 'click', 'point': [511, 432], 'native_year': 3146},
 {'index': 3925, 'action': 'click', 'point': [511, 452], 'native_year': 3146},
 {'index': 3926, 'action': 'click', 'point': [675, 482], 'native_year': 3146},
 {'index': 3928, 'action': 'click', 'point': [512, 658], 'native_year': 3146},
 {'index': 3929, 'action': 'click', 'point': [390, 307], 'native_year': 3146},
 {'index': 3931, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3146},
 {'index': 3933, 'action': 'click', 'point': [511, 432], 'native_year': 3146},
 {'index': 3935, 'action': 'click', 'point': [511, 432], 'native_year': 3147},
 {'index': 3937, 'action': 'click', 'point': [511, 452], 'native_year': 3147},
 {'index': 3938, 'action': 'click', 'point': [675, 482], 'native_year': 3147},
 {'index': 3940, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3147},
 {'index': 3942, 'action': 'click', 'point': [511, 492], 'native_year': 3147},
 {'index': 3944, 'action': 'click', 'point': [511, 432], 'native_year': 3148},
 {'index': 3946, 'action': 'click', 'point': [511, 452], 'native_year': 3148},
 {'index': 3947, 'action': 'click', 'point': [675, 482], 'native_year': 3148},
 {'index': 3949, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3148},
 {'index': 3951, 'action': 'click', 'point': [511, 432], 'native_year': 3149},
 {'index': 3953, 'action': 'click', 'point': [511, 452], 'native_year': 3149},
 {'index': 3954, 'action': 'click', 'point': [675, 482], 'native_year': 3149},
 {'index': 3956, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3149},
 {'index': 3958, 'action': 'click', 'point': [511, 432], 'native_year': 3150},
 {'index': 3960, 'action': 'click', 'point': [511, 432], 'native_year': 3150},
 {'index': 3962, 'action': 'click', 'point': [511, 452], 'native_year': 3150},
 {'index': 3963, 'action': 'click', 'point': [675, 482], 'native_year': 3150},
 {'index': 3965, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3150},
 {'index': 3967, 'action': 'click', 'point': [511, 432], 'native_year': 3151},
 {'index': 3969, 'action': 'click', 'point': [511, 452], 'native_year': 3151},
 {'index': 3970, 'action': 'click', 'point': [675, 482], 'native_year': 3151}]
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': CAMPAIGN_PROVENANCE['viewport']}
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
SAVES = ((1040, 1041, 3141, 296124, '917a09b78c991c684d6f918a42f592dab1b03329a319599bbd222e568cc9d976'),
 (1050, 1051, 3151, 298984, '28ad40fccdae03d4a862e4751daed24c2eb6dd202d556b827f0e433a04420b44'))
SAVE_HASHES = {1040: '42026b73a9378b379ab3708c16c7a3cfe11ededdbf2e8634ea862ea1f4deb872',
 1050: '99e43cc69569b886c8d56709bfc344f3d70d949232e67231274d901c46f2f93b'}
TERMINAL_HASH = '5f74be36efb05b6e5d1af7884f4e3841897c77a9fccccc6813296aa3fd5500c0'
LABELS = {'20': 'Unified Field Theory', '31': 'Super Tensile Solids', '88': 'Transcendent Thought'}
LABS = (((20, 209), (88, 8667)),
 ((20, 220), (88, 8128)),
 ((20, 231), (88, 7781)),
 ((20, 242), (88, 7455)),
 ((20, 253), (88, 7111)),
 ((31, 6), (88, 6733)),
 ((31, 17), (88, 6072)),
 ((31, 28), (88, 5827)),
 ((31, 39), (88, 5644)),
 ((31, 50), (88, 5304)),
 ((31, 61), (88, 5111)))
MARKET_ACKS = (3895, 3902, 3909, 3916, 3923, 3935, 3944, 3951, 3958, 3967)
MARKET_TREASURIES = (70343, 73221, 76092, 78901, 81844, 84608, 87470, 90475, 93405, 96313)
MARKET_SETTLED_VALUES = ((1060, 1000, 67589),
 (1061, 1033, 70343),
 (1062, 1033, 73291),
 (1063, 1033, 76092),
 (1064, 1033, 78901),
 (1065, 1033, 81914),
 (1066, 1033, 84608),
 (1067, 1033, 87470),
 (1068, 1033, 90475),
 (1069, 1033, 93405),
 (1070, 1033, 96313))
START = 'campaign-my3141-t1040-verified-map'
FINAL = 'campaign-my3151-t1050-verified-map'
NAMED_SAVE_STAGE = 'save-1050-named'
CONFIRMED_SAVE_STAGE = 'save-1050-confirmed'
PRIOR_PATH = Path(__file__).with_name('post-retirement-campaign-observations') / 'citizen-gaian-my3141.json'
PRIOR_ARCHIVE_SHA = '2eefe890f7dbce0ca44d3cdd47465150e8978540453e90fdd480d61086e92d61'
PRIOR_NAMED = 'save-1040-named'
PRIOR_FRAME_SHA = '897152ed20d1740b15dd17af8572f2fa8d408e87f459ccdd1e20153946f26497'
PRIOR_NAMED_PROOF = {'name': 'campaign-my3141-original-four-digit-save-named.private.json',
 'sha256': '1176fde36bf8f69b8f4c7e06f5863754402bd4137ff25a964307afa74c4b10c2'}
CURRENT_FRAME_SHA = 'b79dfabb1676067429f6e503c6708381737379b770d1ecd0621b9d737dabbeb6'
MARKETS = tuple(f'campaign-my{year}-hive-market-initiative-notice-t1050' for year in range(3142, 3152))
SETTLED_MARKETS = (START, *(f'MY{y}' for y in range(3142, 3152)))
MARKET_READS = (*SETTLED_MARKETS, *MARKETS, FINAL)
NOTICE_OK = [182, 422, 840, 442]
SCIENCE = 'campaign-my3146-original-unified-field-theory-and-super-tensile-solids-t1050-audit.private.json'
SCIENCE_SHA = 'd161149d89fd6c749cff76550cb710af3d11a304caef37871b3f9e12af1f4f52'
THEORY = 'campaign-my3151-original-hive-theory-of-everything-t1050-audit.private.json'
THEORY_SHA = '6a875d73227a6cbb2eb0999c7bbb26690af77d83b4d3c42494415db5a38b80b7'
STAKE_HERCULES = 'campaign-my3151-original-market-stake-and-hercules-t1050-audit.private.json'
STAKE_HERCULES_SHA = 'e81f43c082961a5e9615feeb0ef134f3362f1bec5e379d3cdb28effcfc2c1256'
CADENCE = 'campaign-my3151-original-external-save-member-and-cadence-t1050.private.json'
CADENCE_SHA = 'a224552e5d8ab771622a045e1112699e850fe90a745017a36fc3c858f356d5b7'
SCIENCE_STAGES = {'before': 'MY3145',
 'award': 'campaign-my3146-original-unified-field-theory-award-t1050',
 'actual_chooser': 'campaign-my3146-original-post-unified-field-theory-research-route-t1050',
 'selected': 'campaign-my3146-original-super-tensile-solids-selected-t1050',
 'settled': 'MY3146',
 'following_settled': 'MY3147'}

AUTH = 'campaign-my3147-original-hive-theory-of-everything-authorization-t1050'
COMPLETE = 'campaign-my3148-original-hive-theory-of-everything-completion-t1050'
FIRST_PROJECT = 'campaign-my3148-original-hive-theory-of-everything-first-settled-t1050'
HERCULES = 'campaign-my3150-original-hercules-perihelion-notice-t1050'
LINKS = (*zip(MARKET_ACKS, MARKETS, ('ok',) * 10, strict=True),
         (3928, SCIENCE_STAGES['award'], 'ok'), (3929, SCIENCE_STAGES['actual_chooser'], 'offer-1'),
         (3933, AUTH, 'ok'), (3942, COMPLETE, 'ok'), (3960, HERCULES, 'ok'))
ORDER = ('MY3141', START, *(key for year in range(3142, 3152) for key in (
    *((AUTH,) if year == 3147 else (COMPLETE,) if year == 3148 else ()),
    MARKETS[year - 3142],
    *((HERCULES,) if year == 3150 else ()),
    f'campaign-my{year}-capital-riot-proceed-offer-t1050',
    f'campaign-my{year}-capital-riot-proceed-selected-t1050',
    *((SCIENCE_STAGES[k] for k in ('award', 'actual_chooser', 'selected')) if year == 3146 else ()),
    *((FIRST_PROJECT,) if year == 3148 else ()),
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
            'Expected an owner-only T1050 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']
    require(isinstance(files, dict) and len(files) == 188
            and all(name not in ('', '.', '..') and Path(name).name == name and isinstance(entry, dict)
                    and type(entry.get('bytes')) is int and entry['bytes'] > 0
                    and isinstance(entry.get('sha256'), str) and SHA256.fullmatch(entry['sha256'])
                    for name, entry in files.items()), 'Invalid T1050 sealed source inventory')

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        path = root / name
        require(path.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(path, entry['sha256'], binary=binary)

    proof_name = 'post-retirement-follow-on-1050.private.json'
    require(files[proof_name]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T1050 follow-on receipt')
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
    require(stages.keys() == {f'MY{y}' for y in range(3141, 3152)}, 'Unexpected T1050 settlement range')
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


    stake, hercules = project_stake_hercules(pinned(STAKE_HERCULES, STAKE_HERCULES_SHA),
                                             market, stages, worlds, raw, files, sealed, journal)
    result = {
        'market': {'source_sha256': MARKET_AUDIT_SHA, 'settled_stages': list(SETTLED_MARKETS)},
        'science': project_science(pinned(SCIENCE, SCIENCE_SHA), stages, worlds, files, sealed, journal),
        'theory_of_everything': project_theory(pinned(THEORY, THEORY_SHA), stages, worlds, files, sealed, journal),
        'stake': stake, 'hercules': hercules,
        'save_cadence': project_cadence(pinned(CADENCE, CADENCE_SHA), files, sealed),
    }
    for year in range(3142, 3152):
        for suffix in ('offer', 'selected'):
            identity = f'campaign-my{year}-capital-riot-proceed-{suffix}-t1050'
            stages[identity]['city_witness'] = {'base': native_city(raw[identity]['native'], 1, [0, 38])}

    current = stages['MY3151']
    data = witness('MY3151', 'dust-cloud', stem='my3151')
    require(data['checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and (data['native_turn'], data['year']) == (1051, 3151), 'Original intake source differs')
    current['intake_witness'] = dust_fields(data)
    data = witness('MY3151', 'living-refinery-and-aerospace', stem='my3151', frame_key='source_frame_sha256')
    require(data['source_checkpoint'] == 'my3151.private.json' and data['source_frame'] == 'my3151-map.png'
            and data['source_checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and data['source_original_session_sha256'] == SESSION_SHA
            and (data['native_turn'], data['actual_year']) == (1051, 3151), 'Original final queue source differs')
    current['project_readback'] = {key: data[key] for key in (
        'original_catalogue_labels', 'project_id', 'project_location_slot', 'city_queues_and_names')}
    research_name = 'research-observed-my3141-my3151.private.json'
    research = sealed(research_name)
    require((research['first_year'], research['last_year']) == (3141, 3151)
            and research['executable_sha256'] == executable and research['definitions_name_by_observed_id'] == LABELS
            and [p['year'] for p in research['points']] == list(range(3141, 3152)), 'Original annual research differs')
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
        if turn == 1040:
            stages[START]['paint_witnesses'] = [seam_frame(prior_archive, receipt, stages[START], journal[3892])]
            result['seam_input'] = seam_input()
        if turn == 1050:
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
    """Check normalized T1050 evidence without opening owner-private inputs."""
    require(doc.keys() == {'version', 'mode', 'coordinates', 'provenance', 'route', 'worlds', 'original_inputs',
                           'input_control_links', 'save_receipts', 'audit', 'research_source'}
            and doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['coordinates'] == COORDINATES and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA,
                'owner_reported_tar_sha256': TAR_SHA}, 'T1050 scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(s['id'] for s in route) == ORDER and {s['world'] for s in route} == worlds.keys(),
            'Unexpected T1050 route or world inventory')
    stages = {s['id']: s for s in route}
    require(doc['original_inputs'] == INPUTS
            and doc['input_control_links'] == action_links(stages, doc['original_inputs'])
            and doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) | {'receipt_sha256': SAVE_HASHES[values[0]]}
                                        for values in SAVES],
            'T1050 input, measured control or save receipts differ')
    previous = None
    for stage in route:
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        settled = identity.startswith('MY')
        turn, modal, cities, count = ((int(identity[2:]) - 2100, 0, *SETTLED_COUNTS[int(identity[2:]) - 3141])
                              if settled else NAMED[identity])
        display_year = source_label_year(identity)
        require(stage['source_label_year'] == display_year and stage['year'] == 2100 + turn and native['turn'] == turn
                and stage['native'] == {'turn': turn, 'modal': modal, 'base_count': cities, 'unit_count': count}
                and (len(native['bases']), len(native['units'])) == (cities, count)
                and [p['id'] for p in native['players'] if p['alive']] == [1, 2]
                and {'checkpoint_sha256', 'frame_sha256'} <= source.keys()
                and all(key.endswith('_sha256') and SHA256.fullmatch(value) for key, value in source.items())
                and (not settled or source.get('paint_source_sha256') == FOLLOW_ON_SHA),
                f'Invalid T1050 stage, native clock or source at {identity}')
        validate_workers(native)
        paint = stage['paint']
        require(len({p['id'] for p in paint}) == len(paint), 'Duplicate measured T1050 element')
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
    require(audits.keys() == {'market', 'science', 'theory_of_everything', 'stake', 'hercules',
                              'save_cadence', 'seam_input', 'save_game'}, 'Original T1050 audit inventory differs')
    validate_markets(stages, worlds, audits['market'])
    validate_science(audits['science'], stages, worlds)
    validate_theory(audits['theory_of_everything'], stages, worlds)
    validate_stake_hercules(audits['stake'], audits['hercules'], stages, worlds)
    validate_cadence(audits['save_cadence'])
    validate_seam(stages, audits['seam_input'], doc['original_inputs'])
    validate_save(stages, audits['save_game'], doc['original_inputs'])
    require(stages[FINAL]['source']['terminal_source_sha256'] == TERMINAL_HASH
            and stages[START]['world'] == stages['MY3141']['world']
            and stages[FINAL]['world'] == stages['MY3151']['world'], 'Original continuation seam differs')
    validate_intakes(stages['MY3151']['intake_witness'], worlds[stages[FINAL]['world']])
    project = stages['MY3151']['project_readback']
    require(project['project_id'] == 93
            and all(queue_fields(q) in worlds[stages[FINAL]['world']]['queues'] for q in project['city_queues_and_names']),
            'Original final queue and named project differ')
    research = doc['research_source']
    require(research.keys() == {'source_sha256', 'definition_labels'}
            and SHA256.fullmatch(research['source_sha256']) and research['definition_labels'] == LABELS,
            'Original annual research receipt differs')
    for offset, labs in enumerate(LABS):
        stage = stages[f'MY{3141 + offset}']
        gaia, hive = worlds[stage['world']]['native']['players'][:2]
        require(tuple((p['research_target'], p['research_accumulated']) for p in (gaia, hive)) == labs
                and {owner: changes['acquired'] for owner, changes in stage['research_changes'].items()}
                    == {str(o): [20] if o == 1 and offset == 5 else [] for o in range(1, 8)},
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
    for key, year, treasury in zip(MARKETS, range(3161, 3171), MARKET_TREASURIES, strict=True):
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
    for key in ('MY3151', FINAL):
        readback = stages[key]['market_witness']
        require(readback['faction_energy']['player:2'] == 96313
                and readback['faction_market_native_fields']['player:2'] == {'deadline_turn': 1070, 'stake': 1033},
                'Original terminal Market readback differs')


def scoped_actions(original_actions):
    wanted = {row['index'] for row in INPUTS}
    actions = [normalize_action(entry) for entry in original_actions if entry['index'] in wanted]
    require(actions == INPUTS, 'Original scoped input journal differs')
    return actions

def source_label_year(identity):
    if identity in (NAMED_SAVE_STAGE, CONFIRMED_SAVE_STAGE):
        return 3151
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
    require((before['native_turn'], before['completed'], before['source']) == (1051, 1050, 'my3151.private.json')
            and len(inventory) == before['original_preexisting_count'] == receipt['number_of_preexisting_native_saves'] == 109
            and all(type(v['bytes']) is int and v['bytes'] > 0 and SHA256.fullmatch(v['sha256'])
                    for v in inventory.values())
            and before['directory_collision_absent'] is True and named['name_available_in_both_dirs'] is True
            and receipt['all_preexisting_native_saves_byte_exact'] is True
            and named['name'] == receipt['original_rendered_exact_filename'] == 'TRACE1050.SAV'
            and named['name'] in before['proposed_unique_names']
            and named['name'] not in {k.upper() for k in inventory}
            and before['protected_existing_name'] == 'TRACE100.SAV'
            and inventory['TRACE100.SAV']['sha256'] == before['protected_existing_sha256']
            and named['field_bounds'] == receipt['filename_field_bounds'] == [362, 476, 662, 496]
            and named['rendered_filename']['text'] == 'TRACE1050.SAV'
            and named['rendered_filename']['bounds'] == receipt['painted_filename_ink_bounds'] == [366, 482, 459, 491]
            and named['rendered_filename']['observed_separate_caret'] == [462, 481, 463, 492]
            and named['viewport_controls'] == receipt['viewport_controls']
            and receipt['actual_original_confirm_action_index'] == 3973,
            'Original unique four-digit filename, control or inventory proof differs')

def read_save_geometry(stages, raw, receipt, files, sealed, pinned, actions, executable):
    before = pinned(SAVE_BEFORE, SAVE_BEFORE_SHA)
    named = pinned(SAVE_NAMED, SAVE_NAMED_SHA)
    handoff = pinned(SAVE_HANDOFF, SAVE_HANDOFF_SHA)
    save_refs(before, named, receipt)
    require((handoff['native_turn'], handoff['completed'], handoff['same_original_executable_sha256'])
            == (1041, 1040, executable)
            and handoff['exact_primary_world_sha256'] == stages['MY3141']['source']['checkpoint_sha256']
            and handoff['original_frame_sha256'] == files[SAVE_HANDOFF.removesuffix('.private.json') + '.png']['sha256'],
            'Original four-digit controller handoff differs')
    current = stages[NAMED_SAVE_STAGE]
    settled = stages['MY3151']
    confirmed = stages[CONFIRMED_SAVE_STAGE]
    require(receipt['original_named_proof'] == {'name': SAVE_NAMED, 'sha256': SAVE_NAMED_SHA}
            and named['original_before'] == receipt['original_before_inventory'] == {'name': SAVE_BEFORE, 'sha256': SAVE_BEFORE_SHA}
            and receipt['original_settled_checkpoint'] == {'name': 'my3151.private.json',
                                                           'sha256': settled['source']['checkpoint_sha256']}
            and receipt['original_confirmed_world'] == {'name': CONFIRMED_SAVE_STAGE + '.private.json',
                                                        'sha256': confirmed['source']['checkpoint_sha256']}
            and named['original_source_world'] == {'name': NAMED_SAVE_STAGE + '.private.json',
                                                   'sha256': current['source']['checkpoint_sha256']}
            and named['native_turn'] == 1051
            and named['frame'] == {'name': frame_name(NAMED_SAVE_STAGE), 'sha256': CURRENT_FRAME_SHA}
            and current['source']['frame_sha256'] == CURRENT_FRAME_SHA
            and raw[CONFIRMED_SAVE_STAGE] == raw[FINAL]
            and 3973 not in {entry['index'] for entry in actions}, 'Original named and confirmed save sources differ')
    for name, digest in (('save-1050-before.png', before['original_before_sha256']),
                         ('save-1050-opened.png', before['original_opened_sha256'])):
        require(files[name]['sha256'] == digest, 'Original Save Game pre-confirmation frame differs')
        sealed(name, binary=True)
    for key in ('prior_original_filename_glyph_source', 'prior_original_save_receipt',
                'original_digit_hash', 'original_digit_save_receipt'):
        ref = named['rendered_filename'][key]
        require(files[ref['name']]['sha256'] == ref['sha256'], 'Original earlier filename reference differs')
        sealed(ref['name'], binary=ref['name'].endswith('.png'))
    current['source']['save_named_proof_sha256'] = SAVE_NAMED_SHA
    return save_paint(named), {
        'named_stage': NAMED_SAVE_STAGE, 'confirmed_stage': CONFIRMED_SAVE_STAGE,
        'save_receipt_sha256': SAVE_HASHES[1050], 'named_proof_sha256': SAVE_NAMED_SHA,
        'inventory_sha256': SAVE_BEFORE_SHA, 'handoff_sha256': SAVE_HANDOFF_SHA,
        'preexisting_save_count': before['original_preexisting_count'],
        'preexisting_files_byte_exact_as_recorded': receipt['all_preexisting_native_saves_byte_exact'],
        'original_confirm_action_index': receipt['actual_original_confirm_action_index'],
    }

def validate_save(stages, audit, actions):
    require(audit == {
        'named_stage': NAMED_SAVE_STAGE, 'confirmed_stage': CONFIRMED_SAVE_STAGE,
        'save_receipt_sha256': SAVE_HASHES[1050], 'named_proof_sha256': SAVE_NAMED_SHA,
        'inventory_sha256': SAVE_BEFORE_SHA, 'handoff_sha256': SAVE_HANDOFF_SHA,
        'preexisting_save_count': 109, 'preexisting_files_byte_exact_as_recorded': True,
        'original_confirm_action_index': 3973,
    } and 3973 not in {entry['index'] for entry in actions}, 'Original one-time save confirmation receipt differs')
    stage = stages[NAMED_SAVE_STAGE]
    require(stage['source']['save_named_proof_sha256'] == SAVE_NAMED_SHA
            and [(p['label'], p['bounds']) for p in stage['paint'] if p['id'] == 'filename-ink']
                == [('TRACE1050.SAV', [366, 482, 459, 491])]
            and [p['bounds'] for p in stage['paint'] if p['id'] == 'filename-caret'] == [[462, 481, 463, 492]]
            and [p['bounds'] for p in stage['paint'] if p['id'] == 'filename-field'] == [[362, 476, 662, 496]]
            and [p['bounds'] for p in stage['paint'] if p['id'] == 'ok'] == [[364, 502, 510, 522]]
            and stages[CONFIRMED_SAVE_STAGE]['world'] == stages[FINAL]['world'],
            'Original Save Game filename glyph, field or confirmed world differs')


def seam_input():
    return {'index': 3892, 'stage': START, 'paint_witness': PRIOR_NAMED, 'element': 'ok'}

def seam_frame(prior_archive, receipt, current, action):
    content = prior_archive.read_bytes()
    require(sha256(content).hexdigest() == PRIOR_ARCHIVE_SHA, 'Frozen T1040 archive digest differs')
    prior = json.loads(content)
    named, = [s for s in prior['route'] if s['id'] == PRIOR_NAMED]
    start, = [s for s in prior['route'] if s['id'] == START]
    old = prior['audit']['save_game']
    require(start['world'] == current['world']
            and all(start['source'][key] == current['source'][key] for key in ('checkpoint_sha256', 'frame_sha256'))
            and named['source']['frame_sha256'] == PRIOR_FRAME_SHA
            and named['source']['save_named_proof_sha256'] == PRIOR_NAMED_PROOF['sha256']
            and old['named_stage'] == PRIOR_NAMED and old['save_receipt_sha256'] == SAVE_HASHES[1040]
            and old['original_confirm_action_index'] == receipt['actual_original_confirm_action_index'] == action['index']
            and receipt['original_named_proof'] == PRIOR_NAMED_PROOF
            and receipt['original_rendered_exact_filename'] == 'TRACE1040.SAV'
            and action == INPUTS[0]
            and receipt['viewport_controls'] == named['paint'][:len(receipt['viewport_controls'])],
            'Original T1040 Save Game seam differs')
    witness = {'id': PRIOR_NAMED, 'paint': named['paint'],
               'source': {'prior_archive_sha256': PRIOR_ARCHIVE_SHA, 'frame_sha256': PRIOR_FRAME_SHA,
                          'save_named_proof_sha256': PRIOR_NAMED_PROOF['sha256'],
                          'save_receipt_sha256': SAVE_HASHES[1040]},
               'viewport_size': COORDINATES['viewport_size'], 'coordinate_space': COORDINATES['paint']}
    validate_seam({START: {'paint_witnesses': [witness]}}, seam_input(), INPUTS)
    return witness

def validate_seam(stages, seam, actions):
    require(seam == seam_input() and actions[:2] == INPUTS[:2] and all(i != 3892 for i, _, _ in LINKS),
            'Original seam action was duplicated or changed')
    witness, = stages[START]['paint_witnesses']
    require(witness['id'] == PRIOR_NAMED and witness['source'] == {
                'prior_archive_sha256': PRIOR_ARCHIVE_SHA, 'frame_sha256': PRIOR_FRAME_SHA,
                'save_named_proof_sha256': PRIOR_NAMED_PROOF['sha256'], 'save_receipt_sha256': SAVE_HASHES[1040],
            } and witness['coordinate_space'] == COORDINATES['paint']
            and witness['viewport_size'] == COORDINATES['viewport_size']
            and [(p['label'], p['bounds']) for p in witness['paint'] if p['id'] == 'ok']
                == [('OK', [364, 502, 510, 522])]
            and [(p['label'], p['bounds']) for p in witness['paint'] if p['id'] == 'filename-ink']
                == [('TRACE1040.SAV', [366, 482, 459, 491])], 'Original seam paint differs')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T1050 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    parser.add_argument('--prior-archive', type=Path, default=PRIOR_PATH, help='Exact public normalized T1040 archive')
    parser.add_argument('--expected-sha256', help='Accepted normalized archive digest, once independently pinned')
    args = parser.parse_args()
    require(not args.out.resolve().is_relative_to(args.root.resolve()), 'Output must be outside the owner seal')
    require(not args.prior_archive.resolve().is_relative_to(args.root.resolve()),
            'The public prior archive must be outside the owner seal')
    data = (json.dumps(project(args.root, args.prior_archive), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(args.expected_sha256 is None or args.expected_sha256 == digest, 'Projected T1050 digest differs')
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
             measured('project', receipt['facility_or_project_line']), measured('advance', receipt['unit_advance']),
             *(measured(f'linked-technology-{i}', p) for i, p in enumerate(receipt['linked_technologies'])),
             row('ok', 'OK', receipt['OK_bounds'])]
    receipt = audit['actual_chooser']['paint']
    chooser = [measured('heading', receipt['heading'])]
    for i, offer in enumerate(receipt['actual_offers']):
        chooser.extend([
            row(f'offer-{i}', offer['title']['text'], offer['card_border_bounds'])
            | {'visually_focused': offer['visually_focused']},
            measured(f'offer-title-{i}', offer['title']),
        ])
        chooser.extend(measured(f'offer-preview-{i}-{j}', p)
                       for j, p in enumerate(offer.get('habitation_dome_preview', [])))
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
    for phase, key, index in (('award', 'original_acknowledgement', 3928),
                              ('actual_chooser', 'original_selection', 3929)):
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
        (1045, 0, 20, 253), (1046, 1, -1, 258), (1046, 1, -1, 258),
        (1046, 0, 31, 6), (1046, 0, 31, 6), (1047, 0, 31, 17),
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
                and 20 not in initial and ownership == (initial if phase == 'before' else initial | {20})
                and stage['source']['research_event_sha256'] == SCIENCE_SHA, 'Original research phase differs')
    award = stages[SCIENCE_STAGES['award']]
    chooser = stages[SCIENCE_STAGES['actual_chooser']]
    require(award['world'] == chooser['world'] and award['source']['frame_sha256'] != chooser['source']['frame_sha256']
            and all(s['source']['ack_before_frame_sha256'] == s['source']['frame_sha256'] for s in (award, chooser)),
            'Original award and chooser sources differ')
    for phase, index, point, stage in (('award', 3928, [512, 658], award),
                                        ('actual_chooser', 3929, [390, 307], chooser)):
        entry = audit['original_inputs'][phase]
        require((entry['action_index'], entry['point'], entry['before_frame']['name'],
                 entry['before_frame']['sha256']) ==
                (index, point, f'action-{index}-before.png', stage['source']['frame_sha256']),
                'Original research input differs')
    require([(p['label'], p['bounds']) for p in award['paint']] == [
        ('OUR RESEARCHERS HAVE MADE A BREAKTHROUGH!', [321, 104, 701, 116]),
        ('UNIFIED FIELD THEORY', [360, 136, 667, 175]), ('THE THEORY OF EVERYTHING', [256, 372, 406, 386]),
        ('TACHYON BOLT (12)', [256, 474, 361, 488]), ('FRICTIONLESS SURFACES', [517, 372, 645, 385]),
        ('SECRETS OF CREATION', [517, 389, 632, 402]), ('OK', [252, 649, 772, 669])],
        'Original research award paint differs')
    require([(p['label'], p['bounds'], p['visually_focused']) for p in chooser['paint'] if 'visually_focused' in p]
            == [('FRICTIONLESS SURFACES', [40, 206, 271, 587], True),
                ('SUPER TENSILE SOLIDS', [275, 206, 508, 587], False),
                ('PLANETARY ECONOMICS', [512, 206, 745, 587], False),
                ('FIELD MODULATION', [749, 206, 982, 587], False)]
            and [(p['label'], p['bounds']) for p in chooser['paint'] if p['id'].startswith('offer-preview-')]
                == [('HABITATION DOME (INCREASE', [300, 535, 483, 548]), ('POPULATION LIMIT)', [333, 551, 448, 564])],
            'Original research chooser paint differs')


THEORY_STAGES = {'authorization': AUTH, 'completion': COMPLETE, 'first_settled': FIRST_PROJECT, 'last_settled': FINAL}
THEORY_NATIVE = ((1046, 1, -1, -88, 3763), (1047, 1, 3, -88, 3502),
                 (1048, 0, 3, 131, 3502), (1051, 0, 3, -69, 3587))
THEORY_ORDINARY = ((131, 3684), (-88, 3763), (131, 3502), (155, 3585), (131, 3497), (-69, 3587))
THEORY_INPUTS = {'authorization': (3933, [511, 432], NOTICE_OK), 'completion': (3942, [511, 492], [182, 482, 840, 502])}


def theory_readback(world, installed):
    return {'original_catalogue_id': 88, 'original_catalogue_label': 'The Theory of Everything',
            'installed_at': {'name': 'U.N. Headquarters', 'state': native_city(world['native'], 2, [14, 60])}
            if installed else None,
            'all_queued_sites': [c for c in world['native']['bases'] if c['project_id'] == -88]}


def project_theory(audit, stages, worlds, files, sealed, journal):
    readings = []
    for phase, identity in THEORY_STAGES.items():
        entry, stage = audit[phase], stages[identity]
        match_boundary(files, identity, stage, entry['original_world'], entry['original_frame'])
        ref = source_ref(files, entry['native'])
        require(ref['name'] == identity + '.theory-of-everything-project.private.json', 'Original project receipt name differs')
        direct = sealed(ref['name'])
        require(direct == {k: entry[k] for k in direct}
                and (direct['source'], direct['source_sha256'], direct['frame_sha256'], direct['session_sha256'])
                    == (entry['original_world']['name'], entry['original_world']['sha256'],
                        entry['original_frame']['sha256'], SESSION_SHA), 'Original project native receipt differs')
        status = direct['status']
        stage['source']['theory_of_everything_sha256'] = ref['sha256']
        stage['named_project_readback'] = theory_readback(worlds[stage['world']], status['project_location_slot'] >= 0)
        reading = {k: entry[k] for k in ('native', 'original_world', 'original_frame', 'status', 'native_turn',
                                          'original_view_modal')} | {'stage': identity}
        if phase in THEORY_INPUTS:
            index, point, bounds = THEORY_INPUTS[phase]
            before, after = (source_ref(files, entry[k]) for k in ('actual_before', 'first_following_surface'))
            require(normalize_action(entry['actual_click']) == journal[index]
                    and journal[index]['point'] == point and entry['original_OK'] == bounds
                    and before['sha256'] == entry['original_frame']['sha256'], 'Original Theory acknowledgment differs')
            for frame in (before, after):
                sealed(frame['name'], binary=True)
            stage['paint'] = notice_paint(entry['painted'], bounds)
            stage['source'].update(ack_before_frame_sha256=before['sha256'], following_frame_sha256=after['sha256'])
            reading.update(ack={'index': index, 'point': point, 'before': before, 'following_view': after})
        readings.append(reading)
    for entry in audit['ordinary_native_site_queue']:
        identity = f"MY{2100 + entry['native_turn']}"
        match_boundary(files, identity, stages[identity], entry['settled'])
    result = {'source_sha256': THEORY_SHA, 'readings': readings, 'ordinary_native_site_queue': audit['ordinary_native_site_queue']}
    validate_theory(result, stages, worlds)
    return result


def validate_theory(audit, stages, worlds):
    require(audit['source_sha256'] == THEORY_SHA, 'Original Theory audit differs')
    for (phase, identity), reading, (turn, modal, location, project, minerals) in zip(
        THEORY_STAGES.items(), audit['readings'], THEORY_NATIVE, strict=True,
    ):
        stage = stages[identity]
        world = worlds[stage['world']]
        status = reading['status']
        queue = status['actual_queue']
        require(reading['stage'] == identity and reading['native']['sha256'] == stage['source']['theory_of_everything_sha256']
                and reading['original_world']['sha256'] == stage['source']['checkpoint_sha256']
                and reading['original_frame']['sha256'] == stage['source']['frame_sha256']
                and reading['native_turn'] == stage['native']['turn'] == turn
                and reading['original_view_modal'] == stage['native']['modal'] == modal
                and (status['project_catalogue_id'], status['actual_catalogue_label'], status['project_location_slot'],
                     status['named_queue_site']) == (88, 'The Theory of Everything', location, 'U.N. Headquarters')
                and status['actual_original_city'] == native_city(world['native'], 2, [14, 60])
                and (queue['base_slot'], queue['owner'], queue['tile'], queue['project'], queue['minerals'])
                    == (3, 2, [14, 60], project, minerals) and queue in world['queues']
                and stage['named_project_readback'] == theory_readback(world, location >= 0),
                'Original Theory project location or queue differs')
        if phase in THEORY_INPUTS:
            index, point, bounds = THEORY_INPUTS[phase]
            ack = reading['ack']
            require((ack['index'], ack['point'], ack['before']['name'], ack['following_view']['name']) ==
                    (index, point, f'action-{index}-before.png', f'pending-{index+1}.png')
                    and ack['before']['sha256'] == stage['source']['frame_sha256'] == stage['source']['ack_before_frame_sha256']
                    and ack['following_view']['sha256'] == stage['source']['following_frame_sha256']
                    and row('ok', 'OK', bounds) in stage['paint'], 'Original Theory measured acknowledgment differs')
    for turn, entry, (project, stock) in zip(range(1046, 1052), audit['ordinary_native_site_queue'], THEORY_ORDINARY, strict=True):
        stage = stages[f'MY{2100 + turn}']
        queue = entry['queue']
        require(entry['native_turn'] == turn and entry['settled']['sha256'] == stage['source']['checkpoint_sha256']
                and (queue['owner'], queue['base_slot'], queue['tile'], queue['project'], queue['minerals'])
                    == (2, 3, [14, 60], project, stock)
                and queue in worlds[stage['world']]['queues'], 'Original Theory ordinary queue differs')

STAKE_STAGES = (START, MARKETS[0], 'MY3142', MARKETS[1], 'MY3151')
STAKE_VALUES = ((1041, 1060, 1000, 67589), (1041, 1061, 1033, 70343), (1042, 1061, 1033, 70343),
                (1042, 1062, 1033, 73221), (1051, 1070, 1033, 96313))
LIFE_STAGES = ('MY3149', HERCULES, 'MY3150', 'MY3151')
LIFE_OK = [182, 422, 840, 442]


def market_point_matches(phase, identity, stage):
    data = stage['market_witness']
    require((phase['all_faction_market'], phase['all_faction_treasury'], phase['installed_headquarters']) ==
            (data['faction_market_native_fields'], data['faction_energy'], data['original_installed_headquarters'])
            and phase['native_turn'] == stage['native']['turn'], 'Original stake market fields differ')
    for key, name, digest in (
        ('measured_market', source_stem(identity) + '.market-campaign.private.json', 'market-campaign_sha256'),
        ('original_world', source_stem(identity) + '.private.json', 'checkpoint_sha256'),
        ('original_frame', frame_name(identity), 'frame_sha256'),
    ):
        require((phase[key]['name'], phase[key]['sha256']) == (name, stage['source'][digest]),
                'Original stake source differs')


def project_stake_hercules(audit, market, stages, worlds, raw, files, sealed, journal):
    stake_data = audit['market_stake']
    ref = source_ref(files, stake_data['market_audit'])
    boundaries = [*stake_data['first_observed_boundaries'],
                  next(p for p in market['market_notice_stages'] if p['original_world']['name'] == MARKETS[1] + '.private.json'),
                  stake_data['through_last_settled']]
    for point in boundaries:
        require(point in market['points'] or point in market['market_notice_stages'], 'Original stake sample not in market audit')
    fields = ('native_turn', 'measured_market', 'original_world', 'original_frame', 'all_faction_market',
              'all_faction_treasury', 'installed_headquarters')
    stake = {'source_sha256': STAKE_HERCULES_SHA, 'market_audit': ref, 'stages': list(STAKE_STAGES),
             'market_boundaries': [{key: point[key] for key in fields} for point in boundaries]}
    life = audit['native_life']
    notice, before = (source_ref(files, life[k]) for k in ('notice_frame', 'click_matched_frame'))
    sealed(before['name'], binary=True)
    require(normalize_action(life['actual_OK']) == journal[3960] and life['original_OK_bounds'] == LIFE_OK
            and journal[3960]['point'] == [511, 432], 'Original perihelion acknowledgment differs')
    stage = stages[HERCULES]
    stage['paint'] = [measured(f'headline-{i}', p) for i, p in enumerate(life['painted_notice'])]
    stage['paint'].append(row('ok', 'OK', LIFE_OK))
    stage['source'].update(hercules_audit_sha256=STAKE_HERCULES_SHA, ack_before_frame_sha256=before['sha256'])
    for identity, entry in zip(LIFE_STAGES, life['native_stages'], strict=True):
        match_boundary(files, identity, stages[identity], entry['world'])
        grid = raw[identity]['world_tiles']
        (tile,) = [t for t in grid['tiles'] if t[1:3] == [3, 1]]
        require(grid['tile_columns'] == TILE_COLUMNS and tile == entry['world_tile_3_1'],
                'Original perihelion scoped terrain row differs')
        stages[identity]['scoped_tiles'] = [dict(zip(TILE_COLUMNS, tile, strict=True))]
    hercules = {'source_sha256': STAKE_HERCULES_SHA, 'stages': list(LIFE_STAGES), 'notice_frame': notice,
                'original_acknowledgement': {'index': 3960, 'point': journal[3960]['point'], 'before_frame': before},
                'native_stages': life['native_stages'], 'tile_columns': TILE_COLUMNS}
    validate_stake_hercules(stake, hercules, stages, worlds)
    return stake, hercules


def validate_stake_hercules(stake, hercules, stages, worlds):
    require(stake['source_sha256'] == hercules['source_sha256'] == STAKE_HERCULES_SHA
            and stake['stages'] == list(STAKE_STAGES) and hercules['stages'] == list(LIFE_STAGES)
            and stake['market_audit']['name'] == MARKET_AUDIT and stake['market_audit']['sha256'] == MARKET_AUDIT_SHA
            and hercules['tile_columns'] == TILE_COLUMNS, 'Original stake or perihelion audit differs')
    for identity, point, (turn, deadline, value, wallet) in zip(
        STAKE_STAGES, stake['market_boundaries'], STAKE_VALUES, strict=True,
    ):
        market_point_matches(point, identity, stages[identity])
        require(point['native_turn'] == turn
                and point['all_faction_market']['player:2'] == {'deadline_turn': deadline, 'stake': value}
                and point['all_faction_treasury']['player:2'] == wallet, 'Original stake progression differs')
    notice = stages[HERCULES]
    before = hercules['original_acknowledgement']
    require(hercules['notice_frame']['name'] == frame_name(HERCULES)
            and notice['source']['frame_sha256'] == hercules['notice_frame']['sha256']
            and notice['source']['hercules_audit_sha256'] == STAKE_HERCULES_SHA
            and (before['index'], before['point'], before['before_frame']['name']) == (3960, [511, 432], 'action-3960-before.png')
            and before['before_frame']['sha256'] == notice['source']['ack_before_frame_sha256']
            and [(p['label'], p['bounds']) for p in notice['paint']] == [
                ('HERCULES (ALPHA CENTAURI B) IS APPROACHING PERIHELION! FOR THE', [389, 293, 817, 308]),
                ('NEXT 20 YEARS, WE EXPECT NATIVE LIFE ACTIVITY TO INCREASE', [389, 313, 768, 328]),
                ('DRAMATICALLY.', [389, 333, 473, 348]), ('OK', LIFE_OK)],
            'Original perihelion paint or acknowledgment differs')
    for identity, entry, turn, count, on_tile in zip(
        LIFE_STAGES, hercules['native_stages'], (1049, 1050, 1050, 1051), (7, 9, 6, 6),
        ([], [(1358, 14), (1359, 10)], [], []), strict=True,
    ):
        stage = stages[identity]
        world = worlds[stage['world']]
        actors = [u for u in world['native']['units'] if u['owner'] == 0]
        require(entry['world']['name'] == source_stem(identity) + '.private.json'
                and entry['world']['sha256'] == stage['source']['checkpoint_sha256']
                and entry['native_turn'] == stage['native']['turn'] == turn
                and entry['neutral_actors'] == actors and len(actors) == count
                and [(u['runtime_id'], u['prototype_id']) for u in actors if (u['x'], u['y']) == (3, 1)] == on_tile
                and entry['original_prototypes'] == [p for p in world['prototype_registry'] if p['slot'] in (10, 14)]
                and {(p['slot'], p['name']) for p in entry['original_prototypes']}
                    == {(10, 'Locusts of Chiron'), (14, 'Sealurk')}
                and entry['world_tile_3_1'][1:3] == [3, 1]
                and stage['scoped_tiles'] == [dict(zip(TILE_COLUMNS, entry['world_tile_3_1'], strict=True))],
                'Original perihelion native actors, prototypes or tile differ')


FOREIGN_SAVE = {'name': 'OAK010.SAV', 'bytes': 296696,
                'sha256': 'a4b993106496d65bb477295844569eaaf6024ab55bd988cef2d4788fc986c859'}
PRIOR_INVENTORY = {'name': 'campaign-my3141-original-four-digit-save-before.private.json',
                   'sha256': '4eb60c81c5694aa3ed98b9095eb09ee00906f1a5e94b4cc3ee4ca2e40c4736a3', 'bytes': 15042}


def project_cadence(audit, files, sealed):
    earlier, current = audit['primary_inventories']
    require(earlier == PRIOR_INVENTORY and earlier['name'] not in files
            and source_ref(files, current)['name'] == SAVE_BEFORE and current['sha256'] == SAVE_BEFORE_SHA,
            'Original save inventory sources differ')
    current_files = sealed(current['name'])['original_preexisting_saves']
    require(len(current_files) == 109 and current_files[FOREIGN_SAVE['name']] ==
                {k: FOREIGN_SAVE[k] for k in ('bytes', 'sha256')}
            and FOREIGN_SAVE['name'] not in files and audit['excluded_from_primary_cadence'] == [FOREIGN_SAVE['name']]
            and audit['external_save_data_not_copied'] is True, 'Original external save scope differs')
    cadence = audit['primary_scheduled_saves']
    for turn, entry in zip(range(0, 1051, 10), cadence, strict=True):
        save, receipt = entry['save'], entry['receipt']
        expected_save = 'TRACE.SAV' if turn == 0 else f'TRACE{turn:03}.SAV'
        require(entry['completed'] == turn and save['name'] == expected_save and receipt['name'] == f'save-{turn:03}.private.json'
                and all(SHA256.fullmatch(r['sha256']) and type(r['bytes']) is int and r['bytes'] > 0
                        for r in (save, receipt)), 'Original scheduled save cadence differs')
        if turn < 1050:
            require(current_files[save['name']] == {k: save[k] for k in ('bytes', 'sha256')},
                    'Original scheduled save differs from current inventory')
        if turn in (1040, 1050):
            source_ref(files, save)
            source_ref(files, receipt)
            require(receipt['sha256'] == SAVE_HASHES[turn], 'Original cadence endpoint receipt differs')
    terminal = source_ref(files, audit['terminal_primary_save_confirmation'])
    require(terminal == cadence[-1]['receipt'] and FOREIGN_SAVE == audit['other_save'],
            'Original cadence terminal or external member differs')
    normalized = {
        'source_sha256': CADENCE_SHA, 'prior_inventory': earlier, 'current_inventory': current,
        'prior_inventory_in_current_seal': False, 'foreign_save': FOREIGN_SAVE, 'foreign_save_scope': 'separate player fork',
        'foreign_save_excluded_from_primary_cadence': True, 'foreign_save_bytes_in_seal': False,
        'primary_scheduled_save_count': len(cadence), 'completed_turn_range': [0, 1050], 'completed_turn_step': 10,
        'prior_files_byte_exact': audit['prior_existing_files_in_both_inventories_byte_exact'],
        'current_files_byte_exact_through_confirm': audit['current_preexisting_files_byte_exact_through_confirm'],
        'terminal_primary_save_confirmation': terminal,
    }
    validate_cadence(normalized)
    return normalized


def validate_cadence(audit):
    require(audit['source_sha256'] == CADENCE_SHA and audit['foreign_save'] == FOREIGN_SAVE
            and audit['foreign_save_scope'] == 'separate player fork'
            and audit['foreign_save_excluded_from_primary_cadence'] is True
            and audit['foreign_save_bytes_in_seal'] is False
            and audit['prior_inventory_in_current_seal'] is False
            and audit['prior_inventory'] == PRIOR_INVENTORY
            and (audit['current_inventory']['name'], audit['current_inventory']['sha256']) == (SAVE_BEFORE, SAVE_BEFORE_SHA)
            and (audit['terminal_primary_save_confirmation']['name'], audit['terminal_primary_save_confirmation']['sha256'])
                == ('save-1050.private.json', SAVE_HASHES[1050])
            and (audit['primary_scheduled_save_count'], audit['completed_turn_range'], audit['completed_turn_step'],
                 audit['prior_files_byte_exact'], audit['current_files_byte_exact_through_confirm'])
                == (106, [0, 1050], 10, 107, 109), 'Original cadence summary differs')


if __name__ == '__main__':
    main()
