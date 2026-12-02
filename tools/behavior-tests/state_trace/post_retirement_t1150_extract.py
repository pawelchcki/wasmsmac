"""Project and validate the owner-sealed original Crossfire T1140–T1150 continuation."""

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

MANIFEST_SHA = '406ac632054519f46ac2526ea640df175ad640f2600e88d449d6dd13c2d84739'
OWNER_TAR_SHA = 'c858dfe07ab43ebe8fd8017c67f48f87402d164c3b2478840f3b8032a3b1d7ee'
FOLLOW_ON_SHA = '4f307aa6102e84da2e7edbace86ac904002a245c92969a67fc76d92e88c96e4d'
MARKET_AUDIT = 'campaign-my3251-hive-market-original-t1150-audit.private.json'
MARKET_AUDIT_SHA = 'b2ed7b9420cc63cb3f538b9503313fec1778aebb89764c9da9e6be4b19146f74'
TRANSPORT_SHA = '08ef71a4f270857349232fae13dc8b804ad1007590173aa82e76a664dea1239f'
PRIOR_SHA = 'da46865ac038c2ddd8c48083aeabac49dab28267433467bef8bd3a485f1e7b0b'
SAVE_BEFORE = 'campaign-my3251-original-four-digit-save-before.private.json'
SAVE_BEFORE_SHA = '0ae15fcb22f6538275c7fd9df6e7f6dfcbda3211ae85d20d3bdb4cf6a02bf031'
SAVE_NAMED = 'campaign-my3251-original-four-digit-save-named.private.json'
SAVE_NAMED_SHA = '76858822fb1f16022e2f81844d5cdc6192ee7868956032600c4dc231e6cf9ac5'
SAVE_HANDOFF = 'campaign-my3241-original-t1150-save-handoff.private.json'
SAVE_HANDOFF_SHA = '57f2a92d4c0f24f0a6c92920f6b969ab64d0abba79e5c493c31bc862f236e188'
AUDIT = 'campaign-my3251-original-second-solar-perihelion-and-census-t1150-audit.private.json'
AUDIT_SHA = '3f1ffdec92a79ccc0a1767347b1cf1c5beba3cbcf87f465f20c8f7630aa116b4'
TRANSPORT = 'campaign-my3251-original-action-and-transport-t1150.private.json'
PROOF = 'post-retirement-follow-on-1150.private.json'
FINAL_SETTLED_SHA = '84dcd8e174bf93af16b940af9f0b761818f3813cbe3e01e2eee9bf1d1815f610'
TERMINAL_SHA = '3b93bbcd6e592f7140ee3af57cbd79571496eb5a0432b3f79924f164cc7d5f4a'

PRIOR_PATH = Path(__file__).with_name('post-retirement-campaign-observations') / 'citizen-gaian-my3241.json'
START = 'campaign-my3241-t1140-verified-map'
FINAL = 'campaign-my3251-t1150-verified-map'
YEARS = tuple(range(3241, 3252))
MARKETS = tuple(f'campaign-my{year}-hive-market-initiative-notice-t1150' for year in YEARS[1:])
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left',
               'viewport_size': CAMPAIGN_PROVENANCE['viewport']}
OK = [182, 422, 840, 442]
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
SAVE_VALUES = (
    (1140, 1141, 3241, 333600, '3a0735d09de48ba41cbe0dd94d7e7eab85855577e5930b964f66ba55a0f74538'),
    (1150, 1151, 3251, 333600, '1b4b0d60a537ddf5f91ab88117d97b85617afbeedf06d881902c3dd8e63e6326'),
)
SAVE_HASHES = ('39f9cab60cc639a88067aa95b8745f22728b46803aa1d7b77a13c5060e11c0ab',
               'f8fe0dfe6f8c941d84bc94f3501cf84824151bcdfcaa93f3f83f9a718237eb94')
SAVE_CONFIRMATION_FRAMES = (
    '4832f76ba38f1eeb6492715c0305ff41a3d50be48b5ab7270b2623bdc0c00337',
    '0701513cd42481034473baa78cbc1a4130a51dae40504cacec74fc0958023338',
)
# The exact RGB regions match on both authenticated original frames.
SAVE_CONFIRMATION_REGIONS = {
    'ok': 'd8ef9b1b39e62bd820bb0785e39a46b4b518dffbf01f44f14818c4f3d7234449',
    'ok-label': 'c2638b98d238fc1afe261e55d86b238c61b92f1b0e5846ccba08a17cad0b3248',
    'cancel': '7cc3a2b96b75a21b3ca6c580594c3a2726ea79cb8c0899233a8b8a39d98520f0',
    'cancel-label': '46d9b30dd0cbb4bc743a358b1bbb05a6dc64499fdb0a67de9c8c1da29dad5ade',
    'filename-ink': '7975d78e2c387743544130237b27a1547d9803613f50569990d9e584a45ff01f',
}
HISTORICAL_HERCULES_FRAMES = (
    '49ff549916c99cf6d99a9925d9fc6fdec31f577037b8a18562c5d17bfad8d064',
    '47d77f9f7422fc5bccaa3fcabc9d25412d58f04d2a2848cc12a03f7c748260dc',
)
CUMULATIVE = {'settled_worlds': 1151, 'scheduled_saves': 116, 'acquisitions': 287, 'queue_changes': 7214,
              'roster_changes': 1027, 'all_seven_progress': 4594}


def journal_rows(rows):
    fields = {'click': ('screen', 'native_year', 'point'), 'turn-complete': ('year', 'point'),
              'settled': ('year', 'completed'), 'decision-required': ('detail',)}
    result = [{'index': e['index'], 'action': e['action'], **{k: e[k] for k in fields[e['action']]}} for e in rows]
    require([e['index'] for e in result] == list(range(4853, 5109))
            and Counter(e['action'] for e in result) ==
                {'click': 131, 'turn-complete': 10, 'decision-required': 105, 'settled': 10},
            'Original journal inventory differs')
    physical = [normalize_action(e) for e in result if e['action'] in ('click', 'turn-complete')]
    require([e['native_year'] for e in physical if e['action'] == 'turn-complete'] == list(YEARS[:-1])
            and physical[-1] == {'index': 5108, 'action': 'click', 'point': [437, 512], 'native_year': 3251}
            and [(e['year'], e['completed']) for e in result if e['action'] == 'settled']
                == [(y, y - 2101) for y in YEARS[1:]]
            and all(0 <= e['point'][0] < COORDINATES['viewport_size'][0]
                    and 0 <= e['point'][1] < COORDINATES['viewport_size'][1] for e in physical),
            'Original physical action or settled calendar differs')
    return result, physical


def transport_rows(entries):
    require(len(entries) == 141, 'Original controller receipt inventory differs')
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
    require(sha256(raw).hexdigest() == PRIOR_SHA, 'Frozen T1140 archive differs')
    doc = json.loads(raw)
    old, = [s for s in doc['route'] if s['id'] == START]
    named, = [s for s in doc['route'] if s['id'] == 'save-1140-named']
    require(old['world'] == start['world'] and old['source']['checkpoint_sha256'] == start['source']['checkpoint_sha256']
            and old['source']['frame_sha256'] == start['source']['frame_sha256']
            and receipt['actual_original_confirm_action_index'] == 4852
            and doc['audit']['save_game']['receipt_sha256'] == SAVE_HASHES[0]
            and doc['audit']['save_game']['confirmed_ordinal'] == 4852
            and doc['original_inputs'][-1] == {'index': 4852, 'action': 'click', 'point': [437, 512], 'native_year': 3241}
            and named['source']['save_named_proof_sha256'] == receipt['original_named_proof']['sha256']
            and [p['bounds'] for p in named['paint'] if p['id'] == 'ok'] == [[364, 502, 510, 522]],
            'Original T1140 overlap or save evidence differs')
    return {'archive_sha256': PRIOR_SHA, 'start_stage': START, 'previous_named_stage': named['id'],
            'previous_named_frame_sha256': named['source']['frame_sha256'], 'previous_receipt_sha256': SAVE_HASHES[0],
            'previous_confirm_ordinal': 4852,
            'previous_confirm_point': [437, 512], 'previous_named_ok_bounds': [364, 502, 510, 522],
            'previous_confirm_before_frame': doc['audit']['save_game']['confirmation_layout']['before_frame']}


def check_journal_overlap(proof_actions, actual_actions, ordinary_turns):
    require(len(proof_actions) == len(actual_actions) == 256
            and [(e['index'], e['action']) for e in proof_actions[:2]] ==
                [(4851, 'decision-required'), (4852, 'click')]
            and proof_actions[1]['point'] == [437, 512]
            and proof_actions[2:] == actual_actions[:-2] and ordinary_turns == 10
            and [(e['index'], e['action']) for e in actual_actions[-2:]] ==
                [(5107, 'decision-required'), (5108, 'click')], 'Original journal seam or exact overlap differs')
    return journal_rows(actual_actions)


def save_confirmation_layout(named_stage, named_frame, before_frame):
    require((named_frame['sha256'], before_frame['sha256']) == SAVE_CONFIRMATION_FRAMES,
            'Original measured confirmation frames differ')
    elements = {element['id']: element for element in named_stage['paint']}
    paint = []
    for key, digest in SAVE_CONFIRMATION_REGIONS.items():
        button = key in ('ok', 'cancel')
        element = elements[key]
        paint.append({**element, 'role': 'button' if button else 'text',
                      'measurement': 'painted-control' if button else 'glyph-pixels', 'region_rgb_sha256': digest})
    return {'before_frame': before_frame, 'named_frame': named_frame, 'paint': paint}


def project_save(receipt, stages, add, sealed, item, actions, item_clicks):
    named = sealed(receipt['original_named_proof'])
    before = sealed(receipt['original_before_inventory'])
    current, _ = add('save-1150-named', named['original_source_world'], named['frame'])
    confirmed, _ = add('save-1150-confirmed', receipt['original_confirmed_world'])
    glyph = named['rendered_filename']
    require((receipt['original_named_proof']['name'], receipt['original_named_proof']['sha256']) == (SAVE_NAMED, SAVE_NAMED_SHA)
            and (receipt['original_before_inventory']['name'], receipt['original_before_inventory']['sha256'])
                == (SAVE_BEFORE, SAVE_BEFORE_SHA)
            and receipt['actual_original_confirm_action_index'] == 5108
            and receipt['original_rendered_exact_filename'] == named['name'] == glyph['text'] == 'TRACE1150.SAV'
            and named['viewport_controls'] == receipt['viewport_controls']
            and named['field_bounds'] == receipt['filename_field_bounds'] == [362, 476, 662, 496]
            and glyph['bounds'] == receipt['painted_filename_ink_bounds'] == [366, 482, 459, 491]
            and named['name_available_in_both_dirs'] is True and before['directory_collision_absent'] is True
            and confirmed['world'] == stages[FINAL]['world']
            and receipt['original_settled_checkpoint']['sha256'] == stages['MY3251']['source']['checkpoint_sha256'] == FINAL_SETTLED_SHA,
            'Original four-digit named Save Game differs')
    current['paint'] = named['viewport_controls'] + [
        row('filename-field', 'Save filename field', named['field_bounds']),
        row('filename-ink', glyph['text'], glyph['bounds']) | {'measurement': glyph['measurement']}]
    if glyph.get('observed_separate_caret') is not None:
        current['paint'].append(row('filename-caret', 'Filename caret', glyph['observed_separate_caret']))
    current['source']['save_named_proof_sha256'] = receipt['original_named_proof']['sha256']
    click = 'action-5108-before.png'
    require(item_clicks['name'] == click, 'Original save click frame name differs')
    current['source']['confirm_before_frame_sha256'] = item_clicks['sha256']
    item(click, current['source']['confirm_before_frame_sha256'], binary=True)
    handoff = item(SAVE_HANDOFF, SAVE_HANDOFF_SHA)
    require((handoff['native_turn'], handoff['completed'], handoff['exact_primary_world_sha256'],
             handoff['same_original_executable_sha256']) == (1141, 1140, stages['MY3241']['source']['checkpoint_sha256'],
                                                           CAMPAIGN_PROVENANCE['executable_sha256']),
            'Original controller save handoff differs')
    # The named rectangle belongs to the named frame. Keep the separately sourced click visible without inventing image equality.
    require(actions[5108]['point'] == [437, 512]
            and [p['bounds'] for p in current['paint'] if p['id'] == 'ok'] == [[364, 502, 510, 522]],
            'Original save paint or click differs')
    inventory = before['original_preexisting_saves']
    prior_inventory = item('campaign-my3241-original-four-digit-save-before.private.json',
                           'd1cfc30c2267566da2b55138a70240d9bb0dd674b24efedcff8f7ab8ab5dbae9')['original_preexisting_saves']
    require(set(inventory) - set(prior_inventory) == {'TRACE1140.SAV'}
            and all(inventory.get(name) == ref for name, ref in prior_inventory.items()),
            'Original retained top-level save inventory differs')
    scheduled = {'TRACE.SAV', *(f'TRACE{turn:03}.SAV' for turn in range(10, 1150, 10))}
    require(len(inventory) == before['original_preexisting_count'] == 119
            and receipt['number_of_preexisting_native_saves'] == 119 and receipt['all_preexisting_native_saves_byte_exact'] is True
            and scheduled <= inventory.keys() and set(inventory) - scheduled == {'BR636.SAV', 'BR641.SAV', 'BR644.SAV', 'OAK010.SAV'},
            'Original complete save cadence differs')
    foreign = inventory['OAK010.SAV']
    require(foreign == {'bytes': 296696, 'sha256': 'a4b993106496d65bb477295844569eaaf6024ab55bd988cef2d4788fc986c859'},
            'Original unchanged external member differs')
    return {'receipt_sha256': SAVE_HASHES[1], 'confirmation_before_frame': item_clicks,
            'confirmation_layout': save_confirmation_layout(current, named['frame'], item_clicks),
            'named_stage': current['id'], 'confirmed_stage': confirmed['id'],
            'excluded_foreign_inventory_member': {'name': 'OAK010.SAV', **foreign},
            'confirmed_ordinal': 5108, 'before_frame_name': click, 'preexisting_byte_exact_count': 119,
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
    require(args.expected_sha256 is None or digest == args.expected_sha256, 'Projected T1150 digest differs')
    with args.out.open('xb') as stream:
        stream.write(blob)
    print(digest)


def project(root, prior_archive=PRIOR_PATH):
    mode = root.lstat()
    require(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.geteuid() and not mode.st_mode & 0o077,
            'Expected an owner-only original seal')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']
    require(len(files) == 828 and all(Path(name).name == name and name not in ('.', '..')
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
                 (int(identity[2:]) if identity.startswith('MY') else (3241 if identity == START else 3251)),
                 'paint': [], **reference}
        if compact:
            stage['census'] = census
            stage['world_sha256'] = reference['world']
            stage.pop('world')
        stages[identity] = stage
        return stage, payload

    research_name = 'research-observed-my3241-my3251.private.json'
    research = item(research_name)
    require((research['first_year'], research['last_year'], research['executable_sha256']) ==
            (3241, 3251, CAMPAIGN_PROVENANCE['executable_sha256']), 'Original research window differs')
    for year, fact, census, point in zip(YEARS, proof['all_worlds'], audit['census'], research['points'], strict=True):
        stage, payload = add(f'MY{year}', fact['native_world'], fact['map_frame'], wrapped=True)
        require(fact['calendar'] == {'year': year, 'native_turn': year - 2100, 'completed_turns': year - 2101}
                and census['year'] == year and census['source']['sha256'] == stage['source']['checkpoint_sha256']
                and census['all_faction_actor_counts'] == owner_counts(payload['native'], 'units')
                and census['all_seven_research'] == payload['native']['players'], 'Original settled census differs')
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

    def input_ref(activation):
        idx = activation['index']
        require(actions[idx]['point'] == activation['point'] and before_by_index[idx] == activation['actual_paint'],
                'Original input point or pre-click frame differs')
        sealed(activation['actual_paint'], binary=True)
        return {'index': idx, 'before_frame': activation['actual_paint']}

    def bind(stage, element, activation):
        ref = input_ref(activation)
        stage['original_input_index'] = ref['index']
        if ref['before_frame']['sha256'] == stage['source']['frame_sha256']:
            links.append({'stage': stage['id'], 'element': element, **ref})
        return ref

    events = project_events(audit, sealed, add, stages, worlds, actions, bind, input_ref)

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
        if turn == 1140:
            seam = prior_seam(prior_archive, start, receipt)
        else:
            save = project_save(receipt, stages, add, sealed, item, actions, before_by_index[5108])
    require(audit['current_save']['sha256'] == SAVE_HASHES[1], 'Original audit save differs')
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
            identity = f'campaign-my{year}-capital-riot-proceed-{suffix}-t1150'
            if identity + '.private.json' not in files:
                continue
            stage, _ = add(identity, compact=True)
            observed, = [a for a in physical if a['point'] == point and a['native_year'] == year
                         and before_by_index.get(a['index'], {}).get('sha256') == stage['source']['frame_sha256']]
            stage['original_input_index'] = observed['index']
            riots.append(identity)

    enter = {identity: stage['original_input_index'] for identity, stage in stages.items()
             if 'original_input_index' in stage}
    enter.update({report['stage']: report['opening_indices'][-1] for report in events['satellite_surveys']})
    settle = {f"MY{e['year']}": e['index'] for e in journal if e['action'] == 'settled'}
    middle = sorted(enter.keys() | settle.keys(), key=lambda key: enter.get(key, settle.get(key)))
    order = [START, 'MY3241', *middle, FINAL, save['named_stage'], save['confirmed_stage']]
    require(len(order) == len(stages) and set(order) == stages.keys(), 'Original route coverage differs')
    doc = {'version': 1, 'mode': 'one consecutive original campaign', 'coordinates': COORDINATES,
           'provenance': CAMPAIGN_PROVENANCE | {'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA},
           'route': [stages[key] for key in order], 'worlds': worlds, 'original_inputs': physical,
           'original_journal': journal, 'input_control_links': sorted(links, key=lambda x: x['index']),
           'save_receipts': saves, 'audit': {'seam': seam, 'save_game': save, **events, 'riots': riots,
               'market_source_sha256': MARKET_AUDIT_SHA, 'transport': transport,
               'transport_source_sha256': TRANSPORT_SHA, 'click_frames': click_frames,
               'journal_overlap': {'rows': len(actual_actions) - 2, 'previous_confirm_ordinal': 4852},
               'prior_save_proof_journal_head': proof['original_actions'][:2],
               'owner_reported_tar_sha256': OWNER_TAR_SHA,
               'events_source_sha256': AUDIT_SHA, 'owner_reported_cumulative': CUMULATIVE}}
    validate(doc)
    return doc


ORBITAL_TOTALS = {3244: 22, 3245: 35, 3246: 23, 3247: 2}
SURVEYS = [
    ['44', '44', '0', '0/0', '35'],
    ['44', '44', '22', '0/0', '35'],
    ['44', '44', '42', '15/15', '35'],
    ['44', '44', '43', '37/37', '35'],
]
UNITS = [2048, 2048, 2048, 2048, 2048, 2044, 2048, 2048, 2043, 2048, 2048]


def notice(stage, entry):
    require(entry['bounds'] == OK, 'Original acknowledgment geometry differs')
    stage['paint'] = [paint(f'headline-{i}', p) for i, p in enumerate(entry['glyphs'])] + [row('ok', 'OK', OK)]


def survey_paint(data, expected):
    require(data['size'] == COORDINATES['viewport_size'] and data['summary_selected'] is True
            and [r['owner'] for r in data['rows']] == list(range(1, 8))
            and all(len(r['counters']) == 5 for r in data['rows']),
            'Original Satellite Survey cells differ')
    raw_hive = [cell['ocr'] for cell in data['rows'][1]['counters']]
    require(raw_hive[:3] == expected[:3] and raw_hive[4] == expected[4]
            and raw_hive[3] in {'0/0': ('OO',), '15/15': ('15/15',), '37/37': ('37137',)}[expected[3]],
            'Original defense glyph differs from its audited readback')
    controls = [row(p['id'], p['id'].replace('-', ' ').upper(), p['bounds'])
                | {'role': 'button', 'measurement': 'painted-control'} for p in data['controls']]
    lines = [row(f'rule-{i}', p['label'], p['bounds']) | {'role': 'text', 'measurement': 'glyph-pixels'}
             for i, p in enumerate(data['visible_rule_lines'])]
    cells = [row(f"counter-{r['owner']}-{i}", f"{r['label']} {p['column']} {p['ocr']}", p['bounds'])
             | {'owner_slot': r['owner'], 'column': p['column'], 'original_ocr': p['ocr'], 'ink_rgb': p['ink_rgb'],
                'role': 'report-value', 'measurement': 'glyph-pixels'}
             for r in data['rows'] for i, p in enumerate(r['counters'])]
    return controls + lines + cells


def orbital_paint(entry, data, stage):
    require((entry['project'], entry['independent_direct_builder_binding']) in ((-67, None), (-68, None))
            and data['original_pending_input_index'] + 1 == entry['ack']['index']
            and data['original_pending_native_turn'] == entry['year'] - 2100 == stage['native']['turn'] + 1
            and data['original_captured_native_world'] == ref_name(entry['typed_original_world'])
            and data['original_captured_native_world_sha256'] == stage['source']['checkpoint_sha256']
            and data['original_current_frame_sha256'] == data['typed_frame_sha256'] ==
                stage['source']['frame_sha256'] == entry['ack']['actual_paint']['sha256']
            and data['typed_and_pending_whole_frame_match'] is True
            and data['available_ocr_label'] == entry['readable_builder_label']
            and data['original_ok_control'] == OK and data['original_input_point'] == entry['ack']['point'] == [511, 432],
            'Original orbital notice measurement or activation differs')
    return [row('reported-build', data['available_ocr_label'], data['bounds'])
            | {'role': 'text', 'measurement': 'glyph-pixels'}, row('ok', 'OK', OK)]


def project_events(audit, sealed, add, stages, worlds, actions, bind, input_ref):
    storm = audit['storm_notice']
    stage, payload = add(storm['native']['name'].removesuffix('.private.json'),
                         storm['native'], storm['original_frame'], compact=True)
    storm_id = stage['id']
    notice(stage, storm)
    require(stage['native']['turn'] == 1143 and stage['native']['modal'] == 1
            and storm['activation']['index'] == 4864, 'Original storm phase differs')
    storm_input = bind(stage, 'ok', storm['activation'])
    intake = sealed(audit['paused_native_intakes'])
    require((intake['native_turn'], intake['checkpoint_sha256'], intake['frame_sha256']) ==
            (1143, stage['source']['checkpoint_sha256'], stage['source']['frame_sha256'])
            and intake['native_treasuries'] == energies(payload['all_faction_diplomacy']), 'Original paused storm intake source differs')
    require([(r['tile'], list(r['intake'].values())) for r in intake['city_stored_intakes'] if r['owner'] == 1] ==
            [([0, 38], [40, 2, 3]), ([4, 38], [33, 2, 2])], 'Original paused Gaian intake differs')
    stage['source']['dust-cloud_sha256'] = audit['paused_native_intakes']['sha256']
    stage['intake_witness'] = {k: intake[k] for k in ('stored_dust_cloud_word', 'native_treasuries', 'city_stored_intakes')}
    ordinary = []
    for entry, year in zip(audit['ordinary_intakes'], range(3242, 3247), strict=True):
        current = stages[f'MY{year}']
        data = sealed(entry['source'])
        cities = data['original_gaian_cities']
        require(entry['year'] == year and data['native_turn'] == year - 2100
                and data['checkpoint_sha256'] == entry['native_world']['sha256'] == current['source']['checkpoint_sha256']
                and data['frame_sha256'] == entry['original_map']['sha256'] == current['source']['frame_sha256']
                and [c['stored_intakes'] for c in cities] == entry['intake_nutrients_minerals_energy']
                and all(c['native_city'] == native_city(worlds[current['world']]['native'], 1, c['tile']) for c in cities),
                'Original settled storm intake differs')
        ordinary.append(entry | {'city_names': [c['city_name'] for c in cities],
                                 'city_tiles': [c['tile'] for c in cities],
                                 'intake_nutrient_mineral_energy': entry['intake_nutrients_minerals_energy']})
        current['source']['oak-haze-native_sha256'] = entry['source']['sha256']
        current['intake_witness'] = {'stored_dust_cloud_word': data['global_stored_dust_word'],
                                     'city_stored_intakes': [
                                         {'owner': 1, 'slot': c['native_city']['runtime_id'], 'tile': c['tile'],
                                          'intake': dict(zip(('nutrients', 'minerals', 'energy'), c['stored_intakes'], strict=True))}
                                         for c in cities]}

    reports = []
    for entry, year, expected in zip(audit['original_satellite_surveys'], range(3243, 3247), SURVEYS, strict=True):
        data = sealed(entry['original_painted_counters'])
        identity = entry['source_world']['name'].removesuffix('.private.json')
        frame = {'name': data['frame'], 'sha256': data['frame_sha256']}
        current, _ = add(identity, entry['source_world'], frame, compact=True)
        sealed(entry['returned_world'])
        require(entry['year'] == year == current['year'] and current['native']['modal'] == 1
                and data['checkpoint'] == entry['source_world']['name']
                and data['checkpoint_sha256'] == current['source']['checkpoint_sha256']
                and frame['sha256'] == entry['close']['actual_paint']['sha256']
                and entry['hive'] == expected, 'Original Survey source differs')
        require(all(normalize_action(e) == actions[e['index']] for e in entry['original_open_actions']),
                'Original Survey opening journal differs')
        current['paint'] = survey_paint(data, expected)
        current['source']['satellite-survey_sha256'] = entry['original_painted_counters']['sha256']
        close = bind(current, 'close', entry['close'])
        reports.append({'stage': identity, 'year': year, 'hive_painted_order': expected,
                        'opening_indices': [e['index'] for e in entry['original_open_actions']],
                        'close': close, 'map_return': entry['returned_world']})

    orbital = []
    for entry in audit['original_orbital_notices']:
        data = sealed(entry['chosen_paint'])
        identity = entry['typed_original_world']['name'].removesuffix('.private.json')
        current, _ = add(identity, entry['typed_original_world'],
                         {'name': frame_name(identity), 'sha256': data['typed_frame_sha256']}, compact=True)
        sealed({'name': data['original_current_frame'], 'sha256': data['original_current_frame_sha256']}, binary=True)
        measured = orbital_paint(entry, data, current)
        for control in measured:
            if control['id'] == 'ok':
                control.update(role='button', measurement='painted-control')
        orbital.append({'id': identity, 'source': current['source'], 'year': entry['year'],
                        'native': current['native'], 'census': current['census'], 'world_sha256': current['world_sha256'],
                        'project': entry['project'], 'paint': measured, 'measured_control': entry['chosen_paint'],
                        'measured_pending_journal_index': data['original_pending_input_index'],
                        'input': input_ref(entry['ack']), 'independent_named_city_binding': None})
        del stages[identity]

    historical, recent = audit['original_Hercules_perihelion']
    sealed(historical['original_frame'], binary=True)
    earlier = stage_census(sealed(historical['native']))
    sealed(historical['activation']['actual_paint'], binary=True)
    identity = recent['native']['name'].removesuffix('.private.json')
    current, _ = add(identity, recent['native'], recent['original_frame'], compact=True)
    notice(current, recent)
    recent_input = bind(current, 'ok', recent['activation'])
    require((earlier['native_turn'], earlier['modal'], current['native']['turn'], current['native']['modal']) ==
            (1130, 1, 1150, 1) and audit['observed_elapsed_years'] == 20
            and historical['activation']['index'] == 4753 and recent['activation']['index'] == 5095,
            'Original Hercules phase or elapsed years differ')
    historical_observation = {k: historical[k] for k in ('bounds', 'glyphs', 'original_frame', 'native', 'activation')}
    require((historical['original_frame']['sha256'], historical['activation']['actual_paint']['sha256'])
            == HISTORICAL_HERCULES_FRAMES, 'Original measured Hercules approach frames differ')
    historical_observation['activation_frame_matches_measured_regions'] = True
    return {'storm': {'stage': storm_id, 'paused_native_city_read': audit['paused_native_intakes'],
                      'paused_gaian_intakes': [r for r in intake['city_stored_intakes'] if r['owner'] == 1],
                      'input': storm_input, 'settled': ordinary},
            'satellite_surveys': reports, 'orbital': orbital,
            'hercules': {'historical_observation': historical_observation, 'historical_census': earlier,
                         'current_stage': identity, 'current_input': recent_input, 'elapsed_observed_years': 20},
            'census': [{k: e[k] for k in ('year', 'source', 'all_faction_actor_counts',
                                         'same_owner_prototype_census_increments',
                                         'same_owner_prototype_census_decreases')} for e in audit['census']]}


def validate(doc):
    require(doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign' and doc['coordinates'] == COORDINATES
            and doc['provenance'] == CAMPAIGN_PROVENANCE | {'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA},
            'Original T1150 scope differs')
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

    previous_players, previous_designs = None, None
    for year, count, census in zip(YEARS, UNITS, audit['census'], strict=True):
        stage = stages[f'MY{year}']
        world = worlds[stage['world']]
        native = world['native']
        require(stage['year'] == year and stage['native'] ==
                {'turn': year - 2100, 'modal': 0, 'base_count': 37, 'unit_count': count}
                and census['year'] == year and census['source']['sha256'] == stage['source']['checkpoint_sha256']
                and census['all_faction_actor_counts'] == owner_counts(native, 'units')
                and {(p['id'], p['label']) for p in stage['paint']} ==
                    {('mission-year', f'MISSION YEAR {year}'), ('turn-complete', 'TURN COMPLETE')}
                and set(stage['research_changes']) == {str(i) for i in range(1, 8)}, 'Original settled phase differs')
        designs = Counter((u['owner'], u['prototype_id']) for u in native['units'])
        if previous_players is not None:
            for now, old in zip(native['players'], previous_players, strict=True):
                require(stage['research_changes'][str(now['id'])] == {
                    'acquired': sorted(set(now['owned_tech_ids']) - set(old['owned_tech_ids'])),
                    'target_before': old['research_target'], 'target_after': now['research_target']},
                    'Original settled research changes differ')
            for label, delta in (('increments', designs - previous_designs), ('decreases', previous_designs - designs)):
                require({(owner, design): quantity for owner, design, _, quantity
                         in census['same_owner_prototype_census_' + label]} == delta,
                        'Original observed design count changes differ')
        previous_players, previous_designs = native['players'], designs

    journal, actions = journal_rows(doc['original_journal'])
    require(journal == doc['original_journal'] and actions == doc['original_inputs']
            and validated_transport(audit['transport'], actions) == audit['transport']
            and audit['transport_source_sha256'] == TRANSPORT_SHA and audit['events_source_sha256'] == AUDIT_SHA
            and audit['journal_overlap'] == {'rows': 254, 'previous_confirm_ordinal': 4852},
            'Original journal or controller receipt differs')
    previous_head = audit['prior_save_proof_journal_head']
    require([(r['index'], r['action']) for r in previous_head] ==
            [(4851, 'decision-required'), (4852, 'click')]
            and previous_head[-1]['point'] == audit['seam']['previous_confirm_point'] == [437, 512]
            and audit['owner_reported_tar_sha256'] == OWNER_TAR_SHA, 'Original save seam provenance differs')
    physical = {a['index']: a for a in actions}
    frames = {e['index']: e['before_frame'] for e in audit['click_frames']}
    require(list(frames) == [e['index'] for e in actions if e['action'] == 'click']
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

    orbital = audit['orbital']
    require(Counter(e['year'] for e in orbital) == ORBITAL_TOTALS
            and Counter(e['project'] for e in orbital) == {-67: 45, -68: 37}
            and len({e['id'] for e in orbital}) == len({e['input']['index'] for e in orbital}) == 82
            and all(e['independent_named_city_binding'] is None
                    and e['native']['modal'] == 1 and e['native']['turn'] == e['year'] - 2101
                    and e['input']['before_frame'] == frames[e['input']['index']]
                    and e['input']['before_frame']['sha256'] == e['source']['frame_sha256']
                    and physical[e['input']['index']]['point'] == [511, 432]
                    and e['measured_pending_journal_index'] + 1 == e['input']['index']
                    and SHA256.fullmatch(e['world_sha256']) for e in orbital),
            'Original orbital scope differs')
    for event in orbital:
        for element in event['paint']:
            row(element['id'], element['label'], element['bounds'])
        require([e['bounds'] for e in event['paint'] if e['id'] == 'ok'] == [OK]
                and SHA256.fullmatch(event['measured_control']['sha256']), 'Original orbital paint differs')
    require([e['hive_painted_order'] for e in audit['satellite_surveys']] == SURVEYS
            and all(sum(p.get('role') == 'report-value' for p in stages[e['stage']]['paint']) == 35
                    for e in audit['satellite_surveys']), 'Original survey inventory differs')

    final = stages[FINAL]
    world = worlds[final['world']]
    market = stages['MY3251']['market_witness']
    require(stages[START]['world'] == stages['MY3241']['world'] and final['world'] == stages['MY3251']['world']
            and final['source']['terminal_source_sha256'] == TERMINAL_SHA
            and stages['MY3251']['source']['checkpoint_sha256'] == FINAL_SETTLED_SHA
            and [(p['research_target'], p['research_accumulated']) for p in world['native']['players'][:2]] ==
                [(61, 280), (88, 11351)]
            and (market['faction_energy']['player:1'], market['faction_energy']['player:2']) == (0, 332295)
            and market['faction_market_native_fields']['player:2'] == {'deadline_turn': 1170, 'stake': 1112}
            and [(q['base_slot'], q['tile'], q['project'], q['minerals']) for q in world['queues'] if q['owner'] == 1] ==
                [(35, [0, 38], -69, 0), (36, [4, 38], -69, 1)],
            'Original terminal native or financial state differs')
    require(len([s for s in route if 'market_witness' in s]) == 21
            and all(stages[identity]['native']['modal'] == 1 for identity in MARKETS),
            'Original Market route inventory differs')
    require(len(audit['riots']) == 20
            and all(stages[name]['source']['frame_sha256'] ==
                    frames[stages[name]['original_input_index']]['sha256'] for name in audit['riots'])
            and audit['storm']['input'] == {'index': 4864, 'before_frame': frames[4864]}
            and audit['hercules']['current_input'] == {'index': 5095, 'before_frame': frames[5095]}
            and audit['hercules']['historical_observation']['activation']['index'] == 4753
            and audit['hercules']['elapsed_observed_years'] == 20
            and audit['save_game']['confirmation_before_frame'] == frames[5108],
            'Original riot, storm, perihelion or save activation differs')
    layout = audit['save_game']['confirmation_layout']
    require(layout == save_confirmation_layout(stages['save-1150-named'], layout['named_frame'], frames[5108]),
            'Original measured confirmation layout differs')
    history = audit['hercules']['historical_observation']
    require(history['activation_frame_matches_measured_regions'] is True
            and (history['original_frame']['sha256'], history['activation']['actual_paint']['sha256'])
                == HISTORICAL_HERCULES_FRAMES, 'Original measured Hercules approach frame link differs')
    require(doc['save_receipts'] == [dict(zip(SAVE_FIELDS, v, strict=True)) | {'receipt_sha256': digest}
                                    for v, digest in zip(SAVE_VALUES, SAVE_HASHES, strict=True)]
            and (audit['save_game']['confirmed_ordinal'], audit['save_game']['preexisting_byte_exact_count'],
                 audit['save_game']['scheduled_primary_entries']) == (5108, 119, 116)
            and audit['owner_reported_cumulative'] == CUMULATIVE, 'Original Save Game or reported cumulative figures differ')
    reject_glyph_matrices(doc)


if __name__ == '__main__':
    main()
