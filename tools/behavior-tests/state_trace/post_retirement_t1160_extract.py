"""Project and validate the owner-sealed original Crossfire T1150–T1160 continuation."""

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

MANIFEST_SHA = '170e7632c1211064a997d08b9d8724bea71a3d942353cf47bc2bc0d92ecc4585'
OWNER_TAR_SHA = '452d68edbe5a1d45038cc54694a83294bb60f0c6d76d618795d6436b20ac5381'
FOLLOW_ON_SHA = '6e53681c76213a45980fca0bafaf2751e3aca40c1d5d6e96aa3467f491fcbd79'
MARKET_AUDIT = 'campaign-my3261-hive-market-original-t1160-audit.private.json'
MARKET_AUDIT_SHA = '5967c76ea6243fcfe5b4c17902a2b71c20a307be2a93453317af5197fca3bd5c'
TRANSPORT_SHA = 'ea26970c305622b9d80bebbbe6d0369d5257b644a007bae11ebae7177217868b'
PRIOR_SHA = '5bba62f1377c6b66ec778e9fab81eb927a5f157b6454e701b30d0abd17ec20e4'
SAVE_BEFORE = 'campaign-my3261-original-four-digit-save-before.private.json'
SAVE_BEFORE_SHA = 'f72780bda0458eb6b733cc34614c3ed8e580a1714a8aeef05cdcc56b76f56ead'
SAVE_NAMED = 'campaign-my3261-original-four-digit-save-named.private.json'
SAVE_NAMED_SHA = '4817fa0a7348f1185d52f5ad80e560465820be59bd344763c46517008faa750d'
SAVE_HANDOFF = 'campaign-my3251-original-t1160-save-handoff.private.json'
SAVE_HANDOFF_SHA = 'ef3e16b7703e85ca4fca33f413f5bf031ee15761eb9fc2bf51b05e2c19203517'
AUDIT = 'campaign-my3261-original-oak-trance-quantum-and-ascetic-t1160-audit.private.json'
AUDIT_SHA = '590c619fa5d5dc1f1d2ad0c23ea826a70e926637b872afe402ed7599ecfd03e8'
TRANSPORT = 'campaign-my3261-original-action-and-transport-t1160.private.json'
PROOF = 'post-retirement-follow-on-1160.private.json'
FINAL_SETTLED_SHA = 'b86a9b73d3fe8d212875d84db5b70c551356def7151873eac4860bdaf19ae8e3'
TERMINAL_SHA = '8fe43ba28e6289e655f7958230deb6cdf7cf4757bff3b48387c60b7c0e66f0ad'

PRIOR_PATH = Path(__file__).with_name('post-retirement-campaign-observations') / 'citizen-gaian-my3251.json'
START = 'campaign-my3251-t1150-verified-map'
FINAL = 'campaign-my3261-t1160-verified-map'
YEARS = tuple(range(3251, 3262))
MARKETS = tuple(f'campaign-my{year}-hive-market-initiative-notice-t1160' for year in YEARS[1:])
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left',
               'viewport_size': CAMPAIGN_PROVENANCE['viewport']}
OK = [182, 422, 840, 442]
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
SAVE_VALUES = (
    (1150, 1151, 3251, 333600, '1b4b0d60a537ddf5f91ab88117d97b85617afbeedf06d881902c3dd8e63e6326'),
    (1160, 1161, 3261, 333600, 'f12a6f0600299129c4dec24f28e4d581507384b17e48c8108d98180bbcb63ff3'),
)
SAVE_HASHES = ('f8fe0dfe6f8c941d84bc94f3501cf84824151bcdfcaa93f3f83f9a718237eb94',
               '87a49559bddd626fc6ada9b9f5a81dc5c180e3dba29e155d1b4c50ce25bd4f41')
CUMULATIVE = {'settled_worlds': 1161, 'scheduled_saves': 117, 'acquisitions': 288, 'queue_changes': 7261,
              'roster_changes': 1032, 'all_seven_progress': 4614}


def journal_rows(rows):
    fields = {'click': ('screen', 'native_year', 'point'),
              'double-click': ('screen', 'native_year', 'point'), 'key': ('screen', 'native_year', 'key'), 'turn-complete': ('year', 'point'),
              'settled': ('year', 'completed'), 'decision-required': ('detail',)}
    result = [{'index': e['index'], 'action': e['action'], **{k: e[k] for k in fields[e['action']]}} for e in rows]
    require([e['index'] for e in result] == list(range(5109, 5222))
            and Counter(e['action'] for e in result) ==
                {'click': 63, 'double-click': 3, 'key': 1, 'turn-complete': 10, 'decision-required': 26, 'settled': 10},
            'Original journal inventory differs')
    physical = [normalize_action(e) for e in result if e['action'] in ('click', 'double-click', 'key', 'turn-complete')]
    require([e['native_year'] for e in physical if e['action'] == 'turn-complete'] == list(YEARS[:-1])
            and physical[-1] == {'index': 5221, 'action': 'click', 'point': [437, 512], 'native_year': 3261}
            and [(e['year'], e['completed']) for e in result if e['action'] == 'settled']
                == [(y, y - 2101) for y in YEARS[1:]]
            and all(0 <= e['point'][0] < COORDINATES['viewport_size'][0]
                    and 0 <= e['point'][1] < COORDINATES['viewport_size'][1] for e in physical if 'point' in e),
            'Original physical action or settled calendar differs')
    return result, physical


def transport_rows(entries):
    require(len(entries) == 73, 'Original controller receipt inventory differs')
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
    for entry, action in zip(entries, (e for e in physical if e['action'] in ('click', 'turn-complete')), strict=True):
        require(entry['point'] == action['point'], 'Ordered original controller and journal points differ')
        result.append(entry | {'journal_index': action['index'], 'native_year': action['native_year'], 'verified_same_original_window': True})
    return result


def prior_seam(path, start, receipt):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == PRIOR_SHA, 'Frozen T1150 archive differs')
    doc = json.loads(raw)
    old, = [s for s in doc['route'] if s['id'] == START]
    named, = [s for s in doc['route'] if s['id'] == 'save-1150-named']
    require(old['world'] == start['world'] and old['source']['checkpoint_sha256'] == start['source']['checkpoint_sha256']
            and old['source']['frame_sha256'] == start['source']['frame_sha256']
            and receipt['actual_original_confirm_action_index'] == 5108
            and doc['audit']['save_game']['receipt_sha256'] == SAVE_HASHES[0]
            and doc['audit']['save_game']['confirmed_ordinal'] == 5108
            and doc['original_inputs'][-1] == {'index': 5108, 'action': 'click', 'point': [437, 512], 'native_year': 3251}
            and named['source']['save_named_proof_sha256'] == receipt['original_named_proof']['sha256']
            and [p['bounds'] for p in named['paint'] if p['id'] == 'ok'] == [[364, 502, 510, 522]],
            'Original T1150 overlap or save evidence differs')
    return {'archive_sha256': PRIOR_SHA, 'start_stage': START, 'previous_named_stage': named['id'],
            'previous_named_frame_sha256': named['source']['frame_sha256'], 'previous_receipt_sha256': SAVE_HASHES[0],
            'previous_confirm_ordinal': 5108,
            'previous_confirm_point': [437, 512], 'previous_named_ok_bounds': [364, 502, 510, 522],
            'previous_confirm_before_frame': doc['audit']['save_game']['confirmation_layout']['before_frame']}


def check_journal_overlap(proof_actions, actual_actions, ordinary_turns):
    require(len(proof_actions) == len(actual_actions) == 113
            and [(e['index'], e['action']) for e in proof_actions[:2]] ==
                [(5107, 'decision-required'), (5108, 'click')]
            and proof_actions[1]['point'] == [437, 512]
            and proof_actions[2:] == actual_actions[:-2] and ordinary_turns == 10
            and [(e['index'], e['action']) for e in actual_actions[-2:]] ==
                [(5220, 'decision-required'), (5221, 'click')], 'Original journal seam or exact overlap differs')
    return journal_rows(actual_actions)


def save_confirmation_layout(stage, named, before, sealed):
    from io import BytesIO

    from PIL import Image

    # Compare only named controls and filename ink. A dynamic caret or another
    # changed region does not establish a correspondence.
    with Image.open(BytesIO(sealed(named, binary=True))) as left, Image.open(
            BytesIO(sealed(before, binary=True))) as right:
        require(list(left.size) == list(right.size) == COORDINATES['viewport_size'],
                'Original save viewport differs')
        paint_rows = []
        for element in stage['paint']:
            if element['id'] not in ('ok', 'ok-label', 'cancel', 'cancel-label', 'filename-ink'):
                continue
            bounds = element['bounds']
            region = left.crop(bounds).convert('RGB').tobytes()
            if region == right.crop(bounds).convert('RGB').tobytes():
                paint_rows.append({'role': 'text', **element, 'region_rgb_sha256': sha256(region).hexdigest()})
    return {'before_frame': before, 'named_frame': named, 'paint': paint_rows}


def project_save(receipt, stages, add, sealed, item, actions, item_clicks):
    named = sealed(receipt['original_named_proof'])
    before = sealed(receipt['original_before_inventory'])
    current, _ = add('save-1160-named', named['original_source_world'], named['frame'])
    confirmed, _ = add('save-1160-confirmed', receipt['original_confirmed_world'])
    glyph = named['rendered_filename']
    require((receipt['original_named_proof']['name'], receipt['original_named_proof']['sha256']) == (SAVE_NAMED, SAVE_NAMED_SHA)
            and (receipt['original_before_inventory']['name'], receipt['original_before_inventory']['sha256'])
                == (SAVE_BEFORE, SAVE_BEFORE_SHA)
            and receipt['actual_original_confirm_action_index'] == 5221
            and receipt['original_rendered_exact_filename'] == named['name'] == glyph['text'] == 'TRACE1160.SAV'
            and named['viewport_controls'] == receipt['viewport_controls']
            and named['field_bounds'] == receipt['filename_field_bounds'] == [362, 476, 662, 496]
            and glyph['bounds'] == receipt['painted_filename_ink_bounds'] == [366, 482, 459, 491]
            and named['name_available_in_both_dirs'] is True and before['directory_collision_absent'] is True
            and confirmed['world'] == stages[FINAL]['world']
            and receipt['original_settled_checkpoint']['sha256'] == stages['MY3261']['source']['checkpoint_sha256'] == FINAL_SETTLED_SHA,
            'Original four-digit named Save Game differs')
    current['paint'] = named['viewport_controls'] + [
        row('filename-field', 'Save filename field', named['field_bounds']),
        row('filename-ink', glyph['text'], glyph['bounds']) | {'measurement': glyph['measurement']}]
    if glyph.get('observed_separate_caret') is not None:
        current['paint'].append(row('filename-caret', 'Filename caret', glyph['observed_separate_caret']))
    current['source']['save_named_proof_sha256'] = receipt['original_named_proof']['sha256']
    click = 'action-5221-before.png'
    require(item_clicks['name'] == click, 'Original save click frame name differs')
    current['source']['confirm_before_frame_sha256'] = item_clicks['sha256']
    item(click, current['source']['confirm_before_frame_sha256'], binary=True)
    handoff = item(SAVE_HANDOFF, SAVE_HANDOFF_SHA)
    require((handoff['native_turn'], handoff['completed'], handoff['exact_primary_world_sha256'],
             handoff['same_original_executable_sha256']) == (1151, 1150, stages['MY3251']['source']['checkpoint_sha256'],
                                                           CAMPAIGN_PROVENANCE['executable_sha256']),
            'Original controller save handoff differs')
    # The named rectangle belongs to the named frame. Keep the separately sourced click visible without inventing image equality.
    require(actions[5221]['point'] == [437, 512]
            and [p['bounds'] for p in current['paint'] if p['id'] == 'ok'] == [[364, 502, 510, 522]],
            'Original save paint or click differs')
    inventory = before['original_preexisting_saves']
    prior_inventory = item('campaign-my3251-original-four-digit-save-before.private.json',
                           '0ae15fcb22f6538275c7fd9df6e7f6dfcbda3211ae85d20d3bdb4cf6a02bf031')['original_preexisting_saves']
    require(set(inventory) - set(prior_inventory) == {'TRACE1150.SAV'}
            and all(inventory.get(name) == ref for name, ref in prior_inventory.items()),
            'Original retained top-level save inventory differs')
    scheduled = {'TRACE.SAV', *(f'TRACE{turn:03}.SAV' for turn in range(10, 1160, 10))}
    require(len(inventory) == before['original_preexisting_count'] == 120
            and receipt['number_of_preexisting_native_saves'] == 120 and receipt['all_preexisting_native_saves_byte_exact'] is True
            and scheduled <= inventory.keys() and set(inventory) - scheduled == {'BR636.SAV', 'BR641.SAV', 'BR644.SAV', 'OAK010.SAV'},
            'Original complete save cadence differs')
    foreign = inventory['OAK010.SAV']
    require(foreign == {'bytes': 296696, 'sha256': 'a4b993106496d65bb477295844569eaaf6024ab55bd988cef2d4788fc986c859'},
            'Original unchanged external member differs')
    return {'receipt_sha256': SAVE_HASHES[1], 'confirmation_before_frame': item_clicks,
            'confirmation_layout': save_confirmation_layout(current, named['frame'], item_clicks, sealed),
            'named_stage': current['id'], 'confirmed_stage': confirmed['id'],
            'excluded_foreign_inventory_member': {'name': 'OAK010.SAV', **foreign},
            'confirmed_ordinal': 5221, 'before_frame_name': click, 'preexisting_byte_exact_count': 120,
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
    require(args.expected_sha256 is None or digest == args.expected_sha256, 'Projected T1160 digest differs')
    with args.out.open('xb') as stream:
        stream.write(blob)
    print(digest)


def project(root, prior_archive=PRIOR_PATH):
    mode = root.lstat()
    require(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.geteuid() and not mode.st_mode & 0o077,
            'Expected an owner-only original seal')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']
    require(len(files) == 425 and all(Path(name).name == name and name not in ('.', '..')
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
        source = {'checkpoint_sha256': checkpoint['sha256'], 'frame_sha256': frame['sha256']}
        destination = {} if compact else worlds
        reference = state_reference(payload, destination)
        if compact:
            validate_world(destination[reference['world']], reference['world'])
        require(identity not in stages, 'Duplicate original stage')
        stage = {'id': identity, 'source': source, 'year': 2100 + census['native_turn'],
                 'source_label_year': int(identity[11:15]) if identity.startswith('campaign-my') else
                 (int(identity[2:]) if identity.startswith('MY') else (3251 if identity == START else 3261)),
                 'paint': [], **reference}
        if compact:
            stage['census'] = census
            stage['world_sha256'] = reference['world']
            stage.pop('world')
        stages[identity] = stage
        return stage, payload

    research_name = 'research-observed-my3251-my3261.private.json'
    research = item(research_name)
    require((research['first_year'], research['last_year'], research['executable_sha256']) ==
            (3251, 3261, CAMPAIGN_PROVENANCE['executable_sha256']), 'Original research window differs')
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
        if turn == 1150:
            seam = prior_seam(prior_archive, start, receipt)
        else:
            save = project_save(receipt, stages, add, sealed, item, actions, before_by_index[5221])
    require(audit['original_pre_click_named_save']['sha256'] == SAVE_NAMED_SHA, 'Original audit save differs')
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
            identity = f'campaign-my{year}-capital-riot-proceed-{suffix}-t1160'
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
    order = [START, 'MY3251', *middle, FINAL, save['named_stage'], save['confirmed_stage']]
    require(len(order) == len(stages) and set(order) == stages.keys(), 'Original route coverage differs')
    doc = {'version': 1, 'mode': 'one consecutive original campaign', 'coordinates': COORDINATES,
           'provenance': CAMPAIGN_PROVENANCE | {'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA},
           'route': [stages[key] for key in order], 'worlds': worlds, 'original_inputs': physical,
           'original_journal': journal, 'input_control_links': sorted(links, key=lambda x: x['index']),
           'save_receipts': saves, 'audit': {'seam': seam, 'save_game': save, **events, 'riots': riots,
               'market_source_sha256': MARKET_AUDIT_SHA, 'transport': transport,
               'transport_source_sha256': TRANSPORT_SHA, 'click_frames': click_frames,
               'journal_overlap': {'rows': len(actual_actions) - 2, 'previous_confirm_ordinal': 5108},
               'prior_save_proof_journal_head': proof['original_actions'][:2],
               'owner_reported_tar_sha256': OWNER_TAR_SHA,
               'events_source_sha256': AUDIT_SHA, 'owner_reported_cumulative': CUMULATIVE}}
    validate(doc)
    return doc



OAK = [4, 38]
DESIGN = {'slot': 72, 'name': 'Trance Scout Infantry', 'chassis_id': 0, 'weapon_id': 0,
          'armor_id': 0, 'reactor_id': 1, 'ability_flags': 262144, 'stored_cost': 1,
          'obsolete_for_player': False, 'prototyped': True}
RECIPE_KEYS = ('chassis_id', 'weapon_id', 'armor_id', 'reactor_id', 'ability_flags')
STOCKS = (3, 5, 7, 1, 3, 5, 7, 1, 3, 5)
CENSUS = (2048, 2047, 2048, 2048, 2048, 2047, 2045, 2048, 2048, 2048, 2048)
PROJECT_PHASES = ((1152, -1, -83, 13934), (1153, -1, -83, 13934),
                  (1153, 8, -83, 13814), (1154, 8, -26, 13814))
TITLES = ('CENTAURI EMPATHY', 'QUANTUM POWER', 'NEURAL GRAFTING', 'FIELD MODULATION')


def identifier(ref, suffix='.private.json'):
    name = ref_name(ref)
    require(name.endswith(suffix), 'Original source suffix differs')
    return name.removesuffix(suffix)


def oak_queue(payload):
    queue, = [q for q in payload['queues'] if q['owner'] == 1 and q['tile'] == OAK]
    require(queue['base_slot'] == 36, 'Original Oak slot differs')
    return queue


def scoped_design_units(payload):
    return [u for u in payload['native']['units'] if (u['owner'], u['prototype_id']) == (1, 72)]


def check_design(design, workshop, pickers):
    require(design['new_design'] == DESIGN
            and [len(s['designs']) for s in workshop] == [183, 183, 183, 183, 184]
            and all(s['native_turn'] == 1151 for s in workshop)
            and tuple(workshop[-2]['draft'][k] for k in RECIPE_KEYS) == (0, 0, 0, 1, 262144)
            and tuple(workshop[-1]['draft'][k] for k in RECIPE_KEYS) == (0, 0, 0, 1, 262144)
            and [r for r in workshop[-1]['designs'] if r['slot'] == 72] == [DESIGN]
            and all(r['slot'] != 72 for r in workshop[-2]['designs']),
            'Original Trance recipe or applied registry differs')
    require([q['painted_cost'] for q in design['quotes']] == [24, 32, 24, 8, 8]
            and design['quotes'][-1]['frame']['sha256'] == workshop[-2]['frame_sha256']
            and [q['native_oak']['minerals'] for q in design['settled_build']] == list(STOCKS)
            and all(q['scoped_actor_count'] == 0 for q in design['settled_build']),
            'Original quote or settled mineral sequence differs')
    for p, visible, selected in zip(pickers, (False, True, True), (24, 24, 1), strict=True):
        require((p['native_turn'], p['city_slot'], p['city_tile'], p['owner'], p['authored_index'],
                 p['authored_visible'], p['selected_index']) == (1151, 36, OAK, 1, 1, visible, selected)
                and p['authored'] == p['native_options'][1] ==
                    {'id': 72, 'label': DESIGN['name'], 'details': ['4 turns', '1-1t-1']},
                'Original Oak production picker phase differs')
        if visible:
            require(p['measured_controls']['card'] == [311, 69, 443, 174],
                    'Original authored picker card differs')


def check_action_receipt(step, journal, sealed):
    action = step['action']
    idx = action['index']
    require(action == journal[idx], 'Actual input receipt differs from original journal')
    for phase in ('before', 'after'):
        ref = step[phase]
        require(ref_name(ref) == f'action-{idx}-{phase}.png', 'Original input frame label differs')
        sealed(ref, binary=True)
    return {key: step[key] for key in ('action', 'before', 'after')}


def scoped_route(data, payload):
    """Match the direct seven-tile receipt to its exact settled world."""
    rows = data['route_terrain_and_occupants']
    tiles = {tuple(t[1:3]): t for t in payload['world_tiles']['tiles']}
    require([r['tile'] for r in rows] == [[3, 37], [5, 37], [2, 38], OAK, [6, 38], [3, 39], [5, 39]]
            and data['original_trance_units'] == scoped_design_units(payload) == []
            and data['gaian_city_queues'] == [q for q in payload['queues'] if q['owner'] == 1]
            and data['all_faction_slots'] == list(range(1, 8))
            and data['executable_sha256'] == CAMPAIGN_PROVENANCE['executable_sha256'],
            'Original direct Trance and local world readback differs')
    tile_fields = ('address_offset_bytes', 'x', 'y', 'climate', 'contour', 'region',
                   'visibility_mask', 'territory_owner_slot', 'occupant_slot', 'items', 'landmarks')
    for entry in rows:
        x, y = entry['tile']
        require([entry['native_terrain'][k] for k in tile_fields] == tiles[x, y]
                and all(entry[key] == [a for a in payload['native'][domain] if (a['x'], a['y']) == (x, y)]
                        for key, domain in (('actors', 'units'), ('cities', 'bases'))),
                'Original local tile or occupant readback differs')
    return {k: data[k] for k in ('selection', 'camera_words', 'route_terrain_and_occupants',
                                 'original_trance_units', 'gaian_city_queues')}


def project_events(audit, sealed, add, stages, worlds, actual_actions, links, before_frames):
    journal = {entry['index']: entry for entry in actual_actions}
    order = {}

    def add_event(checkpoint, frame, anchor):
        stage, payload = add(identifier(checkpoint), checkpoint, frame, compact=True)
        order[stage['id']] = anchor
        return stage, payload

    def add_frame(frame, anchor):
        identity = identifier(frame, '.png')
        if identity in stages:
            return stages[identity]
        stage, _ = add(identity, frame=frame, compact=True)
        order[identity] = anchor
        return stage

    def bind(stage, element, step):
        idx = step['action']['index']
        require(step['before'] == before_frames[idx], 'Original pre-click digest differs')
        if step['before']['sha256'] == stage['source']['frame_sha256']:
            links.append({'stage': stage['id'], 'element': element, 'index': idx, 'before_frame': step['before']})

    design = audit['design']
    require(list(map(int, design['actual_ui_steps'])) == list(range(5109, 5137)), 'Original 28-action Workshop sequence differs')
    inputs = {int(i): check_action_receipt(step, journal, sealed) for i, step in design['actual_ui_steps'].items()}
    require([(i, inputs[i]['action']['point']) for i in (5129, 5134, 5135)] ==
            [(5129, [295, 498]), (5134, [377, 126]), (5135, [562, 515])],
            'Original apply or queue points differ')
    workshop = [sealed(ref) for ref in design['measured_prior_and_draft_workshop']]
    pickers = [sealed(entry['source']) for entry in design['actual_picker']]
    check_design(design, workshop, pickers)
    workshop_samples = []
    for ref, observed, anchor in zip(design['measured_prior_and_draft_workshop'], workshop,
                                     (5111.5, 5118.5, 5123.5, 5128.5, 5129.5), strict=True):
        identity = identifier(ref, '.workshop.private.json')
        frame = {'name': frame_name(identity), 'sha256': observed['frame_sha256']}
        stage = add_frame(frame, anchor)
        require(stage['source']['checkpoint_sha256'] == observed['native_source_sha256'],
                'Original Workshop companion checkpoint differs')
        stage['source']['workshop_sha256'] = ref['sha256']
        stage['workshop'] = {k: observed[k] for k in ('native_window', 'native_card_bounds', 'measured_controls')}
        stage['paint'] = [row(key, key.replace('-', ' ').title(), control['painted_bounds'])
                          | {'measurement': 'painted-control', 'role': 'button'}
                          for key, control in (observed['measured_controls'] or {}).items() if control.get('painted_bounds')]
        workshop_samples.append({'stage': identity, 'draft': observed['draft'], 'registry_count': len(observed['designs'])})
    bind(stages[workshop_samples[-2]['stage']], 'apply', inputs[5129])
    require(inputs[5129]['after']['sha256'] == stages[workshop_samples[-1]['stage']]['source']['frame_sha256'],
            'Original Apply after frame differs')

    for quote, anchor in zip(design['quotes'], (5118.5, 5121, 5123.5, 5125.5, 5128.5), strict=True):
        stage = add_frame(quote['frame'], anchor)
        stage['paint'].append(paint('cost', quote['visible_quote']))
    for sample, anchor in zip(design['alternating_ability_price_paint'], (5116.5, 5121.5, 5126.5), strict=True):
        stage = add_frame(sample['original_frame'], anchor)
        stage['paint'].append(paint('ability-row', sample['painted_ability_row']))

    picker_samples = []
    for entry, observed, anchor in zip(design['actual_picker'], pickers, (5132.5, 5133.5, 5134.5), strict=True):
        stage = add_frame(entry['paint'], anchor)
        require((observed['frame_sha256'], observed['checkpoint_sha256']) ==
                (stage['source']['frame_sha256'], stage['source']['checkpoint_sha256']),
                'Original production picker source differs')
        stage['source']['native-picker_sha256'] = entry['source']['sha256']
        stage['paint'] = [row(k, observed['authored']['label'] if k.startswith('card') else k.upper(), bounds)
                          for k, bounds in observed['measured_controls'].items()]
        picker_samples.append({'stage': stage['id'], 'original_index': observed['authored_index'],
                               'original_selected_index': observed['selected_index'], 'original_option': observed['authored'],
                               'original_options': observed['native_options']})
    bind(stages[picker_samples[1]['stage']], 'card', inputs[5134])
    bind(stages[picker_samples[2]['stage']], 'ok', inputs[5135])

    resources = []
    for sample, anchor in zip(design['original_oak_city_resources'], (5109.5, 5135.5, 5176.5), strict=True):
        stage, payload = add_event(sample['native'], sample['frame'], anchor)
        stage['paint'] = [paint('mineral-label', sample['mineral_label']), paint('mineral-numbers', sample['mineral_numbers'])]
        stage['city_witness'] = {'base': native_city(payload['native'], 1, OAK)}
        queue = oak_queue(payload)
        treasury = energies(payload['all_faction_diplomacy'])['player:1']
        require(treasury == 0 and queue['minerals'] == 1 and not scoped_design_units(payload)
                and sample['mineral_numbers']['text'] == '003-001', 'Original Oak resource witness differs')
        resources.append({'stage': stage['id'], 'queue': queue, 'treasury': treasury, 'painted_mineral_balance': 2})
    require(resources[0]['queue'] == design['before_queue'] == resources[1]['queue'] | {'project': -69}
            and resources[1]['queue'] == design['applied_queue'] and resources[1]['queue']['project'] == 72
            and stages[resources[1]['stage']]['source']['frame_sha256'] == inputs[5135]['after']['sha256'],
            'Original queue confirmation readback differs')

    for entry, year, stock in zip(design['settled_build'], YEARS[1:], STOCKS, strict=True):
        stage = stages[f'MY{year}']
        payload = worlds[stage['world']]
        require(entry['year'] == year and entry['world']['sha256'] == stage['source']['checkpoint_sha256']
                and entry['native_oak'] == oak_queue(payload)
                and (entry['native_oak']['project'], entry['native_oak']['minerals']) == (72, stock)
                and entry['all_actor_count'] == len(payload['native']['units']) and not scoped_design_units(payload),
                'Original settled Trance queue or census differs')
    rollovers = []
    for event, year in zip(design['rollovers'], (3255, 3259), strict=True):
        pending = []
        for ref in event['pending']:
            stage = stages[identifier(ref)]
            payload = sealed(ref)
            queue = oak_queue(payload)
            require(ref['sha256'] == stage['source']['checkpoint_sha256'] and not scoped_design_units(payload)
                    and (queue['project'], queue['minerals']) == (72, 7), 'Original paused rollover differs')
            pending.append({'stage': stage['id'], 'queue': queue, 'source': ref, 'scoped_actor_count': 0})
        ref = event['independent_native_home_and_camera']
        direct = sealed(ref)
        stage = stages[f'MY{year}']
        raw = sealed(event['settled'])['state']
        require(event['year'] == year and len(pending) == 2 and direct['native_turn'] == year - 2100
                and direct['source_checkpoint_sha256'] == event['settled']['sha256'] == stage['source']['checkpoint_sha256']
                and direct['source_frame_sha256'] == stage['source']['frame_sha256']
                and oak_queue(raw)['minerals'] == 1, 'Original settled rollover source differs')
        stage['source']['trance-native_sha256'] = ref['sha256']
        rollovers.append({'year': year, 'pending': pending, 'settled_stage': stage['id'],
                          'direct_source': ref, 'native_scope': scoped_route(direct, raw)})

    science = audit['science']
    first, chooser, chosen = [
        add_event(native, frame, anchor) for native, frame, anchor in
        zip(science['native'], science['measured_frames'], (5146, 5147, 5147.5), strict=True)]
    award, award_native = first
    cards, chooser_native = chooser
    selected, selected_native = chosen
    require(science['prior']['sha256'] == stages['MY3251']['source']['checkpoint_sha256']
            and [e['visible_title']['text'] for e in science['offered']] == list(TITLES)
            and science['award_ok'] == [252, 649, 772, 669]
            and science['award_title']['text'] == 'PLANETARY ECONOMICS',
            'Original award or chooser paint differs')
    require([(e['native']['turn'], e['native']['modal']) for e in (award, cards, selected)] ==
            [(1152, 1), (1152, 1), (1152, 0)], 'Original award, chooser or selection native phase differs')
    check_science([p['native']['players'][0] for p in (award_native, chooser_native, selected_native)])
    require(61 not in worlds[stages['MY3251']['world']]['native']['players'][0]['owned_tech_ids'],
            'Original prior already owned the awarded technology')
    award['paint'] = [paint('award-title', science['award_title']), row('ok', 'OK', science['award_ok'])]
    for i, offer in enumerate(science['offered']):
        cards['paint'] += [row(f'card-{i}', offer['visible_title']['text'], offer['card']),
                            paint(f'card-title-{i}', offer['visible_title'])]
    ack = check_action_receipt(science['original_ack'], journal, sealed)
    choice = check_action_receipt(science['original_selection'], journal, sealed)
    require((ack['action']['index'], ack['action']['point'], choice['action']['index'], choice['action']['point']) ==
            (5146, [512, 658], 5147, [390, 244])
            and ack['after']['sha256'] == cards['source']['frame_sha256'],
            'Original award and choice action differs')
    bind(award, 'ok', ack)
    bind(cards, 'card-1', choice)

    hive = audit['original_hive_project']
    project_samples = []
    project_acks = [check_action_receipt(hive[key], journal, sealed)
                    for key in ('observed_authorize', 'observed_completion')]
    require((project_acks[0]['action']['index'], project_acks[0]['action']['point']) == (5153, [511, 432]),
            'Original project authorization acknowledgment differs')
    for index, entry in enumerate([*hive['actual_sequence'], {'source': hive['terminal_project_location']}]):
        ref = entry['source']
        observed = sealed(ref)
        checkpoint = {'name': observed['source_checkpoint'], 'sha256': observed['source_checkpoint_sha256']}
        frame = {'name': observed['source_frame'], 'sha256': observed['source_frame_sha256']}
        if index in (0, 2):
            stage, payload = add_event(checkpoint, frame, project_acks[index // 2]['action']['index'])
        else:
            stage = stages[f"MY{observed['native_turn'] + 2100}"]
            payload = worlds[stage['world']]
        native = payload['native']
        queue, = [q for q in observed['city_queues_and_names'] if q['tile'] == [1, 53] and q['owner'] == 2]
        site = native_city(native, 2, [1, 53])
        phase = (observed['native_turn'], observed['project_location_slot'], queue['project'], queue['minerals'])
        expected = PROJECT_PHASES[index] if index < 4 else (1161, 8, 131, 14418)
        require(phase == expected and (index == 4 or queue == entry['queue'] and phase[:2] ==
                                    (entry['native_turn'], entry['registry']))
                and observed['project_id'] == 83 and observed['original_catalogue_labels']['83'] == 'The Ascetic Virtues'
                and observed['source_original_session_sha256'] == SESSION_SHA
                and (checkpoint['sha256'], frame['sha256']) ==
                    (stage['source']['checkpoint_sha256'], stage['source']['frame_sha256'])
                and any(q == {k: queue[k] for k in q} for q in payload['queues'] if q['tile'] == [1, 53])
                and site['runtime_id'] == 8,
                'Original Ascetic Virtues phase source or city differs')
        stage['source']['ascetic-virtues_sha256'] = ref['sha256']
        stage['named_project_readback'] = {'original_catalogue_id': 83, 'original_catalogue_label': 'The Ascetic Virtues',
                                           'installed_at': {'name': queue['city_name'], 'state': site} if phase[1] == 8 else None,
                                           'all_queued_sites': [c for c in native['bases'] if c['project_id'] == -83]}
        project_samples.append({'stage': stage['id'], 'source': ref, 'native_turn': phase[0],
                                'registry': phase[1], 'queue': queue})
    completion = stages[project_samples[2]['stage']]
    require(hive['completion_ok'] == [182, 488, 840, 508]
            and (project_acks[1]['action']['index'], project_acks[1]['action']['point']) == (5162, [511, 498]),
            'Original project completion control differs')
    completion['paint'] = [paint('completed-title', hive['completed_title']), row('ok', 'OK', hive['completion_ok'])]
    bind(completion, 'ok', project_acks[1])

    save_click = check_action_receipt(audit['actual_save_confirm'], journal, sealed)
    require(save_click['action']['index'] == 5221 and save_click['action']['point'] == [437, 512],
            'Original save confirmation input differs')
    return {'workshop': {'inputs': list(inputs.values()), 'draft_samples': workshop_samples, 'quotes': design['quotes'],
                          'picker_samples': picker_samples, 'resources': resources, 'new_design': DESIGN,
                          'settled_build': design['settled_build'], 'rollovers': rollovers},
            'research': {'award_stage': award['id'], 'chooser_stage': cards['id'], 'chosen_stage': selected['id'],
                         'ack': ack, 'choice': choice, 'chosen_target': 25},
            'ascetic_virtues': {'stages': project_samples, 'acknowledgments': project_acks},
            'save_confirmation_input': save_click}, order


def check_science(players):
    require([(p['research_target'], p['research_accumulated']) for p in players] ==
            [(-1, 289), (-1, 289), (25, 0)] and all(p['id'] == 1 and 61 in p['owned_tech_ids'] for p in players),
            'Original Planetary Economics award or Quantum selection differs')


def validate(doc):
    require(doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign' and doc['coordinates'] == COORDINATES
            and doc['provenance'] == CAMPAIGN_PROVENANCE | {'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA},
            'Original T1160 scope differs')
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
            require(SHA256.fullmatch(stage['world_sha256'])
                    and (census['native_turn'], census['modal'], census['base_count'], census['unit_count']) ==
                        tuple(stage['native'][k] for k in ('turn', 'modal', 'base_count', 'unit_count'))
                    and all(set(census['owner_counts'][domain]) == {str(i) for i in range(8)}
                            for domain in ('bases', 'units'))
                    and all(sum(census['owner_counts'][domain].values()) == census[count]
                            for domain, count in (('bases', 'base_count'), ('units', 'unit_count'))),
                    'Original compact world differs')

    previous_players = None
    for year, count in zip(YEARS, CENSUS, strict=True):
        stage = stages[f'MY{year}']
        world = worlds[stage['world']]
        native = world['native']
        require(stage['year'] == year and stage['native'] ==
                {'turn': year - 2100, 'modal': 0, 'base_count': 37, 'unit_count': count}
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
            and audit['journal_overlap'] == {'rows': 111, 'previous_confirm_ordinal': 5108},
            'Original journal or controller receipt differs')
    previous_head = audit['prior_save_proof_journal_head']
    require([(r['index'], r['action']) for r in previous_head] ==
            [(5107, 'decision-required'), (5108, 'click')]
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

    design = audit['workshop']
    require(design['new_design'] == DESIGN
            and [entry['action']['index'] for entry in design['inputs']] == list(range(5109, 5137))
            and [entry['registry_count'] for entry in design['draft_samples']] == [183, 183, 183, 183, 184]
            and [e['painted_cost'] for e in design['quotes']] == [24, 32, 24, 8, 8],
            'Original Workshop route differs')
    expected_links = {(5129, 'apply'), (5134, 'card'), (5135, 'ok'),
                      (5146, 'ok'), (5147, 'card-1'), (5162, 'ok')}
    require(expected_links <= {(link['index'], link['element']) for link in doc['input_control_links']},
            'Original verified Workshop, research, or project control linkage differs')
    for entry in design['inputs']:
        idx = entry['action']['index']
        require(normalize_action(entry['action']) == physical[idx] and entry['before'] == frames[idx]
                and entry['after']['name'] == f'action-{idx}-after.png' and SHA256.fullmatch(entry['after']['sha256']),
                'Original Workshop before/after source differs')
    require([e['year'] for e in design['rollovers']] == [3255, 3259]
            and all(len(e['pending']) == 2 and len(e['native_scope']['route_terrain_and_occupants']) == 7
                    and e['native_scope']['original_trance_units'] == [] for e in design['rollovers']),
            'Original rollover witness inventory differs')
    for year, stock, sample in zip(YEARS[1:], STOCKS, design['settled_build'], strict=True):
        stage = stages[f'MY{year}']
        world = worlds[stage['world']]
        require(sample['year'] == year and sample['world']['sha256'] == stage['source']['checkpoint_sha256']
                and sample['native_oak'] == oak_queue(world)
                and (sample['native_oak']['project'], sample['native_oak']['minerals']) == (72, stock)
                and sample['scoped_actor_count'] == len(scoped_design_units(world)) == 0,
                'Original settled design and queue observation differs')
    research = audit['research']
    first_research = worlds[stages['MY3252']['world']]['native']['players'][0]
    require((first_research['research_target'], first_research['research_accumulated']) == (25, 0)
            and 61 in first_research['owned_tech_ids']
            and [p['label'] for p in stages[research['chooser_stage']]['paint'] if p['id'].startswith('card-title-')] ==
                list(TITLES), 'Original first settled Quantum or chooser differs')
    project = audit['ascetic_virtues']['stages']
    require([(r['native_turn'], r['registry'], r['queue']['project'], r['queue']['minerals']) for r in project] ==
            [*PROJECT_PHASES, (1161, 8, 131, 14418)]
            and all(r['queue']['tile'] == [1, 53] and r['queue']['owner'] == 2 and r['queue']['base_slot'] == 8
                    for r in project), 'Original Ascetic Virtues route differs')
    final = stages[FINAL]
    world = worlds[final['world']]
    market = stages['MY3261']['market_witness']
    require(stages[START]['world'] == stages['MY3251']['world'] and final['world'] == stages['MY3261']['world']
            and final['source']['terminal_source_sha256'] == TERMINAL_SHA
            and stages['MY3261']['source']['checkpoint_sha256'] == FINAL_SETTLED_SHA
            and owner_counts(world['native'], 'units') == {str(i): {1: 13, 2: 2035}.get(i, 0) for i in range(8)}
            and (world['native']['players'][0]['research_target'], world['native']['players'][0]['research_accumulated']) ==
                (25, 99)
            and market['faction_energy']['player:2'] == 356890
            and market['faction_market_native_fields']['player:2'] == {'deadline_turn': 1180, 'stake': 1701}
            and len([s for s in route if 'market_witness' in s]) == 21,
            'Original terminal native or financial state differs')
    require([stages[key]['market_witness']['faction_market_native_fields']['player:2']['stake']
             for key in MARKETS] == [1112] + [1701] * 9, 'Original Market stake observations differ')
    require([(year, faction, tech) for year in YEARS[1:]
             for faction, change in stages[f'MY{year}']['research_changes'].items()
             for tech in change['acquired']] == [(3252, '1', 61)],
            'Original acquired technology scope differs')
    save = audit['save_game']
    require(doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) | {'receipt_sha256': digest}
                                    for values, digest in zip(SAVE_VALUES, SAVE_HASHES, strict=True)]
            and (save['confirmed_ordinal'], save['preexisting_byte_exact_count'], save['scheduled_primary_entries']) ==
                (5221, 120, 117)
            and save['confirmation_before_frame'] == frames[5221] == audit['save_confirmation_input']['before']
            and audit['owner_reported_cumulative'] == CUMULATIVE,
            'Original Save Game or reported cumulative figures differ')
    reject_glyph_matrices(doc)


if __name__ == '__main__':
    main()
