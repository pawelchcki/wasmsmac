"""Project and validate the owner-sealed original Crossfire T1190–T1200 continuation."""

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
    owner_counts, ref_name, source_transport, stage_census, validate_world,
)
from state_trace.post_retirement_t970_extract import notice_paint
from state_trace.post_retirement_t1170_extract import named_queue
from state_trace.post_retirement_t1190_extract import rgb_regions
from state_trace.post_retirement_t1160_extract import (
    identifier, oak_queue, save_confirmation_layout, scoped_design_units, scoped_route,
)

MANIFEST_SHA = 'c1515af632dbd1965713e1b388880802779804ea6d32502c29e6d46a9bb35f84'
OWNER_TAR_SHA = '1346556c195fe8863d761b4f6a93b8938df814ee94224f5c862d8f6558a35c6a'
FOLLOW_ON_SHA = 'b9d67bda46d10aa0a6958e0fed4a5f5839144a42524c8b859f5f451ce3aca134'
MARKET_AUDIT = 'campaign-my3301-hive-market-original-t1200-audit.private.json'
MARKET_AUDIT_SHA = 'e847bef5578fea091eee13b7217d0521d9d8ea80a3c6579491fc2f08bd684c31'
TRANSPORT_SHA = '136ab49f4bc2f361ce0b030b3c26c68e7dedd059d7586a94ea3d3899fcbeb22d'
PRIOR_SHA = 'dcad00e09e5503f65ee5cbd80a7d6a6932381b63eb59ecd857a6d562ddfc7e93'
SAVE_BEFORE = 'campaign-my3301-original-four-digit-save-before.private.json'
SAVE_BEFORE_SHA = '74371024583016e1abb50b7af3f2bc3e862d55d35f536a8d0428e5ed7008ef37'
SAVE_NAMED = 'campaign-my3301-original-four-digit-save-named.private.json'
SAVE_NAMED_SHA = 'f573e143732c359cd8f07422221cbf2323906f56f1fd251a6a31fd44171019a9'
SAVE_HANDOFF = 'campaign-my3291-original-t1200-save-handoff.private.json'
SAVE_HANDOFF_SHA = '26247701909b18d70505e63d45d98007f651aedda7abf8c0a6c43d172d244276'
AUDIT = 'campaign-my3301-original-trance-market-and-science-t1200-audit.private.json'
AUDIT_SHA = '6af5093c502dfcfdd8f9c862d4bef73d30e2f2b292622bdf449880a3cd6ea37c'
TRANSPORT = 'campaign-my3301-original-action-and-transport-t1200.private.json'
PROOF = 'post-retirement-follow-on-1200.private.json'
FINAL_SETTLED_SHA = '63c97da86a5f842570e046544e701c866d096dd3eb527229ad548600bf8e4e35'
TERMINAL_SHA = '2d47658dc1a584edd38d02b4fc0dec07525e31a2f61299f6d01d9d9875cca2fe'

PRIOR_PATH = Path(__file__).with_name('post-retirement-campaign-observations') / 'citizen-gaian-my3291.json'
START = 'campaign-my3291-t1190-verified-map'
FINAL = 'campaign-my3301-t1200-verified-map'
YEARS = tuple(range(3291, 3302))
MARKETS = tuple(f'campaign-my{year}-hive-market-initiative-notice-t1200' for year in YEARS[1:])
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left',
               'viewport_size': CAMPAIGN_PROVENANCE['viewport']}
OK = [182, 422, 840, 442]
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
SAVE_VALUES = (
    (1190, 1191, 3291, 333600, '508909d523625ea74029a1a67d9c0ee594208a8ba4440bf4d2a180ba661ac194'),
    (1200, 1201, 3301, 333600, 'c0d3cf81af3b89e840d693d0b0d11a426fc0a3b7255917f60d99032151828b28'),
)
SAVE_HASHES = ('92325f1ccd5e32be8934001b8a99afa46eae7b430b6f3a170f4febff21171a8c',
               'd03a67fe0d9574845e6a90c928ec1b23f3a29df5d8fb49051432b3ff7ea20859')
CUMULATIVE = {'settled_worlds': 1201, 'scheduled_saves': 121, 'acquisitions': 289, 'queue_changes': 7361,
              'roster_changes': 1032, 'all_seven_progress': 4694}


def journal_rows(rows):
    fields = {'click': ('screen', 'native_year', 'point'),
              'turn-complete': ('year', 'point'),
              'settled': ('year', 'completed'), 'decision-required': ('detail',)}
    result = [{'index': e['index'], 'action': e['action'], **{k: e[k] for k in fields[e['action']]}} for e in rows]
    require([e['index'] for e in result] == list(range(5462, 5534))
            and Counter(e['action'] for e in result) ==
                {'click': 31, 'turn-complete': 10, 'decision-required': 21, 'settled': 10},
            'Original journal inventory differs')
    physical = [normalize_action(e) for e in result if e['action'] in ('click', 'turn-complete')]
    require([e['native_year'] for e in physical if e['action'] == 'turn-complete'] == list(YEARS[:-1])
            and physical[-1] == {'index': 5533, 'action': 'click', 'point': [437, 512], 'native_year': 3301}
            and [(e['year'], e['completed']) for e in result if e['action'] == 'settled']
                == [(y, y - 2101) for y in YEARS[1:]]
            and all(0 <= e['point'][0] < COORDINATES['viewport_size'][0]
                    and 0 <= e['point'][1] < COORDINATES['viewport_size'][1] for e in physical if 'point' in e),
            'Original physical action or settled calendar differs')
    return result, physical


def transport_rows(entries):
    require(len(entries) == 41, 'Original controller receipt inventory differs')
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
    require(sha256(raw).hexdigest() == PRIOR_SHA, 'Frozen T1190 archive differs')
    doc = json.loads(raw)
    old, = [s for s in doc['route'] if s['id'] == START]
    named, = [s for s in doc['route'] if s['id'] == 'save-1190-named']
    require(old['world'] == start['world'] and old['source']['checkpoint_sha256'] == start['source']['checkpoint_sha256']
            and old['source']['frame_sha256'] == start['source']['frame_sha256']
            and receipt['actual_original_confirm_action_index'] == 5461
            and doc['audit']['save_game']['receipt_sha256'] == SAVE_HASHES[0]
            and doc['audit']['save_game']['confirmed_ordinal'] == 5461
            and doc['original_inputs'][-1] == {'index': 5461, 'action': 'click', 'point': [437, 512], 'native_year': 3291}
            and named['source']['save_named_proof_sha256'] == receipt['original_named_proof']['sha256']
            and [p['bounds'] for p in named['paint'] if p['id'] == 'ok'] == [[364, 502, 510, 522]],
            'Original T1190 overlap or save evidence differs')
    comparison, = [e for e in doc['audit']['commlink']['comparisons'] if e['phase'] == 'restored']
    opened, = [s for s in doc['route'] if s['id'] == comparison['stages'][1]['stage']]
    history = {'stage': opened['id'], 'frame_sha256': opened['source']['frame_sha256'],
               'bounds': doc['audit']['commlink']['bounds'],
               'matching_rgb_sha256': doc['audit']['commlink']['matching_rgb_sha256'],
               'notice': doc['audit']['sunspot']['restored']['original_world']}
    return {'historical_commlink': history, 'archive_sha256': PRIOR_SHA, 'start_stage': START, 'previous_named_stage': named['id'],
            'previous_named_frame_sha256': named['source']['frame_sha256'], 'previous_receipt_sha256': SAVE_HASHES[0],
            'previous_confirm_ordinal': 5461,
            'previous_confirm_point': [437, 512], 'previous_named_ok_bounds': [364, 502, 510, 522],
            'previous_confirm_before_frame': doc['audit']['save_game']['confirmation_layout']['before_frame']}


def check_journal_overlap(proof_actions, actual_actions, ordinary_turns):
    require(len(proof_actions) == len(actual_actions) == 72
            and [(e['index'], e['action']) for e in proof_actions[:2]] ==
                [(5460, 'decision-required'), (5461, 'click')]
            and proof_actions[1]['point'] == [437, 512]
            and proof_actions[2:] == actual_actions[:-2] and ordinary_turns == 10
            and [(e['index'], e['action']) for e in actual_actions[-2:]] ==
                [(5532, 'decision-required'), (5533, 'click')], 'Original journal seam or exact overlap differs')
    return journal_rows(actual_actions)


def project_save(receipt, stages, add, sealed, item, actions, item_clicks):
    named = sealed(receipt['original_named_proof'])
    before = sealed(receipt['original_before_inventory'])
    current, _ = add('save-1200-named', named['original_source_world'], named['frame'])
    confirmed, _ = add('save-1200-confirmed', receipt['original_confirmed_world'])
    glyph = named['rendered_filename']
    require((receipt['original_named_proof']['name'], receipt['original_named_proof']['sha256']) == (SAVE_NAMED, SAVE_NAMED_SHA)
            and (receipt['original_before_inventory']['name'], receipt['original_before_inventory']['sha256'])
                == (SAVE_BEFORE, SAVE_BEFORE_SHA)
            and receipt['actual_original_confirm_action_index'] == 5533
            and receipt['original_rendered_exact_filename'] == named['name'] == glyph['text'] == 'TRACE1200.SAV'
            and named['viewport_controls'] == receipt['viewport_controls']
            and named['field_bounds'] == receipt['filename_field_bounds'] == [362, 476, 662, 496]
            and glyph['bounds'] == receipt['painted_filename_ink_bounds'] == [366, 482, 459, 491]
            and named['name_available_in_both_dirs'] is True and before['directory_collision_absent'] is True
            and confirmed['world'] == stages[FINAL]['world']
            and receipt['original_settled_checkpoint']['sha256'] == stages['MY3301']['source']['checkpoint_sha256'] == FINAL_SETTLED_SHA,
            'Original four-digit named Save Game differs')
    current['paint'] = named['viewport_controls'] + [
        row('filename-field', 'Save filename field', named['field_bounds']),
        row('filename-ink', glyph['text'], glyph['bounds']) | {'measurement': glyph['measurement']}]
    if glyph.get('observed_separate_caret') is not None:
        current['paint'].append(row('filename-caret', 'Filename caret', glyph['observed_separate_caret']))
    current['source']['save_named_proof_sha256'] = receipt['original_named_proof']['sha256']
    click = 'action-5533-before.png'
    require(item_clicks['name'] == click, 'Original save click frame name differs')
    current['source']['confirm_before_frame_sha256'] = item_clicks['sha256']
    item(click, current['source']['confirm_before_frame_sha256'], binary=True)
    handoff = item(SAVE_HANDOFF, SAVE_HANDOFF_SHA)
    require((handoff['native_turn'], handoff['completed'], handoff['exact_primary_world_sha256'],
             handoff['same_original_executable_sha256']) == (1191, 1190, stages['MY3291']['source']['checkpoint_sha256'],
                                                           CAMPAIGN_PROVENANCE['executable_sha256']),
            'Original controller save handoff differs')
    # The named rectangle belongs to the named frame. Keep the separately sourced click visible without inventing image equality.
    require(actions[5533]['point'] == [437, 512]
            and [p['bounds'] for p in current['paint'] if p['id'] == 'ok'] == [[364, 502, 510, 522]],
            'Original save paint or click differs')
    inventory = before['original_preexisting_saves']
    prior_inventory = item('campaign-my3291-original-four-digit-save-before.private.json',
                           '9ad94517da1e27549a710c69d560072f26daf689a21119205c177b1029460b45')['original_preexisting_saves']
    require(set(inventory) - set(prior_inventory) == {'TRACE1190.SAV'}
            and all(inventory.get(name) == ref for name, ref in prior_inventory.items()),
            'Original retained top-level save inventory differs')
    scheduled = {'TRACE.SAV', *(f'TRACE{turn:03}.SAV' for turn in range(10, 1200, 10))}
    require(len(inventory) == before['original_preexisting_count'] == 124
            and receipt['number_of_preexisting_native_saves'] == 124 and receipt['all_preexisting_native_saves_byte_exact'] is True
            and scheduled <= inventory.keys() and set(inventory) - scheduled == {'BR636.SAV', 'BR641.SAV', 'BR644.SAV', 'OAK010.SAV'},
            'Original complete save cadence differs')
    foreign = inventory['OAK010.SAV']
    require(foreign == {'bytes': 296696, 'sha256': 'a4b993106496d65bb477295844569eaaf6024ab55bd988cef2d4788fc986c859'},
            'Original unchanged external member differs')
    return {'receipt_sha256': SAVE_HASHES[1], 'confirmation_before_frame': item_clicks,
            'confirmation_layout': save_confirmation_layout(current, named['frame'], item_clicks, sealed),
            'named_stage': current['id'], 'confirmed_stage': confirmed['id'],
            'excluded_foreign_inventory_member': {'name': 'OAK010.SAV', **foreign},
            'confirmed_ordinal': 5533, 'save_mode': '0600', 'before_frame_name': click, 'preexisting_byte_exact_count': 124,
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
    require(args.expected_sha256 is None or digest == args.expected_sha256, 'Projected T1200 digest differs')
    with args.out.open('xb') as stream:
        stream.write(blob)
    print(digest)


def project(root, prior_archive=PRIOR_PATH):
    mode = root.lstat()
    require(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.geteuid() and not mode.st_mode & 0o077,
            'Expected an owner-only original seal')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']
    require(len(files) == 255 and all(Path(name).name == name and name not in ('.', '..')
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
    check_original_action_scope(physical)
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
                 (int(identity[2:]) if identity.startswith('MY') else (3291 if identity == START else 3301)),
                 'paint': [], **reference}
        if compact:
            stage['gaian_design_72_actor_count'] = 0
            stage['census'] = census
            stage['world_sha256'] = reference['world']
            stage.pop('world')
        stages[identity] = stage
        return stage, payload

    research_name = 'research-observed-my3291-my3301.private.json'
    research = item(research_name)
    require((research['first_year'], research['last_year'], research['executable_sha256']) ==
            (3291, 3301, CAMPAIGN_PROVENANCE['executable_sha256']), 'Original research window differs')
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
        if turn == 1190:
            seam = prior_seam(prior_archive, start, receipt)
        else:
            require(stat.S_IMODE((root / ref_name(refs['save'])).lstat().st_mode) == 0o600,
                    'Original TRACE1200 save mode differs')
            save = project_save(receipt, stages, add, sealed, item, actions, before_by_index[5533])
    require(audit['original_save'] == {'name': 'save-1200.private.json', 'sha256': SAVE_HASHES[1]},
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
            link = {'stage': identity, 'element': 'ok', 'index': idx, 'before_frame': before}
            if before['sha256'] == stage['source']['frame_sha256']:
                links.append(link)
            else:
                named, = rgb_regions(record['original_frame'], [OK], sealed)
                clicked, = rgb_regions(before, [OK], sealed)
                if named == clicked:
                    digest = sha256(named).hexdigest()
                    stage['paint'][0]['crop_rgb_sha256'] = digest
                    stage['source']['control_frame_sha256'] = before['sha256']
                    links.append(link | {'region_rgb_sha256': digest})

    riots = []
    measure_riot = riot_measurement(root, sealed)
    for year in YEARS[1:]:
        for suffix, point in (('offer', [511, 452]), ('selected', [675, 482])):
            identity = f'campaign-my{year}-capital-riot-proceed-{suffix}-t1200'
            if identity + '.private.json' not in files:
                continue
            stage, _ = add(identity, compact=True)
            observed, = [a for a in physical if a.get('point') == point and a['native_year'] == year
                         and before_by_index.get(a['index'], {}).get('sha256') == stage['source']['frame_sha256']]
            stage['original_input_index'] = observed['index']
            control = 'proceed' if suffix == 'offer' else 'ok'
            before = before_by_index[observed['index']]
            stage['paint'] = measure_riot(before, suffix)
            links.append({'stage': identity, 'element': control, 'index': observed['index'], 'before_frame': before})
            riots.append(identity)

    events = project_events(audit, sealed, stages, worlds, seam)
    enter = {identity: stage['original_input_index'] for identity, stage in stages.items()
             if 'original_input_index' in stage}

    settle = {f"MY{e['year']}": e['index'] for e in journal if e['action'] == 'settled'}
    middle = sorted(enter.keys() | settle.keys(), key=lambda key: (enter.get(key, settle.get(key)), key))
    order = [START, 'MY3291', *middle, FINAL, save['named_stage'], save['confirmed_stage']]
    require(len(order) == len(stages) and set(order) == stages.keys(), 'Original route coverage differs')
    doc = {'version': 1, 'mode': 'one consecutive original campaign', 'coordinates': COORDINATES,
           'provenance': CAMPAIGN_PROVENANCE | {'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA},
           'route': [stages[key] for key in order], 'worlds': worlds, 'original_inputs': physical,
           'original_journal': journal, 'input_control_links': sorted(links, key=lambda x: x['index']),
           'save_receipts': saves, 'audit': {'seam': seam, 'save_game': save, **events, 'riots': riots,
               'market_source_sha256': MARKET_AUDIT_SHA, 'transport': transport,
               'transport_source_sha256': TRANSPORT_SHA, 'click_frames': click_frames,
               'journal_overlap': {'rows': len(actual_actions) - 2, 'previous_confirm_ordinal': 5461},
               'prior_save_proof_journal_head': proof['original_actions'][:2],
               'owner_reported_tar_sha256': OWNER_TAR_SHA,
               'events_source_sha256': AUDIT_SHA, 'owner_reported_cumulative': CUMULATIVE}}
    validate(doc)
    return doc





DIPLOMACY = {'modal': 0, 'commlink': 0, 'session': 0, 'peer_slot': 2}
ROSTER = {str(i): {1: 13, 2: 2035}.get(i, 0) for i in range(8)}
STOCKS = (1, 3, 5, 7, 1, 3, 5, 7, 1, 3, 5)
LABS = (138, 149, 160, 171, 182, 193, 204, 215, 226, 237, 248)
ROLLOVERS = (3295, 3299)
MORGAN = [1, 53]
HISTORICAL_AUDIT = {
    'name': 'campaign-my3291-original-sunspot-restoration-and-orbits-t1190-audit.private.json',
    'sha256': '36303fdac2ea42966b33859e23b8ce8087021d18254f46f81c72ca10674fd7c5',
}
ASCETIC = {'name': 'my3301.ascetic-virtues.private.json',
           'sha256': '226047bf35055a55b303a664b9b01112374929d02c4ee7d74d415bb56b988b27'}


def check_original_action_scope(actions):
    for year in YEARS[1:]:
        require([e['point'] for e in actions if e['action'] == 'click'
                 and e['native_year'] == year and e['index'] != 5533] ==
                [[511, 432], [511, 452], [675, 482]], 'Original Market and Civil Disorder input sequence differs')
    require([e for e in actions if e['action'] == 'click' and e['native_year'] not in YEARS[1:]] == [],
            'Original click scope extends beyond recorded notice years')


def riot_measurement(root, sealed):
    """Use the accepted original notice reader on a verified still frame."""
    from io import BytesIO

    from PIL import Image
    from state_trace import workshop_t1070_dome_queue_original as reader

    vision = reader.DomeVision(root)

    def measure(frame, phase):
        with Image.open(BytesIO(sealed(frame, binary=True))) as image:
            require(list(image.size) == COORDINATES['viewport_size'], 'Original riot viewport differs')
            measured, _ = reader.notice_view(image.convert('RGB'), vision,
                                             'riot-before' if phase == 'offer' else 'riot-proceed')
        result = []
        for element in measured:
            label = 'Notice image' if element['id'] == 'notice-image' else element['label']
            result.append(row(element['id'], label, element['bounds']) |
                          {k: element[k] for k in ('role', 'measurement', 'selected') if element.get(k) is not None})
        return result

    return measure


def check_settled_receipt(sample, year, stock, labs):
    gaia = sample['all_faction_player_rows'][0]
    require(sample['year'] == year and ref_name(sample['native']) == f'my{year}.private.json'
            and sample['oak_minerals'] == stock and sample['gaian_slot72_count'] == 0
            and sample['all_actor_count'] == 2048
            and [r['id'] for r in sample['all_faction_player_rows']] == list(range(1, 8))
            and (gaia['research_target'], gaia['research_accumulated']) == (69, labs),
            'Original settled audit science or Oak observation differs')


def project_events(audit, sealed, stages, worlds, seam):
    require(audit['last_original_sunspot_menu'] == HISTORICAL_AUDIT, 'Original historical menu audit differs')
    prior = sealed(audit['last_original_sunspot_menu'])
    prior_menu, = [e for e in prior['commlink'] if e['phase'] == 'restored']
    historical = seam['historical_commlink']
    require(prior_menu['year'] == 3290 and identifier(prior_menu['original_worlds'][1]) == historical['stage']
            and prior_menu['original_frames'][1]['sha256'] == historical['frame_sha256']
            and prior_menu['original_commlink_bounds'] == historical['bounds'] == [884, 356, 1024, 519]
            and prior['sunspot_notices'][1]['original_world'] == historical['notice'],
            'Original historical menu differs from frozen T1190 observation')

    settled = []
    for year, stock, labs, sample in zip(YEARS, STOCKS, LABS, audit['settled_worlds'], strict=True):
        check_settled_receipt(sample, year, stock, labs)
        stage = stages[f'MY{year}']
        world = worlds[stage['world']]
        raw = sealed(sample['native'])['state']
        queue = oak_queue(world)
        current = sample['market_source']
        native_fields = {k: raw['all_faction_diplomacy'][k] for k in DIPLOMACY}
        require(sample['native']['sha256'] == stage['source']['checkpoint_sha256']
                and sample['all_faction_player_rows'] == world['native']['players']
                and ref_name(current) == f'my{year}.market-campaign.private.json'
                and current['sha256'] == stage['source']['market-campaign_sha256']
                and native_fields == stage['market_witness']['actual_diplomacy_context'] == DIPLOMACY
                and (queue['project'], queue['minerals']) == (72, stock)
                and owner_counts(world['native'], 'units') == ROSTER and not scoped_design_units(world),
                'Original independent settled diplomacy, roster, or Oak queue differs')
        settled.append({'stage': stage['id'], 'source': sample['native'], 'diplomacy_source': current,
                        'native_diplomacy': native_fields, 'queue': queue, 'gaian_slot72_count': 0})

    rollovers = []
    for year, sample in zip(ROLLOVERS, audit['trance_rollovers'], strict=True):
        require(sample['year'] == year, 'Original Oak rollover year differs')
        paused = []
        for clock, ref in zip((year - 2101, year - 2100), sample['paused'], strict=True):
            stage = stages[identifier(ref)]
            payload = sealed(ref)
            queue = oak_queue(payload)
            require(ref['sha256'] == stage['source']['checkpoint_sha256']
                    and stage['native'] == {'turn': clock, 'modal': 1, 'base_count': 37, 'unit_count': 2048}
                    and (queue['project'], queue['minerals']) == (72, 7) and not scoped_design_units(payload),
                    'Original paused Oak rollover differs')
            paused.append({'stage': stage['id'], 'source': ref, 'queue': queue})
        stage = stages[f'MY{year}']
        ref = sample['settled']
        direct = sealed(ref)
        checkpoint = {'name': f'my{year}.private.json', 'sha256': stage['source']['checkpoint_sha256']}
        require((direct['year'], direct['native_turn'], direct['source_checkpoint_sha256'], direct['source_frame_sha256']) ==
                (year, year - 2100, checkpoint['sha256'], stage['source']['frame_sha256']),
                'Original direct settled Oak source differs')
        local = scoped_route(direct, sealed(checkpoint)['state'])
        stage['source']['trance-native_sha256'] = ref['sha256']
        rollovers.append({'year': year, 'pending': paused, 'settled_stage': stage['id'],
                          'direct_source': ref, 'native_scope': local})

    install_ref = audit['persistent_original_ascetic']
    require(install_ref == ASCETIC, 'Original installed project receipt differs')
    receipt = sealed(install_ref)
    final = stages['MY3301']
    world = worlds[final['world']]
    require((receipt['native_turn'], receipt['actual_year'], receipt['project_id'], receipt['project_location_slot'],
             receipt['source_original_session_sha256'], receipt['original_catalogue_labels']['83']) ==
            (1201, 3301, 83, 8, SESSION_SHA, 'The Ascetic Virtues')
            and (receipt['source_checkpoint'], receipt['source_frame']) == ('my3301.private.json', 'my3301-map.png')
            and (receipt['source_checkpoint_sha256'], receipt['source_frame_sha256']) ==
                (final['source']['checkpoint_sha256'], final['source']['frame_sha256']),
            'Original installed project provenance or native slot differs')
    site = native_city(world['native'], 2, MORGAN)
    queue = named_queue(world, 2, 8, MORGAN)
    named, = [e for e in receipt['city_queues_and_names'] if e['owner'] == 2 and e['tile'] == MORGAN]
    require(named['city_name'] == 'Morgan Collections'
            and queue == {k: named[k] for k in queue} and (queue['project'], queue['minerals']) == (131, 20197),
            'Original installed project city readback differs')
    final['source']['ascetic-virtues_sha256'] = install_ref['sha256']
    final['named_project_readback'] = {'original_catalogue_id': 83, 'original_catalogue_label': 'The Ascetic Virtues',
                                       'installed_at': {'name': 'Morgan Collections', 'state': site},
                                       'all_queued_sites': [c for c in world['native']['bases'] if c['project_id'] == -83]}
    return {'oak_trance': {'settled': settled, 'rollovers': rollovers},
            'restored_diplomacy': {'historical_source': HISTORICAL_AUDIT, 'historical_menu': historical,
                                   'settled_stages': [e['stage'] for e in settled]},
            'ascetic_virtues': {'stage': final['id'], 'source': install_ref, 'queue': queue}}


def validate(doc):
    require(doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign' and doc['coordinates'] == COORDINATES
            and doc['provenance'] == CAMPAIGN_PROVENANCE | {'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA},
            'Original T1200 scope differs')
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
            and audit['journal_overlap'] == {'rows': 70, 'previous_confirm_ordinal': 5461},
            'Original journal or controller receipt differs')
    previous_head = audit['prior_save_proof_journal_head']
    require([(r['index'], r['action']) for r in previous_head] ==
            [(5460, 'decision-required'), (5461, 'click')]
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
        same_frame = link['before_frame']['sha256'] == stage['source']['frame_sha256']
        matching_market_region = ('market_witness' in stage and link['element'] == 'ok'
                                  and stage['source'].get('control_frame_sha256') == link['before_frame']['sha256']
                                  and link.get('region_rgb_sha256') == measurement.get('crop_rgb_sha256')
                                  and SHA256.fullmatch(link.get('region_rgb_sha256', '')))
        require(x1 <= x < x2 and y1 <= y < y2 and link['before_frame'] == frames[link['index']]
                and (same_frame or matching_market_region), 'Original bound input geometry differs')

    check_original_action_scope(actions)
    require(all(not scoped_design_units(world) for world in worlds.values())
            and all(not change['acquired'] for year in YEARS[1:]
                    for change in stages[f'MY{year}']['research_changes'].values()),
            'Original sampled design roster or acquisition inventory differs')
    oak = audit['oak_trance']
    for year, stock, labs, sample in zip(YEARS, STOCKS, LABS, oak['settled'], strict=True):
        stage = stages[f'MY{year}']
        world = worlds[stage['world']]
        gaia = world['native']['players'][0]
        require(sample['stage'] == stage['id'] and sample['source']['sha256'] == stage['source']['checkpoint_sha256']
                and (sample['queue']['project'], sample['queue']['minerals']) == (72, stock)
                and sample['queue'] == oak_queue(world) and sample['gaian_slot72_count'] == 0
                and owner_counts(world['native'], 'units') == ROSTER
                and sample['native_diplomacy'] == stage['market_witness']['actual_diplomacy_context'] == DIPLOMACY
                and sample['diplomacy_source']['sha256'] == stage['source']['market-campaign_sha256']
                and (gaia['research_target'], gaia['research_accumulated']) == (69, labs),
                'Original normalized settled Oak or diplomacy differs')
    for year, sample in zip(ROLLOVERS, oak['rollovers'], strict=True):
        stage = stages[sample['settled_stage']]
        require(sample['year'] == stage['year'] == year and len(sample['pending']) == 2
                and sample['direct_source']['sha256'] == stage['source']['trance-native_sha256']
                and len(sample['native_scope']['route_terrain_and_occupants']) == 7
                and sample['native_scope']['original_trance_units'] == [],
                'Original direct Oak native scope differs')
        for pending, clock in zip(sample['pending'], (year - 2101, year - 2100), strict=True):
            state = stages[pending['stage']]
            require(pending['source']['sha256'] == state['source']['checkpoint_sha256']
                    and state['native'] == {'turn': clock, 'modal': 1, 'base_count': 37, 'unit_count': 2048}
                    and (pending['queue']['project'], pending['queue']['minerals']) == (72, 7),
                    'Original paused Oak rollover scope differs')

    diplomacy = audit['restored_diplomacy']
    require(diplomacy['historical_source'] == HISTORICAL_AUDIT
            and diplomacy['historical_menu'] == audit['seam']['historical_commlink']
            and diplomacy['historical_menu']['stage'] not in stages
            and diplomacy['settled_stages'] == [f'MY{year}' for year in YEARS]
            and SHA256.fullmatch(diplomacy['historical_menu']['matching_rgb_sha256']),
            'Original historical menu or current readback scope differs')
    final = stages[FINAL]
    terminal = stages['MY3301']
    world = worlds[final['world']]
    market = terminal['market_witness']
    install = audit['ascetic_virtues']
    require(stages[START]['world'] == stages['MY3291']['world'] and final['world'] == terminal['world']
            and terminal['source']['checkpoint_sha256'] == FINAL_SETTLED_SHA
            and final['source']['terminal_source_sha256'] == TERMINAL_SHA
            and install['stage'] == terminal['id'] and install['source'] == ASCETIC
            and install['source']['sha256'] == terminal['source']['ascetic-virtues_sha256']
            and install['queue'] == named_queue(world, 2, 8, MORGAN)
            and terminal['named_project_readback']['installed_at'] ==
                {'name': 'Morgan Collections', 'state': native_city(world['native'], 2, MORGAN)}
            and market['faction_energy']['player:2'] == 440251
            and market['faction_market_native_fields']['player:2'] == {'deadline_turn': 1220, 'stake': 1701}
            and len([s for s in route if 'market_witness' in s]) == 21,
            'Original T1200 terminal or Ascetic Virtues readback differs')
    riot_links = {(link['stage'], link['index'], link['element']) for link in doc['input_control_links']}
    require(len(audit['riots']) == 20
            and all(stages[name]['source']['frame_sha256'] ==
                    frames[stages[name]['original_input_index']]['sha256']
                    and (name, stages[name]['original_input_index'],
                         'proceed' if '-offer-' in name else 'ok') in riot_links for name in audit['riots']),
            'Original Civil Disorder pre-click frame or measured control differs')
    save = audit['save_game']
    require(doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) | {'receipt_sha256': digest}
                                    for values, digest in zip(SAVE_VALUES, SAVE_HASHES, strict=True)]
            and (save['confirmed_ordinal'], save['preexisting_byte_exact_count'], save['scheduled_primary_entries'],
                 save['save_mode']) == (5533, 124, 121, '0600')
            and save['confirmation_before_frame'] == frames[5533] == save['confirmation_layout']['before_frame']
            and save['confirmation_layout']['named_frame']['sha256'] ==
                stages[save['named_stage']]['source']['frame_sha256']
            and audit['owner_reported_cumulative'] == CUMULATIVE, 'Original Save Game or reported cumulative figures differ')
    reject_glyph_matrices(doc)


if __name__ == '__main__':
    main()
