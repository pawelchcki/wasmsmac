"""Extract the sealed original T750–T760 campaign episode."""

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
from state_trace.post_retirement_t710_extract import SESSION_SHA
from state_trace.post_retirement_t730_extract import chooser_paint, source_matches
from state_trace.post_retirement_t740_extract import market_witness, validate_market
from state_trace.post_retirement_t750_extract import validate_project

MANIFEST_SHA = '0374a7c411ad6c24f11a11cd9a3d073ff730495a1eccb23a54788332a90d493c'
FOLLOW_ON_SHA = '804866a2b7ef46048b8056b6b23a09a691d19483b2abef2c6996e42261917c65'
START = 'campaign-my2851-t750-verified-map'
AWARD = 'campaign-my2858-progenitor-psych-breakthrough'
CHOOSER = 'campaign-my2858-progenitor-psych-research-chooser'
SELECTED = 'campaign-my2858-organic-superlubricant-selected'
VERIFIED = 'campaign-my2861-t760-verified-map'
NAMED = {AWARD: (758, 1, 100), CHOOSER: (758, 1, 100), SELECTED: (758, 0, 100), VERIFIED: (761, 0, 106)}
ORDER = (*(f'MY{y}' for y in range(2851, 2858)), AWARD, CHOOSER, SELECTED,
         *(f'MY{y}' for y in range(2858, 2862)), VERIFIED)
COORDINATES = {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]}
SAVES = (
    (750, 751, 2851, 234588, '3723abee7f04628b9fc939eca685f591e680226b4af739b8ddd90eee0300f12b'),
    (760, 761, 2861, 235316, '269d0a35107da93c82bad09010ad4ce3193918cb8d371a73ced56b54b76c7351'),
)
SAVE_FIELDS = ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')
ACTIONS = (
    (2251, 2858, [512, 658], AWARD, 'ok', [252, 649, 772, 669]),
    (2252, 2858, [879, 278], CHOOSER, 'card-4', [791, 206, 970, 587]),
)
PROJECTS = {'MY2851': (8, 147, 36), AWARD: (8, 129, 113), 'MY2861': (8, 129, 170)}
MARKET = (AWARD, VERIFIED)
HIVE_LABS = (1332, 631, 1579, 855, 110, 1041, 298, 1690, 902, 146, 1120)


def validate_recon(stage, world):
    actors = stage['recon_speeders']
    require(stage['native_selection'] == {'mode': 0, 'selected_native_slot': -1}
            and [(a['runtime_id'], a['owner'], a['prototype_id'], a['home_base_id'], a['x'], a['y']) for a in actors]
            == [(55, 1, 64, 45, 6, 38), (83, 1, 64, 45, 4, 38)]
            and all(a['prototype_name'] == 'Recon Speeder' and a['order_code'] == 2
                    and {k: v for k, v in a.items() if k != 'home_base_id'} in world['native']['units'] for a in actors),
            'Direct Recon Speeder identity, home or selection differs')


def project(root):
    mode = root.lstat()
    require(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.geteuid() and not mode.st_mode & 0o077,
            'Expected an owner-only T760 seal directory')
    files = read(root / 'manifest.private.json', MANIFEST_SHA)['files']

    def sealed(name, binary=False):
        require(Path(name).name == name, 'Expected one sealed file name')
        entry = files[name]
        path = root / name
        require(path.lstat().st_size == entry['bytes'], 'Seal entry size differs')
        return read(path, entry['sha256'], binary=binary)

    proof_name = 'post-retirement-follow-on-760.private.json'
    require(files[proof_name]['sha256'] == FOLLOW_ON_SHA, 'Unexpected T760 follow-on receipt')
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
    require(stages.keys() == {f'MY{y}' for y in range(2851, 2862)}, 'Unexpected T760 settlement range')
    for stem in NAMED:
        name = stem + '.private.json'
        stage(stem, name, stem + '.png', sealed(name), [])

    current = stages[AWARD]
    pending_name = 'pending-2250.ocr.private.json'
    pending = sealed(pending_name)
    require(pending['frame_sha256'] == files['pending-2250.png']['sha256'] == current['source']['frame_sha256'],
            'Pending Progenitor Psych OCR is not the named original frame')
    sealed('pending-2250.png', binary=True)
    (bounds, label), = pending['measured_controls']
    current['source']['paint_source_sha256'] = files[pending_name]['sha256']
    current['paint'] = [row(key, text, bounds) for key, (bounds, text) in
                        zip(('headline', 'technology'), pending['blocks'], strict=True)]
    current['paint'].append(row('ok', label, bounds))
    stages[CHOOSER]['paint'] = chooser_paint(witness(CHOOSER, 'actual-cards'))
    for identity in MARKET:
        current = stages[identity]
        data = witness(identity, 'market-campaign')
        current['market_witness'] = market_witness(data, current, worlds[current['world']])
    for identity, expected in PROJECTS.items():
        current = stages[identity]
        data = witness(identity, 'supercollider-campaign', stem=identity.lower() if identity.startswith('MY') else identity)
        require((data['native_turn'], data['year']) == (current['native']['turn'], current['year']),
                'Original Supercollider clock differs')
        project_readback = {key: data[key] for key in ('project_name', 'project_location_slot', 'raw_location_slots',
                                                       'project_city_queues')}
        validate_project(project_readback, worlds[current['world']], expected)
        current['project_registry'] = project_readback

    current = stages[VERIFIED]
    state = raw[VERIFIED]
    colony = witness(VERIFIED, 'colony-route')
    require((colony['native_turn'], colony['year']) == (761, 2861) and colony['viewport_size'] == [1024, 768]
            and colony['original_executable_sha256'] == CAMPAIGN_PROVENANCE['executable_sha256']
            and colony['session_sha256'] == SESSION_SHA and colony['selection'] == state['active_selection'],
            'Verified T760 colony route differs')
    grid = {tuple(t[1:3]): dict(zip(TILE_COLUMNS, t, strict=True)) for t in state['world_tiles']['tiles']}
    require(all(t == grid[t['x'], t['y']] for t in colony['native_tiles']), 'Scoped native map tile differs')
    current.update(native_camera={('top_left_tile' if key == 'origin_tile' else key): value
                                  for key, value in colony['camera'].items()},
                   native_selection=colony['selection'], scoped_tiles=colony['native_tiles'],
                   recon_speeders=[u for u in colony['gaian_actors_with_original_home'] if u['prototype_id'] == 64],
                   paint=colony['paint'])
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
            anchor = {'id': START, 'year': 2851, 'source': source, 'native': {'turn': state['native']['turn']}}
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
    """Check normalized T760 evidence without opening owner-private inputs."""
    require(doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['coordinates'] == COORDINATES and doc['provenance'] == CAMPAIGN_PROVENANCE | {
                'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': FOLLOW_ON_SHA}, 'T760 scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(tuple(s['id'] for s in route) == ORDER and {s['world'] for s in route} == worlds.keys(),
            'Unexpected T760 route or world inventory')
    require(doc['original_inputs'] == [
        {'index': index, 'action': 'click', 'native_year': year, 'point': point}
        for index, year, point, *_ in ACTIONS]
        and doc['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) for values in SAVES],
        'T760 inputs or save receipts differ')
    stages = {s['id']: s for s in route}
    for _, _, (x, y), identity, element, expected in ACTIONS:
        bounds, = [p['bounds'] for p in stages[identity]['paint'] if p['id'] == element]
        require(bounds == expected and bounds[0] <= x < bounds[2] and bounds[1] <= y < bounds[3],
                'Actual T760 input misses measured control')
    extra_keys = {
        AWARD: {'paint_source_sha256'}, CHOOSER: {'actual-cards_sha256'},
        VERIFIED: {'terminal_source_sha256', 'colony-route_sha256'},
    }
    previous = None
    for stage in route:
        identity, source = stage['id'], stage['source']
        world = worlds[stage['world']]
        native = world['native']
        settled = identity.startswith('MY')
        turn, modal, unit_count = (int(identity[2:]) - 2100, 0, len(native['units'])) if settled else NAMED[identity]
        keys = {'checkpoint_sha256', 'frame_sha256'} | extra_keys.get(identity, set())
        if settled:
            keys.add('paint_source_sha256')
        if identity in MARKET:
            keys.add('market-campaign_sha256')
        if identity in PROJECTS:
            keys.add('supercollider-campaign_sha256')
        require(stage['year'] == 2100 + turn and native['turn'] == turn
                and stage['native'] == {'turn': turn, 'modal': modal, 'base_count': 46, 'unit_count': unit_count}
                and (len(native['bases']), len(native['units'])) == (46, unit_count)
                and [p['id'] for p in native['players'] if p['alive']] == [1, 2]
                and {(city['x'], city['y']) for city in native['bases'] if city['owner'] == 1} == {(0, 38), (4, 38)}
                and source.keys() == keys and all(SHA256.fullmatch(value) for value in source.values())
                and (not settled or source['paint_source_sha256'] == FOLLOW_ON_SHA),
                'Invalid T760 stage, native clock or source')
        paint = stage['paint']
        require(len({p['id'] for p in paint}) == len(paint), 'Duplicate measured T760 element')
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
        if identity in PROJECTS:
            validate_project(stage['project_registry'], world, PROJECTS[identity])

    def at(identity):
        return worlds[stages[identity]['world']]

    (opening,) = doc['market_anchors']
    require(opening['id'] == START and opening['year'] == 2851 and opening['native'] == {'turn': 751}
            and opening['source'].keys() == {
                'checkpoint_sha256', 'frame_sha256', 'market-campaign_sha256', 'terminal_source_sha256'}
            and all(SHA256.fullmatch(value) for value in opening['source'].values()), 'Opening market source differs')
    validate_market(opening['market_witness'], at('MY2851'))
    sites = {(b['x'], b['y']) for b in at('MY2851')['native']['bases']}
    require(len(sites) == 46 and all({(b['x'], b['y']) for b in world['native']['bases']} == sites
                                    for world in worlds.values()), 'Observed T760 city sites differ')
    changes = [(stage['year'], int(owner), tech) for stage in route
               for owner, change in stage.get('research_changes', {}).items() for tech in change['acquired']]
    require(changes == [(2858, 1, 78)], 'Unexpected new technology in T760 settled scope')
    observed = [at(f'MY{y}')['native']['players'][1] for y in range(2851, 2862)]
    require([(p['research_target'], p['research_accumulated']) for p in observed]
            == [(88, labs) for labs in HIVE_LABS], 'Hive target or native labs differ')
    for identity, target, labs, owns in (
        ('MY2857', 78, 104, False), (AWARD, -1, 110, True), (CHOOSER, -1, 110, True),
        (SELECTED, 68, 0, True), ('MY2858', 68, 0, True), ('MY2861', 68, 18, True),
        (VERIFIED, 68, 18, True),
    ):
        player = at(identity)['native']['players'][0]
        require((player['research_target'], player['research_accumulated'], 78 in player['owned_tech_ids'])
                == (target, labs, owns), 'Original Progenitor Psych or Organic Superlubricant readback differs')
    require([p['label'] for p in stages[AWARD]['paint']] ==
            ['OUR RESEARCHERS HAVE MADE A BREAKTHROUGH!', 'PROGENITOR PSYCH', 'OK']
            and [p['id'] for p in stages[CHOOSER]['paint'] if p['id'] in {f'card-{i}' for i in range(5)}]
            == [f'card-{i}' for i in range(5)]
            and [p['label'] for p in stages[CHOOSER]['paint'] if p['id'].startswith('card-4-title-')]
            == ['ORGANIC', 'SUPERLUBRICANT', '.'], 'Measured award or chooser differs')
    final = stages[VERIFIED]
    require(final['market_witness']['faction_energy']['player:2'] == 815, 'Final Hive treasury differs')
    validate_project(stages['MY2861']['project_registry'], at(VERIFIED), PROJECTS['MY2861'])
    validate_recon(final, at(VERIFIED))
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
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original T760 seal directory')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    parser.add_argument('--expected-sha256', help='Accepted normalized archive digest, once independently pinned')
    args = parser.parse_args()
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(args.expected_sha256 is None or args.expected_sha256 == digest, 'Projected T760 digest differs')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
