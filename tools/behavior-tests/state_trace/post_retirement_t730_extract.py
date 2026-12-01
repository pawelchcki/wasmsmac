"""Extract the sealed original T720–T730 campaign episode."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import stat

from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, SHA256, world_hash
from state_trace.original_campaign_verify import require
from state_trace.post_retirement_t510_extract import native_tile, read, row, state_reference
from state_trace.post_retirement_t710_extract import SESSION_SHA, validate_market, verify_market
from state_trace.post_retirement_t720_extract import validate_intake

MANIFEST_SHA = '4499589ba81c581f402c1601dee2a82cdeee43a7ae6ebb41b629703a0ae60020'
FOLLOW_ON_SHA = 'de0eb18edc7fb11e73e9c81fe12b12bcf0bb06e473ac8ebf3b392fd980169a3d'
AWARD = 'campaign-my2826-applied-relativity-breakthrough'
CHOOSER = 'campaign-my2826-applied-relativity-research-chooser'
SELECTED = 'campaign-my2826-advanced-ecological-engineering-selected'
SUPER = 'campaign-my2828-hive-supercollider-authorization'
SECRETS = 'campaign-my2830-hive-secrets-of-alpha-centauri'
HERCULES = SECRETS + '-acknowledged'
DISMISSED = 'campaign-my2830-third-hercules-announcement-dismissed'
VERIFIED = 'campaign-my2831-t730-verified-map'
NAMED = {
    AWARD: (726, 1, 104), CHOOSER: (726, 1, 104), SELECTED: (726, 0, 104),
    SUPER: (727, 1, 102), SUPER + '-dismissed': (728, 0, 103),
    SECRETS: (729, 1, 107), HERCULES: (730, 1, 115), DISMISSED: (730, 0, 111), VERIFIED: (731, 0, 114),
}
ORDER = (*(f'MY{y}' for y in range(2821, 2826)), AWARD, CHOOSER, SELECTED, 'MY2826', 'MY2827',
         SUPER, SUPER + '-dismissed', 'MY2828', 'MY2829', SECRETS, HERCULES, DISMISSED, 'MY2830', 'MY2831', VERIFIED)
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]}
SAVES = (
    (720, 721, 2821, 235616, '6641c2144768d2f9e89967f91f43e90a031f18cc9a3417ecdd6a9d0beb723b1e'),
    (730, 731, 2831, 236032, '3501c24ca76a17f09abd1c253af8871712626261fb0665ffde0cdcfe9d332a7c'),
)
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
ACTIONS = (
    (2162, 2826, [512, 658], AWARD, 'ok', [252, 649, 772, 669]),
    (2163, 2826, [696, 275], CHOOSER, 'card-3', [606, 206, 785, 587]),
    (2169, 2828, [511, 432], SUPER, 'ok', [182, 422, 840, 442]),
    (2175, 2830, [511, 352], SECRETS, 'ok', [181, 342, 841, 362]),
    (2177, 2830, [511, 432], HERCULES, 'ok', [182, 422, 840, 442]),
)
LINES = {
    SUPER: (('NETFLASH!', [473, 266, 547, 276]),
            ('Chairman Yang of the Hive has authorized a secret project,', [389, 293, 794, 308]),
            ('codenamed "The Supercollider’”.', [389, 313, 612, 328])),
    SECRETS: (('SECRETS OF ALPHA CENTAURI', [403, 266, 613, 276]),
              ('Hive researchers have discovered the Secrets of Alpha Centauri! The discovery has stimulated',
               [182, 293, 837, 308]),
              ('burst of Hive research', [182, 313, 333, 325])),
}
MARKET = (*(f'MY{y}' for y in range(2822, 2831)), AWARD, SUPER, SECRETS, HERCULES, VERIFIED)
INTAKES = {'MY2825': 9, AWARD: 3, 'MY2826': 3}
PROJECTS = {SUPER: 0, 'MY2828': 0, 'MY2831': 64}
LABELS = {'64': 'Secrets of Alpha Centauri', '55': 'The Will to Power', '54': 'Eudaimonia'}
ANCHORS = ('campaign-my2807-hive-economic-countdown-notice', 'campaign-my2821-t720-verified-map')


def source_matches(receipt, stage):
    require(all(receipt[key] == stage['source'][key] for key in ('checkpoint_sha256', 'frame_sha256')),
            'Direct original receipt source differs')


def cropped_ok(named, pending, bounds):
    """Check that the measured OK region matches across the named and pending frames."""
    from io import BytesIO
    from PIL import Image

    with Image.open(BytesIO(named)) as first, Image.open(BytesIO(pending)) as second:
        require(first.size == second.size == (1024, 768), 'Original OK viewport differs')
        a, b = (image.convert('RGB').crop(bounds).tobytes() for image in (first, second))
    require(a == b, 'Original OK RGB crop differs')
    return sha256(a).hexdigest()


def chooser_paint(receipt):
    cards = receipt['first_card_row']
    require(receipt['viewport'] == COORDINATES['viewport_size']
            and [card['column'] for card in cards] == list(range(5)), 'Original five-card chooser differs')
    caption = receipt['caption']
    paint = [row('caption', caption['painted_label'], caption['bounds'])]
    for card in cards:
        key = f"card-{card['column']}"
        titles = card['title_rows']
        paint.append(row(key, ' '.join(title['painted_label'] for title in titles if title['painted_label'] is not None),
                         card['card_bounds']))
        paint.extend(row(f'{key}-title-{i}', title['painted_label'], title['bounds']) for i, title in enumerate(titles))
    return paint


def validate_project(witness, world, stock):
    queues = witness['project_city_queues']
    require(witness['project_name'] == 'The Supercollider'
            and len(witness['raw_location_slots']) == 64
            and witness['raw_location_slots'][12] == witness['project_location_slot'] == -1
            and len(queues) == 1 and queues[0] in world['queues'], 'Direct Supercollider registry differs')
    q = queues[0]
    require((q['base_slot'], q['owner'], q['tile'], q['project'], q['minerals']) == (9, 2, [31, 1], -82, stock),
            'Observed Supercollider queue differs')


def project(root):
    mode = root.lstat()
    require(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.geteuid() and not mode.st_mode & 0o077,
            'Expected an owner-only T730 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        path = root / name
        require(path.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(path, entry['sha256'], binary=binary)

    proof_name = 'post-retirement-follow-on-730.private.json'
    require(files[proof_name]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T730 follow-on receipt')
    proof = sealed(proof_name)
    require(files['session.private.json']['sha256'] == SESSION_SHA, 'Original session digest differs')
    session = sealed('session.private.json')
    require(all(session[key] == value for key, value in CAMPAIGN_PROVENANCE.items()), 'Original session differs')
    worlds, stages, raw = {}, {}, {}

    def stage(identity, state_name, frame_name, state, paint):
        sealed(frame_name, binary=True)
        source = {'checkpoint_sha256': files[state_name]['sha256'], 'frame_sha256': files[frame_name]['sha256']}
        current = {'id': identity, 'year': 2100 + state['native']['turn'], 'source': source, 'paint': paint,
                   **state_reference(state, worlds)}
        raw[identity], stages[identity] = state, current
        return current

    def witness(identity, suffix, *, stem=None, checkpoint=True):
        name = f'{stem or identity}.{suffix}.private.json'
        data = sealed(name)
        current = stages[identity]
        require(data['frame_sha256'] == current['source']['frame_sha256'], f'Original {suffix} frame differs')
        if checkpoint:
            source_matches(data, current)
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
    require(stages.keys() == {f'MY{y}' for y in range(2821, 2832)}, 'Unexpected T730 settlement range')
    for stem in NAMED:
        name = stem + '.private.json'
        stage(stem, name, stem + '.png', sealed(name), [])

    current = stages[AWARD]
    pending_name = 'pending-2161.ocr.private.json'
    pending = sealed(pending_name)
    require(pending['frame_sha256'] == files['pending-2161.png']['sha256'] == current['source']['frame_sha256'],
            'Pending Applied Relativity OCR is not the named original frame')
    sealed('pending-2161.png', binary=True)
    current['source']['paint_source_sha256'] = files[pending_name]['sha256']
    current['paint'] = [row(key, text, bounds) for key, (bounds, text) in
                        zip(('headline', 'technology'), pending['blocks'], strict=True)]
    (bounds, label), = pending['measured_controls']
    current['paint'].append(row('ok', label, bounds))
    stages[CHOOSER]['paint'] = chooser_paint(witness(CHOOSER, 'actual-cards'))
    for identity in (SUPER, SECRETS):
        data = witness(identity, 'ocr-lines', checkpoint=False)
        lines = [(item['label'], item['bounds']) for item in data['lines']]
        require(data['size'] == [1024, 768] and all(edge in lines for edge in LINES[identity]),
                'Measured Supercollider or Secrets OCR differs')
        stages[identity]['paint'] = [row(f'line-{i}', text, bounds)
                                     for i, (text, bounds) in enumerate(LINES[identity])]
    pending_name = 'pending-2168.ocr.private.json'
    pending = sealed(pending_name)
    frame_name = 'pending-2168.png'
    bounds = ACTIONS[2][-1]
    require(pending['frame_sha256'] == files[frame_name]['sha256']
            and [bounds, 'OK'] in pending['measured_controls'], 'Measured Supercollider OK differs')
    digest = cropped_ok(sealed(SUPER + '.png', binary=True), sealed(frame_name, binary=True), bounds)
    stages[SUPER]['source'].update(control_source_sha256=files[pending_name]['sha256'],
                                   control_frame_sha256=files[frame_name]['sha256'])
    stages[SUPER]['paint'].append(row('ok', 'OK', bounds) | {'crop_rgb_sha256': digest})
    control = witness(SECRETS, 'secrets-notice-elements')
    require(control['observed_ok_bounds'] == ACTIONS[3][-1] and control['input_point'] == ACTIONS[3][2]
            and control['size'] == [1024, 768], 'Measured Secrets OK differs')
    stages[SECRETS]['paint'].append(row('ok', 'OK', control['observed_ok_bounds']))
    planet = witness(HERCULES, 'planetologist-elements', checkpoint=False)
    require(planet['size'] == [1024, 768], 'Original Hercules viewport differs')
    stages[HERCULES]['paint'] = planet['elements']
    label_name = HERCULES + '.research-labels.private.json'
    labels = sealed(label_name)
    require(labels['native_turn'] == 730
            and labels['source_checkpoint_sha256'] == stages[HERCULES]['source']['checkpoint_sha256'],
            'Original research definition source differs')
    stages[HERCULES]['source']['research_labels_sha256'] = files[label_name]['sha256']
    stages[HERCULES]['research_labels'] = labels['observed_definition_names']

    for identity in MARKET:
        current = stages[identity]
        data = witness(identity, 'market-campaign', stem=identity.lower() if identity.startswith('MY') else identity)
        current['market_witness'] = verify_market(data, current, worlds[current['world']])
    for identity, energy in INTAKES.items():
        current = stages[identity]
        data = witness(identity, 'solar-flare', stem=identity.lower() if identity.startswith('MY') else identity)
        require((data['native_turn'], data['year']) == (current['native']['turn'], current['year']),
                'Original intake clock differs')
        intake = {key: data[key] for key in ('stored_flare_word', 'native_treasuries', 'city_stored_intakes')}
        validate_intake(intake, worlds[current['world']], energy)
        current['intake_witness'] = intake
    for identity, stock in PROJECTS.items():
        current = stages[identity]
        data = witness(identity, 'supercollider-campaign', stem=identity.lower() if identity.startswith('MY') else identity)
        require((data['native_turn'], data['year']) == (current['native']['turn'], current['year']),
                'Original Supercollider clock differs')
        observed = {key: data[key] for key in ('project_name', 'project_location_slot', 'raw_location_slots',
                                               'project_city_queues')}
        validate_project(observed, worlds[current['world']], stock)
        current['project_registry'] = observed

    anchors = []
    for stem in ANCHORS:
        name, frame, receipt = stem + '.private.json', stem + '.png', stem + '.market-campaign.private.json'
        sealed(frame, binary=True)
        state = sealed(name)
        source = {'checkpoint_sha256': files[name]['sha256'], 'frame_sha256': files[frame]['sha256'],
                  'market-campaign_sha256': files[receipt]['sha256']}
        turn = state['native']['turn']
        anchor = {'id': stem, 'year': 2100 + turn, 'source': source, 'native': {'turn': turn}}
        market_world = {'native': state['native'], 'relationships': state['all_faction_diplomacy']['relationships']}
        anchor['market_witness'] = verify_market(sealed(receipt), anchor, market_world)
        anchors.append(anchor)

    terminal_name = VERIFIED + '.terminal.private.json'
    terminal = sealed(terminal_name)
    current = stages[VERIFIED]
    require('context' in terminal and terminal['world'] == raw[VERIFIED]
            and terminal['native_checkpoint_sha256'] == current['source']['checkpoint_sha256']
            and terminal['frame_sha256'] == current['source']['frame_sha256']
            and terminal['original_executable_sha256'] == CAMPAIGN_PROVENANCE['executable_sha256'],
            'Direct verified T730 terminal differs')
    current['source']['terminal_source_sha256'] = files[terminal_name]['sha256']

    wanted = {entry[0] for entry in ACTIONS}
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
           'route': [stages[key] for key in ORDER], 'worlds': worlds, 'original_inputs': actions, 'save_receipts': saves,
           'market_anchors': anchors}
    validate(doc)
    return doc


def validate(doc):
    """Check normalized T730 evidence without opening owner-private inputs."""
    require(doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['coordinates'] == COORDINATES and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA}, 'T730 scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(s['id'] for s in route) == ORDER and {s['world'] for s in route} == worlds.keys(),
            'Unexpected T730 route or world inventory')
    require(doc['original_inputs'] == [
        {'index': index, 'action': 'click', 'native_year': year, 'point': point}
        for index, year, point, _, _, _ in ACTIONS]
        and doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) for values in SAVES],
        'T730 inputs or save receipts differ')
    stages = {s['id']: s for s in route}
    for _, _, (x, y), identity, element, expected in ACTIONS:
        bounds, = [p['bounds'] for p in stages[identity]['paint'] if p['id'] == element]
        require(bounds == expected and bounds[0] <= x < bounds[2] and bounds[1] <= y < bounds[3],
                'Actual T730 input misses measured control')
    extra_keys = {
        AWARD: {'paint_source_sha256'}, CHOOSER: {'actual-cards_sha256'},
        SUPER: {'ocr-lines_sha256', 'control_source_sha256', 'control_frame_sha256'},
        SECRETS: {'ocr-lines_sha256', 'secrets-notice-elements_sha256'},
        HERCULES: {'planetologist-elements_sha256', 'research_labels_sha256'}, VERIFIED: {'terminal_source_sha256'},
    }
    previous = None
    for stage in route:
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        settled = identity.startswith('MY')
        turn, modal, count = (int(identity[2:]) - 2100, 0, len(native['units'])) if settled else NAMED[identity]
        keys = {'checkpoint_sha256', 'frame_sha256'} | extra_keys.get(identity, set())
        if settled:
            keys.add('paint_source_sha256')
        if identity in MARKET:
            keys.add('market-campaign_sha256')
        if identity in INTAKES:
            keys.add('solar-flare_sha256')
        if identity in PROJECTS:
            keys.add('supercollider-campaign_sha256')
        require(stage['year'] == 2100 + turn and native['turn'] == turn
                and stage['native'] == {'turn': turn, 'modal': modal, 'base_count': 47, 'unit_count': count}
                and (len(native['bases']), len(native['units'])) == (47, count)
                and source.keys() == keys and all(SHA256.fullmatch(value) for value in source.values())
                and (not settled or source['paint_source_sha256'] == FOLLOW_ON_SHA),
                'Invalid T730 stage, native clock or source')
        paint = stage['paint']
        require(len({p['id'] for p in paint}) == len(paint), 'Duplicate measured T730 element')
        for item in paint:
            row(item['id'], item['label'], item['bounds'])
        if settled:
            require({(p['id'], p['label']) for p in paint} == {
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
        if identity in MARKET:
            validate_market(stage['market_witness'], world)
        if identity in INTAKES:
            validate_intake(stage['intake_witness'], world, INTAKES[identity])
        if identity in PROJECTS:
            validate_project(stage['project_registry'], world, PROJECTS[identity])
    anchors = doc['market_anchors']
    require([(r['id'], r['year'], r['native']['turn']) for r in anchors]
            == [(ANCHORS[0], 2806, 706), (ANCHORS[1], 2821, 721)], 'Original market anchor clocks differ')
    for anchor in anchors:
        witness = anchor['market_witness']
        require(anchor['source'].keys() == {'checkpoint_sha256', 'frame_sha256', 'market-campaign_sha256'}
                and all(SHA256.fullmatch(value) for value in anchor['source'].values())
                and len(witness['faction_energy']) == 7, 'Original market anchor source differs')
        validate_market(witness, {
            'native': {'bases': [r['native_base'] for r in witness['original_installed_headquarters']]},
            'relationships': {key: {'energy': value} for key, value in witness['faction_energy'].items()},
        })

    def actors(identity):
        return worlds[stages[identity]['world']]['native']['players']

    for identity, target, labs, owns in (
        ('MY2825', 9, 80, False), (AWARD, -1, 87, True), (CHOOSER, -1, 87, True),
        (SELECTED, 62, 0, True), ('MY2826', 62, 0, True),
    ):
        player = actors(identity)[0]
        require((player['research_target'], player['research_accumulated'], 9 in player['owned_tech_ids'])
                == (target, labs, owns), 'Applied Relativity or Advanced Ecological Engineering readback differs')
    for identity, target, labs, tech64, tech55 in (
        ('MY2829', 64, 1162, False, False), (SECRETS, -1, 1308, True, False),
        (HERCULES, 54, 283, True, True),
    ):
        player = actors(identity)[1]
        owned = player['owned_tech_ids']
        require((player['research_target'], player['research_accumulated'], 64 in owned, 55 in owned)
                == (target, labs, tech64, tech55), 'Observed Hive research boundary differs')
    require(stages[HERCULES]['research_labels'] == LABELS
            and [p['id'] for p in stages[CHOOSER]['paint'] if p['id'] in {f'card-{i}' for i in range(5)}]
            == [f'card-{i}' for i in range(5)]
            and stages[AWARD]['paint'][1]['label'] == 'APPLIED RELATIVITY'
            and stages[HERCULES]['paint'][1]['label'].startswith('HERCULES (ALPHA CENTAURI B} IS APPROACHING')
            and SHA256.fullmatch(stages[SUPER]['paint'][-1]['crop_rgb_sha256']),
            'Original T730 paint or definition labels differ')
    require([p['id'] for p in actors(VERIFIED) if p['alive']] == [1, 2], 'Final T730 alive roster differs')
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
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T730 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    parser.add_argument('--expected-sha256', help='Accepted normalized archive digest, once independently pinned')
    args = parser.parse_args()
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(args.expected_sha256 is None or args.expected_sha256 == digest, 'Projected T730 digest differs')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
