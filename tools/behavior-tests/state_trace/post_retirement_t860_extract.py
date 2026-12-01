"""Extract and validate the owner-sealed original Crossfire T850–T860 continuation."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import stat

from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, SHA256, world_hash
from state_trace.original_campaign_verify import require
from state_trace.post_retirement_t510_extract import native_tile, read, row, state_reference
from state_trace.post_retirement_t770_extract import validate_research_point
from state_trace.post_retirement_t840_extract import COORDINATES, SAVE_FIELDS, queue_fields

MANIFEST_SHA = 'cfd1d3cf1fc9e35a2287b68b2847af421d06a1a5fcbdbbd49ce1f2ea8ee5f277'
PROOF_SHA = '910b72bf407cda528f3cbf4b96fa170f1a6a6c5ace9327139f640f52bb504346'
SESSION_SHA = '9640403d1475ff82f1a76a35454953b23857ed83894a7e723ea33addc8c48090'
YEARS = tuple(range(2951, 2962))
START = 'campaign-my2951-t850-verified-map'
FINAL = 'campaign-my2961-t860-verified-map'
ORDER = ('MY2951', START, *(f'MY{y}' for y in YEARS[1:]), FINAL)
COUNTS = (194, 193, 195, 198, 200, 203, 204, 205, 207, 210, 211)
RESEARCH = 'research-observed-my2951-my2961.private.json'
PROOF = 'post-retirement-follow-on-860.private.json'
LABELS = {'40': 'Photon/Wave Mechanics', '88': 'Transcendent Thought'}
PROJECT_LABELS = {'29': 'Aerospace Complex', '93': 'The Living Refinery'}
PROJECT_FIELDS = ('original_catalogue_labels', 'project_id', 'project_location_slot', 'city_queues_and_names')
SAVES = (
    (850, 851, 2951, 238392, '59a4bade5b8655691aa565a3bdaadf90fa37a98156dee018fd08a49588d8e1b5'),
    (860, 861, 2961, 239276, '2e46700a8ee4bcdb96cddf761db46fc15ef930d057679b6878c599c7e2727950'),
)
PROVENANCE = CAMPAIGN_PROVENANCE | {'seal_sha256': MANIFEST_SHA, 'follow_on_proof_sha256': PROOF_SHA}
PROJECT_SUFFIX = '.living-refinery-and-aerospace.private.json'
SOURCES = {
    'session.private.json', PROOF, RESEARCH,
    *(f'TRACE{turn}.SAV' for turn in (850, 860)),
    *(f'save-{turn}.private.json' for turn in (850, 860)),
    *(f'save-860-{phase}.png' for phase in ('opened', 'named', 'confirmed')),
    *(f'my{year}{suffix}' for year in YEARS for suffix in ('.private.json', '-map.png', PROJECT_SUFFIX)),
    *(stem + suffix for stem in (START, FINAL) for suffix in ('.private.json', '.png', '.terminal.private.json')),
}


def manifest_files(manifest):
    files = manifest.get('files') if isinstance(manifest, dict) else None
    require(isinstance(files, dict) and files.keys() == SOURCES and len(files) == 49
            and all(isinstance(item, dict) and type(item.get('bytes')) is int and item['bytes'] > 0
                    and isinstance(item.get('sha256'), str) and SHA256.fullmatch(item['sha256'])
                    for item in files.values()), 'Invalid T860 sealed source inventory')
    require(files[PROOF]['sha256'] == PROOF_SHA and files['session.private.json']['sha256'] == SESSION_SHA,
            'Original T860 proof or session pin differs')
    return files


def action_links(stages, actions):
    """Bind explicit original journal points to the same-year pre-input HUD."""
    require(isinstance(actions, list) and (not actions or len(actions) == 10),
            'T860 turn clicks require the complete ten-turn journal series')
    links = []
    previous = -1
    for year, action in zip(YEARS[:-1], actions):
        require(isinstance(action, dict) and {'index', 'action', 'native_year', 'point'} <= action.keys()
                and action.keys() <= {'index', 'action', 'native_year', 'point', 'frame_sha256'}
                and action['action'] == 'turn-complete' and action['native_year'] == year
                and type(action['index']) is int and action['index'] > previous,
                'Invalid T860 Turn Complete receipt order or clock')
        if 'frame_sha256' in action:
            require(isinstance(action['frame_sha256'], str) and SHA256.fullmatch(action['frame_sha256']),
                    'Invalid T860 input-frame digest')
        identity = f'MY{year}'
        controls = [p for p in stages[identity]['paint']
                    if p['id'] == 'turn-complete' and p['label'] == 'TURN COMPLETE']
        point = action['point']
        require(len(controls) == 1 and isinstance(point, list) and len(point) == 2
                and all(type(pixel) is int for pixel in point), 'Invalid original T860 turn click geometry')
        left, top, right, bottom = controls[0]['bounds']
        require(left <= point[0] < right and top <= point[1] < bottom,
                'Original T860 click misses the measured Turn Complete control')
        links.append({'index': action['index'], 'stage': identity, 'element': 'turn-complete'})
        previous = action['index']
    return links


def journal_actions(proof):
    actions = proof.get('original_actions', [])
    require(isinstance(actions, list) and all(isinstance(a, dict) for a in actions), 'Invalid T860 action journal')
    rows = []
    for action in actions:
        if action.get('action') != 'turn-complete' or 'point' not in action:
            continue
        year = action.get('native_year', action.get('year'))
        if year not in YEARS[:-1]:
            continue
        require(action.get('year', year) == year, 'Original T860 journal clocks disagree')
        rows.append({'action': 'turn-complete', 'native_year': year, 'index': action.get('index'),
                     'point': action['point'], **{key: action[key] for key in ('frame_sha256',) if key in action}})
    # An unexported or incomplete series establishes no ten-click claim.
    return rows if len(rows) == 10 else []


def project(root):
    mode = root.lstat()
    require(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.geteuid() and not mode.st_mode & 0o077,
            'Expected an owner-only T860 seal directory')
    files = manifest_files(read(root / 'manifest.private.json', MANIFEST_SHA))

    def sealed(name, *, binary=False):
        entry = files[name]
        path = root / name
        require(path.lstat().st_size == entry['bytes'], f'T860 seal entry size differs: {name}')
        return read(path, entry['sha256'], binary=binary)

    proof, session = sealed(PROOF), sealed('session.private.json')
    require(all(session.get(key) == value for key, value in CAMPAIGN_PROVENANCE.items()),
            'Original T860 session differs')
    facts = proof['all_worlds']
    require(isinstance(facts, list) and len(facts) == len(YEARS), 'Invalid T860 annual proof census')
    worlds, stages, raw = {}, {}, {}

    def add(identity, state_name, frame_name, state, paint):
        sealed(frame_name, binary=True)
        require(identity not in stages, 'Duplicate T860 stage')
        stage = {'id': identity, 'year': 2100 + state['native']['turn'], 'paint': paint,
                 'source': {'checkpoint_sha256': files[state_name]['sha256'], 'frame_sha256': files[frame_name]['sha256']},
                 **state_reference(state, worlds)}
        stages[identity], raw[identity] = stage, state
        return stage

    for year, fact in zip(YEARS, facts, strict=True):
        stem, identity = f'my{year}', f'MY{year}'
        name, frame = f'{stem}.private.json', f'{stem}-map.png'
        for key, expected in (('native_world', name), ('map_frame', frame)):
            reference = fact[key]
            require(reference['source'] == expected and reference['sha256'] == files[expected]['sha256'],
                    'Original T860 annual source reference differs')
        record = sealed(name)
        calendar = {'year': year, 'native_turn': year - 2100, 'completed_turns': year - 2101}
        require(fact['calendar'] == calendar and all(record[key] == value for key, value in calendar.items())
                and record['research_changes'] == fact['research_changes'], 'T860 settled calendar or research differs')
        paint = [row(obj['id'], obj['painted_label'], obj['bounds']) for obj in fact['original_hud']
                 if obj['agrees_with_expected']]
        stage = add(identity, name, frame, record['state'], paint)
        stage['research_changes'] = record['research_changes']
        stage['source']['paint_source_sha256'] = PROOF_SHA
        project_name = stem + PROJECT_SUFFIX
        direct = sealed(project_name)
        require(direct['source_checkpoint'] == name and direct['source_frame'] == frame
                and direct['source_checkpoint_sha256'] == files[name]['sha256']
                and direct['source_frame_sha256'] == files[frame]['sha256']
                and direct['source_original_session_sha256'] == SESSION_SHA
                and (direct['native_turn'], direct['actual_year']) == (calendar['native_turn'], year),
                'T860 original direct named project receipt differs')
        stage['source']['living-refinery-and-aerospace_sha256'] = files[project_name]['sha256']
        stage['project_readback'] = {key: direct[key] for key in PROJECT_FIELDS}

    executable = CAMPAIGN_PROVENANCE['executable_sha256']
    for identity in (START, FINAL):
        name, frame = f'{identity}.private.json', f'{identity}.png'
        stage = add(identity, name, frame, sealed(name), [])
        terminal_name = f'{identity}.terminal.private.json'
        terminal = sealed(terminal_name)
        require(terminal['world'] == raw[identity]
                and terminal['native_checkpoint_sha256'] == stage['source']['checkpoint_sha256']
                and terminal['frame_sha256'] == stage['source']['frame_sha256']
                and terminal['original_executable_sha256'] == executable, 'T860 original terminal witness differs')
        stage['source']['terminal_source_sha256'] = files[terminal_name]['sha256']
        stage['terminal_context'] = terminal['context']

    research = sealed(RESEARCH)
    require((research['first_year'], research['last_year']) == (YEARS[0], YEARS[-1])
            and research['executable_sha256'] == executable and research['definitions_name_by_observed_id'] == LABELS
            and [point['year'] for point in research['points']] == list(YEARS), 'T860 direct annual research scope differs')
    for point in research['points']:
        year = point['year']
        require(point['checkpoint'] == f'my{year}.private.json', 'T860 direct annual research source differs')
        validate_research_point(point, stages[f'MY{year}'], raw[f'MY{year}']['native'])

    saves = []
    for turn, *_ in SAVES:
        edge = proof['sources_saves'][str(turn)]
        for kind, name in (('save', f'TRACE{turn}.SAV'), ('receipt', f'save-{turn}.private.json')):
            require(edge[kind]['source'] == name
                    and all(edge[kind][key] == files[name][key] for key in ('sha256', 'bytes')),
                    'Original T860 save proof reference differs')
        data, receipt = sealed(edge['save']['source'], binary=True), sealed(edge['receipt']['source'])
        require(len(data) == receipt['byte_count'] and sha256(data).hexdigest() == receipt['sha256'],
                'T860 sealed original Save Game differs')
        saves.append({key: receipt[key] for key in SAVE_FIELDS})
    for phase in ('opened', 'named', 'confirmed'):
        sealed(f'save-860-{phase}.png', binary=True)

    actions = journal_actions(proof)
    result = {'version': 1, 'mode': 'one consecutive original campaign', 'coordinates': COORDINATES,
              'provenance': PROVENANCE, 'route': [stages[key] for key in ORDER], 'worlds': worlds,
              'original_inputs': actions, 'input_control_links': action_links(stages, actions),
              'save_receipts': saves,
              'research_source': {'source_sha256': files[RESEARCH]['sha256'], 'definition_labels': LABELS}}
    validate(result)
    return result


def validate_world(identity, world):
    native = world['native']
    require(world_hash(world) == identity and SHA256.fullmatch(world['tile_grid_sha256'])
            and native['map'] == {'width': 40, 'height': 80}
            and [p['id'] for p in native['players']] == list(range(1, 8))
            and [p['id'] for p in native['players'] if p['is_human']] == [1]
            and [p['id'] for p in native['players'] if p['alive']] == [1, 2]
            and world['relationships'].keys() == {f'player:{i}' for i in range(1, 8)},
            'Original T860 native world or factual slots differ')
    designs = {entry['slot'] for entry in world['prototype_registry']}
    require(len(designs) == len(world['prototype_registry'])
            and all(unit['prototype_id'] in designs for unit in native['units']), 'Invalid T860 native definitions')
    for domain in ('bases', 'units'):
        actors, locations = native[domain], world['entity_locations'][domain]
        require(len(actors) == len(locations) == len({actor['runtime_id'] for actor in actors}),
                f'Incomplete T860 native {domain}')
        for actor, location in zip(actors, locations, strict=True):
            x, y = actor['x'], actor['y']
            require(native_tile(x, y) and actor['owner'] in range(8)
                    and (actor['runtime_id'], actor['owner'], [x, y])
                    == (location['native_slot'], location['owner'], location['tile'])
                    and 0 <= location['tile_visibility_mask'] <= 255, 'T860 native location differs')
    require(len(world['queues']) == len(native['bases']), 'Incomplete T860 native queues')
    for base, queue in zip(native['bases'], world['queues'], strict=True):
        require((base['runtime_id'], base['owner'], [base['x'], base['y']], base['project_id'], base['raw_minerals'])
                == (queue['base_slot'], queue['owner'], queue['tile'], queue['project'], queue['minerals'])
                and isinstance(queue['waiting'], list)
                and base['workers'] == base['population'] - base['specialists'], 'T860 native city fields differ')


def validate_project(readback, world, year):
    queues = readback['city_queues_and_names']
    witnesses = {
        'Proletarian Knot': (7, 2, [31, 1]),
        'Society Grid': (26, 2, [17, 13]),
        'Children of Earth': (39, 1, [0, 38]),
        'Resplendent Oak': (40, 1, [4, 38]),
    }
    require(readback.keys() == set(PROJECT_FIELDS) and readback['original_catalogue_labels'] == PROJECT_LABELS
            and readback['project_id'] == 93 and readback['project_location_slot'] == 26 and len(queues) == 4
            and {q['city_name']: (q['base_slot'], q['owner'], q['tile']) for q in queues} == witnesses
            and all(queue_fields(q) in world['queues'] for q in queues), 'T860 named project or queue differs')
    children, = [q for q in queues if q['city_name'] == 'Children of Earth']
    require((children['project'], children['minerals'], children['installed_facilities'])
            == (-29, 49 + year - 2951, [1, 3, 4, 6, 7]), 'T860 Aerospace Complex queue, stock or facilities differ')
    require(all(q['installed_facilities'] is None or (
        isinstance(q['installed_facilities'], list)
        and q['installed_facilities'] == sorted(set(q['installed_facilities']))
        and all(type(f) is int and 0 <= f < 96 for f in q['installed_facilities'])) for q in queues),
        'T860 original facility readback differs')


def validate(document):
    """Validate normalized evidence offline without the owner seal."""
    require(isinstance(document, dict) and document.keys() == {
        'version', 'mode', 'coordinates', 'provenance', 'route', 'worlds', 'original_inputs',
        'input_control_links', 'save_receipts', 'research_source',
    } and document['version'] == 1 and document['mode'] == 'one consecutive original campaign'
        and document['coordinates'] == COORDINATES and document['provenance'] == PROVENANCE, 'T860 scope differs')
    stages, worlds = document['route'], document['worlds']
    require(isinstance(stages, list) and isinstance(worlds, dict)
            and all(isinstance(stage, dict) and isinstance(stage.get('world'), str) for stage in stages)
            and tuple(stage.get('id') for stage in stages) == ORDER
            and {stage['world'] for stage in stages} == worlds.keys(), 'Unexpected T860 route and world inventory')
    by_id = {stage['id']: stage for stage in stages}
    require(document['input_control_links'] == action_links(by_id, document['original_inputs'])
            and document['save_receipts'] == [dict(zip(SAVE_FIELDS, values, strict=True)) for values in SAVES],
            'T860 links or save receipts differ')
    research = document['research_source']
    require(research.keys() == {'definition_labels', 'source_sha256'} and research['definition_labels'] == LABELS
            and SHA256.fullmatch(research['source_sha256']), 'T860 research source differs')
    for identity, world in worlds.items():
        validate_world(identity, world)
    previous = None
    for stage in stages:
        identity, year, source = stage['id'], stage['year'], stage['source']
        annual = identity.startswith('MY')
        expected_sources = {'checkpoint_sha256', 'frame_sha256'} | (
            {'paint_source_sha256', 'living-refinery-and-aerospace_sha256'} if annual else {'terminal_source_sha256'})
        world = worlds[stage['world']]
        native = world['native']
        require(year in YEARS and native['turn'] == year - 2100
                and stage['native'] == {'turn': year - 2100, 'modal': 0, 'base_count': 41,
                                        'unit_count': COUNTS[year - YEARS[0]]}
                and (len(native['bases']), len(native['units'])) == (41, stage['native']['unit_count'])
                and source.keys() == expected_sources and all(SHA256.fullmatch(v) for v in source.values()),
                'T860 native clock, census or source differs')
        if not annual:
            expected_year = YEARS[0] if identity == START else YEARS[-1]
            require(year == expected_year and stage['world'] == by_id[f'MY{year}']['world']
                    and stage['paint'] == [] and stage['terminal_context'] == {
                        'turn': native['turn'], 'modal_flag': 0, 'human_mask': 2, 'alive_mask': 7,
                        'base_count': 41, 'unit_count': stage['native']['unit_count'],
                    }, 'Original T860 terminal save edge differs')
            continue
        require(identity == f'MY{year}' and source['paint_source_sha256'] == PROOF_SHA
                and len(stage['paint']) == 2 and {(p['id'], p['label']) for p in stage['paint']}
                == {('mission-year', f'MISSION YEAR {year}'), ('turn-complete', 'TURN COMPLETE')},
                'Original T860 annual paint scope differs')
        for painted in stage['paint']:
            require(all(type(v) is int for v in painted['bounds'])
                    and painted == row(painted['id'], painted['label'], painted['bounds']),
                    'Original T860 measured HUD rectangle differs')
        players = native['players']
        require(previous is None or all(p['owned_tech_ids'] == old['owned_tech_ids']
                    for p, old in zip(players, previous, strict=True)), 'Unexpected T860 owned-technology change')
        require(stage['research_changes'] == {
            str(p['id']): {'acquired': [], 'target_before': old['research_target'], 'target_after': p['research_target']}
            for p, old in zip(players, previous if previous is not None else players, strict=True)
        }, 'T860 annual research differs')
        validate_project(stage['project_readback'], world, year)
        previous = players
    final_players = worlds[by_id[FINAL]['world']]['native']['players']
    require([(p['research_target'], p['research_accumulated']) for p in final_players[:2]]
            == [(40, 113), (88, 2030)], 'Original T860 final native research differs')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, help='Owner-only original T860 seal directory')
    parser.add_argument('--out', type=Path, help='New normalized JSON file outside the seal')
    parser.add_argument('--validate', type=Path, help='Validate a normalized archive without opening an owner seal')
    parser.add_argument('--expected-sha256', help='Independently accepted normalized archive SHA-256')
    args = parser.parse_args()
    require(bool(args.validate) != bool(args.root) and bool(args.out) == bool(args.root),
            'Choose normalized validation or extraction with an output path')
    if args.validate:
        data = args.validate.read_bytes()
        validate(json.loads(data))
    else:
        require(not args.out.resolve().is_relative_to(args.root.resolve()), 'Output must be outside the owner seal')
        data = (json.dumps(project(args.root), indent=2) + '\n').encode()
    digest = sha256(data).hexdigest()
    require(args.expected_sha256 is None or args.expected_sha256 == digest, 'Normalized T860 digest differs')
    if args.out:
        with args.out.open('xb') as entry:
            entry.write(data)
    print(digest)


if __name__ == '__main__':
    main()
