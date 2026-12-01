"""Project and validate the owner-sealed original Crossfire T1010–T1020 continuation."""

import argparse
from collections import Counter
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
from state_trace.post_retirement_t1010_extract import checked_city_byte

MANIFEST_SHA = 'e619adc8d7320e18418bb21e74d258b48caaad130b8608249b067a7ef9947817'
FOLLOW_ON_SHA = '33f5e3be4ffb431e268fd185424340f25becb6b0fadcffd7906f015bf995e139'
TAR_SHA = '96ace90efa85c6535440650df2b01f9cd9f02f9eea930cfaac86371a298472b3'
RESERVE_AUDIT = 'campaign-my3117-original-hive-quarter-reserve-observations-t1020-audit.private.json'
RESERVE_AUDIT_SHA = '25d13179a75a85c032c18395d4493106c8e9ec578b1e6ced4c26056d7e8f78b3'
MARKET_AUDIT = 'campaign-my3121-hive-market-original-t1020-audit.private.json'
MARKET_AUDIT_SHA = '15a51e7d64eeb8989546547e98764fe66aa1a50c52ae1503460da528113c256a'
CENSUS_AUDIT = 'campaign-my3121-original-post-haze-and-hive-census-t1020-audit.private.json'
CENSUS_AUDIT_SHA = '8fbc31f26804c778bb2f688ea0ea43efdbc638f5adc38addab75d5c06068f046'
SAVE_NAMED = 'campaign-my3121-original-four-digit-save-named.private.json'
SAVE_NAMED_SHA = 'bb3763f3498aa2de0e561f6835181a94d1391971d7955af518be0d424bdfb9c8'
SAVE_BEFORE = 'campaign-my3121-original-four-digit-save-before.private.json'
SAVE_BEFORE_SHA = '697131cc9aed01e1610b1f5ce1ec4de6d928c931e4ceab302a4ff8e95545b526'
SAVE_HANDOFF = 'campaign-my3111-original-t1020-save-handoff.private.json'
SAVE_HANDOFF_SHA = 'e8abb2970cbc8dc4de4c80bcede37f7e602965c8d30858f5efef1f034c48c00d'
NAMED = {'campaign-my3111-t1010-verified-map': (1011, 0, 40, 772),
 'campaign-my3112-gaian-children-riots-proceed-selected-t1020': (1012, 1, 40, 787),
 'campaign-my3112-gaian-children-riots-t1020': (1012, 1, 40, 787),
 'campaign-my3112-hive-market-initiative-notice-t1020': (1011, 1, 40, 788),
 'campaign-my3112-hive-orbital-sheng-ji-yang-base-geosync-t1020': (1011, 1, 40, 788),
 'campaign-my3113-gaian-children-riots-proceed-selected-t1020': (1013, 1, 40, 801),
 'campaign-my3113-gaian-children-riots-t1020': (1013, 1, 40, 801),
 'campaign-my3113-hive-market-initiative-notice-t1020': (1012, 1, 40, 801),
 'campaign-my3114-gaian-children-riots-proceed-selected-t1020': (1014, 1, 40, 818),
 'campaign-my3114-gaian-children-riots-t1020': (1014, 1, 40, 818),
 'campaign-my3114-hive-market-initiative-notice-t1020': (1013, 1, 40, 818),
 'campaign-my3115-gaian-children-riots-proceed-selected-t1020': (1015, 1, 40, 834),
 'campaign-my3115-gaian-children-riots-t1020': (1015, 1, 40, 834),
 'campaign-my3115-hive-market-initiative-notice-t1020': (1014, 1, 40, 834),
 'campaign-my3116-gaian-children-riots-proceed-selected-t1020': (1016, 1, 40, 850),
 'campaign-my3116-gaian-children-riots-t1020': (1016, 1, 40, 850),
 'campaign-my3116-hive-market-initiative-notice-t1020': (1015, 1, 40, 850),
 'campaign-my3117-gaian-children-riots-proceed-selected-t1020': (1017, 1, 40, 866),
 'campaign-my3117-gaian-children-riots-t1020': (1017, 1, 40, 866),
 'campaign-my3117-hive-market-initiative-notice-t1020': (1016, 1, 40, 866),
 'campaign-my3117-hive-orbital-plex-anthill-geosync-t1020': (1016, 1, 40, 866),
 'campaign-my3118-gaian-children-riots-proceed-selected-t1020': (1018, 1, 40, 883),
 'campaign-my3118-gaian-children-riots-t1020': (1018, 1, 40, 883),
 'campaign-my3118-hive-market-initiative-notice-t1020': (1017, 1, 40, 883),
 'campaign-my3119-gaian-children-riots-proceed-selected-t1020': (1019, 1, 40, 897),
 'campaign-my3119-gaian-children-riots-t1020': (1019, 1, 40, 897),
 'campaign-my3119-hive-market-initiative-notice-t1020': (1018, 1, 40, 897),
 'campaign-my3119-hive-orbital-chairmans-burrow-geosync-t1020': (1018, 1, 40, 890),
 'campaign-my3120-gaian-children-riots-proceed-selected-t1020': (1020, 1, 40, 913),
 'campaign-my3120-gaian-children-riots-t1020': (1020, 1, 40, 913),
 'campaign-my3120-hive-market-initiative-notice-t1020': (1019, 1, 40, 913),
 'campaign-my3121-gaian-children-riots-proceed-selected-t1020': (1021, 1, 40, 928),
 'campaign-my3121-gaian-children-riots-t1020': (1021, 1, 40, 928),
 'campaign-my3121-hive-market-initiative-notice-t1020': (1020, 1, 40, 928),
 'campaign-my3121-t1020-verified-map': (1021, 0, 40, 928),
 'save-1020-confirmed': (1021, 0, 40, 928),
 'save-1020-named': (1021, 1, 40, 928)}
SETTLED_COUNTS = ((40, 772),
 (40, 787),
 (40, 801),
 (40, 818),
 (40, 834),
 (40, 850),
 (40, 866),
 (40, 883),
 (40, 897),
 (40, 913),
 (40, 928))
INPUTS = [{'index': 3657, 'action': 'click', 'point': [437, 512], 'native_year': 3111},
 {'index': 3658, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3111},
 {'index': 3660, 'action': 'click', 'point': [511, 432], 'native_year': 3111},
 {'index': 3662, 'action': 'click', 'point': [511, 432], 'native_year': 3112},
 {'index': 3664, 'action': 'click', 'point': [511, 452], 'native_year': 3112},
 {'index': 3665, 'action': 'click', 'point': [675, 482], 'native_year': 3112},
 {'index': 3667, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3112},
 {'index': 3669, 'action': 'click', 'point': [511, 432], 'native_year': 3113},
 {'index': 3671, 'action': 'click', 'point': [511, 452], 'native_year': 3113},
 {'index': 3672, 'action': 'click', 'point': [675, 482], 'native_year': 3113},
 {'index': 3674, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3113},
 {'index': 3676, 'action': 'click', 'point': [511, 432], 'native_year': 3114},
 {'index': 3678, 'action': 'click', 'point': [511, 452], 'native_year': 3114},
 {'index': 3679, 'action': 'click', 'point': [675, 482], 'native_year': 3114},
 {'index': 3681, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3114},
 {'index': 3683, 'action': 'click', 'point': [511, 432], 'native_year': 3115},
 {'index': 3685, 'action': 'click', 'point': [511, 452], 'native_year': 3115},
 {'index': 3686, 'action': 'click', 'point': [675, 482], 'native_year': 3115},
 {'index': 3688, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3115},
 {'index': 3690, 'action': 'click', 'point': [511, 432], 'native_year': 3116},
 {'index': 3692, 'action': 'click', 'point': [511, 452], 'native_year': 3116},
 {'index': 3693, 'action': 'click', 'point': [675, 482], 'native_year': 3116},
 {'index': 3695, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3116},
 {'index': 3697, 'action': 'click', 'point': [511, 432], 'native_year': 3116},
 {'index': 3699, 'action': 'click', 'point': [511, 432], 'native_year': 3117},
 {'index': 3701, 'action': 'click', 'point': [511, 452], 'native_year': 3117},
 {'index': 3702, 'action': 'click', 'point': [675, 482], 'native_year': 3117},
 {'index': 3704, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3117},
 {'index': 3706, 'action': 'click', 'point': [511, 432], 'native_year': 3118},
 {'index': 3708, 'action': 'click', 'point': [511, 452], 'native_year': 3118},
 {'index': 3709, 'action': 'click', 'point': [675, 482], 'native_year': 3118},
 {'index': 3711, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3118},
 {'index': 3713, 'action': 'click', 'point': [511, 432], 'native_year': 3118},
 {'index': 3715, 'action': 'click', 'point': [511, 432], 'native_year': 3119},
 {'index': 3717, 'action': 'click', 'point': [511, 452], 'native_year': 3119},
 {'index': 3718, 'action': 'click', 'point': [675, 482], 'native_year': 3119},
 {'index': 3720, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3119},
 {'index': 3722, 'action': 'click', 'point': [511, 432], 'native_year': 3120},
 {'index': 3724, 'action': 'click', 'point': [511, 452], 'native_year': 3120},
 {'index': 3725, 'action': 'click', 'point': [675, 482], 'native_year': 3120},
 {'index': 3727, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3120},
 {'index': 3729, 'action': 'click', 'point': [511, 432], 'native_year': 3121},
 {'index': 3731, 'action': 'click', 'point': [511, 452], 'native_year': 3121},
 {'index': 3732, 'action': 'click', 'point': [675, 482], 'native_year': 3121}]
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]}
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
SAVES = ((1010, 1011, 3111, 268148, 'b93b80c1ea3c1b2077551e5bb7fa88eb42bf3b4ebc22c8122bdcc4d9d6ff9bef'),
 (1020, 1021, 3121, 276260, '5e06c9305ab38f70c919e209246b93909a747d804c8361bacad2fc2cb4cd66b5'))
SAVE_HASHES = {1010: '09ed55a820c9dd48f08b05a477401e16b4a648adbb3d18bc927dc5dd454903fb',
 1020: '97163f26bd5741c31031f462438a91808702add1a70067c6965c821dc0be18db'}
TERMINAL_HASH = '0b536756774242462007eef3025fc200e027f9bb080115442ae0196224c8e984'
LABELS = {'19': 'Matter Compression', '88': 'Transcendent Thought'}
LABS = (((19, 128), (88, 1866)),
 ((19, 139), (88, 1866)),
 ((19, 150), (88, 1866)),
 ((19, 161), (88, 1904)),
 ((19, 172), (88, 1911)),
 ((19, 183), (88, 1914)),
 ((19, 194), (88, 1918)),
 ((19, 205), (88, 1918)),
 ((19, 216), (88, 1918)),
 ((19, 227), (88, 1922)),
 ((19, 238), (88, 1922)))
MARKET_ACKS = (3662, 3669, 3676, 3683, 3690, 3699, 3706, 3715, 3722, 3729)
MARKET_TREASURIES = (27365, 29115, 31168, 33193, 35168, 37025, 11438, 13347, 15633, 17818)
MARKET_SETTLED_VALUES = ((1030, 1000, 25764),
 (1031, 1000, 27435),
 (1032, 1000, 29115),
 (1033, 1000, 31168),
 (1034, 1000, 33193),
 (1035, 1000, 35168),
 (1036, 1000, 9256),
 (1037, 1000, 11438),
 (1038, 1000, 13347),
 (1039, 1000, 15633),
 (1040, 1000, 17818))

START = 'campaign-my3111-t1010-verified-map'
FINAL = 'campaign-my3121-t1020-verified-map'
NAMED_SAVE_STAGE = 'save-1020-named'
CONFIRMED_SAVE_STAGE = 'save-1020-confirmed'
PRIOR_PATH = Path(__file__).with_name('post-retirement-campaign-observations') / 'citizen-gaian-my3111.json'
PRIOR_ARCHIVE_SHA = '4bae27258d7b39bc507a71db49b01e67b9a060be372adb10f497316ebdd2c588'
PRIOR_NAMED = 'save-1010-named-second'
PRIOR_FRAME_SHA = '206b535a98285b274c5f879b1f0aa5b568946df8bf5c7a3da3592e6e652ee050'
PRIOR_NAMED_PROOF = {'name': 'campaign-my3111-original-four-digit-save-named.private.json',
                     'sha256': 'ed57756a5eec51ba5cd7a1846d77375edf7fedeb1d64fb36850b0f78dc35e109'}
CURRENT_FRAME_SHA = 'f38ca1a44c4eea06ab01385fe261af9860804ebf2556d2af26f820a39ada7788'
MARKETS = tuple(f'campaign-my{year}-hive-market-initiative-notice-t1020' for year in range(3112, 3122))
SETTLED_MARKETS = (START, *(f'MY{y}' for y in range(3112, 3122)))
MARKET_READS = (*SETTLED_MARKETS, *MARKETS, FINAL)
NOTICE_OK = [182, 422, 840, 442]
LINKS = tuple((i, stage, 'ok') for i, stage in zip(MARKET_ACKS, MARKETS, strict=True))
ORBITAL = {
    3112: 'campaign-my3112-hive-orbital-sheng-ji-yang-base-geosync-t1020',
    3117: 'campaign-my3117-hive-orbital-plex-anthill-geosync-t1020',
    3119: 'campaign-my3119-hive-orbital-chairmans-burrow-geosync-t1020',
}
ORDER = ('MY3111', START, *(key for year in range(3112, 3122) for key in (
    *((ORBITAL[year],) if year in ORBITAL else ()),
    MARKETS[year - 3112],
    f'campaign-my{year}-gaian-children-riots-t1020',
    f'campaign-my{year}-gaian-children-riots-proceed-selected-t1020',
    f'MY{year}',
)), NAMED_SAVE_STAGE, CONFIRMED_SAVE_STAGE, FINAL)
RESERVE_VALUES = ((983, 2768, 692, 1002), (1000, 26985, 6746, 1019), (1017, 37025, 9256, 1036))
GAIAN_INTAKES = [{'tile': [0, 38], 'intake': [42, 2, 4]}, {'tile': [4, 38], 'intake': [24, 2, 3]}]
PROTOTYPE_131 = {'slot': 131, 'name': 'ECM Stasis Garrison', 'chassis': 0, 'weapon': 1, 'armor': 8,
                 'reactor': 4, 'capacity': 0, 'cost': 6, 'abilities': 262656, 'obsolete': 0,
                 'flags': 5, 'prototyped': True}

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
            'Expected an owner-only T1020 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']
    require(isinstance(files, dict) and len(files) == 166
            and all(name not in ('', '.', '..') and Path(name).name == name and isinstance(entry, dict)
                    and type(entry.get('bytes')) is int and entry['bytes'] > 0
                    and isinstance(entry.get('sha256'), str) and SHA256.fullmatch(entry['sha256'])
                    for name, entry in files.items()), 'Invalid T1020 sealed source inventory')

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        path = root / name
        require(path.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(path, entry['sha256'], binary=binary)

    proof_name = 'post-retirement-follow-on-1020.private.json'
    require(files[proof_name]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T1020 follow-on receipt')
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
    require(stages.keys() == {f'MY{y}' for y in range(3111, 3122)}, 'Unexpected T1020 settlement range')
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
        'reserve': project_reserve(pinned(RESERVE_AUDIT, RESERVE_AUDIT_SHA), files, sealed),
        'census': project_census(pinned(CENSUS_AUDIT, CENSUS_AUDIT_SHA), stages, witness),
    }
    for year in range(3112, 3122):
        for suffix in ('riots', 'riots-proceed-selected'):
            identity = f'campaign-my{year}-gaian-children-{suffix}-t1020'
            stages[identity]['city_witness'] = {'base': native_city(raw[identity]['native'], 1, [0, 38])}

    current = stages['MY3121']
    data = witness('MY3121', 'dust-cloud', stem='my3121')
    require(data['checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and (data['native_turn'], data['year']) == (1021, 3121), 'Original intake source differs')
    current['intake_witness'] = dust_fields(data)
    data = witness('MY3121', 'living-refinery-and-aerospace', stem='my3121', frame_key='source_frame_sha256')
    require(data['source_checkpoint'] == 'my3121.private.json' and data['source_frame'] == 'my3121-map.png'
            and data['source_checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and data['source_original_session_sha256'] == SESSION_SHA
            and (data['native_turn'], data['actual_year']) == (1021, 3121), 'Original final queue source differs')
    current['project_readback'] = {key: data[key] for key in (
        'original_catalogue_labels', 'project_id', 'project_location_slot', 'city_queues_and_names')}
    research_name = 'research-observed-my3111-my3121.private.json'
    research = sealed(research_name)
    require((research['first_year'], research['last_year']) == (3111, 3121)
            and research['executable_sha256'] == executable and research['definitions_name_by_observed_id'] == LABELS
            and [p['year'] for p in research['points']] == list(range(3111, 3122)), 'Original annual research differs')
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
        if turn == 1010:
            stages[START]['paint_witnesses'] = [seam_frame(prior_archive, receipt, stages[START], journal[3657])]
            result['seam_input'] = seam_input()
        if turn == 1020:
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
    """Check normalized T1020 evidence without opening owner-private inputs."""
    require(doc.keys() == {'version', 'mode', 'coordinates', 'provenance', 'route', 'worlds', 'original_inputs',
                           'input_control_links', 'save_receipts', 'audit', 'research_source'}
            and doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['coordinates'] == COORDINATES and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA,
                'owner_reported_tar_sha256': TAR_SHA}, 'T1020 scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(s['id'] for s in route) == ORDER and {s['world'] for s in route} == worlds.keys(),
            'Unexpected T1020 route or world inventory')
    stages = {s['id']: s for s in route}
    require(doc['original_inputs'] == INPUTS
            and doc['input_control_links'] == action_links(stages, doc['original_inputs'])
            and doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) | {'receipt_sha256': SAVE_HASHES[values[0]]}
                                        for values in SAVES],
            'T1020 input, measured control or save receipts differ')
    previous = None
    for stage in route:
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        settled = identity.startswith('MY')
        turn, modal, cities, count = ((int(identity[2:]) - 2100, 0, *SETTLED_COUNTS[int(identity[2:]) - 3111])
                              if settled else NAMED[identity])
        display_year = source_label_year(identity)
        require(stage['source_label_year'] == display_year and stage['year'] == 2100 + turn and native['turn'] == turn
                and stage['native'] == {'turn': turn, 'modal': modal, 'base_count': cities, 'unit_count': count}
                and (len(native['bases']), len(native['units'])) == (cities, count)
                and [p['id'] for p in native['players'] if p['alive']] == [1, 2]
                and {'checkpoint_sha256', 'frame_sha256'} <= source.keys()
                and all(key.endswith('_sha256') and SHA256.fullmatch(value) for key, value in source.items())
                and (not settled or source.get('paint_source_sha256') == FOLLOW_ON_SHA),
                f'Invalid T1020 stage, native clock or source at {identity}')
        validate_workers(native)
        paint = stage['paint']
        require(len({p['id'] for p in paint}) == len(paint), 'Duplicate measured T1020 element')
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
    require(audits.keys() == {'market', 'reserve', 'census', 'seam_input', 'save_game'},
            'Original T1020 audit inventory differs')
    validate_markets(stages, worlds, audits['market'])
    validate_reserve(audits['reserve'], stages)
    validate_census(audits['census'], stages, worlds)
    validate_seam(stages, audits['seam_input'], doc['original_inputs'])
    validate_save(stages, audits['save_game'], doc['original_inputs'])
    require(stages[FINAL]['source']['terminal_source_sha256'] == TERMINAL_HASH
            and stages[START]['world'] == stages['MY3111']['world']
            and stages[FINAL]['world'] == stages['MY3121']['world'], 'Original continuation seam differs')
    validate_intakes(stages['MY3121']['intake_witness'], worlds[stages[FINAL]['world']])
    project = stages['MY3121']['project_readback']
    require(project['project_id'] == 93
            and all(queue_fields(q) in worlds[stages[FINAL]['world']]['queues'] for q in project['city_queues_and_names']),
            'Original final queue and named project differ')
    research = doc['research_source']
    require(research.keys() == {'source_sha256', 'definition_labels'}
            and SHA256.fullmatch(research['source_sha256']) and research['definition_labels'] == LABELS,
            'Original annual research receipt differs')
    for offset, labs in enumerate(LABS):
        stage = stages[f'MY{3111 + offset}']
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
    for key, year, treasury in zip(MARKETS, range(3131, 3141), MARKET_TREASURIES, strict=True):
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
    for key in ('MY3121', FINAL):
        readback = stages[key]['market_witness']
        require(readback['faction_energy']['player:2'] == 17818
                and readback['faction_market_native_fields']['player:2'] == {'deadline_turn': 1040, 'stake': 1000},
                'Original terminal Market readback differs')


def scoped_actions(original_actions):
    wanted = {row['index'] for row in INPUTS}
    actions = [normalize_action(entry) for entry in original_actions if entry['index'] in wanted]
    require(actions == INPUTS, 'Original scoped input journal differs')
    return actions

def source_label_year(identity):
    if identity in (NAMED_SAVE_STAGE, CONFIRMED_SAVE_STAGE):
        return 3121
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
    require((before['native_turn'], before['completed'], before['source']) == (1021, 1020, 'my3121.private.json')
            and len(inventory) == before['original_preexisting_count'] == receipt['number_of_preexisting_native_saves'] == 105
            and all(type(v['bytes']) is int and v['bytes'] > 0 and SHA256.fullmatch(v['sha256'])
                    for v in inventory.values())
            and before['directory_collision_absent'] is True and named['name_available_in_both_dirs'] is True
            and receipt['all_preexisting_native_saves_byte_exact'] is True
            and named['name'] == receipt['original_rendered_exact_filename'] == 'TRACE1020.SAV'
            and named['name'] in before['proposed_unique_names']
            and named['name'] not in {k.upper() for k in inventory}
            and before['protected_existing_name'] == 'TRACE100.SAV'
            and inventory['TRACE100.SAV']['sha256'] == before['protected_existing_sha256']
            and named['field_bounds'] == receipt['filename_field_bounds'] == [362, 476, 662, 496]
            and named['rendered_filename']['text'] == 'TRACE1020.SAV'
            and named['rendered_filename']['bounds'] == receipt['painted_filename_ink_bounds'] == [366, 482, 459, 491]
            and named['rendered_filename']['observed_separate_caret'] == [462, 481, 463, 492]
            and named['viewport_controls'] == receipt['viewport_controls']
            and receipt['actual_original_confirm_action_index'] == 3735,
            'Original unique four-digit filename, control or inventory proof differs')

def read_save_geometry(stages, raw, receipt, files, sealed, pinned, actions, executable):
    before = pinned(SAVE_BEFORE, SAVE_BEFORE_SHA)
    named = pinned(SAVE_NAMED, SAVE_NAMED_SHA)
    handoff = pinned(SAVE_HANDOFF, SAVE_HANDOFF_SHA)
    save_refs(before, named, receipt)
    require((handoff['native_turn'], handoff['completed'], handoff['same_original_executable_sha256'])
            == (1011, 1010, executable)
            and handoff['exact_primary_world_sha256'] == stages['MY3111']['source']['checkpoint_sha256']
            and handoff['original_frame_sha256'] == files[SAVE_HANDOFF.removesuffix('.private.json') + '.png']['sha256'],
            'Original four-digit controller handoff differs')
    current = stages[NAMED_SAVE_STAGE]
    settled = stages['MY3121']
    confirmed = stages[CONFIRMED_SAVE_STAGE]
    require(receipt['original_named_proof'] == {'name': SAVE_NAMED, 'sha256': SAVE_NAMED_SHA}
            and named['original_before'] == receipt['original_before_inventory'] == {'name': SAVE_BEFORE, 'sha256': SAVE_BEFORE_SHA}
            and receipt['original_settled_checkpoint'] == {'name': 'my3121.private.json',
                                                           'sha256': settled['source']['checkpoint_sha256']}
            and receipt['original_confirmed_world'] == {'name': CONFIRMED_SAVE_STAGE + '.private.json',
                                                        'sha256': confirmed['source']['checkpoint_sha256']}
            and named['original_source_world'] == {'name': NAMED_SAVE_STAGE + '.private.json',
                                                   'sha256': current['source']['checkpoint_sha256']}
            and named['native_turn'] == 1021
            and named['frame'] == {'name': frame_name(NAMED_SAVE_STAGE), 'sha256': CURRENT_FRAME_SHA}
            and current['source']['frame_sha256'] == CURRENT_FRAME_SHA
            and raw[CONFIRMED_SAVE_STAGE] == raw[FINAL]
            and 3735 not in {entry['index'] for entry in actions}, 'Original named and confirmed save sources differ')
    for name, digest in (('save-1020-before.png', before['original_before_sha256']),
                         ('save-1020-opened.png', before['original_opened_sha256'])):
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
        'save_receipt_sha256': SAVE_HASHES[1020], 'named_proof_sha256': SAVE_NAMED_SHA,
        'inventory_sha256': SAVE_BEFORE_SHA, 'handoff_sha256': SAVE_HANDOFF_SHA,
        'preexisting_save_count': before['original_preexisting_count'],
        'preexisting_files_byte_exact_as_recorded': receipt['all_preexisting_native_saves_byte_exact'],
        'original_confirm_action_index': receipt['actual_original_confirm_action_index'],
    }

def validate_save(stages, audit, actions):
    require(audit == {
        'named_stage': NAMED_SAVE_STAGE, 'confirmed_stage': CONFIRMED_SAVE_STAGE,
        'save_receipt_sha256': SAVE_HASHES[1020], 'named_proof_sha256': SAVE_NAMED_SHA,
        'inventory_sha256': SAVE_BEFORE_SHA, 'handoff_sha256': SAVE_HANDOFF_SHA,
        'preexisting_save_count': 105, 'preexisting_files_byte_exact_as_recorded': True,
        'original_confirm_action_index': 3735,
    } and 3735 not in {entry['index'] for entry in actions}, 'Original one-time save confirmation receipt differs')
    stage = stages[NAMED_SAVE_STAGE]
    require(stage['source']['save_named_proof_sha256'] == SAVE_NAMED_SHA
            and [(p['label'], p['bounds']) for p in stage['paint'] if p['id'] == 'filename-ink']
                == [('TRACE1020.SAV', [366, 482, 459, 491])]
            and [p['bounds'] for p in stage['paint'] if p['id'] == 'filename-caret'] == [[462, 481, 463, 492]]
            and [p['bounds'] for p in stage['paint'] if p['id'] == 'filename-field'] == [[362, 476, 662, 496]]
            and [p['bounds'] for p in stage['paint'] if p['id'] == 'ok'] == [[364, 502, 510, 522]]
            and stages[CONFIRMED_SAVE_STAGE]['world'] == stages[FINAL]['world'],
            'Original Save Game filename glyph, field or confirmed world differs')


def seam_input():
    return {'index': 3657, 'stage': START, 'paint_witness': PRIOR_NAMED, 'element': 'ok'}

def seam_frame(prior_archive, receipt, current, action):
    content = prior_archive.read_bytes()
    require(sha256(content).hexdigest() == PRIOR_ARCHIVE_SHA, 'Frozen T1010 archive digest differs')
    prior = json.loads(content)
    named, = [s for s in prior['route'] if s['id'] == PRIOR_NAMED]
    start, = [s for s in prior['route'] if s['id'] == START]
    old = prior['audit']['save_game']
    require(start['world'] == current['world']
            and all(start['source'][key] == current['source'][key] for key in ('checkpoint_sha256', 'frame_sha256'))
            and named['source']['frame_sha256'] == PRIOR_FRAME_SHA
            and named['source']['save_named_proof_sha256'] == PRIOR_NAMED_PROOF['sha256']
            and old['named_stage'] == PRIOR_NAMED and old['save_receipt_sha256'] == SAVE_HASHES[1010]
            and old['original_confirm_action_index'] == receipt['actual_original_confirm_action_index'] == action['index']
            and receipt['original_named_proof'] == PRIOR_NAMED_PROOF
            and receipt['original_rendered_exact_filename'] == 'TRACE1010.SAV'
            and action == INPUTS[0]
            and receipt['viewport_controls'] == named['paint'][:len(receipt['viewport_controls'])],
            'Original T1010 Save Game seam differs')
    witness = {'id': PRIOR_NAMED, 'paint': named['paint'],
               'source': {'prior_archive_sha256': PRIOR_ARCHIVE_SHA, 'frame_sha256': PRIOR_FRAME_SHA,
                          'save_named_proof_sha256': PRIOR_NAMED_PROOF['sha256'],
                          'save_receipt_sha256': SAVE_HASHES[1010]},
               'viewport_size': COORDINATES['viewport_size'], 'coordinate_space': COORDINATES['paint']}
    validate_seam({START: {'paint_witnesses': [witness]}}, seam_input(), INPUTS)
    return witness

def validate_seam(stages, seam, actions):
    require(seam == seam_input() and actions[:2] == INPUTS[:2] and all(i != 3657 for i, _, _ in LINKS),
            'Original seam action was duplicated or changed')
    witness, = stages[START]['paint_witnesses']
    require(witness['id'] == PRIOR_NAMED and witness['source'] == {
                'prior_archive_sha256': PRIOR_ARCHIVE_SHA, 'frame_sha256': PRIOR_FRAME_SHA,
                'save_named_proof_sha256': PRIOR_NAMED_PROOF['sha256'], 'save_receipt_sha256': SAVE_HASHES[1010],
            } and witness['coordinate_space'] == COORDINATES['paint']
            and witness['viewport_size'] == COORDINATES['viewport_size']
            and [(p['label'], p['bounds']) for p in witness['paint'] if p['id'] == 'ok']
                == [('OK', [364, 502, 510, 522])]
            and [(p['label'], p['bounds']) for p in witness['paint'] if p['id'] == 'filename-ink']
                == [('TRACE1010.SAV', [366, 482, 459, 491])], 'Original seam paint differs')


MARKET_FIELDS = ('faction_market_native_fields', 'faction_energy', 'original_installed_headquarters',
                 'actual_diplomacy_context')
PLAYER_KEYS = {f'player:{i}' for i in range(1, 8)}

def reserve_link(files, sealed, reference, present):
    name, digest = reference['name'], reference['sha256']
    require(Path(name).name == name and SHA256.fullmatch(digest) and (name in files) == present,
            'Original reserve source availability differs')
    if present:
        require(files[name]['sha256'] == digest, 'Original reserve source digest differs')
        return sealed(name, binary=name.endswith('.png'))
    return None

def project_reserve(audit, files, sealed):
    pairs = []
    for p in audit['recorded_pairs']:
        phases = []
        turn = p['settled_native_turn']
        for modal, receipt, world, frame in zip(
            (1, 0), p['native_observations'], p['all_seven_worlds'],
            (p['original_notice_frame'], p['settled_frame']), strict=True,
        ):
            direct = modal == 1 or turn == 1017
            data = reserve_link(files, sealed, receipt, True)
            state = reserve_link(files, sealed, world, direct)
            reserve_link(files, sealed, frame, direct)
            require(data['checkpoint_sha256'] == world['sha256'] and data['frame_sha256'] == frame['sha256']
                    and data['session_sha256'] == SESSION_SHA
                    and data['original_executable_sha256'] == CAMPAIGN_PROVENANCE['executable_sha256'],
                    'Original reserve receipt links differ')
            if direct:
                payload = state if modal else state['state']
                require(payload['native']['turn'] == data['native_turn']
                        and payload['all_faction_diplomacy']['modal'] == modal
                        and data['faction_energy'] == energies({'relationships': payload['all_faction_diplomacy']['relationships']})
                        and all(h['native_base'] == native_city(payload['native'], h['owner'], h['tile'])
                                for h in data['original_installed_headquarters']),
                        'Original reserve world differs from receipt')
            phases.append({'native_turn': data['native_turn'], 'year': data['year'], 'receipt': receipt,
                           'world_source': world, 'frame_source': frame, 'world_and_frame_in_seal': direct,
                           'market_witness': {key: data[key] for key in MARKET_FIELDS}})
        require(p['original_pending_wallet'] == phases[0]['market_witness']['faction_energy']['player:2']
                and p['original_settled_wallet'] == phases[1]['market_witness']['faction_energy']['player:2']
                and p['original_active_market']
                    == phases[0]['market_witness']['faction_market_native_fields']['player:2'],
                'Original reserve audit values differ')
        pairs.append({'settled_native_turn': turn, 'phases': phases})
    result = {'source_sha256': RESERVE_AUDIT_SHA, 'pairs': pairs}
    validate_reserve(result)
    return result

def validate_reserve(audit, stages=None):
    require(audit['source_sha256'] == RESERVE_AUDIT_SHA, 'Original reserve audit digest differs')
    for pair, (turn, pending, settled, deadline) in zip(audit['pairs'], RESERVE_VALUES, strict=True):
        require(pair['settled_native_turn'] == turn and pending // 4 == settled,
                'Original observed reserve sample differs')
        for phase, modal, wallet in zip(pair['phases'], (1, 0), (pending, settled), strict=True):
            readback = phase['market_witness']
            fields, energy = readback['faction_market_native_fields'], readback['faction_energy']
            require((phase['native_turn'], phase['year']) == (turn - modal, turn - modal + 2100)
                    and phase['world_and_frame_in_seal'] == (modal == 1 or turn == 1017)
                    and all(SHA256.fullmatch(phase[k]['sha256']) for k in ('receipt', 'world_source', 'frame_source'))
                    and readback['actual_diplomacy_context']['modal'] == modal
                    and fields.keys() == energy.keys() == PLAYER_KEYS
                    and fields['player:2'] == {'deadline_turn': deadline, 'stake': 1000}
                    and (energy['player:1'], energy['player:2']) == (0, wallet)
                    and {(h['owner'], h['native_base_slot'], tuple(h['tile']))
                         for h in readback['original_installed_headquarters']}
                        == {(1, 38, (0, 38)), (2, 0, (1, 3))}, 'Original reserve phase differs')
            if stages is not None and turn == 1017:
                stage = stages[MARKETS[5] if modal else 'MY3117']
                source = stage['source']
                require(stage['market_witness'] == readback and (
                    source['checkpoint_sha256'], source['frame_sha256'], source['market-campaign_sha256'],
                ) == tuple(phase[k]['sha256'] for k in ('world_source', 'frame_source', 'receipt')),
                    'Current reserve pair does not match route')



CENSUS_FIELDS = ('native_turn', 'original_checkpoint', 'original_city_readback', 'all_actor_owners',
                 'original_hive_unit_design_131', 'original_hive_actor_counts_by_design',
                 'original_hive_queue_sites_for_131', 'matter_compression_labs')

def project_census(audit, stages, witness):
    require(audit['actual_constant_gaian_intakes'] == GAIAN_INTAKES, 'Original Gaian intake summary differs')
    rows = []
    for year, entry in zip(range(3111, 3122), audit['recorded_turns'], strict=True):
        identity, stem = f'MY{year}', f'my{year}'
        stage = stages[identity]
        data = witness(identity, 'oak-haze-native', stem=stem)
        require(entry['original_checkpoint'] == {'name': stem + '.private.json',
                                                 'sha256': stage['source']['checkpoint_sha256']}
                and entry['original_city_readback'] == {'name': stem + '.oak-haze-native.private.json',
                                                         'sha256': stage['source']['oak-haze-native_sha256']}
                and data['checkpoint_sha256'] == stage['source']['checkpoint_sha256']
                and (data['native_turn'], data['year']) == (year - 2100, year)
                and data['session_sha256'] == SESSION_SHA and data['observed_only'] is True
                and data['original_executable_sha256'] == CAMPAIGN_PROVENANCE['executable_sha256'],
                'Original annual city intake link differs')
        cities = [{key: city[key] for key in ('city_name', 'tile', 'native_city', 'stored_intakes',
                                             'raw_native_row_sha256')}
                  | {'observed_byte_at_offset_292': checked_city_byte(city)} for city in data['original_gaian_cities']]
        rows.append({key: entry[key] for key in CENSUS_FIELDS} | {
            'original_global_dust_word': data['global_stored_dust_word'], 'original_gaian_cities': cities})
    return {'source_sha256': CENSUS_AUDIT_SHA, 'recorded_turns': rows}

def census_counts(world):
    units = world['native']['units']
    owners = Counter(str(unit['owner']) for unit in units)
    require(owners == Counter(str(loc['owner']) for loc in world['entity_locations']['units']),
            'Original owner counts differ from location rows')
    designs = Counter(str(unit['prototype_id']) for unit in units if unit['owner'] == 2)
    queues = [{k: q[k] for k in ('base_slot', 'tile', 'project', 'minerals')}
              for q in world['queues'] if q['owner'] == 2 and q['project'] == 131]
    prototype, = [p for p in world['prototype_registry'] if p['slot'] == 131]
    return (dict(owners), dict(designs), queues, prototype)

def validate_census(audit, stages, worlds):
    require(audit['source_sha256'] == CENSUS_AUDIT_SHA, 'Original census audit digest differs')
    rows = audit['recorded_turns']
    for year, seen in zip(range(3111, 3122), rows, strict=True):
        stage = stages[f'MY{year}']
        world = worlds[stage['world']]
        native = world['native']
        require((seen['native_turn'], seen['original_global_dust_word'], seen['matter_compression_labs'])
                    == (year - 2100, 0, native['players'][0]['research_accumulated'])
                and seen['original_checkpoint']['sha256'] == stage['source']['checkpoint_sha256']
                and seen['original_city_readback']['sha256'] == stage['source']['oak-haze-native_sha256']
                and (seen['all_actor_owners'], seen['original_hive_actor_counts_by_design'],
                     seen['original_hive_queue_sites_for_131'], seen['original_hive_unit_design_131'])
                    == census_counts(world)
                and seen['original_hive_unit_design_131'] == PROTOTYPE_131,
                'Original annual census, design or current queue differs')
        for city, expected, label in zip(seen['original_gaian_cities'], GAIAN_INTAKES,
                                         ('Children of Earth', 'Resplendent Oak'), strict=True):
            require(city['city_name'] == label and city['tile'] == expected['tile']
                    and city['native_city'] == native_city(native, 1, expected['tile'])
                    and city['stored_intakes'] == expected['intake']
                    and city['observed_byte_at_offset_292'] == 0
                    and SHA256.fullmatch(city['raw_native_row_sha256']), 'Original annual intake or city byte differs')
    for seen, owners, count in zip((rows[0], rows[-1]), ({'0': 8, '1': 13, '2': 751},
                                                       {'0': 7, '1': 13, '2': 908}), (455, 572), strict=True):
        require(seen['all_actor_owners'] == owners and seen['original_hive_actor_counts_by_design']['131'] == count,
                'Original census endpoints differ')

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T1020 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    parser.add_argument('--prior-archive', type=Path, default=PRIOR_PATH, help='Exact public normalized T1010 archive')
    parser.add_argument('--expected-sha256', help='Accepted normalized archive digest, once independently pinned')
    args = parser.parse_args()
    require(not args.out.resolve().is_relative_to(args.root.resolve()), 'Output must be outside the owner seal')
    require(not args.prior_archive.resolve().is_relative_to(args.root.resolve()),
            'The public prior archive must be outside the owner seal')
    data = (json.dumps(project(args.root, args.prior_archive), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(args.expected_sha256 is None or args.expected_sha256 == digest, 'Projected T1020 digest differs')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
