"""Project and validate the owner-sealed original Crossfire T1120–T1130 continuation."""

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
from state_trace.post_retirement_t840_extract import frame_name, source_stem
from state_trace.post_retirement_t890_extract import normalize_action, reject_glyph_matrices
from state_trace.post_retirement_t940_extract import energies, native_city
from state_trace.post_retirement_t980_extract import validate_workers
from state_trace.post_retirement_t970_extract import notice_paint

MANIFEST_SHA = '7c0d828e125dcaeffd4bc46860f1621da7a6ab3a26c618010e225e9a9d299eb5'
FOLLOW_ON_SHA = 'c4d2e5fb7ed41cf249ec7f3daa24d3b35323441f33c61d756050b4a53fe6dd14'
MARKET_AUDIT = 'campaign-my3231-hive-market-original-t1130-audit.private.json'
MARKET_AUDIT_SHA = 'f164d9a38ad749ff3f5318415286b2bd6997639b400c7733debfcc240f23c395'
TRANSPORT_SHA = '0865afe34a72134d2674967686b94660a059e0de906924dcd14ffae81d4a0045'
PRIOR_SHA = 'b44ac96c384ad94f90b4f656b8dba0b5fa7bd483b251ec56bada88682d43a07d'
SAVE_BEFORE = 'campaign-my3231-original-four-digit-save-before.private.json'
SAVE_BEFORE_SHA = 'c913faeb6bbfa33631eaa9a4d583069d857e3438cc15c96d37262c0784e489aa'
SAVE_NAMED = 'campaign-my3231-original-four-digit-save-named.private.json'
SAVE_NAMED_SHA = '8dfd5ba5efcf5d16d722515b343aa3af21d3317d6c41bc37aa3afcd96ea316b7'
SAVE_HANDOFF = 'campaign-my3221-original-t1130-save-handoff.private.json'
SAVE_HANDOFF_SHA = '9ba2434124dd58e8186a2f4e1306aebe1b5ab893c5ba07429dac59e76ad9d535'
AUDIT = 'campaign-my3231-original-solar-orbital-science-and-census-t1130-audit.private.json'
AUDIT_SHA = '297b21ce0b17551c7088439e353ff4432490a292a45b1935f478ac6b504dc41b'
TRANSPORT = 'campaign-my3231-original-action-and-transport-t1130.private.json'
PROOF = 'post-retirement-follow-on-1130.private.json'
TERMINAL_SHA = '2093eb5779f421a458e99f339dcddab8414218e08bed19878e63d9bd35cbe368'

PRIOR_PATH = Path(__file__).with_name('post-retirement-campaign-observations') / 'citizen-gaian-my3221.json'
START = 'campaign-my3221-t1120-verified-map'
FINAL = 'campaign-my3231-t1130-verified-map'
AWARD = 'campaign-my3223-original-secrets-human-brain-award-t1130'
CHOOSER = 'campaign-my3223-original-post-secrets-human-brain-research-route-t1130'
CHOSEN = 'campaign-my3223-original-planetary-economics-chosen-t1130'
STORM = 'campaign-my3226-original-major-solar-storm-t1130'
OAK = 'campaign-my3227-original-oak-industrial-collapse-t1130'
YEARS = tuple(range(3221, 3232))
MARKETS = tuple(f'campaign-my{year}-hive-market-initiative-notice-t1130' for year in YEARS[1:])
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left',
               'viewport_size': CAMPAIGN_PROVENANCE['viewport']}
OK = [182, 422, 840, 442]
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
SAVE_VALUES = (
    (1120, 1121, 3221, 331468, 'b838d9f35af1ac5d0eea929f1cc0e2a0c1f8821e1546c169ed469c56f3095651'),
    (1130, 1131, 3231, 333600, '866b8f5d76deacbc8e7704b9ad8eda691c639c14b5b0b0f30bbfb3bb6805ac2a'),
)
SAVE_HASHES = ('c464a3130e0a1dc2eb144b55cf60a638a258e16c96a87e8ea048fc6d61a9e428',
               '271960465389ee9b770005c67441f47a80ecbb074c11808d1d1ac3c499a2f504')
ORBITAL_COUNTS = {(3227, -67): 6, (3228, -67): 31, (3228, -68): 3,
                  (3229, -68): 32, (3230, -67): 3, (3231, -67): 3}
REPORTS = (('43', '43', '0', '0/0', '35'), ('43', '43', '6', '0/0', '35'),
           ('43', '43', '37', '3/3', '35'), ('43', '43', '37', '35/35', '35'))
ENERGIES = ((4, 3), (3, 2), (9, 6), (3, 2), (3, 2))
ACTORS = ('bases', 'units')
CUMULATIVE = {'settled_worlds': 1131, 'scheduled_saves': 114, 'acquisitions': 287, 'queue_changes': 7016,
              'roster_changes': 1023, 'all_seven_progress': 4554}


def ref_name(ref):
    return ref.get('name', ref.get('source'))


def journal_rows(rows):
    fields = {'click': ('screen', 'native_year', 'point'), 'turn-complete': ('year', 'point'),
              'settled': ('year', 'completed'), 'decision-required': ('detail',)}
    result = [{'index': e['index'], 'action': e['action'], **{k: e[k] for k in fields[e['action']]}} for e in rows]
    require([e['index'] for e in result] == list(range(4520, 4773))
            and Counter(e['action'] for e in result) ==
                {'click': 130, 'turn-complete': 10, 'decision-required': 103, 'settled': 10},
            'Original journal inventory differs')
    physical = [normalize_action(e) for e in result if e['action'] in ('click', 'turn-complete')]
    require([e['native_year'] for e in physical if e['action'] == 'turn-complete'] == list(YEARS[:-1])
            and physical[-1] == {'index': 4772, 'action': 'click', 'point': [437, 512], 'native_year': 3231}
            and [(e['year'], e['completed']) for e in result if e['action'] == 'settled']
                == [(y, y - 2101) for y in YEARS[1:]]
            and all(0 <= e['point'][0] < COORDINATES['viewport_size'][0]
                    and 0 <= e['point'][1] < COORDINATES['viewport_size'][1] for e in physical),
            'Original physical action or settled calendar differs')
    return result, physical


def source_transport(data):
    entries = data['transport']
    readbacks = [entry['lifetime_original_control_readback'] for entry in entries]
    initial = readbacks[0]['target']
    require(initial['origin'] == [0, 0] and all(row['target'] == initial for row in readbacks),
            'Original controller target or viewport origin differs')
    return [{'filename': entry['filename'], 'sha256': entry['sha256'],
             'ok': observed['ok'], 'point': observed['point'], 'messages': observed['messages']}
            for entry, observed in zip(entries, readbacks, strict=True)]


def transport_rows(entries):
    require(len(entries) == 140, 'Original controller receipt inventory differs')
    result = []
    for i, entry in enumerate(entries):
        name = f'control-message-{i}.json'
        require(entry['filename'] == name and SHA256.fullmatch(entry['sha256']) and entry['ok'] is True
                and entry['messages'] == [512, 513, 514], 'Original controller receipt differs')
        result.append({key: entry[key] for key in ('filename', 'sha256', 'ok', 'point', 'messages')})
    return result


def validated_transport(data, physical):
    entries = transport_rows(data)
    result = []
    for entry, action in zip(entries, physical, strict=True):
        require(entry['point'] == action['point'], 'Ordered original controller and journal points differ')
        result.append(entry | {'journal_index': action['index'], 'native_year': action['native_year']})
    return result


def owner_counts(native, domain):
    counts = Counter(entry['owner'] for entry in native[domain])
    return {str(i): counts[i] for i in range(8)}


def stage_census(payload):
    native = payload['native']
    validate_workers(native)
    require([p['id'] for p in native['players']] == list(range(1, 8)), 'Original faction roster differs')
    counts = {domain: owner_counts(native, domain) for domain in ACTORS}
    require(all(counts[domain] == owner_counts(payload['entity_locations'], domain) for domain in ACTORS),
            'Original native location census differs')
    return {'native_turn': native['turn'], 'modal': payload['all_faction_diplomacy']['modal'],
            'base_count': len(native['bases']), 'unit_count': len(native['units']), 'owner_counts': counts}


def prior_seam(path, start, receipt):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == PRIOR_SHA, 'Frozen T1120 archive differs')
    doc = json.loads(raw)
    old, = [s for s in doc['route'] if s['id'] == START]
    named, = [s for s in doc['route'] if s['id'] == 'save-1120-named']
    require(old['world'] == start['world'] and old['source']['checkpoint_sha256'] == start['source']['checkpoint_sha256']
            and old['source']['frame_sha256'] == start['source']['frame_sha256']
            and receipt['actual_original_confirm_action_index'] == 4519
            and doc['audit']['save_game']['save_receipt_sha256'] == SAVE_HASHES[0]
            and named['source']['save_named_proof_sha256'] == receipt['original_named_proof']['sha256']
            and [p['bounds'] for p in named['paint'] if p['id'] == 'ok'] == [[364, 502, 510, 522]],
            'Original T1120 overlap or save evidence differs')
    return {'archive_sha256': PRIOR_SHA, 'start_stage': START, 'previous_named_stage': named['id'],
            'previous_named_frame_sha256': named['source']['frame_sha256'], 'previous_receipt_sha256': SAVE_HASHES[0],
            'previous_confirm_ordinal': 4519}


def project(root, prior_archive=PRIOR_PATH):
    mode = root.lstat()
    require(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.geteuid() and not mode.st_mode & 0o077,
            'Expected an owner-only original seal')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']
    require(len(files) == 826 and all(Path(name).name == name and name not in ('.', '..')
            and type(ref['bytes']) is int and ref['bytes'] > 0 and SHA256.fullmatch(ref['sha256'])
            for name, ref in files.items()), 'Original seal inventory differs')

    def sealed(ref, *, binary=False):
        name = ref_name(ref)
        require(Path(name).name == name and name not in ('.', '..') and files[name]['sha256'] == ref['sha256']
                and (root / name).lstat().st_size == files[name]['bytes'] == ref.get('bytes', files[name]['bytes']),
                'Original sealed reference differs')
        return read(root / name, ref['sha256'], binary=binary)

    def item(name, digest=None, *, binary=False):
        return sealed({'name': name, 'sha256': digest or files[name]['sha256']}, binary=binary)

    session = item('session.private.json', SESSION_SHA)
    require(all(session[k] == value for k, value in CAMPAIGN_PROVENANCE.items()), 'Original session differs')
    proof = item(PROOF, FOLLOW_ON_SHA)
    audit = item(AUDIT, AUDIT_SHA)
    transport_audit = item(TRANSPORT, TRANSPORT_SHA)
    proof_actions = proof['original_actions']
    actual_actions = transport_audit['actual_journal']
    require([(entry['index'], entry['action']) for entry in proof_actions[:2]]
            == [(4518, 'decision-required'), (4519, 'click')]
            and proof_actions[1]['point'] == [437, 512]
            and proof_actions[2:] == actual_actions[:-2] and transport_audit['ordinary_turns'] == 10,
            'Original journal seam or exact overlap differs')
    journal, physical = journal_rows(actual_actions)
    transport = validated_transport(source_transport(transport_audit), physical)
    actions = {a['index']: a for a in physical}
    click_frames = []
    for action in physical:
        if action['action'] == 'click':
            name = f"action-{action['index']}-before.png"
            ref = {'name': name, 'sha256': files[name]['sha256']}
            sealed(ref, binary=True)
            click_frames.append({'index': action['index'], 'before_frame': ref})
    worlds, stages = {}, {}

    def add(identity, checkpoint=None, frame=None, *, wrapped=False, compact=False):
        checkpoint = checkpoint or {'name': source_stem(identity) + '.private.json',
                                    'sha256': files[source_stem(identity) + '.private.json']['sha256']}
        frame = frame or {'name': frame_name(identity), 'sha256': files[frame_name(identity)]['sha256']}
        require(ref_name(checkpoint) == source_stem(identity) + '.private.json'
                and ref_name(frame) == frame_name(identity), 'Original stage source name differs')
        raw = sealed(checkpoint)
        sealed(frame, binary=True)
        payload = raw['state'] if wrapped else raw
        census = stage_census(payload)
        source = {'checkpoint_sha256': checkpoint['sha256'], 'frame_sha256': frame['sha256']}
        if compact:
            fingerprint = state_reference(payload, {})['world']
            return {'id': identity, 'source': source, 'census': census, 'world_sha256': fingerprint}, payload
        require(identity not in stages, 'Duplicate original stage')
        stage = {'id': identity, 'source': source, 'year': 2100 + census['native_turn'],
                 'source_label_year': int(identity[11:15]) if identity.startswith('campaign-my') else
                 (int(identity[2:]) if identity.startswith('MY') else 3231),
                 'paint': [], **state_reference(payload, worlds)}
        stages[identity] = stage
        return stage, payload

    original_census = audit['original_all_seven_census']
    for year, fact, census in zip(YEARS, proof['all_worlds'], original_census, strict=True):
        stage, payload = add(f'MY{year}', fact['native_world'], fact['map_frame'], wrapped=True)
        require(fact['calendar'] == {'year': year, 'native_turn': year - 2100, 'completed_turns': year - 2101}
                and census['year'] == year and census['all_native_actor_counts'] == owner_counts(payload['native'], 'units')
                and census['all_seven_tech_and_alive'] == payload['native']['players'], 'Original settled census differs')
        stage['research_changes'] = fact['research_changes']
        stage['source']['paint_source_sha256'] = FOLLOW_ON_SHA
        stage['paint'] = [row(p['id'], p['painted_label'], p['bounds']) for p in fact['original_hud'] if p['agrees_with_expected']]
    start, _ = add(START)
    final, final_raw = add(FINAL)
    terminal = item(FINAL + '.terminal.private.json', TERMINAL_SHA)
    require(terminal['world'] == final_raw and terminal['frame_sha256'] == final['source']['frame_sha256']
            and terminal['native_checkpoint_sha256'] == final['source']['checkpoint_sha256']
            and terminal['original_executable_sha256'] == CAMPAIGN_PROVENANCE['executable_sha256'],
            'Original final terminal differs')
    final['source']['terminal_source_sha256'] = TERMINAL_SHA
    links = []

    def input_ref(entry, before_key='paint_before'):
        index = entry['index']
        action = actions[index]
        require(entry['original_point'] == action['point']
                and entry['native_year_after_input'] == action['native_year'], 'Original input clock or point differs')
        before = entry[before_key]
        require(ref_name(before) == f'action-{index}-before.png', 'Original input frame name differs')
        sealed(before, binary=True)
        return {'index': index, 'before_frame': before}

    science = audit['science']
    for identity, frame_key in ((AWARD, 'award_frame'), (CHOOSER, 'chooser_frame'), (CHOSEN, 'original_chosen_frame')):
        source, = [e['source'] for e in science['stages'] if e['source']['name'] == identity + '.private.json']
        add(identity, source, science[frame_key])
    stages[AWARD]['paint'] = [paint('technology', science['award_title']), row('ok', 'OK', science['award_ok'])]
    stages[CHOOSER]['paint'] = [p for i, card in enumerate(science['offers']) for p in (
        row(f'offer-{i}', card['visible_title']['text'], card['card']), paint(f'title-{i}', card['visible_title']))]
    following = science['painted_follow_on']
    stages[CHOOSER]['paint'].append(row('follow-on', following['visible_text'], following['bounds']) | {'raw_ocr': following['raw_ocr']})
    for identity, key, element in ((AWARD, 'original_award_acknowledgment', 'ok'), (CHOOSER, 'original_selected_point', 'offer-1')):
        ref = input_ref(science[key])
        require(ref['before_frame']['sha256'] == stages[identity]['source']['frame_sha256'], 'Original research input frame differs')
        links.append({'stage': identity, 'element': element, **ref})
    research = sealed(science['all_seven_research_window'])
    require((research['first_year'], research['last_year'], research['executable_sha256']) ==
            (3221, 3231, CAMPAIGN_PROVENANCE['executable_sha256']), 'Original research window differs')
    for year, point in zip(YEARS, research['points'], strict=True):
        stage = stages[f'MY{year}']
        validate_research_point(point, stage, worlds[stage['world']]['native'])
    science_result = {'stages': science['stages'], 'research_source': science['all_seven_research_window'],
                      'selected_target_id': science['selected_target_id']}

    market = item(MARKET_AUDIT, MARKET_AUDIT_SHA)
    market_rows = {r['original_world']['name']: r for r in (*market['points'], *market['market_notice_stages'])}
    require(len(market['points']) == 11 and len(market['market_notice_stages']) == 10 and len(market_rows) == 21,
            'Original Market phase inventory differs')
    for identity in (*MARKETS, START, *(f'MY{year}' for year in YEARS[1:])):
        record = market_rows[source_stem(identity) + '.private.json']
        if identity in MARKETS:
            add(identity, record['original_world'], record['original_frame'])
        stage = stages[identity]
        data = sealed(record['measured_market'])
        require((data['checkpoint_sha256'], data['frame_sha256'], data['native_turn'], data['session_sha256'],
                 data['original_executable_sha256']) ==
                (stage['source']['checkpoint_sha256'], stage['source']['frame_sha256'], stage['native']['turn'], SESSION_SHA,
                 CAMPAIGN_PROVENANCE['executable_sha256']), 'Original Market source differs')
        stage['source']['market-campaign_sha256'] = record['measured_market']['sha256']
        stage['market_witness'] = {k: data[k] for k in ('faction_market_native_fields', 'faction_energy',
                                                       'original_installed_headquarters', 'actual_diplomacy_context')}
        require((record['all_faction_market'], record['all_faction_treasury'], record['installed_headquarters']) ==
                (data['faction_market_native_fields'], data['faction_energy'], data['original_installed_headquarters']),
                'Original Market recorded channels differ')
        if identity in MARKETS:
            ack = record['original_acknowledgment']
            idx = ack['input_index']
            require(ack['point'] == actions[idx]['point'] == [511, 432] and record['painted_OK'] == OK,
                    'Original Market acknowledgment differs')
            before = ack['original_before_frame']
            require(before['name'] == f'action-{idx}-before.png', 'Original Market input frame name differs')
            if before['name'] in files:
                sealed(before, binary=True)
            else:
                require(SHA256.fullmatch(before['sha256']), 'Original Market audit pre-click digest differs')
            stage['paint'] = notice_paint(record['painted_headlines'], OK)
            stage['displayed_market_deadline_year'] = record['painted_deadline']
            links.append({'stage': identity, 'element': 'ok', 'index': idx, 'before_frame': before})

    storm, oak = project_weather(audit, add, sealed, input_ref, links, stages, worlds)
    orbital = project_orbital(audit, add, sealed, input_ref, stages, worlds, root)
    saves = []
    for values, expected_receipt in zip(SAVE_VALUES, SAVE_HASHES, strict=True):
        turn = values[0]
        refs = proof['sources_saves'][str(turn)]
        require(ref_name(refs['save']) == f'TRACE{turn}.SAV' and ref_name(refs['receipt']) == f'save-{turn}.private.json'
                and refs['save']['sha256'] == values[-1] and refs['receipt']['sha256'] == expected_receipt,
                'Original Save Game references differ')
        payload = sealed(refs['save'], binary=True)
        receipt = sealed(refs['receipt'])
        require(tuple(receipt[k] for k in SAVE_FIELDS) == values and len(payload) == values[-2],
                'Original Save Game receipt differs')
        saves.append(dict(zip(SAVE_FIELDS, values, strict=True)) | {'receipt_sha256': expected_receipt})
        if turn == 1120:
            seam = prior_seam(prior_archive, start, receipt)
        else:
            save = project_save(receipt, stages, add, sealed, item, actions)
    riot_order = {}
    for year in YEARS[1:]:
        for suffix, point in (('offer', [511, 452]), ('selected', [675, 482])):
            identity = f'campaign-my{year}-capital-riot-proceed-{suffix}-t1130'
            add(identity)
            observed, = [a for a in physical if a['point'] == point and a['native_year'] == year]
            riot_order[identity] = observed['index']
    # This route orders full worlds by source-labelled year and actual input order where measured.
    order = build_order(stages, links, orbital, storm, journal, riot_order)
    doc = {'version': 1, 'mode': 'one consecutive original campaign', 'coordinates': COORDINATES,
           'provenance': CAMPAIGN_PROVENANCE | {'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA},
           'route': [stages[key] for key in order], 'worlds': worlds, 'original_inputs': physical,
           'original_journal': journal, 'input_control_links': sorted(links, key=lambda x: x['index']),
           'save_receipts': saves, 'audit': {'seam': seam, 'save_game': save, 'science': science_result,
               'market_source_sha256': files[MARKET_AUDIT]['sha256'], 'storm': storm, 'oak_industrial_collapse': oak,
               'orbital': orbital, 'transport': transport, 'transport_source_sha256': TRANSPORT_SHA,
               'click_frames': click_frames,
               'events_source_sha256': AUDIT_SHA, 'owner_reported_cumulative': CUMULATIVE}}
    validate(doc)
    return doc


def paint(identity, evidence):
    return row(identity, evidence['text'], evidence['bounds']) | {
        k: evidence[k] for k in ('raw_ocr', 'transcription') if k in evidence}


def project_weather(audit, add, sealed, input_ref, links, stages, worlds):
    storm = audit['solar_storm']
    stage, _ = add(STORM, storm['original_paused_world'], storm['original_paused_frame'])
    ref = input_ref(storm['original_acknowledgment'])
    require(storm['painted_OK'] == OK, 'Original solar storm OK differs')
    stage['paint'] = [paint(f'headline-{i}', p) for i, p in enumerate(storm['original_announcement'])]
    stage['paint'].append(row('ok', 'OK', OK))
    links.append({'stage': STORM, 'element': 'ok', **ref})
    pending = sealed(storm['paused_native_city_read'])
    require((pending['checkpoint_sha256'], pending['frame_sha256'], pending['native_turn']) ==
            (stage['source']['checkpoint_sha256'], stage['source']['frame_sha256'], stage['native']['turn']),
            'Original solar storm pending intake source differs')
    paused = [c for c in pending['city_stored_intakes'] if c['owner'] == 1]
    require([(c['tile'], c['intake']['energy']) for c in paused] == [([0, 38], 4), ([4, 38], 3)],
            'Original solar storm pending intake differs')
    stage['source']['dust-cloud_sha256'] = storm['paused_native_city_read']['sha256']
    stage['intake_witness'] = {k: pending[k] for k in ('stored_dust_cloud_word', 'native_treasuries', 'city_stored_intakes')}
    for entry, year, energy in zip(storm['native_settled_cities'], range(3225, 3230), ENERGIES, strict=True):
        current = stages[f'MY{year}']
        data = sealed(entry['source'])
        require(entry['year'] == year and data['native_turn'] == year - 2100
                and data['checkpoint_sha256'] == entry['native_world']['sha256'] == current['source']['checkpoint_sha256']
                and data['frame_sha256'] == entry['original_map']['sha256'] == current['source']['frame_sha256']
                and [c['stored_intakes'] for c in data['original_gaian_cities']] == entry['intake_nutrient_mineral_energy']
                and tuple(c['stored_intakes'][2] for c in data['original_gaian_cities']) == energy
                and all(c['native_city'] == native_city(worlds[current['world']]['native'], 1, c['tile'])
                        for c in data['original_gaian_cities']), 'Original settled storm intake differs')
        current['source']['oak-haze-native_sha256'] = entry['source']['sha256']
    reports = []
    for entry, year, expected in zip(storm['original_painted_reports'], range(3226, 3230), REPORTS, strict=True):
        identity = entry['native_world']['name'].removesuffix('.private.json')
        current, _ = add(identity, entry['native_world'], entry['frame'])
        data = sealed(entry['source'])
        sealed(entry['menu'], binary=True)
        sealed(entry['original_map_return'])
        require(entry['year'] == year and entry['native_turn'] == current['native']['turn'] == year - 2100
                and tuple(entry['hive_painted_order']) == expected, 'Original Satellite Survey sequence differs')
        for field in ('frame_sha256', 'checkpoint_sha256'):
            if field in data:
                require(data[field] == current['source'][field], 'Original Survey source differs')
        inputs = [input_ref({'index': e['index'], 'original_point': e['point'],
                             'native_year_after_input': year, 'paint_before': e['frame']})
                  for e in entry['original_inputs']]
        close = input_ref(entry['original_close'])
        require(close['before_frame']['sha256'] == current['source']['frame_sha256'], 'Original Survey Close frame differs')
        require(data['size'] == COORDINATES['viewport_size'] and data['summary_selected'] is True
                and [faction['owner'] for faction in data['rows']] == list(range(1, 8)),
                'Original Satellite Survey viewport or faction slot differs')
        controls = [row(control['id'], control['id'].replace('-', ' ').upper(), control['bounds'])
                    | {'role': 'button', 'measurement': 'painted-control'} for control in data['controls']]
        for control in controls:
            if control['id'] == 'satellite-summary':
                control['selected'] = True
        lines = [row(f'rule-{i}', line['label'], line['bounds']) | {'role': 'text', 'measurement': 'glyph-pixels'}
                 for i, line in enumerate(data['visible_rule_lines'])]
        counters = [row(f"counter-{faction['owner']}-{column}",
                        f"{faction['label']} {counter['column']} {counter['ocr']}", counter['bounds'])
                    | {'role': 'report-value', 'measurement': 'glyph-pixels', 'owner_slot': faction['owner'],
                       'column': counter['column'], 'original_ocr': counter['ocr']}
                    for faction in data['rows'] for column, counter in enumerate(faction['counters'])]
        current['paint'] = controls + lines + counters
        links.append({'stage': identity, 'element': 'close', **close})
        current['source']['satellite-survey_sha256'] = entry['source']['sha256']
        reports.append({'stage': identity, 'year': year, 'receipt': entry['source'], 'hive_painted_order': list(expected),
                        'inputs': inputs, 'close': close, 'map_return': entry['original_map_return']})
    oak = audit['oak_industrial_collapse']
    current, payload = add(OAK, oak['native_pending_world'], oak['frame'])
    ref = input_ref(oak['confirmed_by'])
    require(oak['painted_OK'] == OK, 'Original Oak acknowledgment differs')
    current['paint'] = [paint(f'headline-{i}', p) for i, p in enumerate(oak['original_announcement'])] + [row('ok', 'OK', OK)]
    links.append({'stage': OAK, 'element': 'ok', **ref})
    pending_oak = sealed(oak['original_pending_city_radius'])
    settled_oak = sealed(oak['immediate_original_settlement'])
    current['city_witness'] = {'base': native_city(payload['native'], 1, [4, 38])}
    (city,) = [row for row in settled_oak['original_gaian_cities'] if row['tile'] == [4, 38]]
    require(city['stored_intakes'] == [33, 1, 6]
            and settled_oak['checkpoint_sha256'] == stages['MY3227']['source']['checkpoint_sha256'],
            'Original Oak settled mineral intake differs')
    if 'frame_sha256' in pending_oak:
        require(pending_oak['frame_sha256'] == current['source']['frame_sha256'], 'Original Oak pending radius frame differs')
    return ({'stage': STORM, 'paused_native_city_read': storm['paused_native_city_read'],
             'paused_gaian_intakes': paused, 'settled': storm['native_settled_cities'], 'original_painted_reports': reports},
            {'stage': OAK, 'pending_radius_source': oak['original_pending_city_radius'],
             'settled_source': oak['immediate_original_settlement'], 'settled_intake': city['stored_intakes']})


def project_orbital(audit, add, sealed, input_ref, stages, worlds, root):
    from io import BytesIO

    from PIL import Image
    from state_trace import workshop_t1070_dome_queue_original as reader
    from state_trace.post_retirement_t1120_notice_layouts import measure

    result = []
    vision = reader.DomeVision(root)
    for entry in audit['original_orbital_notices']:
        identity = entry['pending_native_world']['name'].removesuffix('.private.json')
        named = 'current_observed_original_city' in entry
        stage, payload = add(identity, entry['pending_native_world'], entry['paint'], compact=not named)
        ref = input_ref(entry['original_input'])
        require(ref['before_frame']['sha256'] == stage['source']['frame_sha256'], 'Original orbital pre-click frame differs')
        evidence = {'id': identity, 'source': stage['source'], 'year': entry['year'],
                    'project': entry['project'], 'input': ref}
        with Image.open(BytesIO(sealed(entry['paint'], binary=True))) as image:
            require(list(image.size) == COORDINATES['viewport_size'], 'Original orbital notice viewport differs')
            notice_layout = measure(image.convert('RGB'), vision, 'OPERATIONS DIRECTOR', reader)
        for element in notice_layout:
            if element['id'] == 'notice-image':
                element['label'] = 'Notice image'
        if named:
            city = entry['current_observed_original_city']
            site = [city['x'], city['y']]
            previous = worlds[stages[f"MY{entry['year'] - 1}"]['world']]
            require(city == native_city(payload['native'], 2, site) and city['project_id'] == entry['project']
                    and entry['prior_queue'] in previous['queues'], 'Original named orbital city or prior queue differs')
            native_ref = entry['direct_original_native_source']
            direct = sealed(native_ref)
            if 'current_original_cities' in direct:
                require(any(r['city_name'] == entry['original_city_name'] and r['city'] == city
                            for r in direct['current_original_cities']), 'Original builder receipt differs')
            stage['original_builders'] = {'current_original_cities': [{'city_name': entry['original_city_name'], 'city': city}]}
            stage['source']['original-builders_sha256'] = native_ref['sha256']
            label = 'ORBITAL POWER TRANSMITTER' if entry['project'] == -67 else 'ORBITAL DEFENSE POD'
            # The audit supplies the bound label, and its city name comes from a distinct native witness.
            stage['paint'] = notice_layout + [row('reported-build', f"{entry['original_city_name']} · {label}",
                                                    entry['label_bounds'])
                                              | {'measurement': 'named observation at measured headline'}]
            queue, = [q for q in payload['queues'] if q['owner'] == 2 and q['tile'] == site]
            settled = stages[f"MY{entry['year']}"]
            readback = [q for q in worlds[settled['world']]['queues'] if q['owner'] == 2 and q['tile'] == site]
            require(len(readback) <= 1, 'Original settled orbital city site is ambiguous')
            evidence.update(stage=identity, builder_source=native_ref, prior_queue=entry['prior_queue'], current_queue=queue,
                            first_settled={'stage': settled['id'], 'checkpoint_sha256': settled['source']['checkpoint_sha256'],
                                           'same_site_queue': readback[0] if readback else None})
        else:
            require(entry['independent_named_city_binding'] is None, 'Unnamed original orbital binding differs')
            measurement = entry['measured_original_prefix_and_control']
            observed = sealed(measurement)
            require(observed['original_current_frame_sha256'] == stage['source']['frame_sha256']
                    and observed['original_captured_native_world_sha256'] == stage['source']['checkpoint_sha256']
                    and observed['original_pending_input_index'] + 1 == ref['index']
                    and observed['original_ok_control'] == OK and observed['original_input_point'] == [511, 432]
                    and observed['available_ocr_label'] == entry['visible_text_OCR'],
                    'Original unnamed orbital measurement differs from its stage and input')
            notice_layout.append(row('reported-build', observed['available_ocr_label'], observed['bounds'])
                                 | {'role': 'text', 'measurement': 'glyph-pixels'})
            evidence.update(census=stage['census'], world_sha256=stage['world_sha256'], measured_control=measurement,
                            visible_text_OCR=entry['visible_text_OCR'], paint=notice_layout,
                            measured_pending_journal_index=observed['original_pending_input_index'],
                            independent_named_city_binding=None)
        result.append(evidence)
    supplied = {(r['year'], r['project']): r['count'] for r in audit['original_orbital_notice_counts']}
    require(supplied == ORBITAL_COUNTS, 'Original orbital audit counts differ')
    return result


def project_save(receipt, stages, add, sealed, item, actions):
    named = sealed(receipt['original_named_proof'])
    before = sealed(receipt['original_before_inventory'])
    current, _ = add('save-1130-named', named['original_source_world'], named['frame'])
    confirmed, _ = add('save-1130-confirmed', receipt['original_confirmed_world'])
    glyph = named['rendered_filename']
    require((receipt['original_named_proof']['name'], receipt['original_named_proof']['sha256']) == (SAVE_NAMED, SAVE_NAMED_SHA)
            and (receipt['original_before_inventory']['name'], receipt['original_before_inventory']['sha256'])
                == (SAVE_BEFORE, SAVE_BEFORE_SHA)
            and receipt['actual_original_confirm_action_index'] == 4772
            and receipt['original_rendered_exact_filename'] == named['name'] == glyph['text'] == 'TRACE1130.SAV'
            and named['viewport_controls'] == receipt['viewport_controls']
            and named['field_bounds'] == receipt['filename_field_bounds'] == [362, 476, 662, 496]
            and glyph['bounds'] == receipt['painted_filename_ink_bounds'] == [366, 482, 459, 491]
            and named['name_available_in_both_dirs'] is True and before['directory_collision_absent'] is True
            and confirmed['world'] == stages[FINAL]['world']
            and receipt['original_settled_checkpoint']['sha256'] == stages['MY3231']['source']['checkpoint_sha256'],
            'Original four-digit named Save Game differs')
    current['paint'] = named['viewport_controls'] + [
        row('filename-field', 'Save filename field', named['field_bounds']),
        row('filename-ink', glyph['text'], glyph['bounds']) | {'measurement': glyph['measurement']}]
    if glyph.get('observed_separate_caret') is not None:
        current['paint'].append(row('filename-caret', 'Filename caret', glyph['observed_separate_caret']))
    current['source']['save_named_proof_sha256'] = receipt['original_named_proof']['sha256']
    click = 'action-4772-before.png'
    current['source']['confirm_before_frame_sha256'] = '14dead63885b4bec9596614cc89b90ca3d9de56ea5b987e96196b8ceb120f287'
    item(click, current['source']['confirm_before_frame_sha256'], binary=True)
    handoff = item(SAVE_HANDOFF, SAVE_HANDOFF_SHA)
    require((handoff['native_turn'], handoff['completed'], handoff['exact_primary_world_sha256'],
             handoff['same_original_executable_sha256']) == (1121, 1120, stages['MY3221']['source']['checkpoint_sha256'],
                                                           CAMPAIGN_PROVENANCE['executable_sha256']),
            'Original controller save handoff differs')
    # The named rectangle belongs to the named frame. Keep the separately sourced click visible without inventing image equality.
    require(actions[4772]['point'] == [437, 512]
            and [p['bounds'] for p in current['paint'] if p['id'] == 'ok'] == [[364, 502, 510, 522]],
            'Original save paint or click differs')
    inventory = before['original_preexisting_saves']
    prior_inventory = item('campaign-my3221-original-four-digit-save-before.private.json',
                           'a0be8c435f8af1d3f5c35d9515f32a1495d46ce352ab5c2c401ad0b648b39c7b')['original_preexisting_saves']
    require(set(inventory) - set(prior_inventory) == {'TRACE1120.SAV'}
            and all(inventory.get(name) == ref for name, ref in prior_inventory.items()),
            'Original retained top-level save inventory differs')
    scheduled = {'TRACE.SAV', *(f'TRACE{turn:03}.SAV' for turn in range(10, 1130, 10))}
    require(len(inventory) == before['original_preexisting_count'] == 117
            and receipt['number_of_preexisting_native_saves'] == 117 and receipt['all_preexisting_native_saves_byte_exact'] is True
            and scheduled <= inventory.keys() and set(inventory) - scheduled == {'BR636.SAV', 'BR641.SAV', 'BR644.SAV', 'OAK010.SAV'},
            'Original complete save cadence differs')
    return {'receipt_sha256': SAVE_HASHES[1], 'named_stage': current['id'], 'confirmed_stage': confirmed['id'],
            'confirmed_ordinal': 4772, 'before_frame_name': click, 'preexisting_byte_exact_count': 117,
            'scheduled_primary_entries': len(scheduled) + 1}


def build_order(stages, links, orbital, storm, journal, riot_order):
    rank = {key: (idx, 0) for key, idx in riot_order.items()}
    for link in links:
        rank[link['stage']] = (link['index'], 0)
    rank[CHOSEN] = (4535, 1)
    rank['MY3221'], rank[START] = (4519, -2), (4519, -1)
    rank[FINAL] = (4772, 1)
    rank['save-1130-named'], rank['save-1130-confirmed'] = (4772, -1), (4772, 0)
    for entry in orbital:
        if 'stage' in entry:
            rank[entry['stage']] = (entry['input']['index'], 0)
    for report in storm['original_painted_reports']:
        rank[report['stage']] = (report['close']['index'], 0)
    for action in journal:
        if action['action'] == 'settled':
            rank[f"MY{action['year']}"] = (action['index'], 0)
    require(rank.keys() == stages.keys(), 'Original route ordering anchors differ')
    return sorted(stages, key=rank.__getitem__)


def validate_world(world, digest):
    native = world['native']
    require(world_hash(world) == digest and SHA256.fullmatch(world['tile_grid_sha256'])
            and native['map'] == {'width': 40, 'height': 80}
            and [p['id'] for p in native['players']] == list(range(1, 8))
            and [p['id'] for p in native['players'] if p['alive']] == [1, 2]
            and [p['id'] for p in native['players'] if p['is_human']] == [1]
            and world['relationships'].keys() == {f'player:{i}' for i in range(1, 8)},
            'Original normalized world identity or roster differs')
    validate_workers(native)
    registry = {entry['slot'] for entry in world['prototype_registry']}
    require(len(registry) == len(world['prototype_registry'])
            and all(unit['prototype_id'] in registry for unit in native['units']), 'Original design registry differs')
    for domain in ACTORS:
        records, locations = native[domain], world['entity_locations'][domain]
        require(len(records) == len(locations) == len({r['runtime_id'] for r in records}), 'Original packed roster differs')
        for record, loc in zip(records, locations, strict=True):
            x, y = record['x'], record['y']
            require(native_tile(x, y) and record['owner'] in range(8)
                    and (record['runtime_id'], record['owner'], [x, y]) == (loc['native_slot'], loc['owner'], loc['tile'])
                    and 0 <= loc['tile_visibility_mask'] <= 255, 'Original location differs')
    for city, queue in zip(native['bases'], world['queues'], strict=True):
        require((queue['base_slot'], queue['owner'], queue['tile'], queue['project'], queue['minerals'])
                == (city['runtime_id'], city['owner'], [city['x'], city['y']], city['project_id'], city['raw_minerals'])
                and isinstance(queue['waiting'], list), 'Original native queue differs')


def validate_orbital(entries, stages, physical):
    require(len(entries) == len({r['id'] for r in entries}) == 78
            and len({r['input']['index'] for r in entries}) == 78
            and Counter((r['year'], r['project']) for r in entries) == ORBITAL_COUNTS
            and sum('stage' in r for r in entries) == 12, 'Original orbital notice inventory differs')
    for entry in entries:
        source, ack = entry['source'], entry['input']
        idx = ack['index']
        require(physical[idx]['point'] == [511, 432]
                and ack['before_frame']['name'] == f'action-{idx}-before.png'
                and ack['before_frame']['sha256'] == source['frame_sha256']
                and all(SHA256.fullmatch(value) for value in source.values()), 'Original orbital ACK or provenance differs')
        elements = stages[entry['stage']]['paint'] if 'stage' in entry else entry['paint']
        require([element['id'] for element in elements] ==
                ['notice', 'notice-title', 'notice-image', 'ok', 'ok-label', 'reported-build']
                and elements[3]['bounds'] == OK and elements[4]['bounds'] == [501, 426, 520, 438],
                'Measured original orbital notice geometry differs')
        if 'stage' in entry:
            stage = stages[entry['stage']]
            require(entry['stage'] == entry['id'] and source == stage['source']
                    and stage['source']['original-builders_sha256'] == entry['builder_source']['sha256']
                    and entry['current_queue']['tile'] == entry['prior_queue']['tile']
                    and entry['current_queue']['owner'] == entry['prior_queue']['owner'] == 2,
                    'Original named orbital site differs')
        else:
            census = entry['census']
            require(entry['id'] not in stages and entry['independent_named_city_binding'] is None
                    and census['modal'] != 0 and SHA256.fullmatch(entry['measured_control']['sha256'])
                    and SHA256.fullmatch(entry['world_sha256'])
                    and all(set(census['owner_counts'][domain]) == {str(i) for i in range(8)} for domain in ACTORS)
                    and (sum(census['owner_counts']['bases'].values()), sum(census['owner_counts']['units'].values()))
                        == (census['base_count'], census['unit_count']), 'Original compact orbital census differs')


def validate(doc):
    require(doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign' and doc['coordinates'] == COORDINATES
            and doc['provenance'] == CAMPAIGN_PROVENANCE | {'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA},
            'Original T1130 scope differs')
    route, worlds, audit = doc['route'], doc['worlds'], doc['audit']
    stages = {s['id']: s for s in route}
    require(len(stages) == len(route) and {s['world'] for s in route} == worlds.keys(), 'Original route inventory differs')
    for key, world in worlds.items():
        validate_world(world, key)
    for stage in route:
        native = worlds[stage['world']]['native']
        require((stage['native']['turn'], stage['native']['base_count'], stage['native']['unit_count']) ==
                (native['turn'], len(native['bases']), len(native['units']))
                and stage['year'] == 2100 + native['turn']
                and all(k.endswith('_sha256') and SHA256.fullmatch(v) for k, v in stage['source'].items())
                and len({p['id'] for p in stage['paint']}) == len(stage['paint']), 'Original stage source or native clock differs')
        for p in stage['paint']:
            row(p['id'], p['label'], p['bounds'])
    previous = None
    for year in YEARS:
        stage = stages[f'MY{year}']
        native = worlds[stage['world']]['native']
        require(stage['year'] == year and stage['native']['modal'] == 0
                and {(p['id'], p['label']) for p in stage['paint']} ==
                    {('mission-year', f'MISSION YEAR {year}'), ('turn-complete', 'TURN COMPLETE')}
                and set(stage['research_changes']) == {str(i) for i in range(1, 8)}, 'Original settled phase differs')
        if previous is not None:
            for now, old in zip(native['players'], previous, strict=True):
                require(stage['research_changes'][str(now['id'])] == {
                    'acquired': sorted(set(now['owned_tech_ids']) - set(old['owned_tech_ids'])),
                    'target_before': old['research_target'], 'target_after': now['research_target']},
                    'Original settled research changes differ')
        previous = native['players']

    journal, actions = journal_rows(doc['original_journal'])
    require(journal == doc['original_journal'] and actions == doc['original_inputs']
            and validated_transport(audit['transport'], actions) == audit['transport']
            and audit['transport_source_sha256'] == TRANSPORT_SHA and audit['events_source_sha256'] == AUDIT_SHA,
            'Original journal or controller receipt differs')
    physical = {a['index']: a for a in actions}
    click_frames = audit['click_frames']
    require([e['index'] for e in click_frames] == [e['index'] for e in actions if e['action'] == 'click']
            and all(e['before_frame']['name'] == f"action-{e['index']}-before.png"
                    and SHA256.fullmatch(e['before_frame']['sha256']) for e in click_frames),
            'Original click frame inventory differs')
    for link in doc['input_control_links']:
        stage = stages[link['stage']]
        measurement, = [p for p in stage['paint'] if p['id'] == link['element']]
        x1, y1, x2, y2 = measurement['bounds']
        x, y = physical[link['index']]['point']
        require(x1 <= x < x2 and y1 <= y < y2
                and link['before_frame']['name'] == f"action-{link['index']}-before.png"
                and SHA256.fullmatch(link['before_frame']['sha256']), 'Original bound input geometry differs')
    validate_orbital(audit['orbital'], stages, physical)
    journal_by_index = {entry['index']: entry for entry in journal}
    require(all(journal_by_index[r['measured_pending_journal_index']]['action'] == 'decision-required'
                and r['measured_pending_journal_index'] + 1 == r['input']['index']
                for r in audit['orbital'] if 'stage' not in r),
            'Original compact notice decision-to-click boundary differs')

    science = audit['science']
    science_stages = ('MY3221', 'MY3222', AWARD, CHOOSER, CHOSEN, 'MY3223')
    for identity, source, expected in zip(science_stages, science['stages'],
        ((48, 265, False), (48, 276, False), (-1, 281, True), (-1, 281, True), (61, 6, True), (61, 6, True)), strict=True):
        stage = stages[identity]
        player = worlds[stage['world']]['native']['players'][0]
        require((player['research_target'], player['research_accumulated'], 48 in player['owned_tech_ids'])
                    == expected == (source['research_target'], source['labs'], source['acquired_id48'])
                and source['n'] == stage['native']['turn'] and source['modal'] == stage['native']['modal']
                and source['source']['name'] == source_stem(identity) + '.private.json'
                and source['source']['sha256'] == stage['source']['checkpoint_sha256'], 'Original research event differs')
    cards = [p for p in stages[CHOOSER]['paint'] if p['id'].startswith('offer-')]
    require(science['selected_target_id'] == 61 and [(p['label'], p['bounds']) for p in cards] ==
            [('CENTAURI EMPATHY', [40, 206, 271, 587]), ('PLANETARY ECONOMICS', [275, 206, 508, 587]),
             ('NEURAL GRAFTING', [512, 206, 745, 587]), ('FIELD MODULATION', [749, 206, 982, 587])],
            'Original research chooser differs')
    storm = audit['storm']
    require(storm['stage'] == STORM and tuple(c['intake']['energy'] for c in storm['paused_gaian_intakes']) == (4, 3)
            and [tuple(row[2] for row in s['intake_nutrient_mineral_energy']) for s in storm['settled']] == list(ENERGIES)
            and [tuple(r['hive_painted_order']) for r in storm['original_painted_reports']] == list(REPORTS)
            and audit['oak_industrial_collapse']['settled_intake'] == [33, 1, 6], 'Original storm, survey or Oak phase differs')

    for identity in (*MARKETS, START, *(f'MY{y}' for y in YEARS[1:])):
        stage = stages[identity]
        world = worlds[stage['world']]
        market = stage['market_witness']
        require(market['faction_market_native_fields'].keys() == {f'player:{i}' for i in range(1, 8)}
                and market['faction_energy'] == energies(world)
                and market['actual_diplomacy_context']['modal'] == stage['native']['modal']
                and {(h['owner'], tuple(h['tile'])) for h in market['original_installed_headquarters']} == {(1, (0, 38)), (2, (1, 3))}
                and all(h['native_base'] == native_city(world['native'], h['owner'], h['tile'])
                        for h in market['original_installed_headquarters']), 'Original Market world differs')
    market = stages['MY3231']['market_witness']
    final = stages[FINAL]
    native = worlds[final['world']]['native']
    require(stages[START]['world'] == stages['MY3221']['world'] and final['world'] == stages['MY3231']['world']
            and final['source']['terminal_source_sha256'] == TERMINAL_SHA
            and final['native'] == {'turn': 1131, 'modal': 0, 'base_count': 37, 'unit_count': 2048}
            and owner_counts(native, 'units') == {'0': 0, '1': 13, '2': 2035, '3': 0, '4': 0, '5': 0, '6': 0, '7': 0}
            and [(p['research_target'], p['research_accumulated']) for p in native['players'][:2]] == [(61, 91), (88, 4681)]
            and market['faction_energy']['player:2'] == 282230
            and market['faction_market_native_fields']['player:2'] == {'deadline_turn': 1150, 'stake': 1112},
            'Original terminal native or financial state differs')
    save = audit['save_game']
    require(doc['save_receipts'] == [dict(zip(SAVE_FIELDS, v, strict=True)) | {'receipt_sha256': digest}
                                    for v, digest in zip(SAVE_VALUES, SAVE_HASHES, strict=True)]
            and (save['confirmed_ordinal'], save['preexisting_byte_exact_count'], save['scheduled_primary_entries'])
                == (4772, 117, 114) and audit['owner_reported_cumulative'] == CUMULATIVE,
            'Original Save Game or reported cumulative figures differ')
    reject_glyph_matrices(doc)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--prior-archive', type=Path, default=PRIOR_PATH)
    parser.add_argument('--expected-sha256')
    args = parser.parse_args()
    require(not args.out.resolve().is_relative_to(args.root.resolve())
            and not args.prior_archive.resolve().is_relative_to(args.root.resolve()), 'Public archive paths must be outside the seal')
    blob = (json.dumps(project(args.root, args.prior_archive), ensure_ascii=True, separators=(',', ':')) + '\n').encode()
    digest = sha256(blob).hexdigest()
    require(args.expected_sha256 is None or digest == args.expected_sha256, 'Projected T1130 digest differs')
    with args.out.open('xb') as stream:
        stream.write(blob)
    print(digest)


if __name__ == '__main__':
    main()
