"""Extract the sealed original T700–T710 campaign episode."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import stat

from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, SHA256, world_hash
from state_trace.original_campaign_verify import require
from state_trace.post_retirement_t510_extract import native_tile, read, row, state_reference

MANIFEST_SHA = 'ec1dcab8d47bb1aacb4a5fa2e6803de59a60e1cadd5dd9f4729bdf75e9761552'
FOLLOW_ON_SHA = '699a5862e2a83e00fb1d11fceda6018cbf089ccf20dbabef2efd598d31867629'
SESSION_SHA = '9640403d1475ff82f1a76a35454953b23857ed83894a7e723ea33addc8c48090'
RECON = 'campaign-my2805-recon-speeder-'
FREE, FOCUS, PAID, NO, REACTOR = (RECON + suffix for suffix in (
    'free-upgrade-proposal', 'free-upgrade-yes-selected', 'free-upgrade-accepted',
    'paid-upgrade-no-selected', 'paid-upgrade-declined',
))
AWARD = 'campaign-my2805-fusion-reactor-notice-acknowledged'
CHOOSER = 'campaign-my2805-fusion-power-research-chooser'
MARKET = 'campaign-my2807-hive-economic-countdown-notice'
MARKET_ACK = 'campaign-my2807-hive-economic-countdown-acknowledged'
VERIFIED = 'campaign-my2811-t710-verified-map'
UPGRADE = (FREE, FOCUS, PAID, NO, REACTOR, AWARD, CHOOSER)
NAMED = (*UPGRADE, MARKET, MARKET_ACK, VERIFIED)
ORDER = ('MY2801', 'MY2802', 'MY2803', 'MY2804', *UPGRADE, 'MY2805', 'MY2806',
         MARKET, MARKET_ACK, *(f'MY{y}' for y in range(2807, 2812)), VERIFIED)
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]}
SAVES = (
    (700, 701, 2801, 238320, '5de8c885077926205c1d952d9bf98c07b9115769a7e7abc6a151a9a972864b55'),
    (710, 711, 2811, 235668, '94f8be9b1aa983dbc684a339b90dfc47d1a362097d9c0561bdddbafce8cd715b'),
)
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
ACTIONS = (
    (2101, 2805, [224, 394], FREE, 'yes-to-all'),
    (2102, 2805, [511, 424], FREE, 'ok'),
    (2103, 2805, [400, 432], PAID, 'no'),
    (2104, 2805, [511, 482], PAID, 'ok'),
    (2105, 2805, [511, 332], REACTOR, 'ok'),
    (2106, 2805, [512, 658], AWARD, 'ok'),
    (2107, 2805, [510, 239], CHOOSER, 'card-1'),
    (2113, 2807, [511, 432], MARKET, 'ok'),
)
FREE_LINES = (
    ('Shall | upgrade all future Recon Rover (2-2-2) production to the Recon Speeder (2-2-2*2) model',
     [183, 293, 841, 308]),
    ('at no cost?', [183, 313, 257, 325]),
)
MARKET_LINES = (
    ('Chairman Yang of the Hive has launched a plan to corner the', [383, 288, 806, 308]),
    ('Global Energy Market. If we cannot capture the Hive headquarters', [389, 313, 842, 328]),
    ('before M.Y. 2826, we will be force to capitulate!', [383, 333, 718, 355]),
)
MARKET_FIELDS = {f'player:{i}': {'deadline_turn': 726 if i == 2 else 0, 'stake': 1000 if i == 2 else 0}
                 for i in range(1, 8)}


def measured_lines(data, expected):
    actual = [(entry['label'], entry['bounds']) for entry in data['lines']]
    require(all(line in actual for line in expected), 'Measured original notice lines differ')
    return [row(f'line-{i}', text, bounds) for i, (text, bounds) in enumerate(expected)]


def focus_paint(receipt, original, source, selection_source):
    require(receipt['prior_frame_sha256'] == source['frame_sha256']
            and receipt['frame_sha256'] == selection_source['frame_sha256']
            and receipt['state_source_sha256'] == source['checkpoint_sha256']
            and receipt['selection_input'] == [224, 394], 'Original focus source differs')
    changes = {r['id']: r for r in receipt['painted_change_in_choice_row_coordinates']}
    require(changes.keys() == {'no', 'yes-to-all', 'ok'}
            and all(changes[id]['bounds'] == next(p['bounds'] for p in original if p['id'] == id) for id in changes)
            and changes['yes-to-all']['changed_pixels'] == [0, 0, 657, 20]
            and all(changes[id]['changed_pixels'] is None for id in ('no', 'ok')),
            'Original Yes To All focus differs')
    return [row('yes-to-all', 'YES TO ALL.', changes['yes-to-all']['bounds']) | {'focused': True}]


def verify_market(witness, stage, world):
    source = stage['source']
    require((witness['native_turn'], witness['year']) == (stage['native']['turn'], stage['year'])
            and all(witness[key] == source[key] for key in ('checkpoint_sha256', 'frame_sha256'))
            and witness['original_executable_sha256'] == CAMPAIGN_PROVENANCE['executable_sha256']
            and witness['session_sha256'] == SESSION_SHA, 'Direct market source differs')
    result = {key: witness[key] for key in ('faction_market_native_fields', 'faction_energy',
                                            'original_installed_headquarters')}
    validate_market(result, world)
    return result


def validate_market(witness, world):
    headquarters = witness['original_installed_headquarters']
    require(witness['faction_market_native_fields'] == MARKET_FIELDS
            and witness['faction_energy'] == {key: value['energy'] for key, value in world['relationships'].items()}
            and {(r['owner'], r['native_base_slot'], tuple(r['tile']), r['name']) for r in headquarters}
            == {(2, 0, (1, 3), 'The Hive'), (1, 45, (0, 38), 'Children of Earth')}
            and len(headquarters) == 2, 'Original market reserve or headquarters differs')
    for entry in headquarters:
        base = entry['native_base']
        require(base in world['native']['bases']
                and (base['runtime_id'], base['owner'], [base['x'], base['y']])
                == (entry['native_base_slot'], entry['owner'], entry['tile']), 'Market headquarters city differs')


def project(root):
    mode = root.lstat()
    require(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.geteuid() and not mode.st_mode & 0o077,
            'Expected an owner-only T710 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        path = root / name
        require(path.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(path, entry['sha256'], binary=binary)

    proof_name = 'post-retirement-follow-on-710.private.json'
    require(files[proof_name]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T710 follow-on receipt')
    proof = sealed(proof_name)
    require(files['session.private.json']['sha256'] == SESSION_SHA, 'Original session digest differs')
    session = sealed('session.private.json')
    require(all(session[key] == value for key, value in CAMPAIGN_PROVENANCE.items()), 'Original session differs')
    worlds, stages = {}, {}

    def stage(identity, state_name, frame_name, state, paint):
        sealed(frame_name, binary=True)
        source = {'checkpoint_sha256': files[state_name]['sha256'], 'frame_sha256': files[frame_name]['sha256']}
        current = {'id': identity, 'year': 2100 + state['native']['turn'], 'source': source, 'paint': paint,
                   **state_reference(state, worlds)}
        stages[identity] = current
        return current

    def witness(identity, suffix, *, checkpoint=True):
        name = f'{identity}.{suffix}.private.json'
        data = sealed(name)
        source = stages[identity]['source']
        require(data['frame_sha256'] == source['frame_sha256']
                and (not checkpoint or data['checkpoint_sha256'] == source['checkpoint_sha256']),
                f'Original {suffix} receipt differs')
        source[f'{suffix}_sha256'] = files[name]['sha256']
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
    require(stages.keys() == {f'MY{y}' for y in range(2801, 2812)}, 'Unexpected T710 settlement range')

    for stem in NAMED:
        name = stem + '.private.json'
        stage(stem, name, stem + '.png', sealed(name), [])

    offer = witness(FREE, 'upgrade-elements')
    free_paint = measured_lines(witness(FREE, 'ocr-lines', checkpoint=False), FREE_LINES)
    for element in offer['elements']:
        identity, label = element['id'], element['observed_label']
        free_paint.extend((row(identity, label, element['row_bounds']),
                           row(identity + '-glyph', label, element['glyph_bounds'])))
    stages[FREE]['paint'] = free_paint
    focus = witness(FOCUS, 'focus', checkpoint=False)
    stages[FOCUS]['paint'] = focus_paint(focus, free_paint, stages[FREE]['source'], stages[FOCUS]['source'])

    paid = witness(PAID, 'ocr', checkpoint=False)
    bounds, text = paid['blocks'][2]
    require('150 ENERGY CREDITS? (333 AVAILABLE}' in text, 'Original paid upgrade quote differs')
    stages[PAID]['paint'] = [row('paid-quote', text, bounds)] + [
        row(identity, label, bounds) for identity, (bounds, label)
        in zip(('no', 'yes', 'ok'), paid['measured_controls'], strict=True)]

    reactor = witness(REACTOR, 'reactor-notice-elements')
    require(reactor['input_point'] == [511, 332], 'Original reactor acknowledgment differs')
    stages[REACTOR]['paint'] = [row(f'line-{i}', p['label'], p['bounds'])
                                for i, p in enumerate(reactor['painted_text'])]
    stages[REACTOR]['paint'].append(row('ok', 'OK', reactor['observed_ok_bounds']))

    award = witness(AWARD, 'ocr', checkpoint=False)
    stages[AWARD]['paint'] = [row(identity, label, bounds)
                              for identity, (bounds, label) in zip(('headline', 'technology'), award['blocks'][:2], strict=True)]
    bounds, label = award['measured_controls'][0]
    stages[AWARD]['paint'].append(row('ok', label, bounds))

    chooser = witness(CHOOSER, 'actual-cards')
    caption = chooser['caption']
    stages[CHOOSER]['paint'] = [row('caption', caption['painted_label'], caption['bounds'])]
    require(chooser['viewport'] == COORDINATES['viewport_size'], 'Original chooser viewport differs')
    for card in chooser['first_card_row']:
        identity = f"card-{card['column']}"
        title, = card['title_rows']
        stages[CHOOSER]['paint'].extend((row(identity, title['painted_label'], card['card_bounds']),
                                         row(identity + '-title', title['painted_label'], title['bounds'])))

    stages[MARKET]['paint'] = measured_lines(witness(MARKET, 'ocr-lines', checkpoint=False), MARKET_LINES)
    pending_name = 'pending-2112.ocr.private.json'
    pending = sealed(pending_name)
    require(pending['frame_sha256'] == files['pending-2112.png']['sha256']
            and [[182, 422, 840, 442], 'OK'] in pending['measured_controls'], 'Measured market OK differs')
    sealed('pending-2112.png', binary=True)
    require(pending['frame_sha256'] == stages[MARKET]['source']['frame_sha256']
            or verify_ok_crop(sealed(MARKET + '.png', binary=True), sealed('pending-2112.png', binary=True)),
            'Market pending and named OK crops differ')
    stages[MARKET]['source'].update(control_source_sha256=files[pending_name]['sha256'],
                                    control_frame_sha256=files['pending-2112.png']['sha256'])
    stages[MARKET]['paint'].append(row('ok', 'OK', [182, 422, 840, 442]))
    for identity, stem in ((MARKET, MARKET), ('MY2807', 'my2807'), (VERIFIED, VERIFIED)):
        current = stages[identity]
        if identity == 'MY2807':
            name = stem + '.market-campaign.private.json'
            data = sealed(name)
            current['source']['market-campaign_sha256'] = files[name]['sha256']
        else:
            data = witness(identity, 'market-campaign')
        current['market_witness'] = verify_market(data, current, worlds[current['world']])

    current = stages[VERIFIED]
    terminal_name = VERIFIED + '.terminal.private.json'
    terminal = sealed(terminal_name)
    require('context' in terminal and terminal['world'] == sealed(VERIFIED + '.private.json')
            and terminal['native_checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and terminal['frame_sha256'] == current['source']['frame_sha256']
            and terminal['original_executable_sha256'] == CAMPAIGN_PROVENANCE['executable_sha256'],
            'Direct verified T710 terminal differs')
    current['source']['terminal_source_sha256'] = files[terminal_name]['sha256']
    colony = witness(VERIFIED, 'colony-route')
    observed, = [u for u in colony['gaian_actors_with_original_home'] if u['runtime_id'] == 94]
    current['recon_speeder_home'] = observed

    wanted = {action[0] for action in ACTIONS}
    actions = [{key: entry[key] for key in ('index', 'action', 'native_year', 'point')}
               for entry in proof['original_actions'] if entry['index'] in wanted]
    saves = []
    for turn, *_ in SAVES:
        edge = proof['sources_saves'][str(turn)]
        for kind in ('save', 'receipt'):
            ref = edge[kind]
            require(all(ref[key] == files[ref['source']][key] for key in ('sha256', 'bytes')),
                    'Save Game manifest reference differs')
        data = sealed(edge['save']['source'], binary=True)
        receipt = sealed(edge['receipt']['source'])
        require(sha256(data).hexdigest() == receipt['sha256'] and len(data) == receipt['byte_count'],
                'Sealed original Save Game differs')
        saves.append({key: receipt[key] for key in SAVE_FIELDS})
    doc = {'version': 1, 'mode': 'one consecutive original campaign', 'coordinates': COORDINATES,
           'provenance': CAMPAIGN_PROVENANCE | {'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA},
           'route': [stages[key] for key in ORDER], 'worlds': worlds, 'original_inputs': actions, 'save_receipts': saves}
    validate(doc)
    return doc


def verify_ok_crop(named, pending):
    """Compare the measured pending and named original control region only."""
    from io import BytesIO
    from PIL import Image

    bounds = [182, 422, 840, 442]
    with Image.open(BytesIO(named)) as first, Image.open(BytesIO(pending)) as second:
        require(first.size == second.size == (1024, 768), 'Original market viewport differs')
        return first.convert('RGB').crop(bounds).tobytes() == second.convert('RGB').crop(bounds).tobytes()


def validate(doc):
    """Check normalized T710 evidence without opening owner-private inputs."""
    require(doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['coordinates'] == COORDINATES and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA}, 'T710 scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(s['id'] for s in route) == ORDER and {s['world'] for s in route} == worlds.keys(),
            'Unexpected T710 route or world inventory')
    require(doc['original_inputs'] == [
        {'index': index, 'action': 'click', 'native_year': year, 'point': point}
        for index, year, point, _, _ in ACTIONS]
        and doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) for values in SAVES],
        'T710 input or save receipts differ')
    stages = {s['id']: s for s in route}
    for _, _, (x, y), identity, element in ACTIONS:
        bounds, = [r['bounds'] for r in stages[identity]['paint'] if r['id'] == element]
        require(bounds[0] <= x < bounds[2] and bounds[1] <= y < bounds[3], 'Original input misses measured control')
    extra_keys = {
        FREE: {'upgrade-elements_sha256', 'ocr-lines_sha256'}, FOCUS: {'focus_sha256'}, PAID: {'ocr_sha256'},
        REACTOR: {'reactor-notice-elements_sha256'}, AWARD: {'ocr_sha256'}, CHOOSER: {'actual-cards_sha256'},
        MARKET: {'ocr-lines_sha256', 'control_source_sha256', 'control_frame_sha256', 'market-campaign_sha256'},
        'MY2807': {'market-campaign_sha256'},
        VERIFIED: {'terminal_source_sha256', 'colony-route_sha256', 'market-campaign_sha256'},
    }
    previous = None
    for stage in route:
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        settled = identity.startswith('MY')
        if settled:
            turn = int(identity[2:]) - 2100
        else:
            turn = 705 if identity in UPGRADE else {MARKET: 706, MARKET_ACK: 707, VERIFIED: 711}[identity]
        modal = int(identity in UPGRADE or identity == MARKET)
        keys = {'checkpoint_sha256', 'frame_sha256'} | extra_keys.get(identity, set())
        if settled:
            keys.add('paint_source_sha256')
        require(stage['year'] == 2100 + turn and native['turn'] == turn
                and stage['native'] == {'turn': turn, 'modal': modal, 'base_count': 47,
                                        'unit_count': len(native['units'])}
                and len(native['bases']) == 47
                and source.keys() == keys and all(SHA256.fullmatch(value) for value in source.values())
                and (not settled or source['paint_source_sha256'] == FOLLOW_ON_SHA),
                'Invalid T710 stage, native clock or source')
        paint = stage['paint']
        require(len({p['id'] for p in paint}) == len(paint), 'Duplicate measured T710 element')
        for item in paint:
            row(item['id'], item['label'], item['bounds'])
        if settled:
            require({p['id'] for p in paint} <= {'mission-year', 'turn-complete'} and paint, 'Original settled HUD differs')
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
        if identity in (MARKET, 'MY2807', VERIFIED):
            validate_market(stage['market_witness'], world)
        else:
            require('market_witness' not in stage, 'Unmeasured market witness')

    def at(identity):
        return worlds[stages[identity]['world']]

    def oak(identity):
        q, = [q for q in at(identity)['queues'] if q['base_slot'] == 46]
        require((q['owner'], q['tile']) == (1, [4, 38]), 'Resplendent Oak native identity differs')
        return q

    def designs(identity):
        return {p['slot']: p for p in at(identity)['prototype_registry']}

    require((designs('MY2804')[65]['obsolete'], designs(FREE)[65]['obsolete']) == (0, 2),
            'Observed pre-choice obsolete value differs')
    require(stages[FREE]['world'] == stages[FOCUS]['world']
            and stages[PAID]['world'] == stages[NO]['world'] and not stages[NO]['paint'],
            'An observed choice changed the world or claims unmeasured paint')
    focused = stages[FOCUS]['paint']
    require(focused == [row('yes-to-all', 'YES TO ALL.', [182, 384, 839, 404]) | {'focused': True}],
            'Visible Yes To All focus differs')
    require((oak(FREE)['project'], oak(FREE)['minerals']) == (65, 21)
            and oak(PAID) == oak(FREE) | {'project': 64}
            and at(PAID)['queues'] == [q | {'project': 64} if q['base_slot'] == 46 else q for q in at(FREE)['queues']]
            and designs(FREE)[64]['flags'] == 389 and designs(PAID)[64] == designs(FREE)[64] | {'flags': 133},
            'Free production readback differs')
    require(all(at(NO)[key] == at(REACTOR)[key] for key in at(NO) if key != 'prototype_registry')
            and all(at(identity)['relationships']['player:1']['energy'] == 333 for identity in (PAID, NO, REACTOR)),
            'Paid decline changed native state outside the recorded registry')
    for slot, name in ((66, 'Fusion Formers'), (67, 'Fusion Speeder Probe Team'), (69, 'Laser Needlejet')):
        design = designs(REACTOR)[slot]
        require((design['name'], design['reactor']) == (name, 2)
                and design != designs(NO).get(slot), 'Fusion registry transition differs')
    require([(designs(identity)[slot]['flags'], designs(identity)[slot]['obsolete'])
             for identity in (NO, REACTOR) for slot in (1, 127)] == [(1, 156), (5, 0), (1, 158), (5, 2)],
            'Observed registry words for slots 1 and 127 differ')
    for identity in (*UPGRADE, 'MY2805'):
        record = at(identity)['native']['players'][0]
        require(10 in record['owned_tech_ids']
                and (record['research_target'], record['research_accumulated'])
                == ((12, 3) if identity == 'MY2805' else (-1, 63)), 'Fusion award or research choice differs')
    require(stages['MY2805']['research_changes']['1']['acquired'] == [10], 'Fusion acquisition differs')
    for identity, expected in ((MARKET, []), ('MY2807', [106]), (VERIFIED, [94])):
        units = [u for u in at(identity)['native']['units'] if u['owner'] == 1]
        new = [u for u in units if u['prototype_id'] == 64]
        require([u['runtime_id'] for u in new] == expected
                and all((u['prototype_name'], u['x'], u['y']) == ('Recon Speeder', 4, 38) for u in new)
                and sum(u['prototype_id'] == 65 for u in units) == 5, 'Native Recon census differs')
    require(sum(u['owner'] == 1 and u['prototype_id'] == 65 for u in at(FREE)['native']['units']) == 5
            and (oak(MARKET)['project'], oak(MARKET)['minerals']) == (64, 23)
            and (oak('MY2807')['project'], oak('MY2807')['minerals']) == (-3, 0)
            and stages[VERIFIED]['native']['unit_count'] == 107, 'Observed Oak production boundary differs')
    actor = stages[VERIFIED]['recon_speeder_home']
    require((actor['runtime_id'], actor['owner'], actor['prototype_id'], actor['home_base_id']) == (94, 1, 64, 46)
            and {key: value for key, value in actor.items() if key != 'home_base_id'} in at(VERIFIED)['native']['units'],
            'Direct Recon Speeder home witness differs')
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T710 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    parser.add_argument('--expected-sha256', help='Accepted normalized archive digest, once independently pinned')
    args = parser.parse_args()
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(args.expected_sha256 is None or args.expected_sha256 == digest, 'Projected T710 digest differs')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
