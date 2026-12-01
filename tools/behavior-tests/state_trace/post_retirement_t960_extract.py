"""Project and validate the owner-sealed original Crossfire T950–T960 continuation."""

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
from state_trace.post_retirement_t840_extract import frame_name, source_stem
from state_trace.post_retirement_t850_extract import dust_fields
from state_trace.post_retirement_t880_extract import survey_paint
from state_trace.post_retirement_t890_extract import clean_survey, normalize_action, reject_glyph_matrices

from state_trace.post_retirement_t940_extract import energies, intake, native_city

from state_trace.post_retirement_t950_extract import check_tile, validate_workers
from state_trace.post_retirement_t890_extract import COLUMNS, ORBITAL_COLUMN, SKY_COLUMN

MANIFEST_SHA = '1df2c88f2c1701b8dc3ccda2df2746ba5288b50a1542c5cf29243592fa95d580'
FOLLOW_ON_SHA = '69e626fae5c763becaeab06d3232962060e76618b49654246f2d1a69f5ffffe3'
SOCIAL = 'campaign-my3052-original-social-lab-credit-audit.private.json'
SOCIAL_SHA = '63b728f96f4e98f6492d35843e0423af070cbd3ae51bf3707d2766f0419b7be3'
RATE_PAIR = 'campaign-my3051-original-social-laboratory-rate-pair.private.json'
RATE_PAIR_SHA = '39f1282e717be23d390c03300effb4479e6027edd7a890a5e406f3cb3ae3b756'
FIRST_ALLOCATION = 'campaign-my3052-social-allocation-first-settled.allocation-reading.private.json'
FIRST_ALLOCATION_SHA = '75fe7554d349ce70a7cf2722cf1331a3f0353a784cb940b1478597e9c62b920d'
MARKET_AUDIT = 'campaign-my3061-original-hive-three-market-notices-audit.private.json'
MARKET_AUDIT_SHA = '9175ee62b5b6e717ee341a13e9937033d83df94d7f4860c15535e03d7bd97cae'
FIRST_MARKET = 'campaign-my3055-original-hive-market-initiation-audit.private.json'
FIRST_MARKET_SHA = '2a52fda4a3c8cc61b2c7f99a7bb9238e79102939df92c2195130b1405869c00c'
FINAL_MARKET = 'campaign-my3061-t960-verified-map.market-campaign.private.json'
FINAL_MARKET_SHA = 'd11d2a64c63b9b15b6a564b99f2cdaa29508ab4c1f6926e35a4f5bc73b04ffb2'
FIRST_POWER_AUDIT = 'campaign-my3053-original-hive-first-power-audit.private.json'
FIRST_POWER_AUDIT_SHA = '5c2827d7b1ea9f9e37dd50972a7618aa484268728f912ecb469a842645e31fdd'
POWER_TIMELINE = 'campaign-my3061-original-hive-power-launch-timeline.private.json'
POWER_TIMELINE_SHA = '886efc50f156e20164f940d06768ff8bc18739cad2d13529e6dc295fcfe4741b'
GRID_AUDIT = 'campaign-my3055-original-hive-planetary-energy-grid-audit.private.json'
GRID_AUDIT_SHA = '8ddb005b8559d5eabf0b8df1e843a01f27bac71f6a453345c80871ca78195224'
WORKED = 'campaign-my3059-original-capital-population-eleven.private.json'
WORKED_SHA = 'c35c5727ac915bffe62485f0a2546cc6506bf6fce8e0b21369429fecc5a2c18c'
NAMED = {'campaign-my3051-orbital-summary-t950': (951, 1, 40, 367),
 'campaign-my3051-social-allocation-applied-before-upkeep': (951, 0, 40, 367),
 'campaign-my3051-social-allocation-applied': (951, 0, 40, 367),
 'campaign-my3051-social-allocation-cancelled-before-change': (951, 0, 40, 367),
 'campaign-my3051-social-allocation-opened': (951, 1, 40, 367),
 'campaign-my3051-social-allocation-reopened-before-change': (951, 1, 40, 367),
 'campaign-my3051-social-lab-summary-after-apply': (951, 1, 40, 367),
 'campaign-my3051-social-laboratory-entry-menu': (951, 1, 40, 367),
 'campaign-my3051-social-labs-increase-focused': (951, 1, 40, 367),
 'campaign-my3051-social-labs-report-after-apply': (951, 0, 40, 367),
 'campaign-my3051-social-labs-report-bases-before-change': (951, 1, 40, 367),
 'campaign-my3051-social-labs-report-before-change': (951, 1, 40, 367),
 'campaign-my3051-t950-verified-map': (951, 0, 40, 367),
 'campaign-my3052-hive-society-grid-nessus-notice': (951, 1, 40, 382),
 'campaign-my3052-social-allocation-first-settled': (952, 0, 40, 372),
 'campaign-my3053-hive-energy-market-initiative-notice': (952, 1, 40, 383),
 'campaign-my3053-hive-first-orbital-power-notice': (952, 1, 40, 373),
 'campaign-my3053-hive-first-orbital-power-settled': (953, 0, 40, 380),
 'campaign-my3053-hive-power-satellite-summary': (953, 1, 40, 380),
 'campaign-my3054-hive-society-grid-power-notice': (953, 1, 40, 388),
 'campaign-my3054-hive-uhq-power-notice': (953, 1, 40, 381),
 'campaign-my3055-hive-planetary-energy-grid-completion': (954, 1, 40, 388),
 'campaign-my3055-hive-planetary-energy-grid-settled': (955, 0, 40, 395),
 'campaign-my3055-hive-society-grid-power-notice': (954, 1, 40, 393),
 'campaign-my3056-hive-society-grid-power-notice': (955, 1, 40, 401),
 'campaign-my3056-hive-uhq-power-notice': (955, 1, 40, 395),
 'campaign-my3057-hive-society-grid-power-notice': (956, 1, 40, 421),
 'campaign-my3057-hive-uhq-power-notice': (956, 1, 40, 414),
 'campaign-my3058-hive-energy-market-initiative-notice': (957, 1, 40, 433),
 'campaign-my3058-hive-energy-market-initiative-settled': (958, 0, 40, 422),
 'campaign-my3059-hive-society-grid-power-notice': (958, 1, 40, 429),
 'campaign-my3059-hive-uhq-power-notice': (958, 1, 40, 423),
 'campaign-my3060-hive-society-grid-power-notice': (959, 1, 40, 424),
 'campaign-my3060-hive-uhq-power-notice': (959, 1, 40, 418),
 'campaign-my3061-hive-energy-market-initiative-notice': (960, 1, 40, 431),
 'campaign-my3061-hive-society-grid-power-notice': (960, 1, 40, 429),
 'campaign-my3061-orbital-summary-t960': (961, 1, 40, 428),
 'campaign-my3061-t960-verified-map': (961, 0, 40, 428)}
SETTLED_COUNTS = ((40, 367),
 (40, 372),
 (40, 380),
 (40, 387),
 (40, 395),
 (40, 402),
 (40, 412),
 (40, 422),
 (40, 417),
 (40, 423),
 (40, 428))
INPUTS = [{'index': 3021, 'action': 'click', 'point': [60, 539], 'native_year': 3051},
 {'index': 3022, 'action': 'click', 'point': [27, 375], 'native_year': 3051},
 {'index': 3023, 'action': 'click', 'point': [260, 610], 'native_year': 3051},
 {'index': 3024, 'action': 'click', 'point': [636, 520], 'native_year': 3051},
 {'index': 3025, 'action': 'key', 'key': 'e', 'native_year': 3051},
 {'index': 3026, 'action': 'click', 'point': [675, 525], 'native_year': 3051},
 {'index': 3027, 'action': 'click', 'point': [60, 539], 'native_year': 3051},
 {'index': 3028, 'action': 'click', 'point': [27, 375], 'native_year': 3051},
 {'index': 3029, 'action': 'click', 'point': [260, 510], 'native_year': 3051},
 {'index': 3030, 'action': 'click', 'point': [181, 585], 'native_year': 3051},
 {'index': 3031, 'action': 'click', 'point': [636, 520], 'native_year': 3051},
 {'index': 3032, 'action': 'key', 'key': 'e', 'native_year': 3051},
 {'index': 3033, 'action': 'click', 'point': [748, 719], 'native_year': 3051},
 {'index': 3034, 'action': 'click', 'point': [346, 525], 'native_year': 3051},
 {'index': 3035, 'action': 'key', 'key': 'F2', 'native_year': 3051},
 {'index': 3036, 'action': 'click', 'point': [60, 539], 'native_year': 3051},
 {'index': 3037, 'action': 'click', 'point': [27, 375], 'native_year': 3051},
 {'index': 3038, 'action': 'click', 'point': [260, 510], 'native_year': 3051},
 {'index': 3039, 'action': 'click', 'point': [636, 520], 'native_year': 3051},
 {'index': 3040, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3051},
 {'index': 3042, 'action': 'click', 'point': [511, 432], 'native_year': 3052},
 {'index': 3044, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3052},
 {'index': 3046, 'action': 'click', 'point': [511, 432], 'native_year': 3052},
 {'index': 3048, 'action': 'click', 'point': [511, 432], 'native_year': 3053},
 {'index': 3050, 'action': 'click', 'point': [60, 539], 'native_year': 3053},
 {'index': 3051, 'action': 'click', 'point': [27, 375], 'native_year': 3053},
 {'index': 3052, 'action': 'click', 'point': [260, 610], 'native_year': 3053},
 {'index': 3053, 'action': 'click', 'point': [636, 520], 'native_year': 3053},
 {'index': 3054, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3053},
 {'index': 3056, 'action': 'click', 'point': [511, 432], 'native_year': 3053},
 {'index': 3058, 'action': 'click', 'point': [511, 432], 'native_year': 3054},
 {'index': 3060, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3054},
 {'index': 3062, 'action': 'click', 'point': [511, 498], 'native_year': 3054},
 {'index': 3064, 'action': 'click', 'point': [511, 432], 'native_year': 3055},
 {'index': 3066, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3055},
 {'index': 3068, 'action': 'click', 'point': [511, 432], 'native_year': 3055},
 {'index': 3070, 'action': 'click', 'point': [511, 432], 'native_year': 3056},
 {'index': 3072, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3056},
 {'index': 3074, 'action': 'click', 'point': [511, 432], 'native_year': 3056},
 {'index': 3076, 'action': 'click', 'point': [511, 432], 'native_year': 3057},
 {'index': 3078, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3057},
 {'index': 3080, 'action': 'click', 'point': [511, 432], 'native_year': 3058},
 {'index': 3082, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3058},
 {'index': 3084, 'action': 'click', 'point': [511, 432], 'native_year': 3058},
 {'index': 3086, 'action': 'click', 'point': [511, 432], 'native_year': 3059},
 {'index': 3088, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3059},
 {'index': 3090, 'action': 'click', 'point': [511, 432], 'native_year': 3059},
 {'index': 3092, 'action': 'click', 'point': [511, 432], 'native_year': 3060},
 {'index': 3094, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3060},
 {'index': 3096, 'action': 'click', 'point': [511, 432], 'native_year': 3060},
 {'index': 3098, 'action': 'click', 'point': [511, 432], 'native_year': 3061}]
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]}
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
SAVES = ((950, 951, 3051, 247088, '879d7f17f67ae7686927d1f557009d742452b223907b0223713cbc2fcb9319f4'),
 (960, 961, 3061, 250260, 'd1e2247f0df7f24c7cd77e472170edd3cf010225646bd4f5d4b1619cf5497315'))
SAVE_HASHES = {950: '65dd1253197f6a82fe2289d9ddf30bd3028908165f1fccd3862675970b5bb30b',
 960: '10dcb6eb1d33d05b39b63548b0ae25e3cfd2bb9609754abd0fa1af10d6348bbf'}
TERMINAL_HASH = '773d141e11a611e87e63a517f7e01e3d0fa4788b58300a1de2b32ad959134aa9'
LABELS = {'29': 'Probability Mechanics', '88': 'Transcendent Thought'}
LABS = ((13, 1742),
 (22, 4410),
 (31, 1907),
 (40, 4717),
 (49, 1779),
 (58, 4850),
 (67, 2125),
 (76, 5371),
 (85, 2773),
 (94, 105),
 (103, 3600))

START = 'campaign-my3051-t950-verified-map'
FINAL = 'campaign-my3061-t960-verified-map'
OPEN, CANCEL, ENTRY, REPORT, BASE_REPORT, REOPEN, FOCUS, APPLIED, AFTER_APPLY, SUMMARY, BEFORE_UPKEEP = (
    f'campaign-my3051-social-{suffix}' for suffix in (
        'allocation-opened', 'allocation-cancelled-before-change', 'laboratory-entry-menu',
        'labs-report-before-change', 'labs-report-bases-before-change',
        'allocation-reopened-before-change', 'labs-increase-focused', 'allocation-applied',
        'labs-report-after-apply', 'lab-summary-after-apply', 'allocation-applied-before-upkeep'))
FIRST_SETTLED = 'campaign-my3052-social-allocation-first-settled'
SOCIAL_ORDER = (START, OPEN, CANCEL, REPORT, BASE_REPORT, REOPEN, FOCUS, APPLIED, SUMMARY, BEFORE_UPKEEP)
ALLOCATION = (OPEN, BASE_REPORT, REOPEN, FOCUS, AFTER_APPLY, FIRST_SETTLED)
SOCIAL_ACTIONS = {'cancel_without_change': [675, 525], 'original_lab_menu': [260, 510],
                  'labs_increase': [748, 719], 'apply': [346, 525]}
MARKETS = tuple(f'campaign-my{year}-hive-energy-market-initiative-notice' for year in (3053, 3058, 3061))
MARKET_SETTLED = 'campaign-my3058-hive-energy-market-initiative-settled'
FIRST_POWER = 'campaign-my3053-hive-first-orbital-power-notice'
POWER_SETTLED = 'campaign-my3053-hive-first-orbital-power-settled'
PAST_GRID = 'campaign-my3051-hive-planetary-energy-grid-authorized'
GRID = 'campaign-my3055-hive-planetary-energy-grid-completion'
GRID_SETTLED = 'campaign-my3055-hive-planetary-energy-grid-settled'
MARKET_READS = (MARKETS[0], POWER_SETTLED, GRID, GRID_SETTLED, MARKETS[1], MARKET_SETTLED, MARKETS[2], FINAL)
REGISTRY_READS = (START, POWER_SETTLED, GRID, GRID_SETTLED, FINAL)
SURVEYS = ('campaign-my3051-orbital-summary-t950', 'campaign-my3053-hive-power-satellite-summary',
           'campaign-my3061-orbital-summary-t960')
POWER_ORDER = (FIRST_POWER, *(f'campaign-my{year}-hive-{site}-power-notice' for year, site in (
    (3054, 'uhq'), (3054, 'society-grid'), (3055, 'society-grid'), (3056, 'uhq'),
    (3056, 'society-grid'), (3057, 'uhq'), (3057, 'society-grid'), (3059, 'uhq'),
    (3059, 'society-grid'), (3060, 'uhq'), (3060, 'society-grid'), (3061, 'society-grid'))))
FIRST_NESSUS = 'campaign-my3052-hive-society-grid-nessus-notice'
ORDER = ('MY3051', START, SURVEYS[0], OPEN, CANCEL, ENTRY, REPORT, BASE_REPORT, REOPEN, FOCUS, APPLIED,
         AFTER_APPLY, SUMMARY, BEFORE_UPKEEP, FIRST_NESSUS, 'MY3052', FIRST_SETTLED, FIRST_POWER, MARKETS[0],
         'MY3053', POWER_SETTLED, SURVEYS[1], *POWER_ORDER[1:3], 'MY3054', GRID, POWER_ORDER[3],
         'MY3055', GRID_SETTLED, *POWER_ORDER[4:6], 'MY3056', *POWER_ORDER[6:8], 'MY3057', MARKETS[1],
         'MY3058', MARKET_SETTLED, *POWER_ORDER[8:10], 'MY3059', *POWER_ORDER[10:12], 'MY3060',
         POWER_ORDER[12], MARKETS[2], 'MY3061', SURVEYS[2], FINAL)
NOTICE_OK = [182, 422, 840, 442]
GRID_OK = [182, 488, 840, 508]
POWER_ACKS = (3046, 3056, 3058, 3064, 3068, 3070, 3074, 3076, 3084, 3086, 3090, 3092, 3096)
LINKS = (
    (3024, SURVEYS[0], 'close'), (3026, OPEN, 'cancel'), (3033, REOPEN, 'labs-increase'),
    (3034, FOCUS, 'ok'), (3048, MARKETS[0], 'ok'), (3053, SURVEYS[1], 'close'),
    (3062, GRID, 'ok'), (3080, MARKETS[1], 'ok'), (3098, MARKETS[2], 'ok'),
    *((i, stage, 'ok') for i, stage in zip(POWER_ACKS, POWER_ORDER, strict=True)),
)
INTAKES = (FIRST_SETTLED, FIRST_POWER, POWER_SETTLED, GRID, GRID_SETTLED, 'MY3061')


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
            'Expected an owner-only T960 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']
    require(isinstance(files, dict) and len(files) == 173
            and all(name not in ('', '.', '..') and Path(name).name == name and isinstance(entry, dict)
                    and type(entry.get('bytes')) is int and entry['bytes'] > 0
                    and isinstance(entry.get('sha256'), str) and SHA256.fullmatch(entry['sha256'])
                    for name, entry in files.items()), 'Invalid T960 sealed source inventory')

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        path = root / name
        require(path.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(path, entry['sha256'], binary=binary)

    proof_name = 'post-retirement-follow-on-960.private.json'
    require(files[proof_name]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T960 follow-on receipt')
    proof = sealed(proof_name)
    require(files['session.private.json']['sha256'] == SESSION_SHA, 'Original session digest differs')
    session = sealed('session.private.json')
    require(all(session[key] == value for key, value in CAMPAIGN_PROVENANCE.items()), 'Original session differs')
    worlds, stages, raw = {}, {}, {}

    def stage(identity, state_name, frame_name, state, paint):
        sealed(frame_name, binary=True)
        source = {'checkpoint_sha256': files[state_name]['sha256'], 'frame_sha256': files[frame_name]['sha256']}
        current = {'id': identity, 'year': 2100 + state['native']['turn'],
                   'source_label_year': int(identity[11:15]) if identity.startswith('campaign-my') else int(identity[2:]),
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
    require(stages.keys() == {f'MY{y}' for y in range(3051, 3062)}, 'Unexpected T960 settlement range')
    for stem in NAMED:
        name = stem + '.private.json'
        stage(stem, name, stem + '.png', sealed(name), [])


    executable = CAMPAIGN_PROVENANCE['executable_sha256']

    def pinned(name, digest):
        require(files[name]['sha256'] == digest, 'Original focal receipt digest differs')
        return sealed(name)

    def audit(name, digest):
        result = pinned(name, digest)
        for key, value in result['sources'].items():
            require(Path(key).name == key and files[key]['sha256'] == value, 'Original focal audit source differs')
        return result

    social = audit(SOCIAL, SOCIAL_SHA)
    require(social['proved_actions'] == SOCIAL_ACTIONS
            and social['first_settled_checkpoint'] == FIRST_SETTLED + '.private.json'
            and social['actual_first_research_credit'] == 9, 'Original Social audit episode differs')
    for identity, entry in zip(SOCIAL_ORDER, social['same_year_world_checkpoints'], strict=True):
        current = stages[identity]
        require(entry['checkpoint'] == identity + '.private.json'
                and entry['checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and (entry['native_turn'], entry['modal']) == (current['native']['turn'], current['native']['modal']),
                'Original Social checkpoint differs')
    for identity, audited in zip(ALLOCATION, social['all_faction_native_policies_and_allocations'], strict=True):
        require(witness(identity, 'allocation-reading') == audited, 'Original Social native receipt differs from audit')
    for identity in (*ALLOCATION, GRID_SETTLED, MARKET_SETTLED, FINAL):
        current = stages[identity]
        data = witness(identity, 'allocation-reading')
        require(data['world_sha256'] == current['source']['checkpoint_sha256']
                and data['source_executable'] == executable and data['native_turn'] == current['native']['turn']
                and data['raw_gaian_research'] == raw[identity]['native']['players'][0],
                'Original Social readback checkpoint differs')
        current['social_witness'] = {key: data[key] for key in (
            'original_native_open', 'map_parent_registered_count', 'all_faction_allocations', 'all_faction_policies',
            'draft', 'registered', 'original_gaian_city_energy_fields', 'raw_gaian_research')}
        if data['paint'] is not None:
            current['paint'] = social_paint(data['paint'])
    for identity, exact in zip((OPEN, FOCUS), social['original_social_estimates'], strict=True):
        current = stages[identity]
        data = witness(identity, 'exact-rate-paint')
        require(data == exact and data['source_checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and data['frame'] == frame_name(identity) and data['viewport_size'] == [1024, 768],
                'Original Social estimate frame differs')
        estimate = data['original_estimate']
        current['paint'] = [p for p in current['paint'] if p['id'] != 'breakthrough_estimate']
        current['paint'].append(row('breakthrough_estimate', estimate['text'], estimate['bounds']))
    for identity in (REPORT, BASE_REPORT):
        data = witness(identity, 'lab-report-reading')
        require(data['frame'] == frame_name(identity) and data['viewport_size'] == [1024, 768],
                'Original Laboratory report frame differs')
        stages[identity]['paint'].extend(row(key, p['text'], p['bounds']) for key, p in data['measured'].items())
    pair = pinned(RATE_PAIR, RATE_PAIR_SHA)
    require(pair['original_readings'] == social['original_report_rate_pair'], 'Original Laboratory rate audit differs')
    for identity, data in zip((REPORT, SUMMARY), pair['original_readings'], strict=True):
        current = stages[identity]
        require((data['source_frame'], data['native_world'], data['frame_sha'], data['world_sha']) ==
                (frame_name(identity), identity + '.private.json',
                 current['source']['frame_sha256'], current['source']['checkpoint_sha256']),
                'Original Laboratory rate source differs')
        current['source']['report_rate_sha256'] = RATE_PAIR_SHA
        current['lab_report_rate'] = data['rendered_lab_rate']
        current['paint'].append(row('lab-rate-digit', str(data['rendered_lab_rate']), data['digit_glyph_bounds']))

    market = audit(MARKET_AUDIT, MARKET_AUDIT_SHA)
    first_market = audit(FIRST_MARKET, FIRST_MARKET_SHA)
    for identity, observed in zip(MARKET_READS, market['observed_market_clocks'], strict=True):
        current = stages[identity]
        data = witness(identity, 'market-campaign')
        require(data == observed and data['checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and (data['native_turn'], data['year']) == (current['native']['turn'], current['year'])
                and data['original_executable_sha256'] == executable and data['session_sha256'] == SESSION_SHA,
                'Original market native checkpoint differs')
        current['market_witness'] = {key: data[key] for key in (
            'faction_market_native_fields', 'faction_energy', 'original_installed_headquarters', 'actual_diplomacy_context')}
    require(market['notices'][0] == first_market['notice_glyphs'] and first_market['notice_ok'] == NOTICE_OK
            and first_market['original_ack'] == [511, 432]
            and market['native_deadlines'] == [972, 977, 980]
            and market['painted_deadlines'] == [3072, 3077, 3080]
            and market['actual_acknowledgements'] == [[511, 432]] * 3 and market['same_original_hive_hq'] == [1, 3],
            'Original Market notice audit values differ')
    for identity, lines, deadline in zip(MARKETS, market['notices'], market['painted_deadlines'], strict=True):
        current = stages[identity]
        data = witness(identity, 'ocr-lines')
        require(data['space'] == COORDINATES['paint'] and data['size'] == [1024, 768]
                and [NOTICE_OK, 'OK'] in witness(identity, 'ocr')['measured_controls'],
                'Original Market notice viewport or OK differs')
        if identity != MARKETS[0]:
            require(lines == data['lines'], 'Original Market narrow OCR differs from audit')
        current['source']['market_notice_audit_sha256'] = MARKET_AUDIT_SHA
        current['displayed_market_deadline_year'] = deadline
        current['paint'] = [row('ok', 'OK', NOTICE_OK)] + [
            row(f'line-{i}', p.get('label', p.get('text')), p['bounds']) for i, p in enumerate(lines)]

    for identity in INTAKES:
        current = stages[identity]
        data = witness(identity, 'dust-cloud', stem=source_stem(identity))
        require(data['checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and (data['native_turn'], data['year']) == (current['native']['turn'], current['year']),
                'Original city intake source differs')
        current['intake_witness'] = dust_fields(data)

    first = audit(FIRST_POWER_AUDIT, FIRST_POWER_AUDIT_SHA)
    timeline = pinned(POWER_TIMELINE, POWER_TIMELINE_SHA)
    require(timeline['count_measured_notices'] == timeline['hive_power_displayed_delta'] == 13,
            'Original Power audit scope differs')
    for event in timeline['recorded_progress_and_notices']:
        _, identity, _ = power_stages(event)
        current = stages[identity]
        label = event['painted_headline']
        current['source']['power_timeline_sha256'] = POWER_TIMELINE_SHA
        current['paint'] = [row('build-report', label['text'], label['bounds']), row('ok', 'OK', event['measured_ok'])]
        current['original_builders'] = {'current_original_cities': [
            {'city_name': event['site_city'], 'city': event['city_phases'][1]}]}
    require(first['painted_headline'] == timeline['recorded_progress_and_notices'][0]['painted_headline']
            and [first['painted_ok'], 'OK'] in witness(FIRST_POWER, 'ocr')['measured_controls']
            and first['actual_original_ack'] == [511, 432]
            and first['reported_site'] == [14, 60]
            and first['phase_names'] == [FIRST_SETTLED, FIRST_POWER, POWER_SETTLED],
            'Original first Power notice audit differs')
    for identity, ending in zip(SURVEYS, timeline['report_endpoints'], strict=True):
        current = stages[identity]
        data = witness(identity, 'satellite-survey')
        require(data['checkpoint'] == identity + '.private.json'
                and data['checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and data['frame'] == frame_name(identity) and data['size'] == [1024, 768]
                and ending['source'] == {'name': identity + '.satellite-survey.private.json',
                                         'sha256': current['source']['satellite-survey_sha256']}
                and ending['original_frame_sha256'] == current['source']['frame_sha256'],
                'Original satellite summary source differs')
        current['satellite_survey'] = clean_survey(data)
        require(current['satellite_survey']['rows'] == clean_survey(data | {'rows': ending['rows']})['rows'],
                'Original Power audit and direct clean counters differ')
        current['paint'] = survey_paint(current['satellite_survey'])

    grid = audit(GRID_AUDIT, GRID_AUDIT_SHA)
    registry_audit = {x['checkpoint']: x for x in grid['original_registry']}
    for identity in REGISTRY_READS:
        current = stages[identity]
        data = witness(identity, 'named-project')
        require(data['checkpoint'] == identity + '.private.json'
                and data['checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and data['native_turn'] == current['native']['turn'] and data['original_source'] == executable,
                'Original Grid registry source differs')
        if data['checkpoint'] in registry_audit:
            require(data == registry_audit[data['checkpoint']], 'Original Grid direct registry and audit differ')
        current['named_project_readback'] = {key: data[key] for key in
            ('original_catalogue_id', 'original_catalogue_label', 'installed_at', 'all_queued_sites')}
    authorization = sealed(PAST_GRID + '.named-project.private.json')
    earlier_world = sealed(PAST_GRID + '.private.json')
    require(authorization == registry_audit[PAST_GRID + '.private.json']
            and authorization['installed_at'] is None
            and authorization['native_turn'] == earlier_world['native']['turn'] == 950
            and authorization['checkpoint_sha256'] == files[PAST_GRID + '.private.json']['sha256']
            and authorization['original_source'] == executable
            and authorization['all_queued_sites'] == [native_city(earlier_world['native'], 2, [32, 20])],
            'Original earlier Grid authorization differs')
    past_lines = sealed(PAST_GRID + '.ocr-lines.private.json')
    past_frame = frame_name(PAST_GRID)
    sealed(past_frame, binary=True)
    require(past_lines == grid['original_paint'][0] and past_lines['frame_sha256'] == files[past_frame]['sha256'],
            'Original earlier Grid authorization frame differs')
    data = witness(GRID, 'ocr-lines')
    require(data == grid['original_paint'][1] and [GRID_OK, 'OK'] in witness(GRID, 'ocr')['measured_controls']
            and grid['completion_ack'] == [511, 498] and grid['authorization_ack'] == [511, 432],
            'Original Grid completion glyph or input differs')
    stages[GRID]['paint'] = [row('ok', 'OK', GRID_OK)] + [
        row(f'line-{i}', p['label'], p['bounds']) for i, p in enumerate(data['lines'])]

    worked = pinned(WORKED, WORKED_SHA)
    require(worked['source_executable'] == executable, 'Original worked tile executable differs')
    worked_entries = []
    for entry in worked['stages']:
        identity = entry['source'].split('.')[0].upper()
        current = stages[identity]
        require(entry['source'] == source_stem(identity) + '.private.json'
                and entry['sha256'] == current['source']['checkpoint_sha256']
                and entry['native_turn'] == current['native']['turn'], 'Original worked tile checkpoint differs')
        for item in entry['worked']:
            check_tile(raw[identity], item['tile'], item['terrain'])
        worked_entries.append({'stage': identity, 'checkpoint_sha256': entry['sha256'],
                               'native_city': entry['native_city'], 'worked': entry['worked']})
    stages[worked_entries[-1]['stage']]['newly_worked_tile'] = worked['newly_worked']
    stages[worked_entries[-1]['stage']]['source']['worked_tiles_sha256'] = WORKED_SHA

    result = {
        'social': {'source_sha256': SOCIAL_SHA, 'proved_actions': SOCIAL_ACTIONS,
                   'first_research_credit': social['actual_first_research_credit'],
                   'concurrent_hive_before_after': social['original_concurrent_hive_policy']},
        'market': {'source_sha256': MARKET_AUDIT_SHA, 'first_source_sha256': FIRST_MARKET_SHA,
                   'notice_stages': list(MARKETS), 'probability_mechanics_stock': market['probability_mechanics_stock']},
        'power': {'source_sha256': POWER_TIMELINE_SHA, 'first_source_sha256': FIRST_POWER_AUDIT_SHA,
                  'notices': timeline['recorded_progress_and_notices'],
                  'first_native_boundaries': first['same_site_raw_production'],
                  'first_intakes': first['all_city_storage_intakes']},
        'grid': {'source_sha256': GRID_AUDIT_SHA, 'phases': grid['phases'],
                 'earlier_authorization': {
                     'checkpoint_sha256': files[PAST_GRID + '.private.json']['sha256'],
                     'frame_sha256': files[past_frame]['sha256'],
                     'registry_source_sha256': files[PAST_GRID + '.named-project.private.json']['sha256'],
                     'paint_source_sha256': files[PAST_GRID + '.ocr-lines.private.json']['sha256'],
                     'paint': past_lines['lines']}},
        'growth': {'source_sha256': WORKED_SHA, 'worked_tiles': worked_entries},
    }

    research_name = 'research-observed-my3051-my3061.private.json'
    research = sealed(research_name)
    require((research['first_year'], research['last_year']) == (3051, 3061)
            and research['executable_sha256'] == executable and research['definitions_name_by_observed_id'] == LABELS
            and [p['year'] for p in research['points']] == list(range(3051, 3062)), 'Original annual research differs')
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
           'provenance': CAMPAIGN_PROVENANCE | {'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA},
           'route': [stages[key] for key in ORDER], 'worlds': worlds, 'original_inputs': actions,
           'input_control_links': action_links(stages, actions),
           'save_receipts': saves, 'audit': result,
           'research_source': {'source_sha256': files[research_name]['sha256'], 'definition_labels': LABELS}}
    validate(doc)
    return doc


def validate(doc):
    """Check normalized T960 evidence without opening owner-private inputs."""
    require(doc.keys() == {'version', 'mode', 'coordinates', 'provenance', 'route', 'worlds', 'original_inputs',
                           'input_control_links', 'save_receipts', 'audit', 'research_source'}
            and doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['coordinates'] == COORDINATES and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA}, 'T960 scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(s['id'] for s in route) == ORDER and {s['world'] for s in route} == worlds.keys(),
            'Unexpected T960 route or world inventory')
    stages = {s['id']: s for s in route}
    require(doc['original_inputs'] == INPUTS
            and doc['input_control_links'] == action_links(stages, doc['original_inputs'])
            and doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) | {'receipt_sha256': SAVE_HASHES[values[0]]}
                                        for values in SAVES],
            'T960 input, measured control or save receipts differ')
    previous = None
    for stage in route:
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        settled = identity.startswith('MY')
        turn, modal, cities, count = ((int(identity[2:]) - 2100, 0, *SETTLED_COUNTS[int(identity[2:]) - 3051])
                              if settled else NAMED[identity])
        label_year = int(identity[2:] if settled else identity[11:15])
        require(stage['source_label_year'] == label_year and stage['year'] == 2100 + turn and native['turn'] == turn
                and stage['native'] == {'turn': turn, 'modal': modal, 'base_count': cities, 'unit_count': count}
                and (len(native['bases']), len(native['units'])) == (cities, count)
                and [p['id'] for p in native['players'] if p['alive']] == [1, 2]
                and {'checkpoint_sha256', 'frame_sha256'} <= source.keys()
                and all(key.endswith('_sha256') and SHA256.fullmatch(value) for key, value in source.items())
                and (not settled or source.get('paint_source_sha256') == FOLLOW_ON_SHA),
                'Invalid T960 stage, native clock or source')
        paint = stage['paint']
        require(len({p['id'] for p in paint}) == len(paint), 'Duplicate measured T960 element')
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
        validate_workers(native)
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
    require(audits.keys() == {'social', 'market', 'power', 'grid', 'growth'}, 'Original T960 audit inventory differs')
    validate_social(stages, worlds, audits['social'])
    validate_markets(stages, worlds, audits['market'])
    validate_power(stages, worlds, audits['power'])
    for identity in INTAKES:
        stage = stages[identity]
        validate_intakes(stage['intake_witness'], worlds[stage['world']])
    validate_grid(stages, worlds, audits['grid'])
    validate_growth(stages, worlds, audits['growth'])
    require(stages[FINAL]['source']['terminal_source_sha256'] == TERMINAL_HASH
            and stages[START]['world'] == stages['MY3051']['world']
            and stages[FINAL]['world'] == stages['MY3061']['world'], 'Original continuation seam differs')
    research = doc['research_source']
    require(research.keys() == {'source_sha256', 'definition_labels'}
            and SHA256.fullmatch(research['source_sha256']) and research['definition_labels'] == LABELS,
            'Original annual research receipt differs')
    for offset, labs in enumerate(LABS):
        stage = stages[f'MY{3051 + offset}']
        gaia, hive = worlds[stage['world']]['native']['players'][:2]
        require((gaia['research_target'], hive['research_target']) == (29, 88)
                and (gaia['research_accumulated'], hive['research_accumulated']) == labs
                and all(not change['acquired'] for change in stage['research_changes'].values()),
                'Original annual research differs')


def social_paint(paint):
    items = []
    for lane, data in paint['lanes'].items():
        for arrow in ('increase', 'decrease'):
            items.append(row(f'{lane}-{arrow}', f'{lane.title()} {arrow}', data[arrow])
                         | {'focused': arrow in data['highlighted_arrows']})
        items.append(row(f'{lane}-lock', f'{lane.title()} lock', data['lock']) | {'locked': data['locked']})
        caption = data['caption']
        items.append(row(f'{lane}-caption', caption['text'], caption['bounds']))
        for key in ('bar_track', 'bar_fill'):
            if data[key] is not None:
                items.append(row(f'{lane}-{key}', f'{lane.title()} {key.replace("_", " ")}', data[key]))
    items.extend(row(key, data['label'], data['bounds']) for key, data in paint['footer'].items())
    items.extend(row(key, data['text'], data['bounds']) for key, data in paint['estimates'].items())
    return items


def validate_social(stages, worlds, audit):
    require(audit['source_sha256'] == SOCIAL_SHA and audit['proved_actions'] == SOCIAL_ACTIONS
            and audit['first_research_credit'] == 9
            and stages[FIRST_SETTLED]['source']['allocation-reading_sha256'] == FIRST_ALLOCATION_SHA,
            'Original Social audit or first settlement receipt differs')
    require(len({stages[i]['world'] for i in (START, OPEN, CANCEL, REPORT, BASE_REPORT, REOPEN)}) == 1
            and stages[FIRST_SETTLED]['world'] == stages['MY3052']['world'],
            'Original Social opening, Cancel or baseline changed the native world')
    for identity in (*ALLOCATION, GRID_SETTLED, MARKET_SETTLED, FINAL):
        stage = stages[identity]
        data = stage['social_witness']
        world = worlds[stage['world']]
        allocations, policies = data['all_faction_allocations'], data['all_faction_policies']
        require(allocations.keys() == policies.keys() == {str(o) for o in range(1, 8)}
                and all(sum(p.values()) == 100 and p.keys() == {'economy', 'psych', 'labs'} for p in allocations.values())
                and data['raw_gaian_research'] == world['native']['players'][0]
                and {f'player:{owner}': p['energy'] for owner, p in policies.items()} == energies(world),
                'Original Social native allocations or treasury source differs')
        for field in data['original_gaian_city_energy_fields']:
            city = native_city(world['native'], 1, field['tile'])
            require(field['slot'] == city['runtime_id'] and field['native_doctor_codes'] == city['doctor_codes']
                    and field['nutrients'] == city['raw_nutrients'], 'Original city specialist or nutrient fields differ')
    baseline = stages[OPEN]['social_witness']
    before = stages[REOPEN]['social_witness']
    focused = stages[FOCUS]['social_witness']
    applied = stages[AFTER_APPLY]['social_witness']
    settled = stages[FIRST_SETTLED]['social_witness']
    require(before['all_faction_allocations'] == baseline['all_faction_allocations']
            and focused['all_faction_allocations'] == applied['all_faction_allocations']
                == baseline['all_faction_allocations'] | {'1': {'economy': 40, 'psych': 0, 'labs': 60}}
            and baseline['all_faction_allocations']['1'] == {'economy': 50, 'psych': 0, 'labs': 50}
            and focused['all_faction_policies'] == applied['all_faction_policies'] == baseline['all_faction_policies']
            and before['draft'] == focused['draft'] == baseline['draft'],
            'Original Social arrow, policy or apply phase differs')
    for identity, labs in ((OPEN, [3, 5]), (REOPEN, [3, 5]), (FOCUS, [4, 5]),
                            (AFTER_APPLY, [4, 5]), (FIRST_SETTLED, [4, 5])):
        data = stages[identity]['social_witness']
        require([c['tile'] for c in data['original_gaian_city_energy_fields']] == [[0, 38], [4, 38]]
                and [c['labs'] for c in data['original_gaian_city_energy_fields']] == labs,
                'Original per-city Social lab fields differ')
    for identity in (OPEN, REOPEN, FOCUS):
        data = stages[identity]['social_witness']
        registered = data['registered']
        widgets = registered['allocation_widgets']
        expected = {f'{lane}-{role}' for lane in ('economy', 'psych', 'labs') for role in ('increase', 'decrease', 'lock')}
        require(data['original_native_open'] is True and len(widgets) == 9
                and expected == {w['id'] for w in widgets}
                and registered['allocation_locks'] == {'economy': False, 'psych': False, 'labs': False},
                'Original Social arrow and lock registry differs')
        for widget in widgets:
            local, viewport = widget['local_bounds'], widget['viewport_bounds']
            require(widget['parent'] == 'lower-hud' and widget['subtree_visible']
                    and viewport == [local[0], local[1] + 511, local[2], local[3] + 511]
                    and any(p['id'] == widget['id'] and p['bounds'] == viewport for p in stages[identity]['paint']),
                    'Original measured and native Social allocation bounds differ')
        for key in ('ok', 'cancel'):
            matches = [p for p in stages[identity]['paint'] if p['id'] == key]
            # Cancel is physically registered in the audit's footer paint even when the native registry omits it.
            require(len(matches) == 1 and matches[0]['bounds'] ==
                    ([265, 515, 427, 535] if key == 'ok' else [595, 515, 757, 535]),
                    'Original Social footer control differs')
    require(row('breakthrough_estimate', 'BREAKTHROUGHS: 28 TURNS', [270, 642, 400, 653]) in stages[OPEN]['paint']
            and row('breakthrough_estimate', 'BREAKTHROUGHS: 25 TURNS', [270, 642, 400, 653]) in stages[FOCUS]['paint']
            and stages[REPORT]['lab_report_rate'] == 8 and stages[SUMMARY]['lab_report_rate'] == 9
            and row('lab-rate-digit', '8', [714, 606, 718, 613]) in stages[REPORT]['paint']
            and row('lab-rate-digit', '9', [713, 606, 718, 613]) in stages[SUMMARY]['paint'],
            'Original Social estimates or Laboratory report rate differs')
    require([(r['raw_gaian_research']['research_target'], r['raw_gaian_research']['research_accumulated'],
              r['all_faction_policies']['1']['energy']) for r in (baseline, applied, settled)]
            == [(29, 13, 119), (29, 13, 119), (29, 22, 112)], 'Original first settled Social credit differs')
    old, new = baseline['all_faction_policies']['2'], settled['all_faction_policies']['2']
    require(audit['concurrent_hive_before_after'] == [old, new]
            and (old['models'], new['models'], old['pending_models'], new['pending_models']) ==
              ([1, 2, 2, 3], [1, 2, 1, 3], [1, 2, 1, 3], [1, 2, 2, 3])
            and old['ratings'] == new['pending_ratings'] and old['pending_ratings'] == new['ratings']
            and (old['energy'], new['energy']) == (1094, 1453), 'Original concurrent Hive policy differs')


def validate_markets(stages, worlds, audit):
    require(audit['source_sha256'] == MARKET_AUDIT_SHA and audit['first_source_sha256'] == FIRST_MARKET_SHA
            and audit['notice_stages'] == list(MARKETS)
            and audit['probability_mechanics_stock'] == [a[0] for a in LABS]
            and stages[FINAL]['source']['market-campaign_sha256'] == FINAL_MARKET_SHA, 'Original Market audit differs')
    for identity, (deadline, stake, treasury) in zip(MARKET_READS, (
            (972, 1374, 16), (972, 1374, 16), (972, 1374, 270), (972, 1374, 497),
            (977, 1337, 230), (977, 1337, 230), (980, 1374, 444), (980, 1374, 564)), strict=True):
        stage = stages[identity]
        world = worlds[stage['world']]
        data = stage['market_witness']
        require(data['faction_market_native_fields'] == {
            f'player:{o}': {'deadline_turn': deadline if o == 2 else 0, 'stake': stake if o == 2 else 0}
            for o in range(1, 8)} and data['faction_energy'] == energies(world)
            and data['faction_energy']['player:2'] == treasury
            and data['actual_diplomacy_context']['modal'] == stage['native']['modal'],
            'Original native Market stake, date, treasury or modal differs')
        headquarters = data['original_installed_headquarters']
        require(len(headquarters) == 2 and
                {(x['name'], x['owner'], x['native_base_slot'], tuple(x['tile'])) for x in headquarters}
                == {('The Hive', 2, 0, (1, 3)), ('Children of Earth', 1, 38, (0, 38))}
                and all(x['native_base'] == native_city(world['native'], x['owner'], x['tile'])
                        for x in headquarters), 'Original Market headquarters differ')
    for identity, year in zip(MARKETS, (3072, 3077, 3080), strict=True):
        stage = stages[identity]
        require(stage['displayed_market_deadline_year'] == year and row('ok', 'OK', NOTICE_OK) in stage['paint']
                and any(str(year) in p['label'] and p['bounds'] == [389, 333, 718, 348] for p in stage['paint']),
                'Original displayed Market deadline or notice control differs')


def power_stages(event):
    year = event['year']
    builder = {'SOCIETY GRID': ('society-grid', [17, 13]), 'U.N. HEADQUARTERS': ('uhq', [14, 60])}
    suffix, tile = builder[event['site_city']]
    require(event['site'] == tile and event['site_owner'] == 2, 'Original Power builder differs')
    pending = FIRST_POWER if year == 3053 else f'campaign-my{year}-hive-{suffix}-power-notice'
    return f'MY{year-1}', pending, f'MY{year}'


def survey_counts(survey, nessus, power):
    require(survey['summary_selected'] is True and survey['caption'] == 'GAIAN SATELLITE SURVEY'
            and survey['scope'] == 'visible original satellite report, top-left half-open viewport pixels'
            and [r['owner'] for r in survey['rows']] == list(range(1, 8)), 'Original Survey scope differs')
    nonzero = {(1, SKY_COLUMN): 1, (1, ORBITAL_COLUMN): 1, (2, SKY_COLUMN): 15,
               (2, 'Nessus Mining Station'): nessus, (2, ORBITAL_COLUMN): power}
    colors = {SKY_COLUMN: [[116, 156, 56]], ORBITAL_COLUMN: [[224, 156, 28]],
              'Nessus Mining Station': [[144, 184, 228]]}
    for owner in survey['rows']:
        require(owner.keys() == {'owner', 'label', 'counters'}
                and tuple(c['column'] for c in owner['counters']) == COLUMNS, 'Original Survey columns differ')
        for counter in owner['counters']:
            column = counter['column']
            count = nonzero.get((owner['owner'], column), 0)
            require(counter.keys() == {'column', 'ocr', 'bounds', 'ink_rgb'}
                    and counter['ocr'] == (str(count) if count else ('OO' if column == 'Orbital Defense Pod' else '0'))
                    and counter['ink_rgb'] == (colors[column] if count else [[128, 128, 128]]),
                    'Original whitelisted Satellite Survey counter differs')
            row('counter', counter['ocr'], counter['bounds'])



def validate_intakes(witness, world):
    rows = witness['city_stored_intakes']
    require(witness.keys() == {'stored_dust_cloud_word', 'native_treasuries', 'city_stored_intakes'}
            and witness['native_treasuries'] == energies(world)
            and len(rows) == len(world['native']['bases']) == 40
            and [(r['slot'], r['owner'], r['tile']) for r in rows] ==
                [(c['runtime_id'], c['owner'], [c['x'], c['y']]) for c in world['native']['bases']]
            and all(r['intake'].keys() == {'nutrients', 'minerals', 'energy'}
                    and all(type(v) is int for v in r['intake'].values()) for r in rows),
            'Original forty-city stored intake inventory differs')


def validate_power(stages, worlds, audit):
    require(audit['source_sha256'] == POWER_TIMELINE_SHA and audit['first_source_sha256'] == FIRST_POWER_AUDIT_SHA
            and len(audit['notices']) == 13 and {power_stages(e)[1] for e in audit['notices']} == set(POWER_ORDER),
            'Original Power notice inventory differs')
    for event in audit['notices']:
        ordered = power_stages(event)
        identity = ordered[1]
        stage = stages[identity]
        sources = []
        for key, observed in zip(ordered, event['city_phases'], strict=True):
            current = stages[key]
            require(observed == native_city(worlds[current['world']]['native'], 2, event['site']),
                    'Original Power builder city differs')
            sources.append({'name': source_stem(key) + '.private.json', 'sha256': current['source']['checkpoint_sha256']})
        sources.append({'name': frame_name(identity), 'sha256': stage['source']['frame_sha256']})
        headline = event['painted_headline']
        bounds = [389, 293, 748 if event['site'] == [17, 13] else 789, 308]
        require(sources == event['sources']
                and event['clocks'] == [stages[key]['native']['turn'] for key in ordered]
                and event['actors'] == [stages[key]['native']['unit_count'] for key in ordered]
                and headline == {'text': f"{event['site_city']} (HIVE) BUILDS ORBITAL POWER TRANSMITTER.",
                                 'bounds': bounds}
                and event['measured_ok'] == NOTICE_OK and event['actual_original_ack'] == [511, 432]
                and stage['source']['power_timeline_sha256'] == POWER_TIMELINE_SHA
                and stage['paint'] == [row('build-report', headline['text'], bounds), row('ok', 'OK', NOTICE_OK)]
                and stage['original_builders']['current_original_cities'] ==
                    [{'city_name': event['site_city'], 'city': event['city_phases'][1]}],
                'Original Power notice frame or geometry differs')
    for identity, counts in zip(SURVEYS, ((14, 0), (15, 1), (15, 13)), strict=True):
        stage = stages[identity]
        survey_counts(stage['satellite_survey'], *counts)
        require(stage['paint'] == survey_paint(stage['satellite_survey']), 'Original Survey paint differs')
    for identity, city, rows, energy in zip(
            (FIRST_SETTLED, FIRST_POWER, POWER_SETTLED), audit['first_native_boundaries'], audit['first_intakes'],
            (34, 34, 35), strict=True):
        stage = stages[identity]
        world = worlds[stage['world']]
        validate_intakes(stage['intake_witness'], world)
        require(city == native_city(world['native'], 2, [14, 60])
                and stage['intake_witness']['city_stored_intakes'] == rows
                and intake(rows, 2, [14, 60])['energy'] == energy,
                'Original observed first Power builder or stored energy differs')


def validate_grid(stages, worlds, audit):
    earlier = audit['earlier_authorization']
    require(audit['source_sha256'] == GRID_AUDIT_SHA
            and all(SHA256.fullmatch(earlier[key]) for key in
                    ('checkpoint_sha256', 'frame_sha256', 'registry_source_sha256', 'paint_source_sha256'))
            and any('The Planetary Energy Grid' in p['label'] for p in earlier['paint']),
            'Original Grid audit or prior authorization differs')
    sequence = (PAST_GRID, 'MY3051', 'MY3052', POWER_SETTLED, 'MY3054', GRID, GRID_SETTLED)
    for identity, phase, stock in zip(sequence, audit['phases'], (1, 1, 67, 165, 303, 51, 51), strict=True):
        city = phase['same_city']
        turn = 950 if identity == PAST_GRID else stages[identity]['native']['turn']
        require((phase['source'], phase['native_turn']) == (source_stem(identity), turn)
                and (city['runtime_id'], city['owner'], city['x'], city['y'], city['project_id'], city['raw_minerals'])
                == (1, 2, 32, 20, -26 if identity == GRID_SETTLED else -106, stock),
                'Original Grid native queue phase differs')
        if identity != PAST_GRID:
            native = worlds[stages[identity]['world']]['native']
            require(city == native_city(native, 2, [32, 20]), 'Original Grid city differs from world')
    for identity in REGISTRY_READS:
        stage = stages[identity]
        data = stage['named_project_readback']
        world = worlds[stage['world']]
        expected = None if identity in (START, POWER_SETTLED) else {
            'name': 'Sparta Command', 'state': native_city(world['native'], 2, [32, 20])}
        require(data == {'original_catalogue_id': 106, 'original_catalogue_label': 'The Planetary Energy Grid',
                         'installed_at': expected,
                         'all_queued_sites': [c for c in world['native']['bases'] if c['project_id'] == -106]},
                'Original pre/post Grid registry differs')
    require(stages[GRID]['native']['turn'] == 954 and stages[GRID]['source_label_year'] == 3055
            and row('line-0', 'Sparta Command (Hive) builds The Planetary Energy Grid.', [389, 459, 788, 474])
            in stages[GRID]['paint'] and row('ok', 'OK', GRID_OK) in stages[GRID]['paint'],
            'Original Grid build modal clock or acknowledgement differs')


def validate_growth(stages, worlds, audit):
    require(audit['source_sha256'] == WORKED_SHA and [s['stage'] for s in audit['worked_tiles']] == ['MY3058', 'MY3059'],
            'Original capital growth scope differs')
    for entry, (population, workers, mask) in zip(audit['worked_tiles'], ((10, 8, 511), (11, 9, 1023)), strict=True):
        stage = stages[entry['stage']]
        city = entry['native_city']
        require(entry['checkpoint_sha256'] == stage['source']['checkpoint_sha256']
                and city == native_city(worlds[stage['world']]['native'], 1, [0, 38])
                and (city['population'], city['workers'], city['worked_mask']) == (population, workers, mask)
                and [t['bit'] for t in entry['worked']] == list(range(workers + 1))
                and all(t['tile'] == [t['terrain']['x'], t['terrain']['y']] and native_tile(*t['tile'])
                        for t in entry['worked']), 'Original capital growth or worked terrain differs')
    require(stages['MY3059']['newly_worked_tile'] == audit['worked_tiles'][-1]['worked'][-1]
            and stages['MY3059']['newly_worked_tile']['tile'] == [2, 36],
            'Original capital new worked tile differs')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T960 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    parser.add_argument('--expected-sha256', help='Accepted normalized archive digest, once independently pinned')
    args = parser.parse_args()
    require(not args.out.resolve().is_relative_to(args.root.resolve()), 'Output must be outside the owner seal')
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(args.expected_sha256 is None or args.expected_sha256 == digest, 'Projected T960 digest differs')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
