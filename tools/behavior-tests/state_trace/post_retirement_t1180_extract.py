"""Project and validate the owner-sealed original Crossfire T1170–T1180 continuation."""

import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import stat

from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, SHA256, world_hash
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
    identifier, oak_queue, save_confirmation_layout, scoped_design_units, scoped_route,
)

MANIFEST_SHA = '7a8559375de4fc138b3e96c2b4795f3263fa92789b71308058b1aa3f07f79a2a'
OWNER_TAR_SHA = 'b940ddb6312183db43190498918a96cd479d988179a7b73056c76a03ddd6d1d4'
FOLLOW_ON_SHA = '73a7967d02a215f4f6f866bf93863440dad7b1f8c8fa72606c4ac131f17d2a96'
MARKET_AUDIT = 'campaign-my3281-hive-market-original-t1180-audit.private.json'
MARKET_AUDIT_SHA = '425fcad71ac262ac4605b1a0b0d857a0cea34c3f3276b27a09ce00552e574283'
TRANSPORT_SHA = 'e73a923e92644657948eab4122e2b788b1f1832286bb566039791c93957a5966'
PRIOR_SHA = '9a864c87cf4a8e791fddb782e3e899bd65bd1ac52c22ea2d7f54ca538a1eeb1d'
SAVE_BEFORE = 'campaign-my3281-original-four-digit-save-before.private.json'
SAVE_BEFORE_SHA = '48ad248086caa41075f8c8383c9b21c25fd9a639948ff9536ec17c5563f0c8ed'
SAVE_NAMED = 'campaign-my3281-original-four-digit-save-named.private.json'
SAVE_NAMED_SHA = '612b3e7a97effc8bdb8f788a23afe6f867a57c8d46727dc2c5467b2909f0db0d'
SAVE_HANDOFF = 'campaign-my3271-original-t1180-save-handoff.private.json'
SAVE_HANDOFF_SHA = '9b65ecc2c97172cffb15408d5a7dbf57f338bb99ec65e66477659c334eabd4d7'
AUDIT = 'campaign-my3281-original-quantum-chamber-sunspot-and-oak-t1180-audit.private.json'
AUDIT_SHA = '665c5bfb6831cfd31b2870680756e973ebc6dbd5006f5c1d819f3d5027edd0de'
TRANSPORT = 'campaign-my3281-original-action-and-transport-t1180.private.json'
PROOF = 'post-retirement-follow-on-1180.private.json'
FINAL_SETTLED_SHA = 'cab7f0b16b5f14a017ea0274639097627a8336e812acba57ebaedf576c134a16'
TERMINAL_SHA = '2bf43ff38ac6c5d91f1534c404657d0cbc57ad5cb6dc8d23793e005593eebf2a'

PRIOR_PATH = Path(__file__).with_name('post-retirement-campaign-observations') / 'citizen-gaian-my3271.json'
START = 'campaign-my3271-t1170-verified-map'
FINAL = 'campaign-my3281-t1180-verified-map'
YEARS = tuple(range(3271, 3282))
MARKETS = tuple(f'campaign-my{year}-hive-market-initiative-notice-t1180' for year in YEARS[1:])
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left',
               'viewport_size': CAMPAIGN_PROVENANCE['viewport']}
OK = [182, 422, 840, 442]
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
SAVE_VALUES = (
    (1170, 1171, 3271, 333600, 'ed549ddb6544781bef36762d5e2d32476bc8aadd0a9b7dcfd22686365555fc8b'),
    (1180, 1181, 3281, 333600, '0b10e6e6329de0dab136580a5ea996ef73bf72976d4fcd4241665b1020eb8989'),
)
SAVE_HASHES = ('e1df2b982d0111792243e056247f7065057ec2c030054baa5568476ec3a3d505',
               'cf277b2fc41bb8b2305bb6dab5d648f9a626c538107a116409a487aeb98642e9')
CUMULATIVE = {'settled_worlds': 1181, 'scheduled_saves': 119, 'acquisitions': 289, 'queue_changes': 7311,
              'roster_changes': 1032, 'all_seven_progress': 4654}


def journal_rows(rows):
    fields = {'click': ('screen', 'native_year', 'point'),
              'turn-complete': ('year', 'point'),
              'settled': ('year', 'completed'), 'decision-required': ('detail',)}
    result = [{'index': e['index'], 'action': e['action'], **{k: e[k] for k in fields[e['action']]}} for e in rows]
    require([e['index'] for e in result] == list(range(5298, 5378))
            and Counter(e['action'] for e in result) ==
                {'click': 36, 'turn-complete': 10, 'decision-required': 24, 'settled': 10},
            'Original journal inventory differs')
    physical = [normalize_action(e) for e in result if e['action'] in ('click', 'turn-complete')]
    require([e['native_year'] for e in physical if e['action'] == 'turn-complete'] == list(YEARS[:-1])
            and physical[-1] == {'index': 5377, 'action': 'click', 'point': [437, 512], 'native_year': 3281}
            and [(e['year'], e['completed']) for e in result if e['action'] == 'settled']
                == [(y, y - 2101) for y in YEARS[1:]]
            and all(0 <= e['point'][0] < COORDINATES['viewport_size'][0]
                    and 0 <= e['point'][1] < COORDINATES['viewport_size'][1] for e in physical if 'point' in e),
            'Original physical action or settled calendar differs')
    return result, physical


def transport_rows(entries):
    require(len(entries) == 46, 'Original controller receipt inventory differs')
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
    require(sha256(raw).hexdigest() == PRIOR_SHA, 'Frozen T1170 archive differs')
    doc = json.loads(raw)
    old, = [s for s in doc['route'] if s['id'] == START]
    named, = [s for s in doc['route'] if s['id'] == 'save-1170-named']
    require(old['world'] == start['world'] and old['source']['checkpoint_sha256'] == start['source']['checkpoint_sha256']
            and old['source']['frame_sha256'] == start['source']['frame_sha256']
            and receipt['actual_original_confirm_action_index'] == 5297
            and doc['audit']['save_game']['receipt_sha256'] == SAVE_HASHES[0]
            and doc['audit']['save_game']['confirmed_ordinal'] == 5297
            and doc['original_inputs'][-1] == {'index': 5297, 'action': 'click', 'point': [437, 512], 'native_year': 3271}
            and named['source']['save_named_proof_sha256'] == receipt['original_named_proof']['sha256']
            and [p['bounds'] for p in named['paint'] if p['id'] == 'ok'] == [[364, 502, 510, 522]],
            'Original T1170 overlap or save evidence differs')
    return {'archive_sha256': PRIOR_SHA, 'start_stage': START, 'previous_named_stage': named['id'],
            'previous_named_frame_sha256': named['source']['frame_sha256'], 'previous_receipt_sha256': SAVE_HASHES[0],
            'previous_confirm_ordinal': 5297,
            'previous_confirm_point': [437, 512], 'previous_named_ok_bounds': [364, 502, 510, 522],
            'previous_confirm_before_frame': doc['audit']['save_game']['confirmation_layout']['before_frame']}


def check_journal_overlap(proof_actions, actual_actions, ordinary_turns):
    require(len(proof_actions) == len(actual_actions) == 80
            and [(e['index'], e['action']) for e in proof_actions[:2]] ==
                [(5296, 'decision-required'), (5297, 'click')]
            and proof_actions[1]['point'] == [437, 512]
            and proof_actions[2:] == actual_actions[:-2] and ordinary_turns == 10
            and [(e['index'], e['action']) for e in actual_actions[-2:]] ==
                [(5376, 'decision-required'), (5377, 'click')], 'Original journal seam or exact overlap differs')
    return journal_rows(actual_actions)


def project_save(receipt, stages, add, sealed, item, actions, item_clicks):
    named = sealed(receipt['original_named_proof'])
    before = sealed(receipt['original_before_inventory'])
    current, _ = add('save-1180-named', named['original_source_world'], named['frame'])
    confirmed, _ = add('save-1180-confirmed', receipt['original_confirmed_world'])
    glyph = named['rendered_filename']
    require((receipt['original_named_proof']['name'], receipt['original_named_proof']['sha256']) == (SAVE_NAMED, SAVE_NAMED_SHA)
            and (receipt['original_before_inventory']['name'], receipt['original_before_inventory']['sha256'])
                == (SAVE_BEFORE, SAVE_BEFORE_SHA)
            and receipt['actual_original_confirm_action_index'] == 5377
            and receipt['original_rendered_exact_filename'] == named['name'] == glyph['text'] == 'TRACE1180.SAV'
            and named['viewport_controls'] == receipt['viewport_controls']
            and named['field_bounds'] == receipt['filename_field_bounds'] == [362, 476, 662, 496]
            and glyph['bounds'] == receipt['painted_filename_ink_bounds'] == [366, 482, 459, 491]
            and named['name_available_in_both_dirs'] is True and before['directory_collision_absent'] is True
            and confirmed['world'] == stages[FINAL]['world']
            and receipt['original_settled_checkpoint']['sha256'] == stages['MY3281']['source']['checkpoint_sha256'] == FINAL_SETTLED_SHA,
            'Original four-digit named Save Game differs')
    current['paint'] = named['viewport_controls'] + [
        row('filename-field', 'Save filename field', named['field_bounds']),
        row('filename-ink', glyph['text'], glyph['bounds']) | {'measurement': glyph['measurement']}]
    if glyph.get('observed_separate_caret') is not None:
        current['paint'].append(row('filename-caret', 'Filename caret', glyph['observed_separate_caret']))
    current['source']['save_named_proof_sha256'] = receipt['original_named_proof']['sha256']
    click = 'action-5377-before.png'
    require(item_clicks['name'] == click, 'Original save click frame name differs')
    current['source']['confirm_before_frame_sha256'] = item_clicks['sha256']
    item(click, current['source']['confirm_before_frame_sha256'], binary=True)
    handoff = item(SAVE_HANDOFF, SAVE_HANDOFF_SHA)
    require((handoff['native_turn'], handoff['completed'], handoff['exact_primary_world_sha256'],
             handoff['same_original_executable_sha256']) == (1171, 1170, stages['MY3271']['source']['checkpoint_sha256'],
                                                           CAMPAIGN_PROVENANCE['executable_sha256']),
            'Original controller save handoff differs')
    # The named rectangle belongs to the named frame. Keep the separately sourced click visible without inventing image equality.
    require(actions[5377]['point'] == [437, 512]
            and [p['bounds'] for p in current['paint'] if p['id'] == 'ok'] == [[364, 502, 510, 522]],
            'Original save paint or click differs')
    inventory = before['original_preexisting_saves']
    prior_inventory = item('campaign-my3271-original-four-digit-save-before.private.json',
                           'dd6507b237935c0b6eff5222fd803770a58b9c8d93db51527ebc9890af553024')['original_preexisting_saves']
    require(set(inventory) - set(prior_inventory) == {'TRACE1170.SAV'}
            and all(inventory.get(name) == ref for name, ref in prior_inventory.items()),
            'Original retained top-level save inventory differs')
    scheduled = {'TRACE.SAV', *(f'TRACE{turn:03}.SAV' for turn in range(10, 1180, 10))}
    require(len(inventory) == before['original_preexisting_count'] == 122
            and receipt['number_of_preexisting_native_saves'] == 122 and receipt['all_preexisting_native_saves_byte_exact'] is True
            and scheduled <= inventory.keys() and set(inventory) - scheduled == {'BR636.SAV', 'BR641.SAV', 'BR644.SAV', 'OAK010.SAV'},
            'Original complete save cadence differs')
    foreign = inventory['OAK010.SAV']
    require(foreign == {'bytes': 296696, 'sha256': 'a4b993106496d65bb477295844569eaaf6024ab55bd988cef2d4788fc986c859'},
            'Original unchanged external member differs')
    return {'receipt_sha256': SAVE_HASHES[1], 'confirmation_before_frame': item_clicks,
            'confirmation_layout': save_confirmation_layout(current, named['frame'], item_clicks, sealed),
            'named_stage': current['id'], 'confirmed_stage': confirmed['id'],
            'excluded_foreign_inventory_member': {'name': 'OAK010.SAV', **foreign},
            'confirmed_ordinal': 5377, 'save_mode': '0600', 'before_frame_name': click, 'preexisting_byte_exact_count': 122,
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
    require(args.expected_sha256 is None or digest == args.expected_sha256, 'Projected T1180 digest differs')
    with args.out.open('xb') as stream:
        stream.write(blob)
    print(digest)


def project(root, prior_archive=PRIOR_PATH):
    mode = root.lstat()
    require(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.geteuid() and not mode.st_mode & 0o077,
            'Expected an owner-only original seal')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']
    require(len(files) == 282 and all(Path(name).name == name and name not in ('.', '..')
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
                 (int(identity[2:]) if identity.startswith('MY') else (3271 if identity == START else 3281)),
                 'paint': [], **reference}
        if compact:
            stage['gaian_design_72_actor_count'] = 0
            stage['census'] = census
            stage['world_sha256'] = reference['world']
            stage.pop('world')
        stages[identity] = stage
        return stage, payload

    research_name = 'research-observed-my3271-my3281.private.json'
    research = item(research_name)
    require((research['first_year'], research['last_year'], research['executable_sha256']) ==
            (3271, 3281, CAMPAIGN_PROVENANCE['executable_sha256']), 'Original research window differs')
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
        if turn == 1170:
            seam = prior_seam(prior_archive, start, receipt)
        else:
            require(stat.S_IMODE((root / ref_name(refs['save'])).lstat().st_mode) == 0o600,
                    'Original TRACE1180 save mode differs')
            save = project_save(receipt, stages, add, sealed, item, actions, before_by_index[5377])
    require(audit['authentic_save'] == {'name': 'save-1180.private.json', 'sha256': SAVE_HASHES[1]},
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
            identity = f'campaign-my{year}-capital-riot-proceed-{suffix}-t1180'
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
    order = [START, 'MY3271', *middle, FINAL, save['named_stage'], save['confirmed_stage']]
    require(len(order) == len(stages) and set(order) == stages.keys(), 'Original route coverage differs')
    doc = {'version': 1, 'mode': 'one consecutive original campaign', 'coordinates': COORDINATES,
           'provenance': CAMPAIGN_PROVENANCE | {'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA},
           'route': [stages[key] for key in order], 'worlds': worlds, 'original_inputs': physical,
           'original_journal': journal, 'input_control_links': sorted(links, key=lambda x: x['index']),
           'save_receipts': saves, 'audit': {'seam': seam, 'save_game': save, **events, 'riots': riots,
               'market_source_sha256': MARKET_AUDIT_SHA, 'transport': transport,
               'transport_source_sha256': TRANSPORT_SHA, 'click_frames': click_frames,
               'journal_overlap': {'rows': len(actual_actions) - 2, 'previous_confirm_ordinal': 5297},
               'prior_save_proof_journal_head': proof['original_actions'][:2],
               'owner_reported_tar_sha256': OWNER_TAR_SHA,
               'events_source_sha256': AUDIT_SHA, 'owner_reported_cumulative': CUMULATIVE}}
    validate(doc)
    return doc





SCIENCE_FIELDS = ('native_turn', 'modal', 'research_target', 'accumulated', 'has_quantum_power', 'oak_minerals')
SCIENCE_VALUES = (
    (1178, 0, 25, 286, False, 7), (1179, 1, 25, 286, False, 7),
    (1179, 1, -1, 291, True, 7), (1179, 1, -1, 291, True, 7), (1179, 1, -1, 291, True, 7),
    (1179, 0, 69, 6, True, 1), (1179, 0, 69, 6, True, 1),
)
CHANGED_SLOTS = (64, 66, 67, 68, 69, 70, 71, 72, 73, 127)
SUNSPOT_FIELDS = ('native_turn', 'modal', 'commlink', 'session', 'peer_slot')
SUNSPOT_VALUES = ((1179, 0, 0, 0, 2), (1180, 1, 0, 0, 2), (1180, 0, 0, 0, 2), (1181, 0, 0, 0, 2))
SUNSPOT_TEXT = (
    'SUNSPOT ACTIVITY HAS DISRUPTED OUR COMMUNICATIONS! OUR',
    'DIPLOMATIC COMMLINKS MAY BE DISABLED FOR UP TO 20 TURNS! SPY',
    'REPORTS FROM ENEMY FACTIONS MAY ALSO BE SPOFTY.',
)
STOCKS = (1, 3, 5, 7, 1, 3, 5, 7, 1, 3, 5)
OAK = [4, 38]


def compare_registry(before, after):
    old = {r['slot']: r for r in before}
    current = {r['slot']: r for r in after}
    require(len(old) == len(before) and len(current) == len(after), 'Duplicate original design slots')
    return [{'slot': slot, 'previous': old.get(slot), 'observed': current.get(slot)}
            for slot in sorted(old.keys() | current.keys()) if old.get(slot) != current.get(slot)]


def check_registry(changes, before, after):
    require(changes == compare_registry(before, after)
            and tuple(entry['slot'] for entry in changes) == CHANGED_SLOTS,
            'Original Quantum registry delta differs')
    by_slot = {entry['slot']: entry for entry in changes}
    require(all(by_slot[i]['observed']['reactor'] == 3 and by_slot[i]['previous']['reactor'] != 3
                for i in (66, 68, 69, 127))
            and by_slot[73]['previous'] is None
            and (by_slot[73]['observed']['name'], by_slot[73]['observed']['reactor']) == ('Recon Hovertank', 3),
            'Original Quantum reactor and new slot observations differ')
    trance = by_slot[72]
    require(trance['previous']['flags'] == 261 and trance['observed'] == trance['previous'] | {'flags': 5}
            and tuple(trance['observed'][k] for k in ('chassis', 'weapon', 'armor', 'reactor', 'abilities')) ==
                 (0, 0, 0, 1, 262144), 'Original Trance recipe or flag readback differs')


def science_values(payload, modal):
    native = payload['native']
    gaia = native['players'][0]
    return (native['turn'], modal, gaia['research_target'], gaia['research_accumulated'],
            25 in gaia['owned_tech_ids'], oak_queue(payload)['minerals'])


def check_activation(receipt, idx, point, year, journal, sealed):
    action = receipt['real_action']
    require(action == journal[idx] and (action['index'], action['point'], action['native_year']) == (idx, point, year),
            'Original event input differs')
    for phase in ('before', 'after'):
        ref = receipt[phase]
        require(ref_name(ref) == f'action-{idx}-{phase}.png', 'Original event frame name differs')
        sealed(ref, binary=True)
    return {key: receipt[key] for key in ('real_action', 'before', 'after')}


def sunspot_ack_paint(stage, before, sealed):
    from io import BytesIO

    from PIL import Image

    notice = {'name': f"{stage['id']}.png", 'sha256': stage['source']['frame_sha256']}
    paint_rows = []
    with Image.open(BytesIO(sealed(notice, binary=True))) as measured, Image.open(
            BytesIO(sealed(before, binary=True))) as input_frame:
        require(list(measured.size) == list(input_frame.size) == COORDINATES['viewport_size'],
                'Original Sunspot viewport differs')
        for element in stage['paint']:
            bounds = element['bounds']
            region = measured.crop(bounds).convert('RGB').tobytes()
            require(region == input_frame.crop(bounds).convert('RGB').tobytes(),
                    'Original Sunspot painted region differs in the pre-click frame')
            button = element['id'] == 'ok'
            paint_rows.append({**element, 'role': 'button' if button else 'text',
                               'measurement': 'painted-control' if button else 'glyph-pixels',
                               'region_rgb_sha256': sha256(region).hexdigest()})
    return {'notice_frame': notice, 'before_frame': before, 'paint': paint_rows}


def check_sunspot(notice):
    require(tuple(row_['text'] for row_ in notice['original_notice']) == SUNSPOT_TEXT
            and notice['original_ok'] == OK
            and tuple(tuple(sample[k] for k in SUNSPOT_FIELDS) for sample in notice['native_samples']) == SUNSPOT_VALUES,
            'Original Sunspot text, control or native sample differs')


def project_events(audit, sealed, add, stages, worlds, actual_actions, links, before_frames):
    order = {}
    journal = {entry['index']: entry for entry in actual_actions}

    def add_modal(ref, anchor):
        identity = identifier(ref)
        stage, raw = add(identity, ref, compact=True)
        order[identity] = anchor
        return stage, raw

    def phase_world(ref):
        identity = identifier(ref)
        if identity.startswith('my'):
            stage = stages[identity.upper()]
            payload = sealed(ref)['state']
        else:
            stage = stages[identity]
            payload = sealed(ref)
        require(stage['source']['checkpoint_sha256'] == ref['sha256'], 'Original phase source differs')
        return stage, payload

    def bind(stage, element, receipt, *, same_frame=False):
        idx = receipt['real_action']['index']
        frame = receipt['before']
        require(frame == before_frames[idx], 'Original observed before frame differs')
        matches = frame['sha256'] == stage['source']['frame_sha256']
        require(matches or not same_frame, 'Observed control frame differs from original pre-click frame')
        if matches:
            links.append({'stage': stage['id'], 'element': element, 'index': idx, 'before_frame': frame})

    science = audit['science']
    require(science['phase_fields'] == list(SCIENCE_FIELDS), 'Original science field schema differs')
    readings = []
    raw_worlds = []
    for i, (entry, expected) in enumerate(zip(science['phases'], SCIENCE_VALUES, strict=True)):
        ref = entry['native']
        if i in (2, 3, 4, 5):
            stage, payload = add_modal(ref, {2: 5356, 3: 5357, 4: 5358, 5: 5358.5}[i])
        else:
            stage, payload = phase_world(ref)
        values = science_values(payload, payload['all_faction_diplomacy']['modal'])
        require(values == expected == tuple(entry['values']) and ref['sha256'] == stage['source']['checkpoint_sha256'],
                'Original native Quantum phase differs')
        readings.append({'stage': stage['id'], 'source': ref, 'values': list(values)})
        raw_worlds.append(payload)
    previous, engineer_raw = raw_worlds[1:3]
    require(science['actual_actor_and_city_rows_equal_before_vs_engineer'] is True
            and all(previous['native'][domain] == engineer_raw['native'][domain] for domain in ('units', 'bases')),
            'Original Riot→Engineer actor or city equality differs')
    terrain_sources = [world_hash(w['world_tiles']['tiles']) for w in (previous, engineer_raw)]
    terrain_equal = previous['world_tiles']['tiles'] == engineer_raw['world_tiles']['tiles']
    check_registry(science['changed_prototype_slots'], previous['prototype_registry'], engineer_raw['prototype_registry'])
    engineer, award, chooser, chosen = [stages[e['stage']] for e in readings[2:6]]
    require(science['original_engineer_OK'] == [181, 322, 841, 342]
            and science['original_engineer_title'] == {
                'text': 'ALL OF OUR PROTOTYPES HAVE BEEN MODIFIED TO USE THE NEW QUANTUM CHAMBER.',
                'bounds': [181, 293, 705, 308]}
            and science['original_award_title']['text'] == 'QUANTUM POWER'
            and science['original_award_OK'] == [252, 649, 772, 669]
            and [(c['original_title']['text'], c['original_card']) for c in science['offers']] ==
                [('CENTAURI EMPATHY', [172, 143, 508, 651]), ('QUANTUM MACHINERY', [512, 143, 850, 651])],
            'Original Quantum notice or painted chooser differs')
    engineer['paint'] = [paint('engineer-title', science['original_engineer_title']),
                         row('ok', 'OK', science['original_engineer_OK'])]
    award['paint'] = [paint('award-title', science['original_award_title']), row('ok', 'OK', science['original_award_OK'])]
    for i, offer in enumerate(science['offers']):
        label = offer['original_title']['text']
        chooser['paint'] += [row(f'card-{i}', label, offer['original_card']), paint(f'title-{i}', offer['original_title'])]
    inputs = []
    for key, idx, point, stage, element in (
        ('engineer_ack', 5356, [511, 332], engineer, 'ok'), ('award_ack', 5357, [512, 658], award, 'ok'),
        ('choice', 5358, [680, 181], chooser, 'card-1'),
    ):
        step = check_activation(science[key], idx, point, 3279, journal, sealed)
        bind(stage, element, step, same_frame=True)
        inputs.append(step)
    require([e['after']['sha256'] for e in inputs[:2]] ==
            [award['source']['frame_sha256'], chooser['source']['frame_sha256']],
            'Original Engineer or award after-frame differs')

    sunspot = audit['sunspot']
    check_sunspot(sunspot)
    spot_samples = []
    for i, sample in enumerate(sunspot['native_samples']):
        ref = sample['original_world']
        stage, payload = add_modal(ref, 5364) if i == 1 else phase_world(ref)
        diplomacy = payload['all_faction_diplomacy']
        values = {'native_turn': payload['native']['turn']} | {k: diplomacy[k] for k in SUNSPOT_FIELDS[1:]}
        require(all(sample[k] == values[k] for k in SUNSPOT_FIELDS), 'Original Sunspot native readback differs')
        spot_samples.append({'stage': stage['id'], 'source': ref, **values})
    spot_stage = stages[spot_samples[1]['stage']]
    spot_stage['paint'] = notice_paint(sunspot['original_notice'], OK)
    ack = check_activation(sunspot['original_ack'], 5364, [511, 432], 3280, journal, sealed)
    bind(spot_stage, 'ok', ack)

    oak = audit['oak_queue']
    observed_settled = []
    for year, stock, sample in zip(YEARS, STOCKS, oak['all_settled'], strict=True):
        stage = stages[f'MY{year}']
        world = worlds[stage['world']]
        queue = oak_queue(world)
        require((queue['project'], queue['minerals']) == (72, stock)
                and sample['year'] == year and sample['mineral'] == stock
                and sample['world']['sha256'] == stage['source']['checkpoint_sha256']
                and sample['actor_roster_count'] == len(world['native']['units']) == 2048
                and owner_counts(world['native'], 'units') ==
                    {str(i): {1: 13, 2: 2035}.get(i, 0) for i in range(8)}
                and sample['gaian_slot72_count'] == len(scoped_design_units(world)) == 0,
                'Original settled Oak queue or actor census differs')
        observed_settled.append({'stage': stage['id'], 'source': sample['world'], 'queue': queue, 'gaian_slot72_count': 0})
    require(oak['rollover_years'] == [3275, 3279], 'Original Oak rollover years differ')
    native_scope = []
    for year, ref in zip((3275, 3279, 3281), oak['native_home_observations'], strict=True):
        data = sealed(ref)
        stage = stages[f'MY{year}']
        checkpoint = {'name': f'my{year}.private.json', 'sha256': stage['source']['checkpoint_sha256']}
        require((data['year'], data['native_turn'], data['source_checkpoint_sha256'], data['source_frame_sha256']) ==
                (year, year - 2100, checkpoint['sha256'], stage['source']['frame_sha256']),
                'Original direct Oak native scope differs')
        stage['source']['trance-native_sha256'] = ref['sha256']
        native_scope.append({'stage': stage['id'], 'source': ref, 'native_scope': scoped_route(data, sealed(checkpoint)['state'])})

    return {
        'research': {'phase_fields': list(SCIENCE_FIELDS), 'phases': readings, 'inputs': inputs,
                     'changed_prototype_slots': science['changed_prototype_slots'],
                     'riot_selected_to_engineer': {'actor_rows_equal': True, 'city_rows_equal': True,
                                                   'terrain_rows_equal': terrain_equal, 'terrain_row_digests': terrain_sources}},
        'sunspot': {'stage': spot_stage['id'], 'native_samples': spot_samples, 'ack': ack,
                    'ack_layout': sunspot_ack_paint(spot_stage, ack['before'], sealed)},
        'oak_trance': {'settled': observed_settled, 'rollover_years': oak['rollover_years'],
                      'native_home_observations': native_scope,
                      'my3279_pending_stage': engineer['id'], 'my3279_first_observed_zero_modal_stage': chosen['id']},
    }, order


def validate(doc):
    require(doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign' and doc['coordinates'] == COORDINATES
            and doc['provenance'] == CAMPAIGN_PROVENANCE | {'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA},
            'Original T1180 scope differs')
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
            and audit['journal_overlap'] == {'rows': 78, 'previous_confirm_ordinal': 5297},
            'Original journal or controller receipt differs')
    previous_head = audit['prior_save_proof_journal_head']
    require([(r['index'], r['action']) for r in previous_head] ==
            [(5296, 'decision-required'), (5297, 'click')]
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

    research = audit['research']
    require(research['phase_fields'] == list(SCIENCE_FIELDS)
            and [tuple(e['values']) for e in research['phases']] == list(SCIENCE_VALUES),
            'Original Quantum phase inventory differs')
    for phase in research['phases']:
        stage = stages[phase['stage']]
        require(phase['source']['sha256'] == stage['source']['checkpoint_sha256']
                and phase['values'][:2] == [stage['native']['turn'], stage['native']['modal']],
                'Original normalized Quantum phase source differs')
        if 'world' in stage:
            require(tuple(phase['values']) == science_values(worlds[stage['world']], stage['native']['modal']),
                    'Original settled Quantum readback differs')
    changes = research['changed_prototype_slots']
    check_registry(changes, [e['previous'] for e in changes if e['previous'] is not None],
                   [e['observed'] for e in changes if e['observed'] is not None])
    equality = research['riot_selected_to_engineer']
    require(equality['actor_rows_equal'] is True and equality['city_rows_equal'] is True
            and len(equality['terrain_row_digests']) == 2
            and all(SHA256.fullmatch(d) for d in equality['terrain_row_digests'])
            and equality['terrain_rows_equal'] is
                (equality['terrain_row_digests'][0] == equality['terrain_row_digests'][1]),
            'Original observed comparison scope differs')
    for phase, idx, point, element in zip(research['phases'][2:5], (5356, 5357, 5358),
                                           ([511, 332], [512, 658], [680, 181]), ('ok', 'ok', 'card-1'), strict=True):
        stage = stages[phase['stage']]
        require(physical[idx]['point'] == point and stage['source']['frame_sha256'] == frames[idx]['sha256']
                and any(link['stage'] == stage['id'] and link['index'] == idx and link['element'] == element
                        for link in doc['input_control_links']),
                'Original measured Quantum control linkage differs')
    for step, idx in zip(research['inputs'], (5356, 5357, 5358), strict=True):
        require(normalize_action(step['real_action']) == physical[idx] and step['before'] == frames[idx]
                and step['after']['name'] == f'action-{idx}-after.png' and SHA256.fullmatch(step['after']['sha256']),
                'Original Quantum before/after record differs')
    sunspot = audit['sunspot']
    spot_stage = stages[sunspot['stage']]
    layout = sunspot['ack_layout']
    require(layout['before_frame'] == sunspot['ack']['before']
            and layout['notice_frame']['sha256'] == spot_stage['source']['frame_sha256']
            and len(layout['paint']) == 4
            and all((p['id'], p['label'], p['bounds']) == (q['id'], q['label'], q['bounds'])
                    and SHA256.fullmatch(p['region_rgb_sha256'])
                    for p, q in zip(layout['paint'], spot_stage['paint'], strict=True)),
            'Original measured Sunspot pre-click layout differs')
    require(tuple(tuple(r[k] for k in SUNSPOT_FIELDS) for r in sunspot['native_samples']) == SUNSPOT_VALUES
            and tuple(row_['label'] for row_ in spot_stage['paint'] if row_['id'].startswith('line-')) == SUNSPOT_TEXT
            and [row_['bounds'] for row_ in spot_stage['paint'] if row_['id'] == 'ok'] == [OK]
            and normalize_action(sunspot['ack']['real_action']) == physical[5364]
            and sunspot['ack']['before'] == frames[5364]
            and all(stages[r['stage']]['source']['checkpoint_sha256'] == r['source']['sha256']
                    for r in sunspot['native_samples']), 'Original normalized Sunspot phases differ')
    oak = audit['oak_trance']
    require(oak['rollover_years'] == [3275, 3279] and all(not scoped_design_units(world) for world in worlds.values())
            and [s['stage'] for s in oak['native_home_observations']] == ['MY3275', 'MY3279', 'MY3281'],
            'Original Oak rollover or actor scope differs')
    for year, stock, sample in zip(YEARS, STOCKS, oak['settled'], strict=True):
        stage = stages[f'MY{year}']
        require(sample['stage'] == stage['id'] and sample['source']['sha256'] == stage['source']['checkpoint_sha256']
                and (sample['queue']['project'], sample['queue']['minerals']) == (72, stock)
                and sample['queue'] == oak_queue(worlds[stage['world']]) and sample['gaian_slot72_count'] == 0,
                'Original normalized Oak queue differs')
    for sample in oak['native_home_observations']:
        require(sample['source']['sha256'] == stages[sample['stage']]['source']['trance-native_sha256']
                and len(sample['native_scope']['route_terrain_and_occupants']) == 7
                and sample['native_scope']['original_trance_units'] == [], 'Original local Oak native scope differs')
    final = stages[FINAL]
    terminal = stages['MY3281']
    world = worlds[final['world']]
    market = terminal['market_witness']
    require(stages[START]['world'] == stages['MY3271']['world'] and final['world'] == terminal['world']
            and terminal['source']['checkpoint_sha256'] == FINAL_SETTLED_SHA
            and final['source']['terminal_source_sha256'] == TERMINAL_SHA
            and owner_counts(world['native'], 'units') == {str(i): {1: 13, 2: 2035}.get(i, 0) for i in range(8)}
            and (world['native']['players'][0]['research_target'], world['native']['players'][0]['research_accumulated']) ==
                (69, 28)
            and market['faction_energy']['player:2'] == 400938
            and market['faction_market_native_fields']['player:2'] == {'deadline_turn': 1200, 'stake': 1701}
            and len([s for s in route if 'market_witness' in s]) == 21,
            'Original T1180 terminal or Market readback differs')
    require([(year, faction, tech) for year in YEARS[1:]
             for faction, change in stages[f'MY{year}']['research_changes'].items()
             for tech in change['acquired']] == [(3279, '1', 25)],
            'Original acquired technology scope differs')
    require(len(audit['riots']) == 20
            and all(stages[name]['source']['frame_sha256'] ==
                    frames[stages[name]['original_input_index']]['sha256'] for name in audit['riots']),
            'Original riot pre-click frame differs')
    save = audit['save_game']
    require(doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) | {'receipt_sha256': digest}
                                    for values, digest in zip(SAVE_VALUES, SAVE_HASHES, strict=True)]
            and (save['confirmed_ordinal'], save['preexisting_byte_exact_count'], save['scheduled_primary_entries'],
                 save['save_mode']) == (5377, 122, 119, '0600')
            and save['confirmation_before_frame'] == frames[5377] == save['confirmation_layout']['before_frame']
            and save['confirmation_layout']['named_frame']['sha256'] ==
                stages[save['named_stage']]['source']['frame_sha256']
            and audit['owner_reported_cumulative'] == CUMULATIVE, 'Original Save Game or reported cumulative figures differ')
    reject_glyph_matrices(doc)


if __name__ == '__main__':
    main()
