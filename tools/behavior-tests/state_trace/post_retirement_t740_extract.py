"""Extract the sealed original T730–T740 campaign episode."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import stat

from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, SHA256, world_hash
from state_trace.original_campaign_grid import TILE_COLUMNS
from state_trace.original_campaign_verify import require
from state_trace.post_retirement_t510_extract import native_tile, read, row, state_reference
from state_trace.post_retirement_t710_extract import MARKET_FIELDS, SESSION_SHA
from state_trace.post_retirement_t730_extract import source_matches

MANIFEST_SHA = 'fbc8e0a9cf516491b3d941ec057b36566fbf08541b464de1bb0f551d8040032a'
FOLLOW_ON_SHA = 'bb032684a2933533761db48e1915d81b5e726e03a12aa3659fbef56dceb869ec'
START = 'campaign-my2831-t730-verified-map'
SECRETS = 'campaign-my2833-hive-secrets-of-creation'
ACK = SECRETS + '-acknowledged'
AWARD = 'campaign-my2840-advanced-ecological-engineering-breakthrough'
CHOOSER = 'campaign-my2840-advanced-ecological-engineering-research-chooser'
SELECTED = 'campaign-my2840-progenitor-psych-selected'
VERIFIED = 'campaign-my2841-t740-verified-map'
CITY = 'campaign-my2841-resplendent-oak-installed-recycling'
RETURN = CITY + '-returned-map'
NAMED = {
    SECRETS: (732, 1, 47, 116), ACK: (733, 0, 47, 106),
    AWARD: (740, 1, 47, 86), CHOOSER: (740, 1, 47, 86), SELECTED: (740, 0, 47, 86),
    VERIFIED: (741, 0, 46, 86), CITY: (741, 0, 46, 86), RETURN: (741, 0, 46, 86),
}
ORDER = ('MY2831', 'MY2832', SECRETS, ACK, *(f'MY{y}' for y in range(2833, 2840)),
         AWARD, CHOOSER, SELECTED, 'MY2840', 'MY2841', VERIFIED, CITY, RETURN)
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]}
SAVES = (
    (730, 731, 2831, 236032, '3501c24ca76a17f09abd1c253af8871712626261fb0665ffde0cdcfe9d332a7c'),
    (740, 741, 2841, 234276, 'c007cde168f11ed16a9684ab3a6f238ada720210478d75811796531e008de1a9'),
)
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
ACTIONS = (
    (2186, 2833, [511, 352], SECRETS, 'ok', [181, 342, 841, 362]),
    (2202, 2840, [512, 658], AWARD, 'ok', [252, 649, 772, 669]),
    (2203, 2840, [340, 226], CHOOSER, 'card-0', [173, 143, 507, 651]),
)
SECRETS_LINES = (
    ('SECRETS OF CREATION', [429, 266, 591, 276]),
    ('Hive researchers have discovered the Secrets of Creation! The discovery has stimulated a burst',
     [182, 292, 847, 308]),
    ('of Hive research.', [182, 313, 298, 325]),
)
MARKET = (SECRETS, 'MY2833', AWARD, VERIFIED)
LABELS = {'65': 'Secrets of Creation', '26': 'Singularity Mechanics', '27': 'Controlled Singularity'}


def validate_market(witness, world):
    hqs = witness['original_installed_headquarters']
    require(witness['faction_market_native_fields'] == MARKET_FIELDS
            and witness['faction_energy'] == {key: value['energy'] for key, value in world['relationships'].items()}
            and {(r['owner'], tuple(r['tile']), r['name']) for r in hqs}
            == {(2, (1, 3), 'The Hive'), (1, (0, 38), 'Children of Earth')}
            and len(hqs) == 2, 'Original market reserve or headquarters differs')
    for entry in hqs:
        base = entry['native_base']
        require(base in world['native']['bases']
                and (base['runtime_id'], base['owner'], [base['x'], base['y']])
                == (entry['native_base_slot'], entry['owner'], entry['tile']), 'Market headquarters city differs')


def market_witness(receipt, stage, world):
    source_matches(receipt, stage)
    require((receipt['native_turn'], receipt['year']) == (stage['native']['turn'], stage['year'])
            and receipt['original_executable_sha256'] == CAMPAIGN_PROVENANCE['executable_sha256']
            and receipt['session_sha256'] == SESSION_SHA, 'Direct market source differs')
    witness = {key: receipt[key] for key in ('faction_market_native_fields', 'faction_energy',
                                              'original_installed_headquarters')}
    validate_market(witness, world)
    return witness


def validate_city_loss(before, after):
    """Match the two observed city rosters by native tile across slot changes."""
    old = {(b['x'], b['y']): b for b in before}
    new = {(b['x'], b['y']): b for b in after}
    require(len(before) == len(old) == 47 and len(after) == len(new) == 46
            and old.keys() - new.keys() == {(37, 53)} and new.keys() <= old.keys()
            and (old[37, 53]['owner'], old[37, 53]['population']) == (2, 1),
            'Observed city loss differs')
    for tile, slot, population in (((0, 38), 45, 7), ((4, 38), 46, 6)):
        require((old[tile]['runtime_id'], new[tile]['runtime_id']) == (slot, slot - 1)
                and all((cities[tile]['owner'], cities[tile]['population']) == (1, population)
                        for cities in (old, new)), 'Gaian city slot or site continuity differs')


def project(root):
    mode = root.lstat()
    require(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.geteuid() and not mode.st_mode & 0o077,
            'Expected an owner-only T740 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        path = root / name
        require(path.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(path, entry['sha256'], binary=binary)

    proof_name = 'post-retirement-follow-on-740.private.json'
    require(files[proof_name]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T740 follow-on receipt')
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
    require(stages.keys() == {f'MY{y}' for y in range(2831, 2842)}, 'Unexpected T740 settlement range')
    for stem in NAMED:
        name = stem + '.private.json'
        stage(stem, name, stem + '.png', sealed(name), [])

    data = witness(SECRETS, 'ocr-lines', checkpoint=False)
    observed = [(item['label'], item['bounds']) for item in data['lines']]
    require(data['size'] == [1024, 768] and all(line in observed for line in SECRETS_LINES),
            'Original Secrets of Creation OCR differs')
    control = witness(SECRETS, 'secrets-notice-elements')
    require(control['observed_ok_bounds'] == ACTIONS[0][-1] and control['input_point'] == ACTIONS[0][2]
            and control['size'] == [1024, 768], 'Measured Secrets OK differs')
    stages[SECRETS]['paint'] = [row(f'line-{i}', text, bounds) for i, (text, bounds) in enumerate(SECRETS_LINES)]
    stages[SECRETS]['paint'].append(row('ok', 'OK', control['observed_ok_bounds']))

    name = 'my2833.hive-secrets-research-labels.private.json'
    labels = sealed(name)
    current = stages['MY2833']
    require(labels['native_turn'] == 733
            and labels['source_checkpoint_sha256'] == current['source']['checkpoint_sha256'],
            'Original Hive research definition source differs')
    current['source']['research_labels_sha256'] = files[name]['sha256']
    current['research_labels'] = labels['observed_definition_names']

    current = stages[AWARD]
    pending_name = 'pending-2201.ocr.private.json'
    pending = sealed(pending_name)
    require(pending['frame_sha256'] == files['pending-2201.png']['sha256'] == current['source']['frame_sha256'],
            'Pending Advanced Ecological Engineering OCR is not the named original frame')
    sealed('pending-2201.png', binary=True)
    require([ACTIONS[1][-1], 'OK'] in pending['measured_controls'], 'Measured original award OK differs')
    current['source']['paint_source_sha256'] = files[pending_name]['sha256']
    current['paint'] = [row(key, text, bounds) for key, (bounds, text) in
                        zip(('headline', 'technology'), pending['blocks'], strict=True)]
    current['paint'].append(row('ok', 'OK', ACTIONS[1][-1]))
    chooser = witness(CHOOSER, 'actual-cards')
    cards = chooser['first_card_row']
    require(chooser['viewport'] == [1024, 768] and [c['column'] for c in cards] == [0, 1],
            'Original two-card chooser differs')
    caption = chooser['caption']
    stages[CHOOSER]['paint'] = [row('caption', caption['painted_label'], caption['bounds'])]
    for card in cards:
        title, = card['title_rows']
        key = f"card-{card['column']}"
        stages[CHOOSER]['paint'].extend((row(key, title['painted_label'], card['card_bounds']),
                                         row(key + '-title', title['painted_label'], title['bounds'])))
    installed = witness(CITY, 'installed-elements')
    require(installed['size'] == [1024, 768], 'Original Base Control viewport differs')
    stages[CITY]['paint'] = [row(key, installed[field]['label'], installed[field]['bounds'])
                             for key, field in (('city-title', 'confirming_city_title'), ('facility', 'original_facility'))]
    stages[CITY]['paint'].append(row('ok', 'OK', installed['ok_bounds']))
    for identity in (AWARD, VERIFIED):
        current = stages[identity]
        data = witness(identity, 'late-gaian-city')
        require((data['native_turn'], data['year']) == (current['native']['turn'], current['year'])
                and data['base'] in raw[identity]['native']['bases']
                and data['faction_energy'] == {key: rel['energy'] for key, rel in
                                               raw[identity]['all_faction_diplomacy']['relationships'].items()},
                'Original Oak facility witness differs')
        current['city_witness'] = {key: data[key] for key in ('base', 'installed_facility_ids', 'labels')}
    for identity in MARKET:
        current = stages[identity]
        data = witness(identity, 'market-campaign', stem=identity.lower() if identity.startswith('MY') else identity)
        current['market_witness'] = market_witness(data, current, worlds[current['world']])

    current = stages['MY2841']
    data = witness('MY2841', 'supercollider-campaign', stem='my2841')
    require((data['native_turn'], data['year']) == (741, 2841), 'Original Supercollider clock differs')
    current['project_registry'] = {key: data[key] for key in (
        'project_name', 'project_location_slot', 'raw_location_slots', 'project_city_queues')}

    current = stages[VERIFIED]
    colony = witness(VERIFIED, 'colony-route')
    state = raw[VERIFIED]
    require((colony['native_turn'], colony['year']) == (741, 2841) and colony['viewport_size'] == [1024, 768]
            and colony['original_executable_sha256'] == CAMPAIGN_PROVENANCE['executable_sha256']
            and colony['session_sha256'] == SESSION_SHA and colony['selection'] == state['active_selection'],
            'Verified T740 colony route differs')
    grid = {tuple(t[1:3]): dict(zip(TILE_COLUMNS, t, strict=True)) for t in state['world_tiles']['tiles']}
    require(all(t == grid[t['x'], t['y']] for t in colony['native_tiles']), 'Scoped native map tile differs')
    actor, = [u for u in colony['gaian_actors_with_original_home'] if u['prototype_id'] == 64]
    glyph = witness(VERIFIED, 'oak-map-glyph', checkpoint=False)
    current.update(native_camera={('top_left_tile' if key == 'origin_tile' else key): value
                                  for key, value in colony['camera'].items()},
                   native_selection=colony['selection'], scoped_tiles=colony['native_tiles'],
                   recon_speeder_home=actor, oak_projected_tile_center=glyph['projected_tile_center'],
                   paint=[*colony['paint'], row('oak-map-glyph', glyph['painted_ocr'], glyph['glyph_bounds'])])
    for identity in (START, VERIFIED):
        name = identity + '.terminal.private.json'
        terminal = sealed(name)
        if identity == VERIFIED:
            anchor, state = current, raw[VERIFIED]
        else:
            native_name, frame_name = START + '.private.json', START + '.png'
            state = sealed(native_name)
            sealed(frame_name, binary=True)
            source = {'checkpoint_sha256': files[native_name]['sha256'], 'frame_sha256': files[frame_name]['sha256']}
            anchor = {'id': START, 'year': 2831, 'source': source, 'native': {'turn': state['native']['turn']}}
            receipt = START + '.market-campaign.private.json'
            opening_world = {'native': state['native'], 'relationships': state['all_faction_diplomacy']['relationships']}
            anchor['market_witness'] = market_witness(sealed(receipt), anchor, opening_world)
            source['market-campaign_sha256'] = files[receipt]['sha256']
        require('context' in terminal and terminal['world'] == state
                and terminal['native_checkpoint_sha256'] == anchor['source']['checkpoint_sha256']
                and terminal['frame_sha256'] == anchor['source']['frame_sha256']
                and terminal['original_executable_sha256'] == CAMPAIGN_PROVENANCE['executable_sha256'],
                'Direct original terminal differs')
        anchor['source']['terminal_source_sha256'] = files[name]['sha256']
        if identity == START:
            opening = anchor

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
           'market_anchors': [opening]}
    validate(doc)
    return doc


def validate(doc):
    """Check normalized T740 evidence without opening owner-private inputs."""
    require(doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['coordinates'] == COORDINATES and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA}, 'T740 scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(s['id'] for s in route) == ORDER and {s['world'] for s in route} == worlds.keys(),
            'Unexpected T740 route or world inventory')
    require(doc['original_inputs'] == [
        {'index': index, 'action': 'click', 'native_year': year, 'point': point}
        for index, year, point, _, _, _ in ACTIONS]
        and doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) for values in SAVES],
        'T740 inputs or save receipts differ')
    stages = {s['id']: s for s in route}
    for _, _, (x, y), identity, element, expected in ACTIONS:
        bounds, = [p['bounds'] for p in stages[identity]['paint'] if p['id'] == element]
        require(bounds == expected and bounds[0] <= x < bounds[2] and bounds[1] <= y < bounds[3],
                'Actual T740 input misses measured control')
    extra_keys = {
        SECRETS: {'ocr-lines_sha256', 'secrets-notice-elements_sha256'}, 'MY2833': {'research_labels_sha256'},
        AWARD: {'paint_source_sha256', 'late-gaian-city_sha256'}, CHOOSER: {'actual-cards_sha256'},
        'MY2841': {'supercollider-campaign_sha256'}, CITY: {'installed-elements_sha256'},
        VERIFIED: {'terminal_source_sha256', 'colony-route_sha256', 'late-gaian-city_sha256', 'oak-map-glyph_sha256'},
    }
    previous = None
    for stage in route:
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        settled = identity.startswith('MY')
        if settled:
            turn = int(identity[2:]) - 2100
            modal, base_count, unit_count = 0, 46 if turn == 741 else 47, len(native['units'])
        else:
            turn, modal, base_count, unit_count = NAMED[identity]
        keys = {'checkpoint_sha256', 'frame_sha256'} | extra_keys.get(identity, set())
        if settled:
            keys.add('paint_source_sha256')
        if identity in MARKET:
            keys.add('market-campaign_sha256')
        require(stage['year'] == 2100 + turn and native['turn'] == turn
                and stage['native'] == {'turn': turn, 'modal': modal, 'base_count': base_count,
                                        'unit_count': unit_count}
                and (len(native['bases']), len(native['units'])) == (base_count, unit_count)
                and [p['id'] for p in native['players'] if p['alive']] == [1, 2]
                and source.keys() == keys and all(SHA256.fullmatch(value) for value in source.values())
                and (not settled or source['paint_source_sha256'] == FOLLOW_ON_SHA),
                'Invalid T740 stage, native clock or source')
        paint = stage['paint']
        require(len({p['id'] for p in paint}) == len(paint), 'Duplicate measured T740 element')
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
        if identity in MARKET:
            validate_market(stage['market_witness'], world)
        if identity in (AWARD, VERIFIED):
            witness = stage['city_witness']
            base = witness['base']
            require(base in native['bases']
                    and (base['owner'], base['x'], base['y']) == (1, 4, 38)
                    and witness['installed_facility_ids'] == [3] and witness['labels']['3'] == 'Recycling Tanks',
                    'Direct Oak facility witness differs')

    def at(identity):
        return worlds[stages[identity]['world']]['native']

    (opening,) = doc['market_anchors']
    require(opening['id'] == START and opening['year'] == 2831 and opening['native'] == {'turn': 731}
            and opening['source'].keys() == {
                'checkpoint_sha256', 'frame_sha256', 'market-campaign_sha256', 'terminal_source_sha256'}
            and all(SHA256.fullmatch(value) for value in opening['source'].values()), 'Opening market source differs')
    validate_market(opening['market_witness'], worlds[stages['MY2831']['world']])
    require(stages[VERIFIED]['market_witness']['faction_energy']['player:2'] == 587, 'Final Hive treasury differs')

    for identity, target, labs, owns65, owns26 in (
        ('MY2832', 65, 623, False, False), (SECRETS, -1, 1361, True, False),
        (ACK, 27, 377, True, True), ('MY2833', 27, 377, True, True),
    ):
        p = at(identity)['players'][1]
        owned = p['owned_tech_ids']
        require((p['research_target'], p['research_accumulated'], 65 in owned, 26 in owned)
                == (target, labs, owns65, owns26), 'Hive Secrets research boundary differs')
    require(stages['MY2833']['research_labels'] == LABELS, 'Original Hive research definitions differ')
    for identity, target, labs, owns in (
        ('MY2839', 62, 92, False), (AWARD, -1, 100, True), (CHOOSER, -1, 100, True),
        (SELECTED, 78, 0, True), ('MY2840', 78, 0, True), ('MY2841', 78, 8, True),
    ):
        p = at(identity)['players'][0]
        require((p['research_target'], p['research_accumulated'], 62 in p['owned_tech_ids'])
                == (target, labs, owns), 'Original Advanced Ecological Engineering or Progenitor Psych differs')
    require(stages[AWARD]['paint'][1]['label'] == 'ADV. ECOLOGICAL ENGINEERING'
            and [p['label'] for p in stages[CHOOSER]['paint'] if p['id'] == 'card-0'] == ['PROGENITOR PSYCH']
            and [p['label'] for p in stages[CITY]['paint']] == ['RESPLENDENT OAK', 'RECYCLING TANKS', 'OK']
            and not stages[RETURN]['paint'], 'Original research or Base Control paint differs')
    for identity, project, minerals in (('MY2838', -3, 31), ('MY2839', 64, 0)):
        world = worlds[stages[identity]['world']]
        q, = [q for q in world['queues'] if q['owner'] == 1 and q['tile'] == [4, 38]]
        require((q['project'], q['minerals']) == (project, minerals), 'Observed Oak production differs')
    validate_city_loss(at('MY2840')['bases'], at('MY2841')['bases'])
    settled_bases = at('MY2841')['bases']
    require(at(VERIFIED)['bases'] == settled_bases, 'MY2841 verified Save Game roster differs')
    oak, = [b for b in settled_bases if (b['owner'], b['x'], b['y']) == (1, 4, 38)]
    require(oak['doctor_codes'] == [3, 3, 1], 'MY2841 saved Oak specialist codes differ')
    opened_bases = [base | {'doctor_codes': [3, 1, 1]} if base == oak else base for base in settled_bases]
    for identity in (CITY, RETURN):
        require(at(identity)['bases'] == opened_bases, 'MY2841 Base Control specialist witness differs')
    require(stages[CITY]['world'] == stages[RETURN]['world'],
            'Closing original MY2841 Base Control changed the opened world')
    actor = stages[VERIFIED]['recon_speeder_home']
    require((actor['runtime_id'], actor['owner'], actor['prototype_id'], actor['home_base_id']) == (57, 1, 64, 45)
            and {key: value for key, value in actor.items() if key != 'home_base_id'} in at(VERIFIED)['units'],
            'Direct compacted Recon Speeder home witness differs')
    witness = stages['MY2841']['project_registry']
    q, = witness['project_city_queues']
    require(witness['project_name'] == 'The Supercollider'
            and len(witness['raw_location_slots']) == 64
            and witness['raw_location_slots'][12] == witness['project_location_slot'] == -1
            and q in worlds[stages['MY2841']['world']]['queues']
            and (q['base_slot'], q['owner'], q['tile'], q['project'], q['minerals']) == (8, 2, [31, 1], -82, 170),
            'Observed final Supercollider queue or registry differs')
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
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T740 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    parser.add_argument('--expected-sha256', help='Accepted normalized archive digest, once independently pinned')
    args = parser.parse_args()
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(args.expected_sha256 is None or args.expected_sha256 == digest, 'Projected T740 digest differs')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
