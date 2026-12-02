"""Project and validate the owner-sealed original Crossfire T1130–T1140 continuation."""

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
from state_trace.original_campaign_grid import TILE_COLUMNS

MANIFEST_SHA = '06042c7935f30f21ac39a28367a6d6814b7160fb00615f13b42919cb63f8342d'
FOLLOW_ON_SHA = '00dc25fa5e19c794fc20531a61332a6950eb31f4892cfe9f4b4aac7a08ab2609'
MARKET_AUDIT = 'campaign-my3241-hive-market-original-t1140-audit.private.json'
MARKET_AUDIT_SHA = '11b2421b692b85341497da1576bf353c8d3b9ee5285b499c2d604f10c8111d7e'
TRANSPORT_SHA = '2c46444e53502b6747e5dcd1dad248209fe9905e3054f61d1558a2c2a4dab990'
PRIOR_SHA = '60a9e2fe92c188ef40de0fedb447a6b46d55d49b27a2e43a511691e95f4aca7e'
SAVE_BEFORE = 'campaign-my3241-original-four-digit-save-before.private.json'
SAVE_BEFORE_SHA = 'd1cfc30c2267566da2b55138a70240d9bb0dd674b24efedcff8f7ab8ab5dbae9'
SAVE_NAMED = 'campaign-my3241-original-four-digit-save-named.private.json'
SAVE_NAMED_SHA = '9140f49b4cff0791481e65c9a4531914f4376fbe625b9aca9788622da5addf15'
SAVE_HANDOFF = 'campaign-my3231-original-t1140-save-handoff.private.json'
SAVE_HANDOFF_SHA = '3f91b5f606353bf319dc3da9ee8489b043d6bec0267198c3b832965331b8437d'
AUDIT = 'campaign-my3241-original-oak-collapse-creche-and-orbit-t1140-audit.private.json'
AUDIT_SHA = '947b15c3c60fb51cbba7466b5fce0769e3386ca8de0430c229a6253cb5ad3379'
TRANSPORT = 'campaign-my3241-original-action-and-transport-t1140.private.json'
PROOF = 'post-retirement-follow-on-1140.private.json'
TERMINAL_SHA = '98511e5f3532f0e0a14036448aeb34af42b24a8da74e71bbaa798e4a25ecac4f'

PRIOR_PATH = Path(__file__).with_name('post-retirement-campaign-observations') / 'citizen-gaian-my3231.json'
START = 'campaign-my3231-t1130-verified-map'
FINAL = 'campaign-my3241-t1140-verified-map'
YEARS = tuple(range(3231, 3242))
MARKETS = tuple(f'campaign-my{year}-hive-market-initiative-notice-t1140' for year in YEARS[1:])
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left',
               'viewport_size': CAMPAIGN_PROVENANCE['viewport']}
OK = [182, 422, 840, 442]
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
SAVE_VALUES = (
    (1130, 1131, 3231, 333600, '866b8f5d76deacbc8e7704b9ad8eda691c639c14b5b0b0f30bbfb3bb6805ac2a'),
    (1140, 1141, 3241, 333600, '3a0735d09de48ba41cbe0dd94d7e7eab85855577e5930b964f66ba55a0f74538'),
)
SAVE_HASHES = ('271960465389ee9b770005c67441f47a80ecbb074c11808d1d1ac3c499a2f504',
               '39f9cab60cc639a88067aa95b8745f22728b46803aa1d7b77a13c5060e11c0ab')
ACTORS = ('bases', 'units')
CUMULATIVE = {'settled_worlds': 1141, 'scheduled_saves': 115, 'acquisitions': 287, 'queue_changes': 7084,
              'roster_changes': 1023, 'all_seven_progress': 4574}
CRECHE = 'campaign-my3238-original-oak-missing-creche-protest-t1140'
RIOT_ZERO = 'campaign-my3237-capital-riot-proceed-offer-t1140'
ORBITAL = ('campaign-my3234-original-morgan-collections-sky-hydroponics-lab-t1140',
           'campaign-my3235-original-morgan-collections-nessus-mining-station-t1140')
OAK = [4, 38]


def ref_name(ref):
    return ref.get('name', ref.get('source'))


def journal_rows(rows):
    fields = {'click': ('screen', 'native_year', 'point'), 'turn-complete': ('year', 'point'),
              'settled': ('year', 'completed'), 'decision-required': ('detail',)}
    result = [{'index': e['index'], 'action': e['action'], **{k: e[k] for k in fields[e['action']]}} for e in rows]
    require([e['index'] for e in result] == list(range(4773, 4853))
            and Counter(e['action'] for e in result) ==
                {'click': 35, 'turn-complete': 10, 'decision-required': 25, 'settled': 10},
            'Original journal inventory differs')
    physical = [normalize_action(e) for e in result if e['action'] in ('click', 'turn-complete')]
    require([e['native_year'] for e in physical if e['action'] == 'turn-complete'] == list(YEARS[:-1])
            and physical[-1] == {'index': 4852, 'action': 'click', 'point': [437, 512], 'native_year': 3241}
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
    require(initial['origin'] == [0, 0]
            and type(initial['hwnd']) is int and type(initial['pid']) is int
            and initial['title'] == "Sid Meier's Alpha Centauri" and all(row['target'] == initial for row in readbacks),
            'Original controller target or viewport origin differs')
    return [{'filename': entry['filename'], 'sha256': entry['sha256'],
             'ok': observed['ok'], 'point': observed['point'], 'messages': observed['messages']}
            for entry, observed in zip(entries, readbacks, strict=True)]


def transport_rows(entries):
    require(len(entries) == 45, 'Original controller receipt inventory differs')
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
        result.append(entry | {'journal_index': action['index'], 'native_year': action['native_year'], 'verified_same_original_window': True})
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
    require(sha256(raw).hexdigest() == PRIOR_SHA, 'Frozen T1130 archive differs')
    doc = json.loads(raw)
    old, = [s for s in doc['route'] if s['id'] == START]
    named, = [s for s in doc['route'] if s['id'] == 'save-1130-named']
    require(old['world'] == start['world'] and old['source']['checkpoint_sha256'] == start['source']['checkpoint_sha256']
            and old['source']['frame_sha256'] == start['source']['frame_sha256']
            and receipt['actual_original_confirm_action_index'] == 4772
            and doc['audit']['save_game']['receipt_sha256'] == SAVE_HASHES[0]
            and named['source']['save_named_proof_sha256'] == receipt['original_named_proof']['sha256']
            and [p['bounds'] for p in named['paint'] if p['id'] == 'ok'] == [[364, 502, 510, 522]],
            'Original T1130 overlap or save evidence differs')
    return {'archive_sha256': PRIOR_SHA, 'start_stage': START, 'previous_named_stage': named['id'],
            'previous_named_frame_sha256': named['source']['frame_sha256'], 'previous_receipt_sha256': SAVE_HASHES[0],
            'previous_confirm_ordinal': 4772}


def project(root, prior_archive=PRIOR_PATH):
    from io import BytesIO

    from PIL import Image
    from state_trace import workshop_t1070_dome_queue_original as reader

    mode = root.lstat()
    require(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.geteuid() and not mode.st_mode & 0o077,
            'Expected an owner-only original seal')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']
    require(len(files) == 289 and all(Path(name).name == name and name not in ('.', '..')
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
    actual_actions = transport_audit['actual_journal']
    journal, physical = check_journal_overlap(proof['original_actions'], actual_actions, transport_audit['ordinary_turns'])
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

    def add(identity, checkpoint=None, frame=None, *, wrapped=False):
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
        require(identity not in stages, 'Duplicate original stage')
        stage = {'id': identity, 'source': source, 'year': 2100 + census['native_turn'],
                 'source_label_year': int(identity[11:15]) if identity.startswith('campaign-my') else
                 (int(identity[2:]) if identity.startswith('MY') else 3241),
                 'paint': [], **state_reference(payload, worlds)}
        stages[identity] = stage
        return stage, payload

    original_census = audit['all_seven_worlds']
    for year, fact, census in zip(YEARS, proof['all_worlds'], original_census, strict=True):
        stage, payload = add(f'MY{year}', fact['native_world'], fact['map_frame'], wrapped=True)
        require(fact['calendar'] == {'year': year, 'native_turn': year - 2100, 'completed_turns': year - 2101}
                and census['year'] == year and census['world']['sha256'] == stage['source']['checkpoint_sha256']
                and census['native_actor_counts'] == list(owner_counts(payload['native'], 'units').values())
                and census['all_seven_research'] == payload['native']['players'], 'Original settled census differs')
        stage['research_changes'] = fact['research_changes']
        stage['source']['paint_source_sha256'] = FOLLOW_ON_SHA
        stage['paint'] = [row(p['id'], p['painted_label'], p['bounds']) for p in fact['original_hud'] if p['agrees_with_expected']]
    research_name = 'research-observed-my3231-my3241.private.json'
    research = item(research_name)
    require((research['first_year'], research['last_year'], research['executable_sha256']) ==
            (3231, 3241, CAMPAIGN_PROVENANCE['executable_sha256']), 'Original research window differs')
    for year, point in zip(YEARS, research['points'], strict=True):
        stage = stages[f'MY{year}']
        validate_research_point(point, stage, worlds[stage['world']]['native'])
        stage['source']['annual_research_sha256'] = files[research_name]['sha256']
    start, _ = add(START)
    final, final_raw = add(FINAL)
    terminal = item(FINAL + '.terminal.private.json', TERMINAL_SHA)
    require(terminal['world'] == final_raw and terminal['frame_sha256'] == final['source']['frame_sha256']
            and terminal['native_checkpoint_sha256'] == final['source']['checkpoint_sha256']
            and terminal['original_executable_sha256'] == CAMPAIGN_PROVENANCE['executable_sha256'],
            'Original final terminal differs')
    final['source']['terminal_source_sha256'] = TERMINAL_SHA
    links = []

    market = item(MARKET_AUDIT, MARKET_AUDIT_SHA)
    market_rows = {r['original_world']['name']: r for r in (*market['points'], *market['market_notice_stages'])}
    require(len(market['points']) == 11 and len(market['market_notice_stages']) == 10 and len(market_rows) == 21,
            'Original Market phase inventory differs')
    for identity in (*MARKETS, *(f'MY{year}' for year in YEARS)):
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

    vision = reader.DomeVision(root)

    def decode(payload):
        with Image.open(BytesIO(payload)) as image:
            require(list(image.size) == COORDINATES['viewport_size'], 'Original viewport differs')
            return image.convert('RGB')

    def notice_layout(payload):
        from state_trace.post_retirement_t1120_notice_layouts import measure

        elements = measure(decode(payload), vision, 'OPERATIONS DIRECTOR', reader)
        for element in elements:
            if element['id'] == 'notice-image':
                element['label'] = 'Notice image'
        return elements

    orbital = project_morgan(audit['orbital_launches'], add, sealed, stages, worlds, actions, click_frames,
                             notice_layout, links)
    creche = project_creche(audit['actual_creche_protest'], add, sealed, stages, worlds, actions, links)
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
        if turn == 1130:
            seam = prior_seam(prior_archive, start, receipt)
        else:
            save = project_save(receipt, stages, add, sealed, item, actions)
            frame = {'name': save['before_frame_name'],
                     'sha256': stages[save['named_stage']]['source']['confirm_before_frame_sha256']}
            save['confirmation_layout'] = {'before_frame': frame,
                                           'paint': measure_save_confirmation(decode(sealed(frame, binary=True)), vision, reader)}
    riot_order = {}
    for year in YEARS[1:]:
        for suffix, point in (('offer', [511, 452]), ('selected', [675, 482])):
            identity = f'campaign-my{year}-capital-riot-proceed-{suffix}-t1140'
            stage, _ = add(identity)
            observed, = [a for a in physical if a['point'] == point and a['native_year'] == year]
            before, = [r['before_frame'] for r in click_frames if r['index'] == observed['index']]
            require(before['sha256'] == stage['source']['frame_sha256'], 'Original riot pre-click frame differs')
            phase, control = ('riot-before', 'proceed') if suffix == 'offer' else ('riot-proceed', 'ok')
            measured, _ = reader.notice_view(decode(sealed(before, binary=True)), vision, phase)
            stage['paint'] = [{k: v for k, v in element.items()
                               if k in ('id', 'label', 'bounds', 'role', 'measurement', 'selected') and v is not None}
                              for element in measured]
            for element in stage['paint']:
                if element['id'] == 'notice-image':
                    element['label'] = 'Notice image'
            links.append({'stage': identity, 'element': control, 'index': observed['index'], 'before_frame': before})
            riot_order[identity] = observed['index']
    collapse = project_collapse(audit, sealed, stages, worlds)
    order = build_order(stages, links, orbital, journal, riot_order)
    doc = {'version': 1, 'mode': 'one consecutive original campaign', 'coordinates': COORDINATES,
           'provenance': CAMPAIGN_PROVENANCE | {'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA},
           'route': [stages[key] for key in order], 'worlds': worlds, 'original_inputs': physical,
           'original_journal': journal, 'input_control_links': sorted(links, key=lambda x: x['index']),
           'save_receipts': saves, 'audit': {'seam': seam, 'save_game': save, 'collapse': collapse, 'creche': creche,
               'market_source_sha256': MARKET_AUDIT_SHA, 'orbital': orbital, 'transport': transport,
               'transport_source_sha256': TRANSPORT_SHA, 'click_frames': click_frames,
               'journal_overlap': {'rows': len(actual_actions) - 2, 'previous_confirm_ordinal': 4772},
               'events_source_sha256': AUDIT_SHA, 'owner_reported_cumulative': CUMULATIVE}}
    validate(doc)
    return doc


def paint(identity, evidence):
    return row(identity, evidence['text'], evidence['bounds']) | {
        k: evidence[k] for k in ('raw_ocr', 'transcription') if k in evidence}


def measure_save_confirmation(image, vision, reader):
    controls = reader.city.control(image, vision, 'ok', 'OK', (361, 500, 512, 524), (421, 504, 454, 522))
    controls.extend(reader.city.control(image, vision, 'cancel', 'CANCEL', (511, 500, 663, 524), (550, 504, 622, 522)))
    return [{key: element[key] for key in ('id', 'label', 'bounds', 'role', 'measurement')} for element in controls]


def project_save(receipt, stages, add, sealed, item, actions):
    named = sealed(receipt['original_named_proof'])
    before = sealed(receipt['original_before_inventory'])
    current, _ = add('save-1140-named', named['original_source_world'], named['frame'])
    confirmed, _ = add('save-1140-confirmed', receipt['original_confirmed_world'])
    glyph = named['rendered_filename']
    require((receipt['original_named_proof']['name'], receipt['original_named_proof']['sha256']) == (SAVE_NAMED, SAVE_NAMED_SHA)
            and (receipt['original_before_inventory']['name'], receipt['original_before_inventory']['sha256'])
                == (SAVE_BEFORE, SAVE_BEFORE_SHA)
            and receipt['actual_original_confirm_action_index'] == 4852
            and receipt['original_rendered_exact_filename'] == named['name'] == glyph['text'] == 'TRACE1140.SAV'
            and named['viewport_controls'] == receipt['viewport_controls']
            and named['field_bounds'] == receipt['filename_field_bounds'] == [362, 476, 662, 496]
            and glyph['bounds'] == receipt['painted_filename_ink_bounds'] == [366, 482, 459, 491]
            and named['name_available_in_both_dirs'] is True and before['directory_collision_absent'] is True
            and confirmed['world'] == stages[FINAL]['world']
            and receipt['original_settled_checkpoint']['sha256'] == stages['MY3241']['source']['checkpoint_sha256'],
            'Original four-digit named Save Game differs')
    current['paint'] = named['viewport_controls'] + [
        row('filename-field', 'Save filename field', named['field_bounds']),
        row('filename-ink', glyph['text'], glyph['bounds']) | {'measurement': glyph['measurement']}]
    if glyph.get('observed_separate_caret') is not None:
        current['paint'].append(row('filename-caret', 'Filename caret', glyph['observed_separate_caret']))
    current['source']['save_named_proof_sha256'] = receipt['original_named_proof']['sha256']
    click = 'action-4852-before.png'
    current['source']['confirm_before_frame_sha256'] = 'c1c5dcf0439b4b1fec37db556e8b09c85564ac71a56f9657791af4322f089a2b'
    item(click, current['source']['confirm_before_frame_sha256'], binary=True)
    handoff = item(SAVE_HANDOFF, SAVE_HANDOFF_SHA)
    require((handoff['native_turn'], handoff['completed'], handoff['exact_primary_world_sha256'],
             handoff['same_original_executable_sha256']) == (1131, 1130, stages['MY3231']['source']['checkpoint_sha256'],
                                                           CAMPAIGN_PROVENANCE['executable_sha256']),
            'Original controller save handoff differs')
    # The named rectangle belongs to the named frame. Keep the separately sourced click visible without inventing image equality.
    require(actions[4852]['point'] == [437, 512]
            and [p['bounds'] for p in current['paint'] if p['id'] == 'ok'] == [[364, 502, 510, 522]],
            'Original save paint or click differs')
    inventory = before['original_preexisting_saves']
    prior_inventory = item('campaign-my3231-original-four-digit-save-before.private.json',
                           'c913faeb6bbfa33631eaa9a4d583069d857e3438cc15c96d37262c0784e489aa')['original_preexisting_saves']
    require(set(inventory) - set(prior_inventory) == {'TRACE1130.SAV'}
            and all(inventory.get(name) == ref for name, ref in prior_inventory.items()),
            'Original retained top-level save inventory differs')
    scheduled = {'TRACE.SAV', *(f'TRACE{turn:03}.SAV' for turn in range(10, 1140, 10))}
    require(len(inventory) == before['original_preexisting_count'] == 118
            and receipt['number_of_preexisting_native_saves'] == 118 and receipt['all_preexisting_native_saves_byte_exact'] is True
            and scheduled <= inventory.keys() and set(inventory) - scheduled == {'BR636.SAV', 'BR641.SAV', 'BR644.SAV', 'OAK010.SAV'},
            'Original complete save cadence differs')
    foreign = inventory['OAK010.SAV']
    require(foreign == {'bytes': 296696, 'sha256': 'a4b993106496d65bb477295844569eaaf6024ab55bd988cef2d4788fc986c859'},
            'Original unchanged external member differs')
    return {'receipt_sha256': SAVE_HASHES[1], 'named_stage': current['id'], 'confirmed_stage': confirmed['id'],
            'excluded_foreign_inventory_member': {'name': 'OAK010.SAV', **foreign},
            'confirmed_ordinal': 4852, 'before_frame_name': click, 'preexisting_byte_exact_count': 118,
            'scheduled_primary_entries': len(scheduled) + 1}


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
    require(args.expected_sha256 is None or digest == args.expected_sha256, 'Projected T1140 digest differs')
    with args.out.open('xb') as stream:
        stream.write(blob)
    print(digest)


def check_journal_overlap(proof_actions, actual_actions, ordinary_turns):
    require(len(proof_actions) == len(actual_actions) == 80
            and [(e['index'], e['action']) for e in proof_actions[:2]] ==
                [(4771, 'decision-required'), (4772, 'click')]
            and proof_actions[1]['point'] == [437, 512]
            and proof_actions[2:] == actual_actions[:-2] and ordinary_turns == 10
            and [(e['index'], e['action']) for e in actual_actions[-2:]] ==
                [(4851, 'decision-required'), (4852, 'click')], 'Original journal seam or exact overlap differs')
    return journal_rows(actual_actions)


def project_creche(evidence, add, sealed, stages, worlds, actions, links):
    stage, payload = add(CRECHE)
    source = stage['source']
    receipt, definition_ref = (evidence[k] for k in ('original_pending_city', 'native_facility_definition'))
    direct, definition = sealed(receipt), sealed(definition_ref)
    final = stages['MY3241']
    before = evidence['painted_before']
    sealed(before, binary=True)
    require((evidence['original_ack'], evidence['original_point'], evidence['okay'], before['name'])
            == (4825, [511, 432], OK, 'action-4825-before.png')
            and actions[4825]['point'] == evidence['original_point']
            and (direct['checkpoint_sha256'], direct['frame_sha256'], direct['native_turn'], direct['modal'])
                == (source['checkpoint_sha256'], source['frame_sha256'], 1138, 1)
            and (definition['native_turn'], definition['original_executable_sha256'], definition['source_sha256'],
                 definition['facility_id'], definition['definition']) ==
                (1141, CAMPAIGN_PROVENANCE['executable_sha256'], final['source']['checkpoint_sha256'], 2, "Children's Creche"),
            'Original Oak protest source differs')
    city = native_city(payload['native'], 1, OAK)
    observed, = [c for c in direct['original_gaian_cities'] if c['tile'] == OAK]
    pending, = [c for c in direct['original_gaian_installed_bits'] if c['tile'] == OAK]
    end, = [c for c in definition['cities'] if c['tile'] == OAK]
    require(observed['native_city'] == city
            and pending['slot'] == end['native_slot'] == city['runtime_id'] == 36
            and not bytes.fromhex(pending['bits_hex'])[0] & (1 << 2)
            and not bytes.fromhex(end['original_bits_hex'])[0] & (1 << 2)
            and end['installed_creche'] is False and evidence['creche_bit_absent_at_oak'] is True,
            'Original Oak installed facility or city readback differs')
    settled = stages['MY3238']
    after_world = worlds[settled['world']]
    after = native_city(after_world['native'], 1, OAK)
    queue, = [q for q in payload['queues'] if q['owner'] == 1 and q['tile'] == OAK]
    require(queue in after_world['queues'], 'Original Oak protest queue changed')
    fields = evidence['stable_derived_oak_fields']
    stable = {k: city[k] for k in fields}
    require(stable == {k: after[k] for k in fields}, 'Original Oak protest fields changed')
    stage['city_witness'] = {'base': city, 'labels': {'2': definition['definition']}, 'installed_facility_bits': {'2': False}}
    stage['source'].update(creche_city_sha256=receipt['sha256'], creche_definition_sha256=definition_ref['sha256'],
                           ack_before_frame_sha256=before['sha256'])
    stage['paint'] = [paint(f'headline-{i}', p) for i, p in enumerate(evidence['glyphs'])] + [row('ok', 'OK', OK)]
    links.append({'stage': CRECHE, 'element': 'ok', 'index': 4825, 'before_frame': before})
    return {'stage': CRECHE, 'settled_stage': settled['id'], 'pending_city_source': receipt,
            'native_definition_source': definition_ref, 'facility_id': 2, 'installed_at_oak': False,
            'stable_derived_oak_fields': stable, 'same_site_queue': queue, 'direct_drone_count': None}


def project_morgan(entries, add, sealed, stages, worlds, actions, click_frames, notice_layout, links):
    result = []
    for identity, entry, year, index, project in zip(ORBITAL, entries, (3234, 3235), (4791, 4800), (-65, -66), strict=True):
        stage, payload = add(identity, entry['pending_world'], entry['before_frame'])
        evidence = sealed(entry['source'])
        city = native_city(payload['native'], 2, [1, 53])
        builder, = evidence['current_original_cities']
        prior = stages[f'MY{year-1}']
        settled = stages[f'MY{year}']
        require((entry['year'], entry['project'], entry['original_ack']) == (year, project, index)
                and (evidence['native_turn'], evidence['source'], evidence['source_sha256'],
                     evidence['previous_settled_source'], evidence['previous_settled_sha256']) ==
                    (year - 2101, identity + '.private.json', stage['source']['checkpoint_sha256'],
                     f'my{year-1}.private.json', prior['source']['checkpoint_sha256'])
                and builder['city_name'] == 'Morgan Collections' and builder['city'] == city and city['runtime_id'] == 8
                and evidence['previous_queue'] in worlds[prior['world']]['queues']
                and entry['settled_queue'] in worlds[settled['world']]['queues']
                and actions[index]['point'] == [511, 432] and actions[index]['native_year'] == year - 1,
                'Original Morgan Collections city, queues or acknowledgment differs')
        queue, = [q for q in payload['queues'] if q['owner'] == 2 and q['tile'] == [1, 53]]
        before, = [r['before_frame'] for r in click_frames if r['index'] == index]
        require(before['sha256'] == stage['source']['frame_sha256'], 'Original Morgan Collections acknowledgment frame differs')
        stage['original_builders'] = {'current_original_cities': [builder]}
        stage['source']['original-builders_sha256'] = entry['source']['sha256']
        stage['paint'] = notice_layout(sealed(before, binary=True))
        links.append({'stage': identity, 'element': 'ok', 'index': index, 'before_frame': before})
        result.append({'stage': identity, 'index': index, 'before_frame': before, 'builder_source': entry['source'],
                       'prior_stage': prior['id'], 'settled_stage': settled['id'],
                       'prior_queue': evidence['previous_queue'], 'pending_queue': queue, 'settled_queue': entry['settled_queue']})
    return result


COLLAPSE_TURNS = (1126, 1127, *range(1127, 1137), 1137, *range(1137, 1142))
COLLAPSE_BYTES = (0, 10, *range(10, 0, -1), 0, 0, 0, 0, 0, 0)
COLLAPSE_MINERALS = (2, 2, *([1] * 11), *([2] * 5))


def checked_city_byte(city):
    payload = bytes.fromhex(city['raw_native_row_hex'])
    require(len(payload) == 308 and sha256(payload).hexdigest() == city['raw_native_row_sha256'],
            'Original Oak city record does not match its digest')
    return payload[292]


def collapse_readback(data, source, entry, byte_reader):
    city, = [c for c in data['original_gaian_cities'] if c['tile'] == OAK]
    radius = city['original_radius_tiles']
    require(city['native_radius_tile_columns'] == TILE_COLUMNS and len(radius) == 21
            and [r['bit'] for r in radius] == list(range(21))
            and len({tuple(r['row'][1:3]) for r in radius}) == 21
            and all(len(r['row']) == len(TILE_COLUMNS) and native_tile(*r['row'][1:3]) for r in radius)
            and radius[0]['row'][1:3] == OAK
            and city['native_city']['runtime_id'] == 36 and city['native_city']['owner'] == 1
            and SHA256.fullmatch(city['raw_native_row_sha256'])
            and data['native_turn'] == entry['turn']
            and city['stored_intakes'][1] == entry['oak_stored_minerals']
            and byte_reader(city) == entry['observed_city_byte_292'], 'Original Oak city byte, intake or radius differs')
    return {'source': source, 'native_turn': data['native_turn'], 'checkpoint_sha256': data['checkpoint_sha256'],
            'frame_sha256': data['frame_sha256'], 'city': city['native_city'],
            'stored_intake': city['stored_intakes'], 'city_record_sha256': city['raw_native_row_sha256'],
            'observed_byte_at_offset_292': entry['observed_city_byte_292'], 'phase': entry['phase']}, radius


def project_collapse(audit, sealed, stages, worlds, *, byte_reader=checked_city_byte):
    require(audit['oak_radius_rows_equal_across_observed_boundaries'] is True, 'Original Oak radius claim differs')
    entries = []
    measured_radius = None
    for entry in audit['collapse_sequence']:
        ref = entry['prior_reference']
        data = sealed(ref)
        reading, radius = collapse_readback(data, ref, entry, byte_reader)
        if measured_radius is None:
            measured_radius = radius
        require(radius == measured_radius, 'Original Oak measured radius rows differ')
        identity = RIOT_ZERO if entry['phase'] == 'actual-capital-riot-pending' else f"MY{2100 + entry['turn']}"
        if identity in stages:
            stage = stages[identity]
            source = stage['source']
            require((reading['checkpoint_sha256'], reading['frame_sha256'])
                    == (source['checkpoint_sha256'], source['frame_sha256'])
                    and reading['city'] == native_city(worlds[stage['world']]['native'], 1, OAK),
                    'Original Oak route world/frame linkage differs')
            source['oak-collapse-observation_sha256'] = ref['sha256']
            reading['stage'] = identity
        entries.append(reading)
    result = {'source_sha256': AUDIT_SHA, 'site': OAK, 'native_city_slot': 36, 'observations': entries,
              'tile_columns': TILE_COLUMNS, 'radius_tiles': [e['row'][1:3] for e in measured_radius],
              'equal_radius_rows': measured_radius, 'separate_expiry_notice_observed': False}
    validate_collapse(result, stages, worlds)
    return result


def build_order(stages, links, orbital, journal, riot_order):
    rank = {key: (idx, 0) for key, idx in riot_order.items()}
    for link in links:
        rank[link['stage']] = (link['index'], 0)
    rank['MY3231'], rank[START] = (4772, -2), (4772, -1)
    rank[FINAL] = (4852, 1)
    rank['save-1140-named'], rank['save-1140-confirmed'] = (4852, -1), (4852, 0)
    for entry in orbital:
        rank[entry['stage']] = (entry['index'], 0)
    for action in journal:
        if action['action'] == 'settled':
            rank[f"MY{action['year']}"] = (action['index'], 0)
    require(rank.keys() == stages.keys(), 'Original route ordering anchors differ')
    return sorted(stages, key=rank.__getitem__)


def validate(doc):
    require(doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign' and doc['coordinates'] == COORDINATES
            and doc['provenance'] == CAMPAIGN_PROVENANCE | {'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA},
            'Original T1140 scope differs')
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
    require(audit['journal_overlap'] == {'rows': 78, 'previous_confirm_ordinal': 4772}, 'Original journal overlap differs')
    validate_collapse(audit['collapse'], stages, worlds)
    validate_creche(audit['creche'], stages, worlds)
    validate_morgan(audit['orbital'], stages, worlds, physical)
    for identity in (*MARKETS, *(f'MY{y}' for y in YEARS)):
        stage = stages[identity]
        world = worlds[stage['world']]
        market = stage['market_witness']
        require(market['faction_market_native_fields'].keys() == {f'player:{i}' for i in range(1, 8)}
                and market['faction_energy'] == energies(world)
                and market['actual_diplomacy_context']['modal'] == stage['native']['modal']
                and {(h['owner'], tuple(h['tile'])) for h in market['original_installed_headquarters']} == {(1, (0, 38)), (2, (1, 3))}
                and all(h['native_base'] == native_city(world['native'], h['owner'], h['tile'])
                        for h in market['original_installed_headquarters']), 'Original Market world differs')
    market = stages['MY3241']['market_witness']
    final = stages[FINAL]
    native = worlds[final['world']]['native']
    require(stages[START]['world'] == stages['MY3231']['world'] and final['world'] == stages['MY3241']['world']
            and final['source']['terminal_source_sha256'] == TERMINAL_SHA
            and final['native'] == {'turn': 1141, 'modal': 0, 'base_count': 37, 'unit_count': 2048}
            and owner_counts(native, 'units') == {'0': 0, '1': 13, '2': 2035, '3': 0, '4': 0, '5': 0, '6': 0, '7': 0}
            and [(p['research_target'], p['research_accumulated']) for p in native['players'][:2]] == [(61, 181), (88, 1894)]
            and (market['faction_energy']['player:1'], market['faction_energy']['player:2']) == (0, 307519)
            and market['faction_market_native_fields']['player:2'] == {'deadline_turn': 1160, 'stake': 1112},
            'Original terminal native or financial state differs')
    save = audit['save_game']
    layout = save['confirmation_layout']
    confirm = physical[save['confirmed_ordinal']]
    buttons = {element['id']: element for element in layout['paint']}
    require(layout['before_frame']['name'] == save['before_frame_name']
            and layout['before_frame']['sha256'] == stages[save['named_stage']]['source']['confirm_before_frame_sha256']
            and set(buttons) == {'ok', 'ok-label', 'cancel', 'cancel-label'}
            and buttons['ok']['bounds'] == [364, 502, 510, 522] and confirm['point'] == [437, 512],
            'Original confirmation frame or independently measured Save control differs')
    require(doc['save_receipts'] == [dict(zip(SAVE_FIELDS, v, strict=True)) | {'receipt_sha256': digest}
                                    for v, digest in zip(SAVE_VALUES, SAVE_HASHES, strict=True)]
            and (save['confirmed_ordinal'], save['preexisting_byte_exact_count'], save['scheduled_primary_entries'])
                == (4852, 118, 115) and audit['owner_reported_cumulative'] == CUMULATIVE,
            'Original Save Game or reported cumulative figures differ')
    reject_glyph_matrices(doc)


def validate_collapse(audit, stages, worlds):
    require(audit['source_sha256'] == AUDIT_SHA and audit['site'] == OAK and audit['native_city_slot'] == 36
            and audit['tile_columns'] == TILE_COLUMNS and audit['separate_expiry_notice_observed'] is False,
            'Original Oak collapse scope differs')
    rows = audit['equal_radius_rows']
    require(len(rows) == 21 and [r['bit'] for r in rows] == list(range(21))
            and rows[0]['row'][1:3] == OAK and len({tuple(r['row'][1:3]) for r in rows}) == 21
            and audit['radius_tiles'] == [r['row'][1:3] for r in rows],
            'Original Oak radius differs')
    for entry, turn, byte, minerals in zip(audit['observations'], COLLAPSE_TURNS, COLLAPSE_BYTES, COLLAPSE_MINERALS, strict=True):
        city = entry['city']
        require((entry['native_turn'], entry['observed_byte_at_offset_292'], entry['stored_intake'][1])
                == (turn, byte, minerals)
                and (city['runtime_id'], city['owner'], city['x'], city['y']) == (36, 1, *OAK)
                and all(SHA256.fullmatch(entry[k]) for k in ('checkpoint_sha256', 'frame_sha256', 'city_record_sha256'))
                and SHA256.fullmatch(entry['source']['sha256']) and 'raw_native_row_hex' not in entry,
                'Original Oak collapse phase differs')
        identity = RIOT_ZERO if entry['phase'] == 'actual-capital-riot-pending' else f'MY{turn+2100}'
        if identity in stages:
            stage = stages[identity]
            require(entry['stage'] == identity and entry['source']['name'].startswith(source_stem(identity) + '.')
                    and entry['source']['sha256'] == stage['source']['oak-collapse-observation_sha256']
                    and (entry['checkpoint_sha256'], entry['frame_sha256']) ==
                        (stage['source']['checkpoint_sha256'], stage['source']['frame_sha256'])
                    and city == native_city(worlds[stage['world']]['native'], 1, OAK), 'Original Oak stage linkage differs')
        else:
            require('stage' not in entry and turn < 1131, 'Original historical Oak receipt was promoted to a local stage')


def validate_creche(audit, stages, worlds):
    stage, settled = stages[CRECHE], stages['MY3238']
    require((audit['stage'], audit['settled_stage'], audit['facility_id'], audit['installed_at_oak'], audit['direct_drone_count'])
                == (CRECHE, 'MY3238', 2, False, None)
            and audit['pending_city_source']['sha256'] == stage['source']['creche_city_sha256']
            and audit['native_definition_source']['sha256'] == stage['source']['creche_definition_sha256']
            and [(p['label'], p['bounds']) for p in stage['paint']] == [
                ('CITIZENS OF RESPLENDENT OAK PROTEST LACK OF CHILDREN’S CRECHE!', [389, 293, 820, 308]),
                ('DRONE ACTIVITY INCREASED.', [389, 313, 558, 328]), ('OK', OK)],
            'Original Children’s Creche notice differs')
    city, after = (native_city(worlds[s['world']]['native'], 1, OAK) for s in (stage, settled))
    stable = audit['stable_derived_oak_fields']
    require(stable.keys() == {'doctor_codes', 'specialists', 'worked_mask', 'population', 'project_id'}
            and stable == {key: city[key] for key in stable} == {key: after[key] for key in stable}
            and all(audit['same_site_queue'] in worlds[s['world']]['queues'] for s in (stage, settled))
            and (audit['same_site_queue']['owner'], audit['same_site_queue']['tile']) == (1, OAK)
            and stage['city_witness'] == {'base': city, 'labels': {'2': "Children's Creche"},
                                          'installed_facility_bits': {'2': False}},
            'Original Oak protest native field stability differs')


def validate_morgan(entries, stages, worlds, physical):
    for entry, identity, year, index, projects in zip(entries, ORBITAL, (3234, 3235), (4791, 4800),
                                                      ((131, -65, -66), (-66, -66, 131)), strict=True):
        stage = stages[identity]
        require((entry['stage'], entry['index'], entry['prior_stage'], entry['settled_stage'])
                    == (identity, index, f'MY{year-1}', f'MY{year}')
                and entry['builder_source']['sha256'] == stage['source']['original-builders_sha256']
                and entry['before_frame']['name'] == f'action-{index}-before.png'
                and entry['before_frame']['sha256'] == stage['source']['frame_sha256']
                and physical[index]['point'] == [511, 432], 'Original Morgan Collections notice source differs')
        staged = (entry['prior_stage'], identity, entry['settled_stage'])
        for key, phase, project in zip(staged, ('prior_queue', 'pending_queue', 'settled_queue'), projects, strict=True):
            queue = entry[phase]
            require((queue['base_slot'], queue['owner'], queue['tile'], queue['project']) == (8, 2, [1, 53], project)
                    and queue in worlds[stages[key]['world']]['queues'], 'Original Morgan Collections queue phase differs')


if __name__ == '__main__':
    main()
