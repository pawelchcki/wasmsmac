"""Project and validate the owner-sealed original Crossfire T1110–T1120 continuation."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import stat

from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, SHA256, world_hash
from state_trace.original_campaign_verify import require
from state_trace.original_campaign_grid import TILE_COLUMNS
from state_trace.post_retirement_t510_extract import native_tile, read, row, state_reference
from state_trace.post_retirement_t710_extract import SESSION_SHA
from state_trace.post_retirement_t770_extract import validate_research_point
from state_trace.post_retirement_t840_extract import frame_name, queue_fields, source_stem
from state_trace.post_retirement_t850_extract import dust_fields
from state_trace.post_retirement_t890_extract import normalize_action, reject_glyph_matrices
from state_trace.post_retirement_t940_extract import energies, native_city
from state_trace.post_retirement_t970_extract import notice_paint
from state_trace.post_retirement_t980_extract import validate_workers
from state_trace.post_retirement_t1010_extract import original_grid
from state_trace.post_retirement_t1110_extract import RECOVERY_RIOT_PAINT

MANIFEST_SHA = '9c58e2610bdaa0f0c7aa6e08b7f948acfb49966aa1b77b8c0f3b0eb163804c11'
FOLLOW_ON_SHA = '34fea2dcd49397e8212911475e35a2c66e29a558f19f8400729c5dd98f25550d'
TAR_SHA = '42b2746804b2d92b36dc38da6cd4fa070efce5cd48fda472aad0d34867ccd867'
MARKET_AUDIT = 'campaign-my3221-hive-market-original-t1120-audit.private.json'
MARKET_AUDIT_SHA = 'ba14a509f078bb9a33d9af81763d6e51300bcb269467ff8044dd9ef1f94a05b9'
SAVE_NAMED = 'campaign-my3221-original-four-digit-save-named.private.json'
SAVE_NAMED_SHA = '0c074dddf18dd2249e5dc05e4344d2ad9c611e3ebe580699b207187fd7671b9b'
SAVE_BEFORE = 'campaign-my3221-original-four-digit-save-before.private.json'
SAVE_BEFORE_SHA = 'a0be8c435f8af1d3f5c35d9515f32a1495d46ce352ab5c2c401ad0b648b39c7b'
SAVE_HANDOFF = 'campaign-my3211-original-t1120-save-handoff.private.json'
SAVE_HANDOFF_SHA = '823ade32c0d5f3d7093fb8b7a07f9fe69e8904a6144e7cec68a310fd4423e3a4'
NAMED = {'campaign-my3211-t1110-verified-map': (1111, 0, 37, 1837),
 'campaign-my3212-capital-riot-proceed-offer-t1120': (1112, 1, 37, 1854),
 'campaign-my3212-capital-riot-proceed-selected-t1120': (1112, 1, 37, 1854),
 'campaign-my3212-hive-market-initiative-notice-t1120': (1111, 1, 37, 1854),
 'campaign-my3213-capital-riot-proceed-offer-t1120': (1113, 1, 37, 1880),
 'campaign-my3213-capital-riot-proceed-selected-t1120': (1113, 1, 37, 1880),
 'campaign-my3213-hive-market-initiative-notice-t1120': (1112, 1, 37, 1880),
 'campaign-my3214-capital-riot-proceed-offer-t1120': (1114, 1, 37, 1907),
 'campaign-my3214-capital-riot-proceed-selected-t1120': (1114, 1, 37, 1907),
 'campaign-my3214-hive-market-initiative-notice-t1120': (1113, 1, 37, 1907),
 'campaign-my3214-hive-society-grid-sky-hydroponics-lab-t1120': (1113, 1, 37, 1899),
 'campaign-my3215-capital-riot-proceed-offer-t1120': (1115, 1, 37, 1909),
 'campaign-my3215-capital-riot-proceed-selected-t1120': (1115, 1, 37, 1909),
 'campaign-my3215-hive-market-initiative-notice-t1120': (1114, 1, 37, 1909),
 'campaign-my3215-hive-society-grid-nessus-mining-station-t1120': (1114, 1, 37, 1909),
 'campaign-my3216-capital-riot-proceed-offer-t1120': (1116, 1, 37, 1919),
 'campaign-my3216-capital-riot-proceed-selected-t1120': (1116, 1, 37, 1919),
 'campaign-my3216-hive-market-initiative-notice-t1120': (1115, 1, 37, 1919),
 'campaign-my3216-hive-society-grid-orbital-power-transmitter-t1120': (1115, 1, 37, 1919),
 'campaign-my3216-original-capital-nutrient-resource-peters-out-t1120': (1116, 1, 37, 1919),
 'campaign-my3217-capital-riot-proceed-offer-t1120': (1117, 1, 37, 1937),
 'campaign-my3217-capital-riot-proceed-selected-t1120': (1117, 1, 37, 1937),
 'campaign-my3217-hive-market-initiative-notice-t1120': (1116, 1, 37, 1937),
 'campaign-my3218-capital-riot-proceed-offer-t1120': (1118, 1, 37, 1963),
 'campaign-my3218-capital-riot-proceed-selected-t1120': (1118, 1, 37, 1963),
 'campaign-my3218-hive-market-initiative-notice-t1120': (1117, 1, 37, 1999),
 'campaign-my3219-capital-riot-proceed-offer-t1120': (1119, 1, 37, 1993),
 'campaign-my3219-capital-riot-proceed-selected-t1120': (1119, 1, 37, 1993),
 'campaign-my3219-hive-market-initiative-notice-t1120': (1118, 1, 37, 1993),
 'campaign-my3220-capital-riot-proceed-offer-t1120': (1120, 1, 37, 1995),
 'campaign-my3220-capital-riot-proceed-selected-t1120': (1120, 1, 37, 1995),
 'campaign-my3220-hive-market-initiative-notice-t1120': (1119, 1, 37, 1995),
 'campaign-my3221-capital-riot-proceed-offer-t1120': (1121, 1, 37, 2007),
 'campaign-my3221-capital-riot-proceed-selected-t1120': (1121, 1, 37, 2007),
 'campaign-my3221-hive-market-initiative-notice-t1120': (1120, 1, 37, 2007),
 'campaign-my3221-t1120-verified-map': (1121, 0, 37, 2007),
 'save-1120-confirmed': (1121, 0, 37, 2007),
 'save-1120-named': (1121, 1, 37, 2007)}
SETTLED_COUNTS = ((37, 1837),
 (37, 1854),
 (37, 1880),
 (37, 1907),
 (37, 1909),
 (37, 1919),
 (37, 1937),
 (37, 1963),
 (37, 1993),
 (37, 1995),
 (37, 2007))
INPUTS = [{'index': 4439, 'action': 'click', 'point': [437, 512], 'native_year': 3211},
 {'index': 4440, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3211},
 {'index': 4442, 'action': 'click', 'point': [511, 432], 'native_year': 3212},
 {'index': 4444, 'action': 'click', 'point': [511, 452], 'native_year': 3212},
 {'index': 4445, 'action': 'click', 'point': [675, 482], 'native_year': 3212},
 {'index': 4447, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3212},
 {'index': 4449, 'action': 'click', 'point': [511, 432], 'native_year': 3213},
 {'index': 4451, 'action': 'click', 'point': [511, 452], 'native_year': 3213},
 {'index': 4452, 'action': 'click', 'point': [675, 482], 'native_year': 3213},
 {'index': 4454, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3213},
 {'index': 4456, 'action': 'click', 'point': [511, 432], 'native_year': 3213},
 {'index': 4458, 'action': 'click', 'point': [511, 432], 'native_year': 3214},
 {'index': 4460, 'action': 'click', 'point': [511, 452], 'native_year': 3214},
 {'index': 4461, 'action': 'click', 'point': [675, 482], 'native_year': 3214},
 {'index': 4463, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3214},
 {'index': 4465, 'action': 'click', 'point': [511, 432], 'native_year': 3214},
 {'index': 4467, 'action': 'click', 'point': [511, 432], 'native_year': 3215},
 {'index': 4469, 'action': 'click', 'point': [511, 452], 'native_year': 3215},
 {'index': 4470, 'action': 'click', 'point': [675, 482], 'native_year': 3215},
 {'index': 4472, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3215},
 {'index': 4474, 'action': 'click', 'point': [511, 432], 'native_year': 3215},
 {'index': 4476, 'action': 'click', 'point': [511, 432], 'native_year': 3216},
 {'index': 4478, 'action': 'click', 'point': [511, 432], 'native_year': 3216},
 {'index': 4480, 'action': 'click', 'point': [511, 452], 'native_year': 3216},
 {'index': 4481, 'action': 'click', 'point': [675, 482], 'native_year': 3216},
 {'index': 4483, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3216},
 {'index': 4485, 'action': 'click', 'point': [511, 432], 'native_year': 3217},
 {'index': 4487, 'action': 'click', 'point': [511, 452], 'native_year': 3217},
 {'index': 4488, 'action': 'click', 'point': [675, 482], 'native_year': 3217},
 {'index': 4490, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3217},
 {'index': 4492, 'action': 'click', 'point': [511, 432], 'native_year': 3218},
 {'index': 4494, 'action': 'click', 'point': [511, 452], 'native_year': 3218},
 {'index': 4495, 'action': 'click', 'point': [675, 482], 'native_year': 3218},
 {'index': 4497, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3218},
 {'index': 4499, 'action': 'click', 'point': [511, 432], 'native_year': 3219},
 {'index': 4501, 'action': 'click', 'point': [511, 452], 'native_year': 3219},
 {'index': 4502, 'action': 'click', 'point': [675, 482], 'native_year': 3219},
 {'index': 4504, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3219},
 {'index': 4506, 'action': 'click', 'point': [511, 432], 'native_year': 3220},
 {'index': 4508, 'action': 'click', 'point': [511, 452], 'native_year': 3220},
 {'index': 4509, 'action': 'click', 'point': [675, 482], 'native_year': 3220},
 {'index': 4511, 'action': 'turn-complete', 'point': [890, 584], 'native_year': 3220},
 {'index': 4513, 'action': 'click', 'point': [511, 432], 'native_year': 3221},
 {'index': 4515, 'action': 'click', 'point': [511, 452], 'native_year': 3221},
 {'index': 4516, 'action': 'click', 'point': [675, 482], 'native_year': 3221}]
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': CAMPAIGN_PROVENANCE['viewport']}
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
SAVES = ((1110, 1111, 3211, 322628, 'c38ade23fd6e6970958caa668f64f999c3b570b850c7fdfe19296aa829bfb10b'),
 (1120, 1121, 3221, 331468, 'b838d9f35af1ac5d0eea929f1cc0e2a0c1f8821e1546c169ed469c56f3095651'))
SAVE_HASHES = {1110: 'e1aa9368c8dd49a3b318f675863362a3a079c4b523c4d6d4577987ea72b12dca',
 1120: 'c464a3130e0a1dc2eb144b55cf60a638a258e16c96a87e8ea048fc6d61a9e428'}
TERMINAL_HASH = '2010a9fbd89d912c2d3d6d7cc5f8add2dbd251eea5b2495973a2c0a240518413'
LABELS = {'48': 'Secrets of the Human Brain', '88': 'Transcendent Thought'}
LABS = (((48, 155), (88, 5762)),
 ((48, 166), (88, 3505)),
 ((48, 177), (88, 1115)),
 ((48, 188), (88, 10078)),
 ((48, 199), (88, 7880)),
 ((48, 210), (88, 5673)),
 ((48, 221), (88, 3281)),
 ((48, 232), (88, 964)),
 ((48, 243), (88, 10026)),
 ((48, 254), (88, 7232)),
 ((48, 265), (88, 4975)))
MARKET_ACKS = (4442, 4449, 4458, 4467, 4476, 4485, 4492, 4499, 4506, 4513)
MARKET_TREASURIES = (218589, 222459, 226073, 229681, 233438, 237115, 241001, 247416, 251240, 255166)
MARKET_SETTLED_VALUES = ((1130, 1112, 214884),
 (1131, 1112, 218589),
 (1132, 1112, 222459),
 (1133, 1112, 226073),
 (1134, 1112, 229681),
 (1135, 1112, 233438),
 (1136, 1112, 237115),
 (1137, 1112, 243521),
 (1138, 1112, 247416),
 (1139, 1112, 251240),
 (1140, 1112, 255166))
START = 'campaign-my3211-t1110-verified-map'
FINAL = 'campaign-my3221-t1120-verified-map'
NAMED_SAVE_STAGE = 'save-1120-named'
CONFIRMED_SAVE_STAGE = 'save-1120-confirmed'
PRIOR_PATH = Path(__file__).with_name('post-retirement-campaign-observations') / 'citizen-gaian-my3211.json'
PRIOR_ARCHIVE_SHA = 'f777b441fc205cb6f6531f7db1a2a9a4c3e50761ed76974e1fec7893552a9545'
PRIOR_NAMED = 'save-1110-named'
PRIOR_FRAME_SHA = '2f136f028914670d89a1cdaae4c0aa402fc6e2131fbce231862cadc04bcce247'
PRIOR_NAMED_PROOF = {'name': 'campaign-my3211-original-four-digit-save-named.private.json',
 'sha256': '6c61ef24d4c15f793f4e1d38cfa87e02c2503b2a05cd52d05ac3be8c6e95da70'}
CURRENT_FRAME_SHA = 'a92c970b25982bc8ebae3df30066ed4604f40ce7fa9d33197f10661189cb49c2'
CONFIRM_FRAME_SHA = '9d2fe38709c22933f02a9da6f45ad26b40814f90802a4aef52a2492ed454755a'
MARKETS = tuple(f'campaign-my{year}-hive-market-initiative-notice-t1120' for year in range(3212, 3222))
SETTLED_MARKETS = (START, *(f'MY{y}' for y in range(3212, 3222)))
MARKET_READS = (*SETTLED_MARKETS, *MARKETS, FINAL)
NOTICE_OK = [182, 422, 840, 442]
AUDIT = 'campaign-my3221-original-capital-nutrient-and-society-grid-t1120-audit.private.json'
AUDIT_SHA = '6d02f928ef5111ab87c4c18628159dd30e6e9916ad7a50cc8da8c2bdaa363b8c'
EARLIER_SOCIETY = 'campaign-my3171-original-society-grid-orbits-hercules-and-space-elevator-t1070-audit.private.json'
EARLIER_SOCIETY_SHA = '36df60df19a7612a85b9e5705405d513e899758ea5b96d6d404432a611559e52'
SOCIETY = ('campaign-my3214-hive-society-grid-sky-hydroponics-lab-t1120',
 'campaign-my3215-hive-society-grid-nessus-mining-station-t1120',
 'campaign-my3216-hive-society-grid-orbital-power-transmitter-t1120')

NUTRIENT = 'campaign-my3216-original-capital-nutrient-resource-peters-out-t1120'
SOCIETY_YEARS = dict(zip(range(3214, 3217), SOCIETY, strict=True))
RIOT_ACTIONS = ((4444, 4445), (4451, 4452), (4460, 4461), (4469, 4470), (4480, 4481),
                (4487, 4488), (4494, 4495), (4501, 4502), (4508, 4509), (4515, 4516))
RIOT_LINKS = tuple((index, f'campaign-my{year}-capital-riot-proceed-{phase}-t1120', control)
                   for year, pair in zip(range(3212, 3222), RIOT_ACTIONS, strict=True)
                   for index, phase, control in zip(pair, ('offer', 'selected'), ('proceed', 'ok'), strict=True))
RIOT_STAGES = {identity: 'zoom' if control == 'proceed' else 'proceed' for _, identity, control in RIOT_LINKS}
LINKS = (*zip(MARKET_ACKS, MARKETS, ('ok',) * 10, strict=True), (4478, NUTRIENT, 'ok'), *RIOT_LINKS,
         *zip((4456, 4465, 4474), SOCIETY, ('ok',) * 3, strict=True))
ORDER = ('MY3211', START, *(key for year in range(3212, 3222) for key in (
    *((SOCIETY_YEARS[year],) if year in SOCIETY_YEARS else ()),
    MARKETS[year - 3212], *((NUTRIENT,) if year == 3216 else ()),
    f'campaign-my{year}-capital-riot-proceed-offer-t1120', f'campaign-my{year}-capital-riot-proceed-selected-t1120',
    f'MY{year}',
)), NAMED_SAVE_STAGE, CONFIRMED_SAVE_STAGE, FINAL)


def riot_paint(focus):
    # Independently measured on each sealed frame, including the byte-exact input frames.
    paint = [dict(zip(('id', 'label', 'bounds', 'role', 'measurement'), row, strict=True))
             for row in RECOVERY_RIOT_PAINT]
    for item in paint:
        if item['id'] in ('zoom', 'proceed'):
            item['selected'] = item['id'] == focus
    return paint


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
            'Expected an owner-only T1120 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']
    require(isinstance(files, dict) and len(files) == 172
            and all(name not in ('', '.', '..') and Path(name).name == name and isinstance(entry, dict)
                    and type(entry.get('bytes')) is int and entry['bytes'] > 0
                    and isinstance(entry.get('sha256'), str) and SHA256.fullmatch(entry['sha256'])
                    for name, entry in files.items()), 'Invalid T1120 sealed source inventory')

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        path = root / name
        require(path.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(path, entry['sha256'], binary=binary)

    proof_name = 'post-retirement-follow-on-1120.private.json'
    require(files[proof_name]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T1120 follow-on receipt')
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
    require(stages.keys() == {f'MY{y}' for y in range(3211, 3222)}, 'Unexpected T1120 settlement range')
    for stem in NAMED:
        name = stem + '.private.json'
        paint = riot_paint(RIOT_STAGES[stem]) if stem in RIOT_STAGES else []
        stage(stem, name, frame_name(stem), sealed(name), paint)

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


    audit = pinned(AUDIT, AUDIT_SHA)
    require(audit['viewport']['size'] == COORDINATES['viewport_size'], 'Original focal viewport differs')
    result = {
        'market': {'source_sha256': MARKET_AUDIT_SHA, 'settled_stages': list(SETTLED_MARKETS)},
        'capital_nutrient': project_nutrient(audit['capital_nutrient'], stages, worlds, raw, files, sealed, journal),
        'society_grid': project_society(audit['society_grid'], stages, worlds, files, sealed, journal),
    }
    for year in range(3212, 3222):
        for suffix in (('offer',) if year == 3214 else ('offer', 'selected')):
            identity = f'campaign-my{year}-capital-riot-proceed-{suffix}-t1120'
            stages[identity]['city_witness'] = {'base': native_city(raw[identity]['native'], 1, [0, 38])}

    current = stages['MY3221']
    data = witness('MY3221', 'dust-cloud', stem='my3221')
    require(data['checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and (data['native_turn'], data['year']) == (1121, 3221), 'Original intake source differs')
    current['intake_witness'] = dust_fields(data)
    data = witness('MY3221', 'living-refinery-and-aerospace', stem='my3221', frame_key='source_frame_sha256')
    require(data['source_checkpoint'] == 'my3221.private.json' and data['source_frame'] == 'my3221-map.png'
            and data['source_checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and data['source_original_session_sha256'] == SESSION_SHA
            and (data['native_turn'], data['actual_year']) == (1121, 3221), 'Original final queue source differs')
    current['project_readback'] = {key: data[key] for key in (
        'original_catalogue_labels', 'project_id', 'project_location_slot', 'city_queues_and_names')}
    research_name = 'research-observed-my3211-my3221.private.json'
    research = sealed(research_name)
    require((research['first_year'], research['last_year']) == (3211, 3221)
            and research['executable_sha256'] == executable and research['definitions_name_by_observed_id'] == LABELS
            and [p['year'] for p in research['points']] == list(range(3211, 3222)), 'Original annual research differs')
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
        if turn == 1110:
            stages[START]['paint_witnesses'] = [seam_frame(prior_archive, receipt, stages[START], journal[4439])]
            result['seam_input'] = seam_input()
        if turn == 1120:
            stages[NAMED_SAVE_STAGE]['paint'], save_audit = read_save_geometry(
                stages, raw, receipt, files, sealed, pinned, actions, executable)
            result['save_game'] = save_audit
            result['save_cadence'] = project_cadence(audit, receipt, files, sealed)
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
    """Check normalized T1120 evidence without opening owner-private inputs."""
    require(doc.keys() == {'version', 'mode', 'coordinates', 'provenance', 'route', 'worlds', 'original_inputs',
                           'input_control_links', 'save_receipts', 'audit', 'research_source'}
            and doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['coordinates'] == COORDINATES and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA,
                'owner_reported_tar_sha256': TAR_SHA}, 'T1120 scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(s['id'] for s in route) == ORDER and {s['world'] for s in route} == worlds.keys(),
            'Unexpected T1120 route or world inventory')
    stages = {s['id']: s for s in route}
    require(doc['original_inputs'] == INPUTS
            and doc['input_control_links'] == action_links(stages, doc['original_inputs'])
            and doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) | {'receipt_sha256': SAVE_HASHES[values[0]]}
                                        for values in SAVES],
            'T1120 input, measured control or save receipts differ')
    previous = None
    for stage in route:
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        settled = identity.startswith('MY')
        turn, modal, cities, count = ((int(identity[2:]) - 2100, 0, *SETTLED_COUNTS[int(identity[2:]) - 3211])
                              if settled else NAMED[identity])
        display_year = source_label_year(identity)
        require(stage['source_label_year'] == display_year and stage['year'] == 2100 + turn and native['turn'] == turn
                and stage['native'] == {'turn': turn, 'modal': modal, 'base_count': cities, 'unit_count': count}
                and (len(native['bases']), len(native['units'])) == (cities, count)
                and [p['id'] for p in native['players'] if p['alive']] == [1, 2]
                and {'checkpoint_sha256', 'frame_sha256'} <= source.keys()
                and all(key.endswith('_sha256') and SHA256.fullmatch(value) for key, value in source.items())
                and (not settled or source.get('paint_source_sha256') == FOLLOW_ON_SHA),
                f'Invalid T1120 stage, native clock or source at {identity}')
        validate_workers(native)
        paint = stage['paint']
        if identity in RIOT_STAGES:
            require(paint == riot_paint(RIOT_STAGES[identity]), 'Original measured riot paint differs')
        require(len({p['id'] for p in paint}) == len(paint), 'Duplicate measured T1120 element')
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
    require(audits.keys() == {'market', 'capital_nutrient', 'society_grid', 'save_cadence', 'seam_input', 'save_game'},
            'Original T1120 audit inventory differs')
    validate_markets(stages, worlds, audits['market'])
    validate_nutrient(audits['capital_nutrient'], stages, worlds)
    validate_society(audits['society_grid'], stages, worlds)
    validate_cadence(audits['save_cadence'])
    validate_seam(stages, audits['seam_input'], doc['original_inputs'])
    validate_save(stages, audits['save_game'], doc['original_inputs'])
    require(stages[FINAL]['source']['terminal_source_sha256'] == TERMINAL_HASH
            and stages[START]['world'] == stages['MY3211']['world']
            and stages[FINAL]['world'] == stages['MY3221']['world'], 'Original continuation seam differs')
    validate_intakes(stages['MY3221']['intake_witness'], worlds[stages[FINAL]['world']])
    project = stages['MY3221']['project_readback']
    require(project['project_id'] == 93
            and all(queue_fields(q) in worlds[stages[FINAL]['world']]['queues'] for q in project['city_queues_and_names']),
            'Original final queue and named project differ')
    research = doc['research_source']
    require(research.keys() == {'source_sha256', 'definition_labels'}
            and SHA256.fullmatch(research['source_sha256']) and research['definition_labels'] == LABELS,
            'Original annual research receipt differs')
    for offset, labs in enumerate(LABS):
        stage = stages[f'MY{3211 + offset}']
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
                == {(1, 35, (0, 38), 'Children of Earth'), (2, 0, (1, 3), 'The Hive')}
                and all(h['native_base'] == native_city(world['native'], h['owner'], h['tile']) for h in hqs),
                'Original Market headquarters differ')
    for key, year, treasury in zip(MARKETS, range(3231, 3241), MARKET_TREASURIES, strict=True):
        stage = stages[key]
        data = stage['market_witness']
        require(stage['displayed_market_deadline_year'] == year
                and data['faction_market_native_fields']['player:2'] == {'deadline_turn': year - 2100, 'stake': 1112}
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
    for key in ('MY3221', FINAL):
        readback = stages[key]['market_witness']
        require(readback['faction_energy']['player:2'] == 255166
                and readback['faction_market_native_fields']['player:2'] == {'deadline_turn': 1140, 'stake': 1112},
                'Original terminal Market readback differs')


def scoped_actions(original_actions):
    wanted = {row['index'] for row in INPUTS}
    actions = [normalize_action(entry) for entry in original_actions if entry['index'] in wanted]
    require(actions == INPUTS, 'Original scoped input journal differs')
    return actions

def source_label_year(identity):
    if identity in (NAMED_SAVE_STAGE, CONFIRMED_SAVE_STAGE):
        return 3221
    return int(identity[11:15] if identity.startswith('campaign-my') else identity[2:])

def save_paint(named):
    glyph = named['rendered_filename']
    return named['viewport_controls'] + [
        row('filename-field', 'Save filename field', named['field_bounds']),
        row('filename-ink', glyph['text'], glyph['bounds']) | {'measurement': glyph['measurement']},
    ]

def save_refs(before, named, receipt):
    inventory = before['original_preexisting_saves']
    require((before['native_turn'], before['completed'], before['source']) == (1121, 1120, 'my3221.private.json')
            and len(inventory) == before['original_preexisting_count'] == receipt['number_of_preexisting_native_saves'] == 116
            and all(type(v['bytes']) is int and v['bytes'] > 0 and SHA256.fullmatch(v['sha256'])
                    for v in inventory.values())
            and before['directory_collision_absent'] is True and named['name_available_in_both_dirs'] is True
            and receipt['all_preexisting_native_saves_byte_exact'] is True
            and named['name'] == receipt['original_rendered_exact_filename'] == 'TRACE1120.SAV'
            and named['name'] in before['proposed_unique_names']
            and named['name'] not in {k.upper() for k in inventory}
            and before['protected_existing_name'] == 'TRACE100.SAV'
            and inventory['TRACE100.SAV']['sha256'] == before['protected_existing_sha256']
            and named['field_bounds'] == receipt['filename_field_bounds'] == [362, 476, 662, 496]
            and named['rendered_filename']['text'] == 'TRACE1120.SAV'
            and named['rendered_filename']['bounds'] == receipt['painted_filename_ink_bounds'] == [366, 482, 459, 491]
            and named['rendered_filename']['observed_separate_caret'] is None
            and named['viewport_controls'] == receipt['viewport_controls']
            and receipt['actual_original_confirm_action_index'] == 4519,
            'Original unique four-digit filename, control or inventory proof differs')

def read_save_geometry(stages, raw, receipt, files, sealed, pinned, actions, executable):
    before = pinned(SAVE_BEFORE, SAVE_BEFORE_SHA)
    named = pinned(SAVE_NAMED, SAVE_NAMED_SHA)
    handoff = pinned(SAVE_HANDOFF, SAVE_HANDOFF_SHA)
    save_refs(before, named, receipt)
    require((handoff['native_turn'], handoff['completed'], handoff['same_original_executable_sha256'])
            == (1111, 1110, executable)
            and handoff['exact_primary_world_sha256'] == stages['MY3211']['source']['checkpoint_sha256']
            and handoff['original_frame_sha256'] == files[SAVE_HANDOFF.removesuffix('.private.json') + '.png']['sha256'],
            'Original four-digit controller handoff differs')
    current = stages[NAMED_SAVE_STAGE]
    settled = stages['MY3221']
    confirmed = stages[CONFIRMED_SAVE_STAGE]
    require(receipt['original_named_proof'] == {'name': SAVE_NAMED, 'sha256': SAVE_NAMED_SHA}
            and named['original_before'] == receipt['original_before_inventory'] == {'name': SAVE_BEFORE, 'sha256': SAVE_BEFORE_SHA}
            and receipt['original_settled_checkpoint'] == {'name': 'my3221.private.json',
                                                           'sha256': settled['source']['checkpoint_sha256']}
            and receipt['original_confirmed_world'] == {'name': CONFIRMED_SAVE_STAGE + '.private.json',
                                                        'sha256': confirmed['source']['checkpoint_sha256']}
            and named['original_source_world'] == {'name': NAMED_SAVE_STAGE + '.private.json',
                                                   'sha256': current['source']['checkpoint_sha256']}
            and named['native_turn'] == 1121
            and named['frame'] == {'name': frame_name(NAMED_SAVE_STAGE), 'sha256': CURRENT_FRAME_SHA}
            and current['source']['frame_sha256'] == CURRENT_FRAME_SHA
            and raw[CONFIRMED_SAVE_STAGE] == raw[FINAL]
            and 4519 not in {entry['index'] for entry in actions}, 'Original named and confirmed save sources differ')
    for name, digest in (('save-1120-before.png', before['original_before_sha256']),
                         ('save-1120-opened.png', before['original_opened_sha256'])):
        require(files[name]['sha256'] == digest, 'Original Save Game pre-confirmation frame differs')
        sealed(name, binary=True)
    for key in ('prior_original_filename_glyph_source', 'prior_original_save_receipt',
                'original_digit_hash', 'original_digit_save_receipt'):
        ref = named['rendered_filename'][key]
        require(files[ref['name']]['sha256'] == ref['sha256'], 'Original earlier filename reference differs')
        sealed(ref['name'], binary=ref['name'].endswith('.png'))
    before_click = 'action-4519-before.png'
    sealed(before_click, binary=True)
    current['source'].update(save_named_proof_sha256=SAVE_NAMED_SHA,
                             confirm_before_frame_sha256=files[before_click]['sha256'])
    return save_paint(named), {
        'named_stage': NAMED_SAVE_STAGE, 'confirmed_stage': CONFIRMED_SAVE_STAGE,
        'save_receipt_sha256': SAVE_HASHES[1120], 'named_proof_sha256': SAVE_NAMED_SHA,
        'inventory_sha256': SAVE_BEFORE_SHA, 'handoff_sha256': SAVE_HANDOFF_SHA,
        'preexisting_save_count': before['original_preexisting_count'],
        'preexisting_files_byte_exact_as_recorded': receipt['all_preexisting_native_saves_byte_exact'],
        'original_confirm_action_index': receipt['actual_original_confirm_action_index'],
        'original_confirm_before_frame': {'name': before_click, 'sha256': files[before_click]['sha256']},
    }

def validate_save(stages, audit, actions):
    require(audit == {
        'named_stage': NAMED_SAVE_STAGE, 'confirmed_stage': CONFIRMED_SAVE_STAGE,
        'save_receipt_sha256': SAVE_HASHES[1120], 'named_proof_sha256': SAVE_NAMED_SHA,
        'inventory_sha256': SAVE_BEFORE_SHA, 'handoff_sha256': SAVE_HANDOFF_SHA,
        'preexisting_save_count': 116, 'preexisting_files_byte_exact_as_recorded': True,
        'original_confirm_action_index': 4519,
        'original_confirm_before_frame': {'name': 'action-4519-before.png', 'sha256': CONFIRM_FRAME_SHA},
    } and 4519 not in {entry['index'] for entry in actions}, 'Original one-time save confirmation receipt differs')
    stage = stages[NAMED_SAVE_STAGE]
    require(stage['source']['save_named_proof_sha256'] == SAVE_NAMED_SHA
            and stage['source']['confirm_before_frame_sha256'] == CONFIRM_FRAME_SHA
            and [(p['label'], p['bounds']) for p in stage['paint'] if p['id'] == 'filename-ink']
                == [('TRACE1120.SAV', [366, 482, 459, 491])]
            and not any(p['id'] == 'filename-caret' for p in stage['paint'])
            and [p['bounds'] for p in stage['paint'] if p['id'] == 'filename-field'] == [[362, 476, 662, 496]]
            and [p['bounds'] for p in stage['paint'] if p['id'] == 'ok'] == [[364, 502, 510, 522]]
            and stages[CONFIRMED_SAVE_STAGE]['world'] == stages[FINAL]['world'],
            'Original Save Game filename glyph, field or confirmed world differs')


def seam_input():
    return {'index': 4439, 'stage': START, 'paint_witness': PRIOR_NAMED, 'element': 'ok'}

def seam_frame(prior_archive, receipt, current, action):
    content = prior_archive.read_bytes()
    require(sha256(content).hexdigest() == PRIOR_ARCHIVE_SHA, 'Frozen T1110 archive digest differs')
    prior = json.loads(content)
    named, = [s for s in prior['route'] if s['id'] == PRIOR_NAMED]
    start, = [s for s in prior['route'] if s['id'] == START]
    old = prior['audit']['save_game']
    require(start['world'] == current['world']
            and all(start['source'][key] == current['source'][key] for key in ('checkpoint_sha256', 'frame_sha256'))
            and named['source']['frame_sha256'] == PRIOR_FRAME_SHA
            and named['source']['save_named_proof_sha256'] == PRIOR_NAMED_PROOF['sha256']
            and old['named_stage'] == PRIOR_NAMED and old['save_receipt_sha256'] == SAVE_HASHES[1110]
            and old['original_confirm_action_index'] == receipt['actual_original_confirm_action_index'] == action['index']
            and receipt['original_named_proof'] == PRIOR_NAMED_PROOF
            and receipt['original_rendered_exact_filename'] == 'TRACE1110.SAV'
            and action == INPUTS[0]
            and receipt['viewport_controls'] == named['paint'][:len(receipt['viewport_controls'])],
            'Original T1110 Save Game seam differs')
    witness = {'id': PRIOR_NAMED, 'paint': named['paint'],
               'source': {'prior_archive_sha256': PRIOR_ARCHIVE_SHA, 'frame_sha256': PRIOR_FRAME_SHA,
                          'save_named_proof_sha256': PRIOR_NAMED_PROOF['sha256'],
                          'save_receipt_sha256': SAVE_HASHES[1110]},
               'viewport_size': COORDINATES['viewport_size'], 'coordinate_space': COORDINATES['paint']}
    validate_seam({START: {'paint_witnesses': [witness]}}, seam_input(), INPUTS)
    return witness

def validate_seam(stages, seam, actions):
    require(seam == seam_input() and actions[:2] == INPUTS[:2] and all(i != 4439 for i, _, _ in LINKS),
            'Original seam action was duplicated or changed')
    witness, = stages[START]['paint_witnesses']
    require(witness['id'] == PRIOR_NAMED and witness['source'] == {
                'prior_archive_sha256': PRIOR_ARCHIVE_SHA, 'frame_sha256': PRIOR_FRAME_SHA,
                'save_named_proof_sha256': PRIOR_NAMED_PROOF['sha256'], 'save_receipt_sha256': SAVE_HASHES[1110],
            } and witness['coordinate_space'] == COORDINATES['paint']
            and witness['viewport_size'] == COORDINATES['viewport_size']
            and [(p['label'], p['bounds']) for p in witness['paint'] if p['id'] == 'ok']
                == [('OK', [364, 502, 510, 522])]
            and [(p['label'], p['bounds']) for p in witness['paint'] if p['id'] == 'filename-ink']
                == [('TRACE1110.SAV', [366, 482, 459, 491])], 'Original seam paint differs')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T1120 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    parser.add_argument('--prior-archive', type=Path, default=PRIOR_PATH, help='Exact public normalized T1110 archive')
    parser.add_argument('--expected-sha256', help='Accepted normalized archive digest, once independently pinned')
    args = parser.parse_args()
    require(not args.out.resolve().is_relative_to(args.root.resolve()), 'Output must be outside the owner seal')
    require(not args.prior_archive.resolve().is_relative_to(args.root.resolve()),
            'The public prior archive must be outside the owner seal')
    data = (json.dumps(project(args.root, args.prior_archive), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(args.expected_sha256 is None or args.expected_sha256 == digest, 'Projected T1120 digest differs')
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


def validate_intakes(witness, world):
    rows = witness['city_stored_intakes']
    require(witness['native_treasuries'] == energies(world)
            and len(rows) == len(world['native']['bases'])
            and [(r['slot'], r['owner'], r['tile']) for r in rows] ==
                [(c['runtime_id'], c['owner'], [c['x'], c['y']]) for c in world['native']['bases']]
            and all(r['intake'].keys() == {'nutrients', 'minerals', 'energy'}
                    and all(type(v) is int for v in r['intake'].values()) for r in rows),
            'Original stored intake inventory differs')


def project_cadence(audit, receipt, files, sealed):
    prior, current = [source_ref(files, ref) for ref in audit['original_save_inventories']]
    confirmed = source_ref(files, audit['original_save'])
    require(prior == PRIOR_INVENTORY and (current['name'], current['sha256']) == (SAVE_BEFORE, SAVE_BEFORE_SHA),
            'Original cadence inventory source differs')
    earlier, later = (sealed(ref['name'])['original_preexisting_saves'] for ref in (prior, current))
    scheduled = {'TRACE.SAV', *(f'TRACE{turn:03}.SAV' for turn in range(10, 1120, 10))}
    require(len(earlier) == 115 and len(later) == 116 and all(later[name] == value for name, value in earlier.items())
            and set(later) - set(earlier) == {'TRACE1110.SAV'}
            and later['TRACE1110.SAV'] == files['TRACE1110.SAV']
            and scheduled <= later.keys() and set(later) - scheduled == {'BR636.SAV', 'BR641.SAV', 'BR644.SAV', 'OAK010.SAV'}
            and 'OAK010.SAV' not in files
            and later['OAK010.SAV'] == audit['outside_original_cadence_unchanged'] == {k: FOREIGN_SAVE[k] for k in ('bytes', 'sha256')},
            'Original cadence continuity or foreign member differs')
    result = {'source_sha256': AUDIT_SHA, 'previous_inventory': prior, 'current_inventory': current,
              'confirmed_receipt': confirmed, 'observed_preexisting_count': len(later),
              'scheduled_primary_entries_through_confirmation': len(scheduled) + 1,
              'native_save_cadence': {'first_completed_turn': 0, 'last_completed_turn': 1120, 'step': 10},
              'previous_files_byte_exact': receipt['all_preexisting_native_saves_byte_exact'],
              'foreign_member': FOREIGN_SAVE, 'foreign_member_scope': 'separate Workshop fork', 'foreign_member_in_seal': False}
    validate_cadence(result)
    return result


def validate_cadence(audit):
    require(audit['source_sha256'] == AUDIT_SHA and audit['previous_inventory'] == PRIOR_INVENTORY
            and (audit['current_inventory']['name'], audit['current_inventory']['sha256']) == (SAVE_BEFORE, SAVE_BEFORE_SHA)
            and (audit['confirmed_receipt']['name'], audit['confirmed_receipt']['sha256']) == ('save-1120.private.json', SAVE_HASHES[1120])
            and (audit['observed_preexisting_count'], audit['scheduled_primary_entries_through_confirmation']) == (116, 113)
            and audit['native_save_cadence'] == {'first_completed_turn': 0, 'last_completed_turn': 1120, 'step': 10}
            and audit['previous_files_byte_exact'] is True and audit['foreign_member_in_seal'] is False
            and audit['foreign_member'] == FOREIGN_SAVE and audit['foreign_member_scope'] == 'separate Workshop fork',
            'Original primary cadence differs')


FOREIGN_SAVE = {'name': 'OAK010.SAV', 'bytes': 296696,
                'sha256': 'a4b993106496d65bb477295844569eaaf6024ab55bd988cef2d4788fc986c859'}
PRIOR_INVENTORY = {'name': 'campaign-my3211-original-four-digit-save-before.private.json',
                   'sha256': 'a27a6062b8c777b4ed2125d493c770824e36319289c5b09c766b68dc6262bc44', 'bytes': 16127}
CAPITAL = [0, 38]
RADIUS = [[0, 38], [1, 37], [2, 38], [1, 39], [0, 40], [39, 39], [38, 38], [39, 37], [0, 36],
          [2, 36], [2, 40], [38, 40], [38, 36], [1, 35], [3, 37], [3, 39], [1, 41], [39, 41], [37, 39], [37, 37], [39, 35]]
NUTRIENT_STAGES = ('MY3215', NUTRIENT, *(f'MY{y}' for y in range(3216, 3222)))
PENDING_SHA = 'f701c39f14abe61326f57cfcdf0986af20b522dc93f5eac1cac74243b102cf19'
ITEMS_INDEX = TILE_COLUMNS.index('items')
SOCIETY_QUEUES = (((-65, 8931), (-65, 9267), (-66, 9267)), ((-66, 9267), (-66, 9603), (-67, 9603)),
                  ((-67, 9603), (-67, 9945), (131, 9945)))
SOCIETY_LABELS = (('SKY HYDROPONICS LAB', 723), ('NESSUS MINING STATION', 728), ('ORBITAL POWER TRANSMITTER', 748))


def project_notice(event, identity, index, stages, files, sealed, journal):
    stage = stages[identity]
    match_boundary(files, identity, stage, event['world'], event['frame'])
    before = source_ref(files, event['exact_original_clicked_frame'])
    sealed(before['name'], binary=True)
    require(normalize_action(event['actual_click']) == journal[index]
            and event['original_OK_bounds'] == NOTICE_OK, 'Original focal input differs')
    stage['paint'] = [measured('headline-0', event['glyph']), row('ok', 'OK', NOTICE_OK)]
    stage['source'].update(focal_audit_sha256=AUDIT_SHA, ack_before_frame_sha256=before['sha256'])
    return {'stage': identity, 'world': event['world'], 'frame': event['frame'],
            'acknowledgement': {'index': index, 'point': journal[index]['point'], 'before_frame': before}}


def validate_notice(reading, identity, index, stages, headline, bounds):
    stage, ack = stages[identity], reading['acknowledgement']
    require(reading['stage'] == identity and reading['world']['name'] == identity + '.private.json'
            and reading['world']['sha256'] == stage['source']['checkpoint_sha256']
            and reading['frame']['name'] == frame_name(identity) and reading['frame']['sha256'] == stage['source']['frame_sha256']
            and (ack['index'], ack['point'], ack['before_frame']['name']) == (index, [511, 432], f'action-{index}-before.png')
            and ack['before_frame']['sha256'] == stage['source']['ack_before_frame_sha256']
            and stage['source']['focal_audit_sha256'] == AUDIT_SHA
            and stage['paint'] == [row('headline-0', headline, bounds), row('ok', 'OK', NOTICE_OK)],
            'Original focal paint, world or input differs')


def verify_radius(grids, radius_rows, source_rows):
    """Compare only bit 1024 across the measured native radius."""
    require(len(grids) == len(source_rows) == len(NUTRIENT_STAGES)
            and all(grid[tuple(CAPITAL)] == sample['tile'] for grid, sample in zip(grids, source_rows, strict=True))
            and [r['row'] for r in radius_rows] == [grids[0][tuple(tile)] for tile in RADIUS],
            'Original center or previous radius differs from native grid')
    before, pending = grids[:2]
    removed = [tile for tile in RADIUS if before[tuple(tile)][ITEMS_INDEX] & 1024
               and not pending[tuple(tile)][ITEMS_INDEX] & 1024]
    require(removed == [CAPITAL], 'Original observed radius nutrient loss differs')
    return removed


def project_nutrient(audit, stages, worlds, raw, files, sealed, journal):
    grids = [original_grid(raw[key]['world_tiles']) for key in NUTRIENT_STAGES]
    return project_nutrient_metadata(audit, stages, worlds, grids, files, sealed, journal)


def project_nutrient_metadata(audit, stages, worlds, grids, files, sealed, journal):
    require(audit['actual_original_worked_site'] == CAPITAL, 'Original recorded nutrient site differs')
    notice = project_notice(audit['original_notice'], NUTRIENT, 4478, stages, files, sealed, journal)
    pending = source_ref(files, audit['pending_city_resources'])
    stage = stages[NUTRIENT]
    data = sealed(pending['name'])
    require((data['native_turn'], data['checkpoint_sha256'], data['frame_sha256']) ==
            (1116, stage['source']['checkpoint_sha256'], stage['source']['frame_sha256']), 'Original pending intake source differs')
    stage['source']['dust-cloud_sha256'] = pending['sha256']
    stage['intake_witness'] = dust_fields(data)
    stage['city_witness'] = {'base': native_city(worlds[stage['world']]['native'], 1, CAPITAL)}
    intakes = audit['settled_intakes']
    radius_ref = source_ref(files, audit['native_radius'])
    require(radius_ref == intakes[0]['source'], 'Original radius receipt is distinct from prior intake source')
    radius_rows = None
    for identity, entry in zip(('MY3215', *NUTRIENT_STAGES[2:]), intakes, strict=True):
        current = stages[identity]
        ref = source_ref(files, entry['source'])
        data = sealed(ref['name'])
        world = worlds[current['world']]['native']
        require((data['native_turn'], data['checkpoint_sha256'], data['frame_sha256'], data['session_sha256'],
                 data['original_executable_sha256'], data['global_stored_dust_word'])
                == (current['native']['turn'], current['source']['checkpoint_sha256'], current['source']['frame_sha256'],
                    SESSION_SHA, CAMPAIGN_PROVENANCE['executable_sha256'], 0)
                and {c['city_name']: c['stored_intakes'] for c in data['original_gaian_cities']} == entry['actual_intake']
                and all(c['native_city'] == native_city(world, 1, c['tile']) for c in data['original_gaian_cities']),
                'Original nutrient settled readback differs')
        current['source']['oak-haze-native_sha256'] = ref['sha256']
        if identity == 'MY3215':
            (capital,) = [c for c in data['original_gaian_cities'] if c['tile'] == CAPITAL]
            require(capital['native_radius_tile_columns'] == TILE_COLUMNS, 'Original nutrient radius columns differ')
            radius_rows = capital['original_radius_tiles']
    samples = audit['observed_worlds_and_site_rows']
    removed = verify_radius(grids, radius_rows, samples)
    for identity, item in zip(NUTRIENT_STAGES, samples, strict=True):
        current = stages[identity]
        match_boundary(files, identity, current, item['world'])
        current['scoped_tiles'] = [dict(zip(TILE_COLUMNS, item['tile'], strict=True))]
    result = {'source_sha256': AUDIT_SHA, 'notice': notice, 'pending_city_resources': pending, 'native_radius_source': radius_ref,
              'tile_columns': TILE_COLUMNS, 'radius_tiles': RADIUS, 'previous_radius_rows': radius_rows,
              'lost_bit_1024_sites_in_radius': removed, 'stages': list(NUTRIENT_STAGES),
              'observed_worlds_and_site_rows': samples, 'settled_intakes': intakes}
    validate_nutrient(result, stages, worlds)
    return result


def validate_nutrient(audit, stages, worlds):
    require(audit['source_sha256'] == AUDIT_SHA and audit['stages'] == list(NUTRIENT_STAGES)
            and audit['tile_columns'] == TILE_COLUMNS and audit['radius_tiles'] == RADIUS
            and audit['lost_bit_1024_sites_in_radius'] == [CAPITAL], 'Original nutrient scope differs')
    validate_notice(audit['notice'], NUTRIENT, 4478, stages, 'NUTRIENTS RESOURCE PETERS OUT NEAR CHILDREN OF EARTH.', [389, 293, 747, 308])
    stage = stages[NUTRIENT]
    require(audit['notice']['frame']['sha256'] != audit['notice']['acknowledgement']['before_frame']['sha256'],
            'Original nutrient notice and pre-click sources differ')
    native = worlds[stage['world']]['native']
    witness = stage['intake_witness']
    validate_intakes(witness, worlds[stage['world']])
    require((stage['native']['turn'], stage['native']['modal']) == (1116, 1)
            and stage['city_witness'] == {'base': native_city(native, 1, CAPITAL)}
            and (audit['pending_city_resources']['name'], audit['pending_city_resources']['sha256'])
                == (NUTRIENT + '.dust-cloud.private.json', PENDING_SHA)
            and stage['source']['dust-cloud_sha256'] == PENDING_SHA and witness['stored_dust_cloud_word'] == 0
            and [(c['tile'], c['intake']) for c in witness['city_stored_intakes'] if c['owner'] == 1] == [
                (CAPITAL, {'nutrients': 42, 'minerals': 2, 'energy': 4}),
                ([4, 38], {'nutrients': 33, 'minerals': 2, 'energy': 3})],
            'Original pending nutrient intake differs')
    samples = audit['observed_worlds_and_site_rows']
    rows = [sample['tile'] for sample in samples]
    require(len(rows) == len(NUTRIENT_STAGES)
            and rows[0][ITEMS_INDEX] & 1024 and all(r == rows[1] for r in rows[1:])
            and [a ^ b for a, b in zip(rows[0], rows[1], strict=True)]
                == [1024 if i == ITEMS_INDEX else 0 for i in range(len(TILE_COLUMNS))],
            'Original center tile item bit differs')
    radius = audit['previous_radius_rows']
    mask = 8191
    require([r['row'][1:3] for r in radius] == RADIUS
            and [r['bit'] for r in radius] == list(range(21))
            and all(r['worked'] == bool(mask & (1 << r['bit'])) for r in radius)
            and radius[0]['row'] == rows[0]
            and audit['native_radius_source'] == audit['settled_intakes'][0]['source'], 'Original prior worked radius differs')
    for identity, entry in zip(NUTRIENT_STAGES, samples, strict=True):
        current = stages[identity]
        city = native_city(worlds[current['world']]['native'], 1, CAPITAL)
        require((city['runtime_id'], city['worked_mask']) == (35, mask)
                and (entry['world']['name'], entry['world']['sha256'])
                    == (source_stem(identity) + '.private.json', current['source']['checkpoint_sha256'])
                and current['scoped_tiles'] == [dict(zip(TILE_COLUMNS, entry['tile'], strict=True))],
                'Original center geography or city differs')
    for year, entry in zip(range(3215, 3222), audit['settled_intakes'], strict=True):
        current = stages[f'MY{year}']
        require(entry['native_turn'] == current['native']['turn'] == year - 2100
                and (entry['source']['name'], entry['source']['sha256'])
                    == (f'my{year}.oak-haze-native.private.json', current['source']['oak-haze-native_sha256'])
                and entry['actual_intake'] == {'Children of Earth': [42 if year == 3215 else 40, 2, 4],
                                               'Resplendent Oak': [33, 2, 3]},
                'Original settled nutrient intake differs')


def project_society(audit, stages, worlds, files, sealed, journal):
    earlier = source_ref(files, audit['comparison_before_native_city_compaction'])
    require((earlier['name'], earlier['sha256']) == (EARLIER_SOCIETY, EARLIER_SOCIETY_SHA),
            'Earlier original Society Grid audit differs')
    names = [name for name, _ in SOCIETY_LABELS]
    historical = sealed(earlier['name'])['society_grid']
    for entry, name in zip(historical, names, strict=True):
        require(entry['painted_event']['glyphs'][0]['text'] == f'SOCIETY GRID (HIVE) BUILDS {name}.'
                and all((q['base_slot'], q['owner'], q['tile']) == (26, 2, [17, 13]) for q in entry['native_queues']),
                'Earlier original Society Grid same-site evidence differs')
    entries = []
    for year, identity, index, evidence in zip(
        SOCIETY_YEARS, SOCIETY, (4456, 4465, 4474), audit['actual_current_sequence'], strict=True,
    ):
        notice = project_notice(evidence['painted_event'], identity, index, stages, files, sealed, journal)
        phases = [f'MY{year-1}', identity, f'MY{year}']
        for key, checkpoint in zip(phases, evidence['prior_pending_and_settled'], strict=True):
            match_boundary(files, key, stages[key], checkpoint)
        stage = stages[identity]
        stage['original_builders'] = {'current_original_cities': [{'city_name': 'Society Grid',
            'city': native_city(worlds[stage['world']]['native'], 2, [17, 13])}]}
        entries.append(notice | {'stages': phases, 'original_checkpoints': evidence['prior_pending_and_settled'],
                                 'native_queues': evidence['native_queues']})
    result = {'source_sha256': AUDIT_SHA, 'earlier_audit': earlier, 'earlier_event_checkpoints': [
                  e['painted_event']['world'] for e in historical], 'original_site': audit['original_site'],
              'current_native_city_slot': audit['current_native_city_slot'], 'prior_native_city_slot': audit['prior_native_city_slot'],
              'observations': entries}
    validate_society(result, stages, worlds)
    return result


def validate_society(audit, stages, worlds):
    require(audit['source_sha256'] == AUDIT_SHA and (audit['earlier_audit']['name'], audit['earlier_audit']['sha256'])
                == (EARLIER_SOCIETY, EARLIER_SOCIETY_SHA)
            and (audit['original_site'], audit['current_native_city_slot'], audit['prior_native_city_slot'])
                == ([17, 13], 23, 26)
            and len(audit['earlier_event_checkpoints']) == 3
            and all(SHA256.fullmatch(r['sha256']) for r in audit['earlier_event_checkpoints']),
            'Original Society Grid scope differs')
    for year, identity, index, entry, queues, (label, right) in zip(
        SOCIETY_YEARS, SOCIETY, (4456, 4465, 4474), audit['observations'], SOCIETY_QUEUES, SOCIETY_LABELS, strict=True,
    ):
        validate_notice(entry, identity, index, stages, f'SOCIETY GRID (HIVE) BUILDS {label}.', [389, 293, right, 308])
        pending = stages[identity]
        city = native_city(worlds[pending['world']]['native'], 2, [17, 13])
        require(entry['stages'] == [f'MY{year-1}', identity, f'MY{year}']
                and city['runtime_id'] == 23
                and pending['original_builders'] == {'current_original_cities': [{'city_name': 'Society Grid', 'city': city}]}
                and pending['source']['ack_before_frame_sha256'] == pending['source']['frame_sha256'],
                'Original Society Grid builder or frame differs')
        for key, ref, queue, (project, stock) in zip(
            entry['stages'], entry['original_checkpoints'], entry['native_queues'], queues, strict=True,
        ):
            stage = stages[key]
            require(ref['name'] == source_stem(key) + '.private.json' and ref['sha256'] == stage['source']['checkpoint_sha256']
                    and queue in worlds[stage['world']]['queues']
                    and tuple(queue[k] for k in ('owner', 'base_slot', 'tile', 'project', 'minerals'))
                        == (2, 23, [17, 13], project, stock), 'Original Society Grid queue differs')


if __name__ == '__main__':
    main()
