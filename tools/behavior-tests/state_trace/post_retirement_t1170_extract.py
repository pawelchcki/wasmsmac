"""Project and validate the owner-sealed original Crossfire T1160–T1170 continuation."""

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
from state_trace.post_retirement_t1160_extract import (
    OAK, identifier, oak_queue, save_confirmation_layout, scoped_design_units, scoped_route,
)

MANIFEST_SHA = 'a12d5421b3801b5feafe86130d268416070108fdf577c2cd20d2a65c776e7837'
OWNER_TAR_SHA = 'c1038779789b1d740a70f86c5446825577fd7ceaeb628d7b6440d2ba63be63a4'
FOLLOW_ON_SHA = '4219a3229603c2a40ccd59934edfda9ae231e72454f838ad6b8ea7c387a39ffa'
MARKET_AUDIT = 'campaign-my3271-hive-market-original-t1170-audit.private.json'
MARKET_AUDIT_SHA = '00c7830ae1d558bfb7251a8ac413e69344d64ec15772f467dbdccd3fc406a28f'
TRANSPORT_SHA = '66ea2ee91835240e30f6b8bf1278a507e2585da8c7bbdc0620c3f5896c547494'
PRIOR_SHA = '7e24bb5fc847468e7efad87e3b1e243046fb31ee6a3897ac92441dc0767b1c14'
SAVE_BEFORE = 'campaign-my3271-original-four-digit-save-before.private.json'
SAVE_BEFORE_SHA = 'dd6507b237935c0b6eff5222fd803770a58b9c8d93db51527ebc9890af553024'
SAVE_NAMED = 'campaign-my3271-original-four-digit-save-named.private.json'
SAVE_NAMED_SHA = 'f41a6344afd1a417f5e34e24d35295344947276cec8c20bb75cf80b1e76af052'
SAVE_HANDOFF = 'campaign-my3261-original-t1170-save-handoff.private.json'
SAVE_HANDOFF_SHA = 'f71540325c8a160c078edf8d0719d87235e9d64a044af64e55409d22d7ba6731'
AUDIT = 'campaign-my3271-original-oak-trance-and-rival-orbits-t1170-audit.private.json'
AUDIT_SHA = 'e8e9192661db3a6fb0515d889a3423c228a824bb36b070d6e19601e2e9414fa6'
TRANSPORT = 'campaign-my3271-original-action-and-transport-t1170.private.json'
PROOF = 'post-retirement-follow-on-1170.private.json'
FINAL_SETTLED_SHA = 'f09635b2153ead8fea6d74d0a06fdece5e6be1052f6a025003347530ec96e21d'
TERMINAL_SHA = 'e5202c378fb39e65488c1d71cf76b30b30e27d8cf7502fc591f62fdb61adcb44'

PRIOR_PATH = Path(__file__).with_name('post-retirement-campaign-observations') / 'citizen-gaian-my3261.json'
START = 'campaign-my3261-t1160-verified-map'
FINAL = 'campaign-my3271-t1170-verified-map'
YEARS = tuple(range(3261, 3272))
MARKETS = tuple(f'campaign-my{year}-hive-market-initiative-notice-t1170' for year in YEARS[1:])
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left',
               'viewport_size': CAMPAIGN_PROVENANCE['viewport']}
OK = [182, 422, 840, 442]
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
SAVE_VALUES = (
    (1160, 1161, 3261, 333600, 'f12a6f0600299129c4dec24f28e4d581507384b17e48c8108d98180bbcb63ff3'),
    (1170, 1171, 3271, 333600, 'ed549ddb6544781bef36762d5e2d32476bc8aadd0a9b7dcfd22686365555fc8b'),
)
SAVE_HASHES = ('87a49559bddd626fc6ada9b9f5a81dc5c180e3dba29e155d1b4c50ce25bd4f41',
               'e1df2b982d0111792243e056247f7065057ec2c030054baa5568476ec3a3d505')
CUMULATIVE = {'settled_worlds': 1171, 'scheduled_saves': 118, 'acquisitions': 288, 'queue_changes': 7292,
              'roster_changes': 1032, 'all_seven_progress': 4634}


def journal_rows(rows):
    fields = {'click': ('screen', 'native_year', 'point'),
              'turn-complete': ('year', 'point'),
              'settled': ('year', 'completed'), 'decision-required': ('detail',)}
    result = [{'index': e['index'], 'action': e['action'], **{k: e[k] for k in fields[e['action']]}} for e in rows]
    require([e['index'] for e in result] == list(range(5222, 5298))
            and Counter(e['action'] for e in result) ==
                {'click': 33, 'turn-complete': 10, 'decision-required': 23, 'settled': 10},
            'Original journal inventory differs')
    physical = [normalize_action(e) for e in result if e['action'] in ('click', 'turn-complete')]
    require([e['native_year'] for e in physical if e['action'] == 'turn-complete'] == list(YEARS[:-1])
            and physical[-1] == {'index': 5297, 'action': 'click', 'point': [437, 512], 'native_year': 3271}
            and [(e['year'], e['completed']) for e in result if e['action'] == 'settled']
                == [(y, y - 2101) for y in YEARS[1:]]
            and all(0 <= e['point'][0] < COORDINATES['viewport_size'][0]
                    and 0 <= e['point'][1] < COORDINATES['viewport_size'][1] for e in physical if 'point' in e),
            'Original physical action or settled calendar differs')
    return result, physical


def transport_rows(entries):
    require(len(entries) == 43, 'Original controller receipt inventory differs')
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
    require(sha256(raw).hexdigest() == PRIOR_SHA, 'Frozen T1160 archive differs')
    doc = json.loads(raw)
    old, = [s for s in doc['route'] if s['id'] == START]
    named, = [s for s in doc['route'] if s['id'] == 'save-1160-named']
    require(old['world'] == start['world'] and old['source']['checkpoint_sha256'] == start['source']['checkpoint_sha256']
            and old['source']['frame_sha256'] == start['source']['frame_sha256']
            and receipt['actual_original_confirm_action_index'] == 5221
            and doc['audit']['save_game']['receipt_sha256'] == SAVE_HASHES[0]
            and doc['audit']['save_game']['confirmed_ordinal'] == 5221
            and doc['original_inputs'][-1] == {'index': 5221, 'action': 'click', 'point': [437, 512], 'native_year': 3261}
            and named['source']['save_named_proof_sha256'] == receipt['original_named_proof']['sha256']
            and [p['bounds'] for p in named['paint'] if p['id'] == 'ok'] == [[364, 502, 510, 522]],
            'Original T1160 overlap or save evidence differs')
    return {'archive_sha256': PRIOR_SHA, 'start_stage': START, 'previous_named_stage': named['id'],
            'previous_named_frame_sha256': named['source']['frame_sha256'], 'previous_receipt_sha256': SAVE_HASHES[0],
            'previous_confirm_ordinal': 5221,
            'previous_confirm_point': [437, 512], 'previous_named_ok_bounds': [364, 502, 510, 522],
            'previous_confirm_before_frame': doc['audit']['save_game']['confirmation_layout']['before_frame']}


def check_journal_overlap(proof_actions, actual_actions, ordinary_turns):
    require(len(proof_actions) == len(actual_actions) == 76
            and [(e['index'], e['action']) for e in proof_actions[:2]] ==
                [(5220, 'decision-required'), (5221, 'click')]
            and proof_actions[1]['point'] == [437, 512]
            and proof_actions[2:] == actual_actions[:-2] and ordinary_turns == 10
            and [(e['index'], e['action']) for e in actual_actions[-2:]] ==
                [(5296, 'decision-required'), (5297, 'click')], 'Original journal seam or exact overlap differs')
    return journal_rows(actual_actions)


def project_save(receipt, stages, add, sealed, item, actions, item_clicks):
    named = sealed(receipt['original_named_proof'])
    before = sealed(receipt['original_before_inventory'])
    current, _ = add('save-1170-named', named['original_source_world'], named['frame'])
    confirmed, _ = add('save-1170-confirmed', receipt['original_confirmed_world'])
    glyph = named['rendered_filename']
    require((receipt['original_named_proof']['name'], receipt['original_named_proof']['sha256']) == (SAVE_NAMED, SAVE_NAMED_SHA)
            and (receipt['original_before_inventory']['name'], receipt['original_before_inventory']['sha256'])
                == (SAVE_BEFORE, SAVE_BEFORE_SHA)
            and receipt['actual_original_confirm_action_index'] == 5297
            and receipt['original_rendered_exact_filename'] == named['name'] == glyph['text'] == 'TRACE1170.SAV'
            and named['viewport_controls'] == receipt['viewport_controls']
            and named['field_bounds'] == receipt['filename_field_bounds'] == [362, 476, 662, 496]
            and glyph['bounds'] == receipt['painted_filename_ink_bounds'] == [366, 482, 459, 491]
            and named['name_available_in_both_dirs'] is True and before['directory_collision_absent'] is True
            and confirmed['world'] == stages[FINAL]['world']
            and receipt['original_settled_checkpoint']['sha256'] == stages['MY3271']['source']['checkpoint_sha256'] == FINAL_SETTLED_SHA,
            'Original four-digit named Save Game differs')
    current['paint'] = named['viewport_controls'] + [
        row('filename-field', 'Save filename field', named['field_bounds']),
        row('filename-ink', glyph['text'], glyph['bounds']) | {'measurement': glyph['measurement']}]
    if glyph.get('observed_separate_caret') is not None:
        current['paint'].append(row('filename-caret', 'Filename caret', glyph['observed_separate_caret']))
    current['source']['save_named_proof_sha256'] = receipt['original_named_proof']['sha256']
    click = 'action-5297-before.png'
    require(item_clicks['name'] == click, 'Original save click frame name differs')
    current['source']['confirm_before_frame_sha256'] = item_clicks['sha256']
    item(click, current['source']['confirm_before_frame_sha256'], binary=True)
    handoff = item(SAVE_HANDOFF, SAVE_HANDOFF_SHA)
    require((handoff['native_turn'], handoff['completed'], handoff['exact_primary_world_sha256'],
             handoff['same_original_executable_sha256']) == (1161, 1160, stages['MY3261']['source']['checkpoint_sha256'],
                                                           CAMPAIGN_PROVENANCE['executable_sha256']),
            'Original controller save handoff differs')
    # The named rectangle belongs to the named frame. Keep the separately sourced click visible without inventing image equality.
    require(actions[5297]['point'] == [437, 512]
            and [p['bounds'] for p in current['paint'] if p['id'] == 'ok'] == [[364, 502, 510, 522]],
            'Original save paint or click differs')
    inventory = before['original_preexisting_saves']
    prior_inventory = item('campaign-my3261-original-four-digit-save-before.private.json',
                           'f72780bda0458eb6b733cc34614c3ed8e580a1714a8aeef05cdcc56b76f56ead')['original_preexisting_saves']
    require(set(inventory) - set(prior_inventory) == {'TRACE1160.SAV'}
            and all(inventory.get(name) == ref for name, ref in prior_inventory.items()),
            'Original retained top-level save inventory differs')
    scheduled = {'TRACE.SAV', *(f'TRACE{turn:03}.SAV' for turn in range(10, 1170, 10))}
    require(len(inventory) == before['original_preexisting_count'] == 121
            and receipt['number_of_preexisting_native_saves'] == 121 and receipt['all_preexisting_native_saves_byte_exact'] is True
            and scheduled <= inventory.keys() and set(inventory) - scheduled == {'BR636.SAV', 'BR641.SAV', 'BR644.SAV', 'OAK010.SAV'},
            'Original complete save cadence differs')
    foreign = inventory['OAK010.SAV']
    require(foreign == {'bytes': 296696, 'sha256': 'a4b993106496d65bb477295844569eaaf6024ab55bd988cef2d4788fc986c859'},
            'Original unchanged external member differs')
    return {'receipt_sha256': SAVE_HASHES[1], 'confirmation_before_frame': item_clicks,
            'confirmation_layout': save_confirmation_layout(current, named['frame'], item_clicks, sealed),
            'named_stage': current['id'], 'confirmed_stage': confirmed['id'],
            'excluded_foreign_inventory_member': {'name': 'OAK010.SAV', **foreign},
            'confirmed_ordinal': 5297, 'save_mode': '0600', 'before_frame_name': click, 'preexisting_byte_exact_count': 121,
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
    require(args.expected_sha256 is None or digest == args.expected_sha256, 'Projected T1170 digest differs')
    with args.out.open('xb') as stream:
        stream.write(blob)
    print(digest)


def project(root, prior_archive=PRIOR_PATH):
    mode = root.lstat()
    require(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.geteuid() and not mode.st_mode & 0o077,
            'Expected an owner-only original seal')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']
    require(len(files) == 268 and all(Path(name).name == name and name not in ('.', '..')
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
                 (int(identity[2:]) if identity.startswith('MY') else (3261 if identity == START else 3271)),
                 'paint': [], **reference}
        if compact:
            stage['gaian_design_72_actor_count'] = 0
            stage['census'] = census
            stage['world_sha256'] = reference['world']
            stage.pop('world')
        stages[identity] = stage
        return stage, payload

    research_name = 'research-observed-my3261-my3271.private.json'
    research = item(research_name)
    require((research['first_year'], research['last_year'], research['executable_sha256']) ==
            (3261, 3271, CAMPAIGN_PROVENANCE['executable_sha256']), 'Original research window differs')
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
        if turn == 1160:
            seam = prior_seam(prior_archive, start, receipt)
        else:
            require(stat.S_IMODE((root / ref_name(refs['save'])).lstat().st_mode) == 0o600,
                    'Original TRACE1170 save mode differs')
            save = project_save(receipt, stages, add, sealed, item, actions, before_by_index[5297])
    require(audit['exact_save'] == {'name': 'save-1170.private.json', 'sha256': SAVE_HASHES[1]},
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
            identity = f'campaign-my{year}-capital-riot-proceed-{suffix}-t1170'
            if identity + '.private.json' not in files:
                continue
            stage, _ = add(identity, compact=True)
            observed, = [a for a in physical if a.get('point') == point and a['native_year'] == year
                         and before_by_index.get(a['index'], {}).get('sha256') == stage['source']['frame_sha256']]
            stage['original_input_index'] = observed['index']
            riots.append(identity)

    events, event_order = project_events(audit, sealed, add, stages, worlds, actual_actions, links, before_by_index)
    enter = {identity: stage['original_input_index'] for identity, stage in stages.items()
             if 'original_input_index' in stage}

    enter.update(event_order)
    settle = {f"MY{e['year']}": e['index'] for e in journal if e['action'] == 'settled'}
    middle = sorted(enter.keys() | settle.keys(), key=lambda key: (enter.get(key, settle.get(key)), key))
    order = [START, 'MY3261', *middle, FINAL, save['named_stage'], save['confirmed_stage']]
    require(len(order) == len(stages) and set(order) == stages.keys(), 'Original route coverage differs')
    doc = {'version': 1, 'mode': 'one consecutive original campaign', 'coordinates': COORDINATES,
           'provenance': CAMPAIGN_PROVENANCE | {'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA},
           'route': [stages[key] for key in order], 'worlds': worlds, 'original_inputs': physical,
           'original_journal': journal, 'input_control_links': sorted(links, key=lambda x: x['index']),
           'save_receipts': saves, 'audit': {'seam': seam, 'save_game': save, **events, 'riots': riots,
               'market_source_sha256': MARKET_AUDIT_SHA, 'transport': transport,
               'transport_source_sha256': TRANSPORT_SHA, 'click_frames': click_frames,
               'journal_overlap': {'rows': len(actual_actions) - 2, 'previous_confirm_ordinal': 5221},
               'prior_save_proof_journal_head': proof['original_actions'][:2],
               'owner_reported_tar_sha256': OWNER_TAR_SHA,
               'events_source_sha256': AUDIT_SHA, 'owner_reported_cumulative': CUMULATIVE}}
    validate(doc)
    return doc




STOCKS = (5, 7, 1, 3, 5, 7, 1, 3, 5, 7, 1)
ROLLOVER_YEARS = (3263, 3267, 3271)
OWNER_COUNTS = [0, 13, 2035, 0, 0, 0, 0, 0]
MORGAN = [1, 53]
PRIOR_WORKSHOP_SHA = '590c619fa5d5dc1f1d2ad0c23ea826a70e926637b872afe402ed7599ecfd03e8'
ORBITAL_PHASES = (
    (3270, 5280, -65, 15193, 15499, -66, 15499, 'MORGAN COLLECTIONS (HIVE} BUILDS SKY HYDROPONICS LAB.'),
    (3271, 5289, -66, 15499, 15805, -67, 15805, 'MORGAN COLLECTIONS (HIVE) BUILDS NESSUS MINING STATION.'),
)
DESIGN = {'slot': 72, 'name': 'Trance Scout Infantry', 'chassis': 0, 'weapon': 0, 'armor': 0, 'reactor': 1,
          'capacity': 0, 'cost': 1, 'abilities': 262144, 'obsolete': 0, 'flags': 261, 'prototyped': True}


def named_queue(payload, owner, slot, tile):
    queue, = [q for q in payload['queues'] if q['owner'] == owner and q['tile'] == tile]
    require(queue['base_slot'] == slot, 'Native city queue slot differs')
    return queue


def check_oak(queue, stock):
    require((queue['base_slot'], queue['owner'], queue['tile'], queue['project'], queue['minerals']) ==
            (36, 1, OAK, 72, stock), 'Observed Oak queue or stock differs')


def check_pending(entry, year, stages):
    require(len(entry) == 2, 'Expected exactly two original pending witnesses')
    for row_, clock in zip(entry, (year - 2101, year - 2100), strict=True):
        stage = stages[identifier(row_['source'])]
        require((row_['native_turn'], row_['source']['sha256'], row_['paint']['sha256']) ==
                (clock, stage['source']['checkpoint_sha256'], stage['source']['frame_sha256'])
                and stage['native'] == {'turn': clock, 'modal': 1, 'base_count': 37, 'unit_count': 2048},
                'Observed paused clock, census or source differs')


def check_orbital_phases(sample, entry, previous, pending, settled):
    year, click, project, previous_stock, paused_stock, settled_project, settled_stock, text = sample
    require(entry['year'] == year and entry['actual_action']['index'] == click
            and entry['actual_action']['point'] == [511, 432]
            and entry['actual_action']['native_year'] == year - 1
            and entry['original_control'] == OK and entry['original_notice']['text'] == text,
            'Original named orbital headline or acknowledgment differs')
    for queue, state in zip((previous, pending, settled),
                           ((project, previous_stock), (project, paused_stock), (settled_project, settled_stock)),
                           strict=True):
        require((queue['base_slot'], queue['owner'], queue['tile'], queue['project'], queue['minerals']) ==
                (8, 2, MORGAN, *state), 'Original orbital builder queue phase differs')


def project_events(audit, sealed, add, stages, worlds, actual_actions, links, before_frames):
    order = {}
    journal = {row_['index']: row_ for row_ in actual_actions}
    prior_ref = audit['source_prior_workshop']
    require(prior_ref == {'name': 'campaign-my3261-original-oak-trance-quantum-and-ascetic-t1160-audit.private.json',
                          'sha256': PRIOR_WORKSHOP_SHA}, 'Original earlier Workshop audit differs')
    sealed(prior_ref)
    settlements = []
    for year, stock, sample in zip(YEARS, STOCKS, audit['ordinary_settlements'], strict=True):
        stage = stages[f'MY{year}']
        world = worlds[stage['world']]
        queue = oak_queue(world)
        check_oak(queue, stock)
        require(sample['year'] == year and ref_name(sample['world']) == f'my{year}.private.json'
                and sample['world']['sha256'] == stage['source']['checkpoint_sha256']
                and sample['native_oak'] == queue and not scoped_design_units(world)
                and [r for r in world['prototype_registry'] if r['slot'] == 72] == [DESIGN]
                and sample['actor_counts'] == list(owner_counts(world['native'], 'units').values()) == OWNER_COUNTS,
                'Original settled Oak queue, design, or all-owner census differs')
        settlements.append({k: sample[k] for k in ('year', 'native_oak', 'actor_counts', 'world')})

    rollovers = []
    for year, event in zip(ROLLOVER_YEARS, audit['oak_rollovers'], strict=True):
        require(event['year'] == year, 'Original Oak rollover year differs')
        check_pending(event['pending'], year, stages)
        pending = []
        for sample in event['pending']:
            ref = sample['source']
            identity = identifier(ref)
            raw = sealed(ref)
            queue = oak_queue(raw)
            check_oak(queue, 7)
            require(not scoped_design_units(raw) and list(owner_counts(raw['native'], 'units').values()) == OWNER_COUNTS
                    and [r for r in raw['prototype_registry'] if r['slot'] == 72] == [DESIGN],
                    'Original paused Oak owner/design census differs')
            pending.append({'stage': identity, 'source': ref, 'queue': queue, 'scoped_actor_count': 0})
        ref = event['actor_home_camera_source']
        direct = sealed(ref)
        stage = stages[f'MY{year}']
        settled_ref = event['first_settled']
        require(ref_name(settled_ref) == f'my{year}.private.json'
                and (direct['native_turn'], direct['source_checkpoint_sha256'], direct['source_frame_sha256']) ==
                    (year - 2100, stage['source']['checkpoint_sha256'], stage['source']['frame_sha256'])
                and settled_ref['sha256'] == stage['source']['checkpoint_sha256'], 'Original rollover readback source differs')
        raw = sealed(settled_ref)['state']
        check_oak(oak_queue(raw), 1)
        scope = scoped_route(direct, raw)
        oak, = [r for r in scope['route_terrain_and_occupants'] if r['tile'] == OAK]
        require(event['native_tile'] == OAK and oak['calculated_canvas_center'] ==
                event['calculated_original_canvas_center'] == [528, 312]
                and [r['runtime_id'] for r in oak['actors']] == event['actor_slots_at_oak'] == [41, 150],
                'Original local Oak geometry or stacked actor readback differs')
        stage['source']['trance-native_sha256'] = ref['sha256']
        rollovers.append({'year': year, 'pending': pending, 'settled_stage': stage['id'],
                          'settled_source': settled_ref, 'direct_source': ref, 'native_scope': scope})

    orbital = []
    for entry, phase in zip(audit['actual_Morgan_orbits'], ORBITAL_PHASES, strict=True):
        year, idx, project, *_ = phase
        identity = identifier(entry['native'], '.original-builders.private.json')
        measured = sealed(entry['native'])
        stage, payload = add(identity, {'name': measured['source'], 'sha256': measured['source_sha256']},
                             entry['original_frame'], compact=True)
        previous = stages[f'MY{year - 1}']
        settled = stages[f'MY{year}']
        prior_queue = named_queue(worlds[previous['world']], 2, 8, MORGAN)
        paused_queue = named_queue(payload, 2, 8, MORGAN)
        settled_queue = named_queue(worlds[settled['world']], 2, 8, MORGAN)
        check_orbital_phases(phase, entry, prior_queue, paused_queue, settled_queue)
        builder, = measured['current_original_cities']
        require(builder['city_name'] == 'Morgan Collections'
                and builder['city'] == native_city(payload['native'], 2, MORGAN)
                and builder['city']['project_id'] == project
                and measured['previous_settled_source'] == f'my{year - 1}.private.json'
                and measured['previous_settled_sha256'] == previous['source']['checkpoint_sha256']
                and measured['previous_queue'] == prior_queue
                and stage['native']['turn'] == year - 2101 and stage['native']['modal'] == 1
                and journal[idx] == entry['actual_action'], 'Original named orbital settlement or builder differs')
        stage['original_builders'] = {'current_original_cities': [{k: builder[k]
                                                                  for k in ('city_name', 'city', 'facility_ids')}]}
        stage['source']['original-builders_sha256'] = entry['native']['sha256']
        stage['paint'] = [paint('reported-build', entry['original_notice']), row('ok', 'OK', OK)]
        before = before_frames[idx]
        require(before['sha256'] == stage['source']['frame_sha256'], 'Original orbital pre-click frame differs')
        link = {'index': idx, 'before_frame': before}
        links.append({'stage': identity, 'element': 'ok', **link})
        order[identity] = idx
        orbital.append({'stage': identity, 'year': year, 'project': project, 'input': link,
                        'builder_source': entry['native'], 'prior_queue': prior_queue, 'current_queue': paused_queue,
                        'first_settled': {'stage': settled['id'], 'checkpoint_sha256': settled['source']['checkpoint_sha256'],
                                          'same_site_queue': settled_queue}})

    installed_ref = audit['persisted_ascetic_virtues']
    installed = sealed(installed_ref)
    terminal = stages['MY3271']
    world = worlds[terminal['world']]
    site = native_city(world['native'], 2, MORGAN)
    queue = named_queue(world, 2, 8, MORGAN)
    named, = [r for r in installed['city_queues_and_names'] if r['owner'] == 2 and r['tile'] == MORGAN]
    require((installed['native_turn'], installed['actual_year'], installed['project_id'],
             installed['project_location_slot'], installed['original_catalogue_labels']['83']) ==
            (1171, 3271, 83, 8, 'The Ascetic Virtues')
            and installed['source_original_session_sha256'] == SESSION_SHA
            and (installed['source_checkpoint'], installed['source_frame']) == ('my3271.private.json', 'my3271-map.png')
            and (installed['source_checkpoint_sha256'], installed['source_frame_sha256']) ==
                (terminal['source']['checkpoint_sha256'], terminal['source']['frame_sha256'])
            and site['runtime_id'] == 8 and named['city_name'] == 'Morgan Collections'
            and queue == {k: named[k] for k in queue} == orbital[-1]['first_settled']['same_site_queue'],
            'Original persistent Ascetic Virtues readback differs')
    terminal['source']['ascetic-virtues_sha256'] = installed_ref['sha256']
    terminal['named_project_readback'] = {'original_catalogue_id': 83, 'original_catalogue_label': 'The Ascetic Virtues',
                                         'installed_at': {'name': named['city_name'], 'state': site},
                                         'all_queued_sites': [c for c in world['native']['bases'] if c['project_id'] == -83]}
    return {'oak_trance': {'prior_workshop_source': prior_ref, 'design': DESIGN,
                          'settlements': settlements, 'rollovers': rollovers},
            'orbital': orbital, 'ascetic_virtues': {'stage': terminal['id'], 'source': installed_ref}}, order


def validate(doc):
    require(doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign' and doc['coordinates'] == COORDINATES
            and doc['provenance'] == CAMPAIGN_PROVENANCE | {'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA},
            'Original T1170 scope differs')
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
            and audit['journal_overlap'] == {'rows': 74, 'previous_confirm_ordinal': 5221},
            'Original journal or controller receipt differs')
    previous_head = audit['prior_save_proof_journal_head']
    require([(r['index'], r['action']) for r in previous_head] ==
            [(5220, 'decision-required'), (5221, 'click')]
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
                and link['before_frame']['sha256'] == stage['source']['frame_sha256'],
                'Original bound input geometry differs')

    require(all(not scoped_design_units(world) for world in worlds.values())
            and all(not change['acquired'] for year in YEARS[1:]
                    for change in stages[f'MY{year}']['research_changes'].values()),
            'Original sampled design roster or acquired technology differs')
    oak = audit['oak_trance']
    require(oak['design'] == DESIGN and oak['prior_workshop_source']['sha256'] == PRIOR_WORKSHOP_SHA,
            'Original retained Workshop design differs')
    for year, stock, sample in zip(YEARS, STOCKS, oak['settlements'], strict=True):
        stage = stages[f'MY{year}']
        world = worlds[stage['world']]
        check_oak(sample['native_oak'], stock)
        require(sample['year'] == year and sample['world']['sha256'] == stage['source']['checkpoint_sha256']
                and sample['native_oak'] == oak_queue(world)
                and sample['actor_counts'] == list(owner_counts(world['native'], 'units').values()) == OWNER_COUNTS,
                'Original normalized settled Oak or faction census differs')
    for year, event in zip(ROLLOVER_YEARS, oak['rollovers'], strict=True):
        stage = stages[event['settled_stage']]
        require(event['year'] == year == stage['year'] and len(event['pending']) == 2
                and event['settled_source']['sha256'] == stage['source']['checkpoint_sha256']
                and event['direct_source']['sha256'] == stage['source']['trance-native_sha256']
                and len(event['native_scope']['route_terrain_and_occupants']) == 7
                and event['native_scope']['original_trance_units'] == [], 'Original normalized rollover scope differs')
        local, = [r for r in event['native_scope']['route_terrain_and_occupants'] if r['tile'] == OAK]
        require(local['calculated_canvas_center'] == [528, 312]
                and [a['runtime_id'] for a in local['actors']] == [41, 150],
                'Original normalized Oak local geometry differs')
        for pending, clock in zip(event['pending'], (year - 2101, year - 2100), strict=True):
            current = stages[pending['stage']]
            check_oak(pending['queue'], 7)
            require(pending['source']['sha256'] == current['source']['checkpoint_sha256']
                    and current['native'] == {'turn': clock, 'modal': 1, 'base_count': 37, 'unit_count': 2048}
                    and pending['scoped_actor_count'] == current['gaian_design_72_actor_count'] == 0,
                    'Original normalized pending rollover differs')
        check_oak(oak_queue(worlds[stage['world']]), 1)

    for event, phase in zip(audit['orbital'], ORBITAL_PHASES, strict=True):
        year, idx, project, _, _, _, _, _ = phase
        stage = stages[event['stage']]
        settled = stages[event['first_settled']['stage']]
        title, = [item for item in stage['paint'] if item['id'] == 'reported-build']
        check_orbital_phases(phase, {'year': event['year'], 'actual_action': physical[idx],
                                     'original_control': OK, 'original_notice': {'text': title['label']}},
                             event['prior_queue'], event['current_queue'], event['first_settled']['same_site_queue'])
        require(event['project'] == project and event['input'] == {'index': idx, 'before_frame': frames[idx]}
                and stage['source']['frame_sha256'] == frames[idx]['sha256']
                and event['builder_source']['sha256'] == stage['source']['original-builders_sha256']
                and event['first_settled']['checkpoint_sha256'] == settled['source']['checkpoint_sha256']
                and event['first_settled']['same_site_queue'] == named_queue(worlds[settled['world']], 2, 8, MORGAN)
                and any(link['index'] == idx and link['stage'] == stage['id'] and link['element'] == 'ok'
                        for link in doc['input_control_links'])
                and stage['year'] == year - 1 and settled['year'] == year,
                'Original normalized orbital control or queue source differs')

    installed = audit['ascetic_virtues']
    terminal = stages[installed['stage']]
    final = stages[FINAL]
    world = worlds[final['world']]
    market = terminal['market_witness']
    require(stages[START]['world'] == stages['MY3261']['world'] and final['world'] == terminal['world']
            and terminal['id'] == 'MY3271' and terminal['source']['checkpoint_sha256'] == FINAL_SETTLED_SHA
            and final['source']['terminal_source_sha256'] == TERMINAL_SHA
            and installed['source']['sha256'] == terminal['source']['ascetic-virtues_sha256']
            and terminal['named_project_readback']['installed_at'] ==
                {'name': 'Morgan Collections', 'state': native_city(world['native'], 2, MORGAN)}
            and (world['native']['players'][0]['research_target'], world['native']['players'][0]['research_accumulated']) ==
                (25, 209)
            and market['faction_energy']['player:2'] == 378025
            and market['faction_market_native_fields']['player:2'] == {'deadline_turn': 1190, 'stake': 1701}
            and len([s for s in route if 'market_witness' in s]) == 21,
            'Original T1170 terminal or installed project differs')
    require(len(audit['riots']) == 20
            and all(stages[name]['source']['frame_sha256'] ==
                    frames[stages[name]['original_input_index']]['sha256'] for name in audit['riots']),
            'Original riot pre-click frame differs')
    save = audit['save_game']
    require(doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) | {'receipt_sha256': digest}
                                    for values, digest in zip(SAVE_VALUES, SAVE_HASHES, strict=True)]
            and (save['confirmed_ordinal'], save['preexisting_byte_exact_count'], save['scheduled_primary_entries'],
                 save['save_mode']) == (5297, 121, 118, '0600')
            and save['confirmation_before_frame'] == frames[5297] == save['confirmation_layout']['before_frame']
            and save['confirmation_layout']['named_frame']['sha256'] ==
                stages[save['named_stage']]['source']['frame_sha256']
            and audit['owner_reported_cumulative'] == CUMULATIVE, 'Original Save Game or reported cumulative figures differ')
    reject_glyph_matrices(doc)


if __name__ == '__main__':
    main()
