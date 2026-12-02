"""Project and validate the owner-sealed original Crossfire T1180–T1190 continuation."""

import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import stat

from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, SHA256
from state_trace.original_campaign_verify import require
from state_trace.post_retirement_t510_extract import read, row, state_reference
from state_trace.post_retirement_t710_extract import SESSION_SHA
from state_trace.post_retirement_t770_extract import validate_research_point
from state_trace.post_retirement_t840_extract import frame_name, source_stem
from state_trace.post_retirement_t890_extract import normalize_action, reject_glyph_matrices
from state_trace.post_retirement_t940_extract import energies, native_city
from state_trace.post_retirement_t1140_extract import (
    owner_counts, paint, ref_name, source_transport, stage_census, validate_world,
)
from state_trace.post_retirement_t970_extract import notice_paint
from state_trace.post_retirement_t1170_extract import named_queue
from state_trace.post_retirement_t1160_extract import (
    identifier, oak_queue, save_confirmation_layout, scoped_design_units, scoped_route,
)

MANIFEST_SHA = '06db47150ab0f6c9cdd85827f7a9b7cae2ee33dd58b6136944e20929db5d0896'
OWNER_TAR_SHA = 'a55b1f67af8b7765e79cbd0baa19a8da22d1eac87e845c756bfb8071348ef42b'
FOLLOW_ON_SHA = '7c357fac5d85a0a7c3baed8e63acd666b122dc23a1442930e8b51707cc05e2d5'
MARKET_AUDIT = 'campaign-my3291-hive-market-original-t1190-audit.private.json'
MARKET_AUDIT_SHA = 'bb4d8a165d096b5c458333c27a0eb62d3e2681cf31fddaa2f03a302b1b2157b4'
TRANSPORT_SHA = '43ee1abeedd09367044ec17232405ea3d09b92f95007a902b1a53a2b37e37eec'
PRIOR_SHA = 'bd0598cb9dddd35593e8a4a3d9a6fd2a0008f2af0d24f73e37f7355504110338'
SAVE_BEFORE = 'campaign-my3291-original-four-digit-save-before.private.json'
SAVE_BEFORE_SHA = '9ad94517da1e27549a710c69d560072f26daf689a21119205c177b1029460b45'
SAVE_NAMED = 'campaign-my3291-original-four-digit-save-named.private.json'
SAVE_NAMED_SHA = '3d63af74c6b06f0c1ebeafa8fc1c5b74159ae4dbecd830a18b6f9407748e45d5'
SAVE_HANDOFF = 'campaign-my3281-original-t1190-save-handoff.private.json'
SAVE_HANDOFF_SHA = 'f5ab4a4637af4bb2e71fbaa6df9047156559d4c01c21b13c267e90cf263c9150'
AUDIT = 'campaign-my3291-original-sunspot-restoration-and-orbits-t1190-audit.private.json'
AUDIT_SHA = '36303fdac2ea42966b33859e23b8ce8087021d18254f46f81c72ca10674fd7c5'
TRANSPORT = 'campaign-my3291-original-action-and-transport-t1190.private.json'
PROOF = 'post-retirement-follow-on-1190.private.json'
FINAL_SETTLED_SHA = '60a35c43e9e159ffc7990bc87ab7b1ee159f27107dfbc6d0972780727fff1d32'
TERMINAL_SHA = 'b26e3216121408d7ab03480d60a07d90a4d998e5ef1373b529dfd35c94b64064'

PRIOR_PATH = Path(__file__).with_name('post-retirement-campaign-observations') / 'citizen-gaian-my3281.json'
START = 'campaign-my3281-t1180-verified-map'
FINAL = 'campaign-my3291-t1190-verified-map'
YEARS = tuple(range(3281, 3292))
MARKETS = tuple(f'campaign-my{year}-hive-market-initiative-notice-t1190' for year in YEARS[1:])
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left',
               'viewport_size': CAMPAIGN_PROVENANCE['viewport']}
OK = [182, 422, 840, 442]
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
SAVE_VALUES = (
    (1180, 1181, 3281, 333600, '0b10e6e6329de0dab136580a5ea996ef73bf72976d4fcd4241665b1020eb8989'),
    (1190, 1191, 3291, 333600, '508909d523625ea74029a1a67d9c0ee594208a8ba4440bf4d2a180ba661ac194'),
)
SAVE_HASHES = ('cf277b2fc41bb8b2305bb6dab5d648f9a626c538107a116409a487aeb98642e9',
               '92325f1ccd5e32be8934001b8a99afa46eae7b430b6f3a170f4febff21171a8c')
CUMULATIVE = {'settled_worlds': 1191, 'scheduled_saves': 120, 'acquisitions': 289, 'queue_changes': 7336,
              'roster_changes': 1032, 'all_seven_progress': 4674}


def journal_rows(rows):
    fields = {'click': ('screen', 'native_year', 'point'),
              'turn-complete': ('year', 'point'),
              'settled': ('year', 'completed'), 'decision-required': ('detail',)}
    result = [{'index': e['index'], 'action': e['action'], **{k: e[k] for k in fields[e['action']]}} for e in rows]
    require([e['index'] for e in result] == list(range(5378, 5462))
            and Counter(e['action'] for e in result) ==
                {'click': 39, 'turn-complete': 10, 'decision-required': 25, 'settled': 10},
            'Original journal inventory differs')
    physical = [normalize_action(e) for e in result if e['action'] in ('click', 'turn-complete')]
    require([e['native_year'] for e in physical if e['action'] == 'turn-complete'] == list(YEARS[:-1])
            and physical[-1] == {'index': 5461, 'action': 'click', 'point': [437, 512], 'native_year': 3291}
            and [(e['year'], e['completed']) for e in result if e['action'] == 'settled']
                == [(y, y - 2101) for y in YEARS[1:]]
            and all(0 <= e['point'][0] < COORDINATES['viewport_size'][0]
                    and 0 <= e['point'][1] < COORDINATES['viewport_size'][1] for e in physical if 'point' in e),
            'Original physical action or settled calendar differs')
    return result, physical


def transport_rows(entries):
    require(len(entries) == 49, 'Original controller receipt inventory differs')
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


def prior_seam(path, start, receipt):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == PRIOR_SHA, 'Frozen T1180 archive differs')
    doc = json.loads(raw)
    old, = [s for s in doc['route'] if s['id'] == START]
    named, = [s for s in doc['route'] if s['id'] == 'save-1180-named']
    require(old['world'] == start['world'] and old['source']['checkpoint_sha256'] == start['source']['checkpoint_sha256']
            and old['source']['frame_sha256'] == start['source']['frame_sha256']
            and receipt['actual_original_confirm_action_index'] == 5377
            and doc['audit']['save_game']['receipt_sha256'] == SAVE_HASHES[0]
            and doc['audit']['save_game']['confirmed_ordinal'] == 5377
            and doc['original_inputs'][-1] == {'index': 5377, 'action': 'click', 'point': [437, 512], 'native_year': 3281}
            and named['source']['save_named_proof_sha256'] == receipt['original_named_proof']['sha256']
            and [p['bounds'] for p in named['paint'] if p['id'] == 'ok'] == [[364, 502, 510, 522]],
            'Original T1180 overlap or save evidence differs')
    prior_spot = doc['audit']['sunspot']
    prior_notice, = [s for s in doc['route'] if s['id'] == prior_spot['stage']]
    history = {'stage': prior_notice['id'], 'native': prior_notice['native'],
               'source': prior_notice['source'], 'paint': prior_notice['paint'], 'ack': prior_spot['ack'], 'ack_layout': prior_spot['ack_layout']}
    return {'historical_sunspot': history, 'archive_sha256': PRIOR_SHA, 'start_stage': START, 'previous_named_stage': named['id'],
            'previous_named_frame_sha256': named['source']['frame_sha256'], 'previous_receipt_sha256': SAVE_HASHES[0],
            'previous_confirm_ordinal': 5377,
            'previous_confirm_point': [437, 512], 'previous_named_ok_bounds': [364, 502, 510, 522],
            'previous_confirm_before_frame': doc['audit']['save_game']['confirmation_layout']['before_frame']}


def check_journal_overlap(proof_actions, actual_actions, ordinary_turns):
    require(len(proof_actions) == len(actual_actions) == 84
            and [(e['index'], e['action']) for e in proof_actions[:2]] ==
                [(5376, 'decision-required'), (5377, 'click')]
            and proof_actions[1]['point'] == [437, 512]
            and proof_actions[2:] == actual_actions[:-2] and ordinary_turns == 10
            and [(e['index'], e['action']) for e in actual_actions[-2:]] ==
                [(5460, 'decision-required'), (5461, 'click')], 'Original journal seam or exact overlap differs')
    return journal_rows(actual_actions)


def project_save(receipt, stages, add, sealed, item, actions, item_clicks):
    named = sealed(receipt['original_named_proof'])
    before = sealed(receipt['original_before_inventory'])
    current, _ = add('save-1190-named', named['original_source_world'], named['frame'])
    confirmed, _ = add('save-1190-confirmed', receipt['original_confirmed_world'])
    glyph = named['rendered_filename']
    require((receipt['original_named_proof']['name'], receipt['original_named_proof']['sha256']) == (SAVE_NAMED, SAVE_NAMED_SHA)
            and (receipt['original_before_inventory']['name'], receipt['original_before_inventory']['sha256'])
                == (SAVE_BEFORE, SAVE_BEFORE_SHA)
            and receipt['actual_original_confirm_action_index'] == 5461
            and receipt['original_rendered_exact_filename'] == named['name'] == glyph['text'] == 'TRACE1190.SAV'
            and named['viewport_controls'] == receipt['viewport_controls']
            and named['field_bounds'] == receipt['filename_field_bounds'] == [362, 476, 662, 496]
            and glyph['bounds'] == receipt['painted_filename_ink_bounds'] == [366, 482, 459, 491]
            and named['name_available_in_both_dirs'] is True and before['directory_collision_absent'] is True
            and confirmed['world'] == stages[FINAL]['world']
            and receipt['original_settled_checkpoint']['sha256'] == stages['MY3291']['source']['checkpoint_sha256'] == FINAL_SETTLED_SHA,
            'Original four-digit named Save Game differs')
    current['paint'] = named['viewport_controls'] + [
        row('filename-field', 'Save filename field', named['field_bounds']),
        row('filename-ink', glyph['text'], glyph['bounds']) | {'measurement': glyph['measurement']}]
    if glyph.get('observed_separate_caret') is not None:
        current['paint'].append(row('filename-caret', 'Filename caret', glyph['observed_separate_caret']))
    current['source']['save_named_proof_sha256'] = receipt['original_named_proof']['sha256']
    click = 'action-5461-before.png'
    require(item_clicks['name'] == click, 'Original save click frame name differs')
    current['source']['confirm_before_frame_sha256'] = item_clicks['sha256']
    item(click, current['source']['confirm_before_frame_sha256'], binary=True)
    handoff = item(SAVE_HANDOFF, SAVE_HANDOFF_SHA)
    require((handoff['native_turn'], handoff['completed'], handoff['exact_primary_world_sha256'],
             handoff['same_original_executable_sha256']) == (1181, 1180, stages['MY3281']['source']['checkpoint_sha256'],
                                                           CAMPAIGN_PROVENANCE['executable_sha256']),
            'Original controller save handoff differs')
    # The named rectangle belongs to the named frame. Keep the separately sourced click visible without inventing image equality.
    require(actions[5461]['point'] == [437, 512]
            and [p['bounds'] for p in current['paint'] if p['id'] == 'ok'] == [[364, 502, 510, 522]],
            'Original save paint or click differs')
    inventory = before['original_preexisting_saves']
    prior_inventory = item('campaign-my3281-original-four-digit-save-before.private.json',
                           '48ad248086caa41075f8c8383c9b21c25fd9a639948ff9536ec17c5563f0c8ed')['original_preexisting_saves']
    require(set(inventory) - set(prior_inventory) == {'TRACE1180.SAV'}
            and all(inventory.get(name) == ref for name, ref in prior_inventory.items()),
            'Original retained top-level save inventory differs')
    scheduled = {'TRACE.SAV', *(f'TRACE{turn:03}.SAV' for turn in range(10, 1190, 10))}
    require(len(inventory) == before['original_preexisting_count'] == 123
            and receipt['number_of_preexisting_native_saves'] == 123 and receipt['all_preexisting_native_saves_byte_exact'] is True
            and scheduled <= inventory.keys() and set(inventory) - scheduled == {'BR636.SAV', 'BR641.SAV', 'BR644.SAV', 'OAK010.SAV'},
            'Original complete save cadence differs')
    foreign = inventory['OAK010.SAV']
    require(foreign == {'bytes': 296696, 'sha256': 'a4b993106496d65bb477295844569eaaf6024ab55bd988cef2d4788fc986c859'},
            'Original unchanged external member differs')
    return {'receipt_sha256': SAVE_HASHES[1], 'confirmation_before_frame': item_clicks,
            'confirmation_layout': save_confirmation_layout(current, named['frame'], item_clicks, sealed),
            'named_stage': current['id'], 'confirmed_stage': confirmed['id'],
            'excluded_foreign_inventory_member': {'name': 'OAK010.SAV', **foreign},
            'confirmed_ordinal': 5461, 'save_mode': '0600', 'before_frame_name': click, 'preexisting_byte_exact_count': 123,
            'scheduled_primary_entries': len(scheduled) + 1}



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
    require(len(blob) < 24_000_000, 'Projected archive exceeds 24 MB')
    digest = sha256(blob).hexdigest()
    require(args.expected_sha256 is None or digest == args.expected_sha256, 'Projected T1190 digest differs')
    with args.out.open('xb') as stream:
        stream.write(blob)
    print(digest)


def project(root, prior_archive=PRIOR_PATH):
    mode = root.lstat()
    require(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.geteuid() and not mode.st_mode & 0o077,
            'Expected an owner-only original seal')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']
    require(len(files) == 302 and all(Path(name).name == name and name not in ('.', '..')
            and type(ref['bytes']) is int and ref['bytes'] > 0 and SHA256.fullmatch(ref['sha256'])
            for name, ref in files.items()), 'Original seal inventory differs')

    def sealed(ref, *, binary=False):
        name = ref_name(ref)
        require(Path(name).name == name and name not in ('.', '..') and files[name]['sha256'] == ref['sha256']
                and (root / name).lstat().st_size == files[name]['bytes'] == ref.get('bytes', files[name]['bytes']),
                f'Original sealed reference differs for {name}')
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
        if action['action'] != 'turn-complete':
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
        require(not scoped_design_units(payload), 'A Gaian design-72 actor is present in the sampled world')
        source = {'checkpoint_sha256': checkpoint['sha256'], 'frame_sha256': frame['sha256']}
        destination = {} if compact else worlds
        reference = state_reference(payload, destination)
        if compact:
            validate_world(destination[reference['world']], reference['world'])
        require(identity not in stages, 'Duplicate original stage')
        stage = {'id': identity, 'source': source, 'year': 2100 + census['native_turn'],
                 'source_label_year': int(identity[11:15]) if identity.startswith('campaign-my') else
                 (int(identity[2:]) if identity.startswith('MY') else (3281 if identity == START else 3291)),
                 'paint': [], **reference}
        if compact:
            stage['gaian_design_72_actor_count'] = 0
            stage['census'] = census
            stage['world_sha256'] = reference['world']
            stage.pop('world')
        stages[identity] = stage
        return stage, payload

    research_name = 'research-observed-my3281-my3291.private.json'
    research = item(research_name)
    require((research['first_year'], research['last_year'], research['executable_sha256']) ==
            (3281, 3291, CAMPAIGN_PROVENANCE['executable_sha256']), 'Original research window differs')
    for year, fact, point in zip(YEARS, proof['all_worlds'], research['points'], strict=True):
        stage, _ = add(f'MY{year}', fact['native_world'], fact['map_frame'], wrapped=True)
        require(fact['calendar'] == {'year': year, 'native_turn': year - 2100, 'completed_turns': year - 2101}, 'Original settled calendar differs')
        stage['research_changes'] = fact['research_changes']
        validate_research_point(point, stage, worlds[stage['world']]['native'])
        stage['source'].update(paint_source_sha256=FOLLOW_ON_SHA, annual_research_sha256=files[research_name]['sha256'])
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
    before_by_index = {e['index']: e['before_frame'] for e in click_frames}

    saves = []
    for values, expected_receipt in zip(SAVE_VALUES, SAVE_HASHES, strict=True):
        turn = values[0]
        refs = proof['sources_saves'][str(turn)]
        require(ref_name(refs['save']) == f'TRACE{turn}.SAV' and ref_name(refs['receipt']) == f'save-{turn}.private.json'
                and refs['save']['sha256'] == values[-1] and refs['receipt']['sha256'] == expected_receipt,
                'Original Save Game references differ')
        receipt = sealed(refs['receipt'])
        require(tuple(receipt[k] for k in SAVE_FIELDS) == values and len(sealed(refs['save'], binary=True)) == values[-2],
                'Original Save Game receipt differs')
        saves.append(dict(zip(SAVE_FIELDS, values, strict=True)) | {'receipt_sha256': expected_receipt})
        if turn == 1180:
            seam = prior_seam(prior_archive, start, receipt)
        else:
            require(stat.S_IMODE((root / ref_name(refs['save'])).lstat().st_mode) == 0o600,
                    'Original TRACE1190 save mode differs')
            save = project_save(receipt, stages, add, sealed, item, actions, before_by_index[5461])
    require(audit['original_save'] == {'name': 'save-1190.private.json', 'sha256': SAVE_HASHES[1]},
            'Original audit save differs')
    market = item(MARKET_AUDIT, MARKET_AUDIT_SHA)
    market_rows = {r['original_world']['name']: r for r in (*market['points'], *market['market_notice_stages'])}
    require(len(market['points']) == 11 and len(market['market_notice_stages']) == 10 and len(market_rows) == 21,
            'Original Market phase inventory differs')
    for identity in (*MARKETS, *(f'MY{year}' for year in YEARS)):
        record = market_rows[source_stem(identity) + '.private.json']
        if identity in MARKETS:
            _, market_payload = add(identity, record['original_world'], record['original_frame'], compact=True)
        stage = stages[identity]
        data = sealed(record['measured_market'])
        world = ({'native': market_payload['native'],
                  'relationships': market_payload['all_faction_diplomacy']['relationships']}
                 if identity in MARKETS else worlds[stage['world']])
        require(data['faction_energy'] == energies(world)
                and all(h['native_base'] == native_city(world['native'], h['owner'], h['tile'])
                        for h in data['original_installed_headquarters']), 'Original Market world differs')
        require((data['checkpoint_sha256'], data['frame_sha256'], data['native_turn'], data['session_sha256'],
                 data['original_executable_sha256']) ==
                (stage['source']['checkpoint_sha256'], stage['source']['frame_sha256'], stage['native']['turn'], SESSION_SHA,
                 CAMPAIGN_PROVENANCE['executable_sha256']), 'Original Market source differs')
        stage['source']['market-campaign_sha256'] = record['measured_market']['sha256']
        stage['market_witness'] = {k: data[k] for k in ('faction_market_native_fields', 'faction_energy',
                                                       'original_installed_headquarters', 'actual_diplomacy_context')}
        faction_keys = {f'player:{i}' for i in range(1, 8)}
        require(set(data['faction_market_native_fields']) == set(data['faction_energy']) == faction_keys
                and {(card['owner'], tuple(card['tile'])) for card in data['original_installed_headquarters']} ==
                    {(1, (0, 38)), (2, (1, 3))}
                and data['actual_diplomacy_context']['modal'] == stage['native']['modal'],
                'Original Market channels, headquarters or phase differ')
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
            require(before == before_by_index[idx], 'Original Market pre-click frame differs')
            sealed(before, binary=True)
            stage['paint'] = notice_paint(record['painted_headlines'], OK)
            stage['displayed_market_deadline_year'] = record['painted_deadline']
            stage['original_input_index'] = idx
            if before['sha256'] == stage['source']['frame_sha256']:
                links.append({'stage': identity, 'element': 'ok', 'index': idx, 'before_frame': before})

    riots = []
    for year in YEARS[1:]:
        for suffix, point in (('offer', [511, 452]), ('selected', [675, 482])):
            identity = f'campaign-my{year}-capital-riot-proceed-{suffix}-t1190'
            if identity + '.private.json' not in files:
                continue
            stage, _ = add(identity, compact=True)
            observed, = [a for a in physical if a.get('point') == point and a['native_year'] == year
                         and before_by_index.get(a['index'], {}).get('sha256') == stage['source']['frame_sha256']]
            stage['original_input_index'] = observed['index']
            riots.append(identity)

    events, event_order = project_events(audit, sealed, add, stages, worlds, actual_actions, links, before_by_index, seam)
    enter = {identity: stage['original_input_index'] for identity, stage in stages.items()
             if 'original_input_index' in stage}

    enter.update(event_order)
    settle = {f"MY{e['year']}": e['index'] for e in journal if e['action'] == 'settled'}
    middle = sorted(enter.keys() | settle.keys(), key=lambda key: (enter.get(key, settle.get(key)), key))
    order = [START, 'MY3281', *middle, FINAL, save['named_stage'], save['confirmed_stage']]
    require(len(order) == len(stages) and set(order) == stages.keys(), 'Original route coverage differs')
    doc = {'version': 1, 'mode': 'one consecutive original campaign', 'coordinates': COORDINATES,
           'provenance': CAMPAIGN_PROVENANCE | {'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA},
           'route': [stages[key] for key in order], 'worlds': worlds, 'original_inputs': physical,
           'original_journal': journal, 'input_control_links': sorted(links, key=lambda x: x['index']),
           'save_receipts': saves, 'audit': {'seam': seam, 'save_game': save, **events, 'riots': riots,
               'market_source_sha256': MARKET_AUDIT_SHA, 'transport': transport,
               'transport_source_sha256': TRANSPORT_SHA, 'click_frames': click_frames,
               'journal_overlap': {'rows': len(actual_actions) - 2, 'previous_confirm_ordinal': 5377},
               'prior_save_proof_journal_head': proof['original_actions'][:2],
               'owner_reported_tar_sha256': OWNER_TAR_SHA,
               'events_source_sha256': AUDIT_SHA, 'owner_reported_cumulative': CUMULATIVE}}
    validate(doc)
    return doc





LIST_BOUNDS = [884, 356, 1024, 519]
LIST_LABELS = ('1. YANG', 'TREATY', 'COUNCIL', 'VOTES: 28')
DIPLOMACY_FIELDS = ('modal', 'commlink', 'session', 'peer_slot')
ROSTER = {str(i): {1: 13, 2: 2035}.get(i, 0) for i in range(8)}
STOCKS = (5, 7, 1, 3, 5, 7, 1, 3, 5, 7, 1)
ROLLOVERS = (3283, 3287, 3291)
MORGAN = [1, 53]
ORBITS = ((3287, 5417, 131, 17695, -65, 18019), (3288, 5426, -66, 18019, -66, 18340),
          (3289, 5435, -67, 18340, -67, 18668))


def rgb_regions(frame, bounds, sealed):
    """Owner-only comparison of measured regions. Return no pixels to the archive."""
    from io import BytesIO

    from PIL import Image

    with Image.open(BytesIO(sealed(frame, binary=True))) as image:
        require(list(image.size) == COORDINATES['viewport_size'], 'Original viewport differs')
        return [image.crop(rect).convert('RGB').tobytes() for rect in bounds]


def activation(receipt, idx, point, year, journal, sealed):
    action = receipt['actual']
    require(action == journal[idx] and (action['index'], action['point'], action['native_year']) == (idx, point, year),
            'Original observed activation differs')
    for field, phase in (('original_before', 'before'), ('original_after', 'after')):
        ref = receipt[field]
        require(ref_name(ref) == f'action-{idx}-{phase}.png', 'Original activation frame name differs')
        sealed(ref, binary=True)
    return {k: receipt[k] for k in ('actual', 'original_before', 'original_after')}


COMMLINK_BUTTON_BOUNDS = [908, 533, 1014, 547]
COMMLINK_BUTTON_RGB = (
    '767be4477e557854c3226e34c6795b5a94115afd2deb71d353d9f1be16088579',
    'fd7fcf885f8ef36c5697181c7dfb48b378a33292795b3ffc374f79863a3a4754',
)


def commlink_toggle_paint(steps, sealed):
    measured = []
    for step, expected in zip(steps, COMMLINK_BUTTON_RGB, strict=True):
        frame = step['original_before']
        region, = rgb_regions(frame, [COMMLINK_BUTTON_BOUNDS], sealed)
        digest = sha256(region).hexdigest()
        require(digest == expected, 'Original Commlink button RGB readback differs')
        measured.append({'index': step['actual']['index'], 'before_frame': frame,
                         'paint': row('commlink-toggle', 'COMMLINK', COMMLINK_BUTTON_BOUNDS)
                         | {'role': 'button', 'measurement': 'painted-control', 'region_rgb_sha256': digest}})
    return measured


def check_commlink(entry, year):
    expected = (5378, 5379) if year == 3281 else (5451, 5452)
    require(entry['year'] == year and entry['phase'] == ('sunspot' if year == 3281 else 'restored')
            and entry['original_commlink_bounds'] == LIST_BOUNDS
            and tuple(e['text'] for e in entry['painted_entries']) == LIST_LABELS
            and entry['neutral_modal_commlink_session_peer'] == [0, 0, 0, 2]
            and [e['actual']['index'] for e in entry['actual_toggle']] == list(expected)
            and all(e['actual']['point'] == [961, 539] for e in entry['actual_toggle'])
            and len(entry['original_worlds']) == len(entry['original_frames']) == 3
            and len({r['sha256'] for r in entry['original_worlds']}) == 1,
            'Original Commlink source, geometry or toggle scope differs')
    return expected


def check_elapsed(notices):
    old, restored = notices
    require([n['native_turn'] for n in notices] == [1180, 1190]
            and [n['action']['actual']['native_year'] for n in notices] == [3280, 3290]
            and [n['action']['actual']['index'] for n in notices] == [5364, 5446]
            and all(n['ok'] == OK and n['action']['actual']['point'] == [511, 432] for n in notices)
            and [g['text'] for g in restored['glyphs']] == [
                'SUNSPOT ACTIVITY HAS ENDED; OUR COMMUNICATIONS HAVE BEEN', 'RESTORED.']
            and len(old['glyphs']) == 3, 'Original historical or restored Sunspot phase differs')
    return restored['native_turn'] - old['native_turn']


def project_events(audit, sealed, add, stages, worlds, actual_actions, links, before_frames, seam):
    order = {}
    journal = {entry['index']: entry for entry in actual_actions}
    old, restored = audit['sunspot_notices']
    elapsed = check_elapsed((old, restored))
    require(audit['elapsed_notice_years'] == elapsed == 10 and 5364 not in journal,
            'Original Sunspot elapsed years or historical journal scope differs')
    historical = seam['historical_sunspot']
    old_ack = old['action']
    require((old['original_world']['sha256'], old['original_frame']['sha256'], old['native_turn']) ==
            (historical['source']['checkpoint_sha256'], historical['source']['frame_sha256'], historical['native']['turn'])
            and identifier(old['original_world']) == historical['stage']
            and historical['ack'] == {'real_action': old_ack['actual'], 'before': old_ack['original_before'],
                                      'after': old_ack['original_after']}
            and historical['paint'] == notice_paint(old['glyphs'], OK), 'Frozen historical Sunspot witness differs')
    old_raw = sealed(old['original_world'])
    require((old_raw['native']['turn'], old_raw['all_faction_diplomacy']['modal']) == (1180, 1),
            'Historical native Sunspot modal differs')
    for ref in (old['original_frame'], old_ack['original_before'], old_ack['original_after']):
        sealed(ref, binary=True)

    identity = identifier(restored['original_world'])
    restored_stage, _ = add(identity, restored['original_world'], restored['original_frame'], compact=True)
    require(restored_stage['native']['turn'] == 1190 and restored_stage['native']['modal'] == 1,
            'Original restored notice native phase differs')
    current_ack = activation(restored['action'], 5446, [511, 432], 3290, journal, sealed)
    require(current_ack['original_before'] == before_frames[5446], 'Original restored notice pre-click frame differs')
    restored_stage['paint'] = notice_paint(restored['glyphs'], OK)
    checks = [e['bounds'] for e in restored_stage['paint']]
    named_regions = rgb_regions(restored['original_frame'], checks, sealed)
    click_regions = rgb_regions(current_ack['original_before'], checks, sealed)
    matched = [e | {'region_rgb_sha256': sha256(left).hexdigest()} for e, left, right in
               zip(restored_stage['paint'], named_regions, click_regions, strict=True) if left == right]
    if any(e['id'] == 'ok' for e in matched):
        links.append({'stage': identity, 'element': 'ok', 'index': 5446, 'before_frame': before_frames[5446]})
    order[identity] = 5446

    commlink = []
    opened_regions = []
    for year, entry in zip((3281, 3290), audit['commlink'], strict=True):
        indices = check_commlink(entry, year)
        samples = []
        for ref, frame, anchor in zip(entry['original_worlds'], entry['original_frames'],
                                       (indices[0], indices[1], indices[1] + 0.5), strict=True):
            stage_id = identifier(ref)
            stage, raw = add(stage_id, ref, frame, compact=True)
            diplomacy = raw['all_faction_diplomacy']
            values = [diplomacy[k] for k in DIPLOMACY_FIELDS]
            require(values == [0, 0, 0, 2] and stage['native']['turn'] == year - 2100,
                    'Original Commlink native phase differs')
            samples.append({'stage': stage_id, 'native_readback': dict(zip(DIPLOMACY_FIELDS, values, strict=True))})
            order[stage_id] = anchor
        steps = [activation(receipt, idx, [961, 539], year, journal, sealed)
                 for idx, receipt in zip(indices, entry['actual_toggle'], strict=True)]
        require(all(e['original_before'] == before_frames[idx] for idx, e in zip(indices, steps, strict=True)),
                'Original Commlink toggle pre-click source differs')
        opened = stages[samples[1]['stage']]
        opened['paint'] = [row('commlink-list', 'Commlink list', LIST_BOUNDS) | {'role': 'panel'}]
        opened['paint'] += [paint(f'list-label-{i}', p) for i, p in enumerate(entry['painted_entries'])]
        opened_regions.extend(rgb_regions(entry['original_frames'][1], [LIST_BOUNDS], sealed))
        commlink.append({'year': year, 'phase': entry['phase'], 'stages': samples, 'actual_toggle': steps,
                         'open_frame': entry['original_frames'][1], 'toggle_paint': commlink_toggle_paint(steps, sealed)})
    require(audit['matching_commlink_paint_bytes'] is True and len(set(opened_regions)) == 1,
            'Original compared Commlink regions differ')

    orbital = []
    historical_ok, = [e for e in historical['ack_layout']['paint'] if e['id'] == 'ok']
    reference_ok, = rgb_regions(old['original_frame'], [OK], sealed)
    reference_digest = sha256(reference_ok).hexdigest()
    require(reference_digest == historical_ok['region_rgb_sha256'], 'Historical original OK crop differs')
    for entry, (year, idx, prior_project, prior_stock, project, pending_stock) in zip(audit['rival_launches'], ORBITS, strict=True):
        ref = entry['native']
        data = sealed(ref)
        stage_id = identifier(ref, '.original-builders.private.json')
        stage, raw = add(stage_id, {'name': data['source'], 'sha256': data['source_sha256']},
                         entry['original_frame'], compact=True)
        previous, settled = (stages[f'MY{y}'] for y in (year - 1, year))
        old_queue = named_queue(worlds[previous['world']], 2, 8, MORGAN)
        pending = named_queue(raw, 2, 8, MORGAN)
        new_queue = named_queue(worlds[settled['world']], 2, 8, MORGAN)
        builder, = data['current_original_cities']
        require((entry['year'], entry['project'], stage['native']['turn'], stage['native']['modal']) ==
                (year, project, year - 2101, 1)
                and (old_queue['project'], old_queue['minerals'], pending['project'], pending['minerals']) ==
                    (prior_project, prior_stock, project, pending_stock)
                and data['previous_settled_source'] == f'my{year - 1}.private.json'
                and data['previous_settled_sha256'] == previous['source']['checkpoint_sha256']
                and data['previous_queue'] == old_queue
                and builder['city_name'] == 'Morgan Collections'
                and builder['city'] == native_city(raw['native'], 2, MORGAN), 'Original orbital builder phase differs')
        ack = activation(entry['ack'], idx, [511, 432], year - 1, journal, sealed)
        require(ack['original_before'] == before_frames[idx]
                and ack['original_before']['sha256'] == stage['source']['frame_sha256'],
                'Original orbital pre-click frame differs')
        stage['source']['original-builders_sha256'] = ref['sha256']
        stage['original_builders'] = {'current_original_cities': [{k: builder[k]
                                                                  for k in ('city_name', 'city', 'facility_ids')}]}
        stage['paint'] = [paint('reported-build', entry['glyphs'])]
        matched_ok = rgb_regions(entry['original_frame'], [OK], sealed) == [reference_ok]
        if matched_ok:
            stage['paint'].append(row('ok', 'OK', OK) | {'measurement': 'painted-control', 'role': 'button'})
            links.append({'stage': stage_id, 'element': 'ok', 'index': idx, 'before_frame': before_frames[idx]})
        order[stage_id] = idx
        orbital.append({'stage': stage_id, 'year': year, 'project': project, 'input': {'index': idx, 'before_frame': before_frames[idx]},
                        'activation': ack, 'builder_source': ref, 'prior_queue': old_queue, 'current_queue': pending,
                        'matched_ok_source': {'frame': old['original_frame'], 'region_rgb_sha256': reference_digest} if matched_ok else None,
                        'first_settled': {'stage': settled['id'], 'checkpoint_sha256': settled['source']['checkpoint_sha256'],
                                          'same_site_queue': new_queue}})

    oak_logs = []
    for year, stock, sample in zip(YEARS, STOCKS, audit['logs'], strict=True):
        stage = stages[f'MY{year}']
        world = worlds[stage['world']]
        queue = oak_queue(world)
        require(sample['year'] == year and sample['native']['sha256'] == stage['source']['checkpoint_sha256']
                and sample['all_actor_count'] == len(world['native']['units']) == 2048
                and sample['gaian_slot72_count'] == len(scoped_design_units(world)) == 0
                and (queue['project'], queue['minerals'], sample['oak_minerals']) == (72, stock, stock)
                and owner_counts(world['native'], 'units') == ROSTER, 'Original Oak or owner census differs')
        oak_logs.append({'stage': stage['id'], 'source': sample['native'], 'queue': queue, 'gaian_slot72_count': 0})
    rollovers = []
    for year, event in zip(ROLLOVERS, audit['trance_rollovers'], strict=True):
        require(event['year'] == year, 'Original Oak rollover year differs')
        paused = []
        for clock, ref in zip((year - 2101, year - 2100), event['paused'], strict=True):
            stage = stages[identifier(ref)]
            payload = sealed(ref)
            queue = oak_queue(payload)
            require(ref['sha256'] == stage['source']['checkpoint_sha256']
                    and stage['native'] == {'turn': clock, 'modal': 1, 'base_count': 37, 'unit_count': 2048}
                    and (queue['project'], queue['minerals']) == (72, 7) and not scoped_design_units(payload),
                    'Original paused Oak rollover differs')
            paused.append({'stage': stage['id'], 'source': ref, 'queue': queue})
        stage = stages[f'MY{year}']
        ref = event['settled']
        direct = sealed(ref)
        settled = {'name': f'my{year}.private.json', 'sha256': stage['source']['checkpoint_sha256']}
        require((direct['year'], direct['native_turn'], direct['source_checkpoint_sha256'], direct['source_frame_sha256']) ==
                (year, year - 2100, settled['sha256'], stage['source']['frame_sha256']),
                'Original direct settled Oak source differs')
        local = scoped_route(direct, sealed(settled)['state'])
        stage['source']['trance-native_sha256'] = ref['sha256']
        rollovers.append({'year': year, 'pending': paused, 'settled_stage': stage['id'],
                          'direct_source': ref, 'native_scope': local})

    return {'sunspot': {'stage': identity, 'elapsed_notice_years': elapsed, 'historical': old,
                        'restored': restored, 'ack_layout': {'before_frame': before_frames[5446],
                                                            'notice_frame': restored['original_frame'], 'paint': matched}},
            'commlink': {'comparisons': commlink, 'bounds': LIST_BOUNDS, 'matching_rgb_sha256': sha256(opened_regions[0]).hexdigest()},
            'orbital': orbital, 'oak_trance': {'settled': oak_logs, 'rollovers': rollovers}}, order


def validate(doc):
    require(doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign' and doc['coordinates'] == COORDINATES
            and doc['provenance'] == CAMPAIGN_PROVENANCE | {'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA},
            'Original T1190 scope differs')
    route, worlds, audit = doc['route'], doc['worlds'], doc['audit']
    stages = {s['id']: s for s in route}
    require(len(stages) == len(route) and {s['world'] for s in route if 'world' in s} == worlds.keys(),
            'Original route inventory differs')
    for key, world in worlds.items():
        validate_world(world, key)
    for stage in route:
        require(stage['year'] == 2100 + stage['native']['turn']
                and all(k.endswith('_sha256') and SHA256.fullmatch(v) for k, v in stage['source'].items())
                and len({p['id'] for p in stage['paint']}) == len(stage['paint']), 'Original stage source or native clock differs')
        for p in stage['paint']:
            row(p['id'], p['label'], p['bounds'])
        if 'world' in stage:
            native = worlds[stage['world']]['native']
            require((native['turn'], len(native['bases']), len(native['units'])) ==
                    tuple(stage['native'][k] for k in ('turn', 'base_count', 'unit_count')), 'Original full world counts differ')
        else:
            census = stage['census']
            require(stage['gaian_design_72_actor_count'] == 0 and SHA256.fullmatch(stage['world_sha256'])
                    and (census['native_turn'], census['modal'], census['base_count'], census['unit_count']) ==
                        tuple(stage['native'][k] for k in ('turn', 'modal', 'base_count', 'unit_count'))
                    and all(set(census['owner_counts'][domain]) == {str(i) for i in range(8)}
                            for domain in ('bases', 'units'))
                    and all(sum(census['owner_counts'][domain].values()) == census[count]
                            for domain, count in (('bases', 'base_count'), ('units', 'unit_count'))),
                    'Original compact world differs')

    previous_players = None
    for year in YEARS:
        stage = stages[f'MY{year}']
        world = worlds[stage['world']]
        native = world['native']
        require(stage['year'] == year and stage['native'] ==
                {'turn': year - 2100, 'modal': 0, 'base_count': 37, 'unit_count': 2048}
                and {(p['id'], p['label']) for p in stage['paint']} ==
                    {('mission-year', f'MISSION YEAR {year}'), ('turn-complete', 'TURN COMPLETE')}
                and set(stage['research_changes']) == {str(i) for i in range(1, 8)}, 'Original settled phase differs')
        if previous_players is not None:
            for now, old in zip(native['players'], previous_players, strict=True):
                require(stage['research_changes'][str(now['id'])] == {
                    'acquired': sorted(set(now['owned_tech_ids']) - set(old['owned_tech_ids'])),
                    'target_before': old['research_target'], 'target_after': now['research_target']},
                    'Original settled research changes differ')
        previous_players = native['players']

    journal, actions = journal_rows(doc['original_journal'])
    require(journal == doc['original_journal'] and actions == doc['original_inputs']
            and validated_transport(audit['transport'], actions) == audit['transport']
            and audit['transport_source_sha256'] == TRANSPORT_SHA and audit['events_source_sha256'] == AUDIT_SHA
            and audit['journal_overlap'] == {'rows': 82, 'previous_confirm_ordinal': 5377},
            'Original journal or controller receipt differs')
    previous_head = audit['prior_save_proof_journal_head']
    require([(r['index'], r['action']) for r in previous_head] ==
            [(5376, 'decision-required'), (5377, 'click')]
            and previous_head[-1]['point'] == audit['seam']['previous_confirm_point'] == [437, 512]
            and audit['owner_reported_tar_sha256'] == OWNER_TAR_SHA, 'Original save seam provenance differs')
    physical = {a['index']: a for a in actions}
    frames = {e['index']: e['before_frame'] for e in audit['click_frames']}
    require(list(frames) == [e['index'] for e in actions if e['action'] != 'turn-complete']
            and all(ref['name'] == f'action-{idx}-before.png' and SHA256.fullmatch(ref['sha256'])
                    for idx, ref in frames.items()), 'Original click frame inventory differs')
    for link in doc['input_control_links']:
        stage = stages[link['stage']]
        measurement, = [p for p in stage['paint'] if p['id'] == link['element']]
        x1, y1, x2, y2 = measurement['bounds']
        x, y = physical[link['index']]['point']
        require(x1 <= x < x2 and y1 <= y < y2 and link['before_frame'] == frames[link['index']]
                and (link['before_frame']['sha256'] == stage['source']['frame_sha256']
                     or link['index'] == 5446 and link['stage'] == audit['sunspot']['stage']
                     and link['element'] == 'ok' and any(
                         e['id'] == 'ok' and e['bounds'] == measurement['bounds']
                         and SHA256.fullmatch(e['region_rgb_sha256']) for e in audit['sunspot']['ack_layout']['paint'])),
                'Original bound input geometry differs')

    sunspot = audit['sunspot']
    require(sunspot['elapsed_notice_years'] == check_elapsed((sunspot['historical'], sunspot['restored'])) == 10
            and 5364 not in physical and physical[5446]['point'] == [511, 432]
            and normalize_action(sunspot['restored']['action']['actual']) == physical[5446],
            'Original disruption and restoration chronology differs')
    restored = stages[sunspot['stage']]
    layout = sunspot['ack_layout']
    require(restored['native']['turn'] == 1190 and restored['native']['modal'] == 1
            and layout['before_frame'] == frames[5446] == sunspot['restored']['action']['original_before']
            and layout['notice_frame'] == sunspot['restored']['original_frame']
            and layout['notice_frame']['sha256'] == restored['source']['frame_sha256']
            and restored['paint'] == notice_paint(sunspot['restored']['glyphs'], OK)
            and all(SHA256.fullmatch(e['region_rgb_sha256']) and
                    {k: v for k, v in e.items() if k != 'region_rgb_sha256'} in restored['paint'] for e in layout['paint']),
            'Original restored glyph or control source differs')

    comm = audit['commlink']
    require(comm['bounds'] == LIST_BOUNDS and SHA256.fullmatch(comm['matching_rgb_sha256']),
            'Original exact Commlink crop digest differs')
    for year, entry, indices in zip((3281, 3290), comm['comparisons'], ((5378, 5379), (5451, 5452)), strict=True):
        require(entry['year'] == year and len(entry['stages']) == 3, 'Original toggle phase inventory differs')
        states = [stages[e['stage']] for e in entry['stages']]
        opened = states[1]
        require(len({s['source']['checkpoint_sha256'] for s in states}) == 1
                and all(s['year'] == year and s['native']['modal'] == 0 for s in states)
                and all(tuple(e['native_readback'][k] for k in DIPLOMACY_FIELDS) == (0, 0, 0, 2)
                        for e in entry['stages'])
                and opened['source']['frame_sha256'] == entry['open_frame']['sha256']
                and opened['paint'][0]['bounds'] == LIST_BOUNDS
                and tuple(r['label'] for r in opened['paint'][1:]) == LIST_LABELS,
                'Original native or painted Commlink stages differ')
        for action, idx, measured, digest in zip(entry['actual_toggle'], indices, entry['toggle_paint'],
                                                 COMMLINK_BUTTON_RGB, strict=True):
            require(normalize_action(action['actual']) == physical[idx] and physical[idx]['point'] == [961, 539]
                    and action['original_before'] == frames[idx], 'Original Commlink physical point differs')
            expected = row('commlink-toggle', 'COMMLINK', COMMLINK_BUTTON_BOUNDS) | {
                'role': 'button', 'measurement': 'painted-control', 'region_rgb_sha256': digest}
            require(measured == {'index': idx, 'before_frame': frames[idx], 'paint': expected},
                    'Original Commlink button layout differs')

    for event, (year, idx, old_id, old_stock, project, pending_stock) in zip(audit['orbital'], ORBITS, strict=True):
        stage = stages[event['stage']]
        settled = stages[event['first_settled']['stage']]
        old_queue, pending = event['prior_queue'], event['current_queue']
        require((event['year'], stage['native']['turn'], stage['native']['modal'], event['project']) ==
                (year, year - 2101, 1, project)
                and (old_queue['project'], old_queue['minerals'], pending['project'], pending['minerals']) ==
                    (old_id, old_stock, project, pending_stock)
                and old_queue == named_queue(worlds[stages[f'MY{year-1}']['world']], 2, 8, MORGAN)
                and (pending['owner'], pending['base_slot'], pending['tile']) == (2, 8, MORGAN)
                and event['first_settled']['same_site_queue'] == named_queue(worlds[settled['world']], 2, 8, MORGAN)
                and event['first_settled']['checkpoint_sha256'] == settled['source']['checkpoint_sha256']
                and event['input'] == {'index': idx, 'before_frame': frames[idx]}
                and frames[idx]['sha256'] == stage['source']['frame_sha256']
                and physical[idx]['point'] == [511, 432], 'Original normalized orbital builder or acknowledgment differs')
        controls = [e['bounds'] for e in stage['paint'] if e['id'] == 'ok']
        require(controls == ([OK] if event['matched_ok_source'] else []),
                'Original orbital control crop binding differs')

    oak = audit['oak_trance']
    require(all(not scoped_design_units(world) for world in worlds.values())
            and all(not change['acquired'] for year in YEARS[1:]
                    for change in stages[f'MY{year}']['research_changes'].values()),
            'Original sampled design roster or acquired technology differs')
    for year, stock, sample in zip(YEARS, STOCKS, oak['settled'], strict=True):
        stage = stages[f'MY{year}']
        world = worlds[stage['world']]
        require(sample['stage'] == stage['id'] and sample['source']['sha256'] == stage['source']['checkpoint_sha256']
                and (sample['queue']['project'], sample['queue']['minerals']) == (72, stock)
                and sample['queue'] == oak_queue(world) and sample['gaian_slot72_count'] == 0
                and owner_counts(world['native'], 'units') == ROSTER,
                'Original normalized settled Oak or faction census differs')
    for year, event in zip(ROLLOVERS, oak['rollovers'], strict=True):
        stage = stages[event['settled_stage']]
        require(event['year'] == stage['year'] == year and len(event['pending']) == 2
                and event['direct_source']['sha256'] == stage['source']['trance-native_sha256']
                and len(event['native_scope']['route_terrain_and_occupants']) == 7
                and event['native_scope']['original_trance_units'] == [], 'Original direct Oak scope differs')
        for sample, clock in zip(event['pending'], (year - 2101, year - 2100), strict=True):
            state = stages[sample['stage']]
            require(sample['source']['sha256'] == state['source']['checkpoint_sha256']
                    and state['native'] == {'turn': clock, 'modal': 1, 'base_count': 37, 'unit_count': 2048}
                    and (sample['queue']['project'], sample['queue']['minerals']) == (72, 7),
                    'Original paused Oak scope differs')

    final = stages[FINAL]
    terminal = stages['MY3291']
    world = worlds[final['world']]
    market = terminal['market_witness']
    require(stages[START]['world'] == stages['MY3281']['world'] and final['world'] == terminal['world']
            and terminal['source']['checkpoint_sha256'] == FINAL_SETTLED_SHA
            and final['source']['terminal_source_sha256'] == TERMINAL_SHA
            and (world['native']['players'][0]['research_target'], world['native']['players'][0]['research_accumulated']) ==
                (69, 138)
            and market['faction_energy']['player:2'] == 420951
            and market['faction_market_native_fields']['player:2'] == {'deadline_turn': 1210, 'stake': 1701}
            and len([s for s in route if 'market_witness' in s]) == 21,
            'Original T1190 terminal scope differs')
    require(len(audit['riots']) == 20
            and all(stages[name]['source']['frame_sha256'] ==
                    frames[stages[name]['original_input_index']]['sha256'] for name in audit['riots']),
            'Original riot pre-click frame differs')
    save = audit['save_game']
    require(doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) | {'receipt_sha256': digest}
                                    for values, digest in zip(SAVE_VALUES, SAVE_HASHES, strict=True)]
            and (save['confirmed_ordinal'], save['preexisting_byte_exact_count'], save['scheduled_primary_entries'],
                 save['save_mode']) == (5461, 123, 120, '0600')
            and save['confirmation_before_frame'] == frames[5461] == save['confirmation_layout']['before_frame']
            and save['confirmation_layout']['named_frame']['sha256'] ==
                stages[save['named_stage']]['source']['frame_sha256']
            and audit['owner_reported_cumulative'] == CUMULATIVE, 'Original Save Game or reported cumulative figures differ')
    reject_glyph_matrices(doc)


if __name__ == '__main__':
    main()
