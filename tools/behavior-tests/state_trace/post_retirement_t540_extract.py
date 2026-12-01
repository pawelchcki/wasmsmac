"""Extract the sealed original T540 continuation from owner-private receipts."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import stat

from original_locations import LOCAL, NATIVE, at_path, walk_geometry
from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, SHA256, world_hash
from state_trace.original_campaign_verify import require, verify
from state_trace.post_retirement_t510_extract import native_tile, read, row, state_reference
from state_trace.post_retirement_t520_extract import measured

MANIFEST_SHA = 'dd72d68f38fdb7608fefff389d88959ebf1af6092c18e7ec621dc351840a7244'
PROOF_SHA = 'a5b554b454873d1862cfa5b06c2e2378fb7f2ac249328f8f2644d705fd13212c'
WORKSHOP_SHA = 'f3d060953d5cd0b0760ae062131170f22446f49bfeddf072b9023bef42fe01e0'
ARCHIVE_SHA = 'aa22535c9e96a7e50a2640cab20891e1a23ab6dd943292aa12ffdabd77bc6fc5'


def project(root):
    campaign, saves = root / 'campaign', root / 'saves'
    seal = root / 'retirement-continuation-540-seal'
    for directory in (root, campaign, saves, seal):
        mode = directory.lstat()
        require(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.geteuid() and not mode.st_mode & 0o077,
                f'Expected owner-only directory: {directory.name}')
    manifest = read(seal / 'manifest.private.json', MANIFEST_SHA)
    proof = read(seal / 'post-retirement-follow-on-540.private.json', PROOF_SHA)
    workshop = read(seal / 'post-retirement-rover-formers-530-to-532.private.json', WORKSHOP_SHA)
    require(proof['workshop_and_terrain_separate_scope_sha256'] == WORKSHOP_SHA, 'Workshop proof digest differs')
    session = read(campaign / 'session.private.json')
    require(all(session[key] == expected for key, expected in CAMPAIGN_PROVENANCE.items()), 'Original session provenance differs')
    whole = verify(campaign, saves, 2641)

    def sealed(name, expected, binary=False):
        require(Path(name).name == name, 'Expected a direct seal entry')
        entry = manifest['files'][name]
        require(entry['sha256'] == expected and (seal / name).lstat().st_size == entry['bytes'], 'Seal entry digest or size differs')
        return read(seal / name, expected, binary=binary)

    worlds = {}
    settled = []
    for fact in proof['all_worlds']:
        year = fact['calendar']['year']
        receipt_hash, frame_hash = fact['checkpoint_sha256'], fact['frame_sha256']
        sample = sealed(f'my{year}.private.json', receipt_hash)
        sealed(f'my{year}-map.png', frame_hash, binary=True)
        require((sample['native_turn'], sample['year'], sample['completed_turns']) == (year - 2100, year, year - 2101), 'Settled calendar differs')
        require(sample['research_changes'] == fact['research_changes'], 'Settled research differs')
        require(next(obj for obj in sample['state']['queues'] if obj['base_slot'] == 26) == fact['tracked_city_queue'], 'Tracked city queue differs')
        require(next(obj for obj in sample['state']['queues'] if obj['base_slot'] == 0) == fact['capital_queue'], 'Capital queue differs')
        require([obj for obj in sample['state']['native']['units'] if obj['prototype_id'] == 67] == fact['actors_of_tracked_design'], 'Tracked actor roster differs')
        require(next(obj for obj in sample['state']['world_tiles']['tiles'] if obj[1:3] == [21, 67]) == fact['road_target'], 'Road target tile differs')
        hud = [measured(obj['id'], obj['painted_label'], obj['bounds']) for obj in fact['original_hud']]
        settled.append({'id': f'MY{year}', 'year': year, 'source': {'checkpoint_sha256': receipt_hash, 'frame_sha256': frame_hash},
                        'paint': hud, 'research_changes': sample['research_changes'], 'road_target': fact['road_target'],
                        **state_reference(sample['state'], worlds)})

    auxiliary = {name: sealed(name, digest) for name, digest in workshop['exact_auxiliary_proofs'].items()}
    explicit = auxiliary['campaign-530-former-production-and-hurry.elements.private.json']
    late_title = 'campaign-my2632-advanced-military-algorithms-breakthrough'
    late_picker = 'campaign-my2632-technology-chooser'
    retain = 'campaign-my2633-rover-formers-road-retained'

    def seen_elements(name, stage, frame):
        suffix = '.workshop.private.json'
        if name.endswith(suffix) and name.removesuffix(suffix) == stage:
            audit = auxiliary[name]
            require(audit['frame_sha256'] == frame, 'Workshop controls frame differs')
            return audit['measured_controls']
        if name.endswith('.elements.private.json') and name.removesuffix('.elements.private.json') == stage:
            audit = auxiliary[name]
            require(audit['frame_sha256'] == frame, 'Elements frame differs')
            return audit
        if name == 'pending-1576.elements.private.json' and stage == late_title:
            audit = auxiliary[name]
            require(audit['frame_sha256'] == frame, 'Award geometry frame differs')
            return audit
        if name == late_picker + '.fallback-elements.private.json' and stage == late_picker:
            audit = auxiliary[name]
            require(audit['frame_sha256'] == frame, 'Picker geometry frame differs')
            return audit
        return None

    def observed_geometry(stage, frame):
        entries = []
        native_widgets = []
        fingerprints = set()
        for name in auxiliary:
            if name == 'campaign-530-former-production-and-hurry.elements.private.json':
                audit = explicit.get(stage)
                if audit is not None and audit.get('frame_sha256') != frame:
                    raise ValueError(f'Original production paint frame differs: {stage}')
            else:
                audit = seen_elements(name, stage, frame)
            if audit is None:
                continue
            for _, path, label, _, space, bounds in walk_geometry(audit, ('rectangle',)):
                owner = at_path(audit, path[:-1])
                flags = {key: owner[key] for key in ('selected', 'focused', 'local_visible', 'subtree_visible')
                         if isinstance(owner, dict) and type(owner.get(key)) is bool}
                key = '/'.join(map(str, path))
                if isinstance(owner, dict):
                    label = next((owner[name] for name in ('observed', 'observed_label', 'painted_label')
                                  if isinstance(owner.get(name), str)), label)
                label = label or str(path[-1])
                if space in (LOCAL, NATIVE) or any(part in ('map_gui_tree', 'hud_gui_tree') for part in path):
                    native_widgets.append({'id': key, 'label': label, 'bounds': bounds, 'coordinate_space': space,
                                           'source_receipt_sha256': workshop['exact_auxiliary_proofs'][name], **flags})
                    continue
                fingerprint = (label, tuple(bounds), tuple(flags.items()))
                if fingerprint in fingerprints:
                    continue
                fingerprints.add(fingerprint)
                if not (0 <= bounds[0] < bounds[2] <= 1024 and 0 <= bounds[1] < bounds[3] <= 768):
                    raise ValueError(f'Original paint outside visible viewport: {stage} {name} {key} {space} {bounds}')
                entries.append(measured(key, label, bounds, **flags))
        return entries, native_widgets

    stages = []
    for step in workshop['checkpoints']:
        stem = step['source']
        native_sha, frame_sha = step['checkpoint_sha256'], step['frame_sha256']
        candidate = next(name for name, entry in manifest['files'].items()
                         if name in (stem + '.private.json', stem + '.terminal.private.json')
                         and entry['sha256'] == native_sha)
        payload = sealed(candidate, native_sha)
        if 'world' in payload:
            payload = payload['world']
        sealed(f'{stem}.png', frame_sha, binary=True)
        require(payload['native']['turn'] == step['native_turn'], 'Checkpoint native turn differs')
        require(payload['all_faction_diplomacy']['modal'] == step['native_modal'], 'Checkpoint native modal differs')
        require(next(city for city in payload['native']['bases'] if city['runtime_id'] == 0) == step['capital'], 'Capital native base differs')
        paint, widgets = observed_geometry(stem, frame_sha)
        stages.append({'id': stem, 'year': 2100 + payload['native']['turn'],
                       'source': {'checkpoint_sha256': native_sha, 'frame_sha256': frame_sha},
                       'paint': paint, 'native_widget_projections': widgets,
                       **state_reference(payload, worlds)})

    maritime = 'campaign-my2641-lal-maritime-control-center-authorization'
    paint_sha = proof['maritime_control_center_authorization_geometry_sha256']
    maritime_paint = sealed(maritime + '.elements.private.json', paint_sha)
    native_sha, frame_sha = maritime_paint['checkpoint_sha256'], maritime_paint['frame_sha256']
    payload = sealed(maritime + '.private.json', native_sha)
    sealed(maritime + '.png', frame_sha, binary=True)
    late_notice = {'id': maritime, 'year': 2641,
                   'source': {'checkpoint_sha256': native_sha, 'frame_sha256': frame_sha, 'paint_sha256': paint_sha},
                   'paint': [measured(f'glyph-{index}', label, bounds)
                             for index, (bounds, label) in enumerate(maritime_paint['glyphs'])]
                            + [measured('ok', 'OK', maritime_paint['ok_bounds'])],
                   **state_reference(payload, worlds)}
    require(len(stages) == 22 and len(settled) == 11, 'Unexpected original stage counts')
    birth_index = next(i for i, stage in enumerate(stages) if stage['id'] == 'campaign-my2632-rover-formers-birth')
    require(stages[-1]['id'] == retain, 'Final road stage differs')
    route = settled[:1] + stages[:birth_index] + settled[1:2] + stages[birth_index:-1] + settled[2:3] + stages[-1:]
    route += settled[3:-1] + [late_notice] + settled[-1:]

    def input_projection(row):
        return {key: row[key] for key in ('index', 'action', 'native_year', 'year', 'point', 'key') if key in row}

    actions = [input_projection(row) for row in workshop['original_control_actions']
               if row['action'] in ('click', 'key', 'turn-complete')]
    actions += [input_projection(row) for row in proof['original_actions']
                if row['action'] == 'click' and row.get('native_year') == 2641]
    last_two = whole['save_receipts'][-2:]
    require([entry['completed_turns'] for entry in last_two] == [530, 540], 'T530 and T540 Save Game receipts required')
    doc = {
        'version': 1, 'mode': 'one consecutive original campaign',
        'coordinates': {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]},
        'provenance': {key: session[key] for key in CAMPAIGN_PROVENANCE} | {
            'follow_on_proof_sha256': PROOF_SHA, 'workshop_proof_sha256': WORKSHOP_SHA, 'seal_sha256': MANIFEST_SHA,
            'auxiliary_original_proofs': workshop['exact_auxiliary_proofs'],
        },
        'route': route, 'worlds': worlds, 'original_inputs': actions, 'save_receipts': last_two,
        'draft_native': workshop['draft_native'], 'terrain_order_native': workshop['terrain_order_native'],
    }
    validate(doc)
    return doc


VIEWPORT = 'viewport-pixels-top-left'
MARITIME = 'campaign-my2641-lal-maritime-control-center-authorization'
MARITIME_PAINT_SHA = 'd2710f833e407fb3a78662b8cf21d43e649810dd0cedf83e388b7014a30d46a8'
TERRAIN_STAGES = (
    'campaign-my2632-rover-formers-birth', 'campaign-my2632-rover-formers-east',
    'campaign-my2632-rover-formers-road-ordered', 'campaign-my2633-rover-formers-road-retained',
)


def validate(doc):
    """Check normalized T540 evidence without opening private receipts."""
    provenance = dict(doc['provenance'])
    auxiliary = provenance.pop('auxiliary_original_proofs')
    require(doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and provenance == CAMPAIGN_PROVENANCE | {
                'follow_on_proof_sha256': PROOF_SHA, 'workshop_proof_sha256': WORKSHOP_SHA,
                'seal_sha256': MANIFEST_SHA}
            and doc['coordinates'] == {
                'world': 'original-map-tile', 'paint': VIEWPORT, 'viewport_size': [1024, 768]}
            and len(auxiliary) == 19 and all(SHA256.fullmatch(digest) for digest in auxiliary.values()),
            'T540 provenance or coordinate scope differs')
    route, worlds = doc['route'], doc['worlds']
    stages = {stage['id']: stage for stage in route}
    require(len(route) == len(stages) == 34
            and len(worlds) == 18 and {stage['world'] for stage in route} == worlds.keys()
            and len({stage['source']['checkpoint_sha256'] for stage in route}) == 24
            and len({stage['source']['frame_sha256'] for stage in route}) == 32
            and sum(len(stage['paint']) for stage in route) == 262, 'Unexpected T540 stage or evidence inventory')
    require(route[0]['id'] == 'MY2631' and route[-2]['id'] == MARITIME and route[-1]['id'] == 'MY2641'
            and [stage['id'] for stage in route if 'research_changes' in stage]
            == [f'MY{y}' for y in range(2631, 2642)], 'Unexpected T540 settlement sequence')
    widget_spaces = {LOCAL: 0, VIEWPORT: 0}
    projected_outside = 0
    for stage in route:
        is_notice = stage['id'] == MARITIME
        source = stage['source']
        native = worlds[stage['world']]['native']
        require(source.keys() == ({'checkpoint_sha256', 'frame_sha256', 'paint_sha256'} if is_notice
                                  else {'checkpoint_sha256', 'frame_sha256'})
                and all(SHA256.fullmatch(value) for value in source.values())
                and (not is_notice or source['paint_sha256'] == MARITIME_PAINT_SHA)
                and stage['year'] == (2641 if is_notice else 2100 + native['turn'])
                and (not is_notice or (native['turn'], stage['native']['modal']) == (540, 1))
                and stage['native']['modal'] in (0, 1, 2)
                and (stage['native']['turn'], stage['native']['base_count'], stage['native']['unit_count'])
                == (native['turn'], len(native['bases']), len(native['units'])), 'Invalid T540 stage boundary')
        for paint in stage['paint']:
            row(paint['id'], paint['label'], paint['bounds'])
        seen_widgets = set()
        for widget in stage.get('native_widget_projections', ()):
            key = widget['source_receipt_sha256'], widget['id']
            x0, y0, x1, y1 = widget['bounds']
            space = widget['coordinate_space']
            require(key not in seen_widgets and key[0] in auxiliary.values() and space in widget_spaces
                    and all(type(value) is int for value in widget['bounds'])
                    and x0 < x1 and y0 < y1
                    and all(type(widget[flag]) is bool for flag in
                            {'selected', 'focused', 'local_visible', 'subtree_visible'} & widget.keys()),
                    'Invalid or duplicate native widget projection')
            seen_widgets.add(key)
            widget_spaces[space] += 1
            if space == VIEWPORT and not (0 <= x0 < x1 <= 1024 and 0 <= y0 < y1 <= 768):
                projected_outside += 1
    require(widget_spaces == {LOCAL: 239, VIEWPORT: 213} and projected_outside == 3,
            'Native widget projection inventory differs')
    previous = None
    for stage in route:
        if 'research_changes' not in stage:
            continue
        players = worlds[stage['world']]['native']['players']
        changes = stage['research_changes']
        require(stage['native']['modal'] == 0 and len(stage['paint']) == 2
                and changes.keys() == {str(player['id']) for player in players}, 'Invalid settled HUD or research')
        if previous is not None:
            expected = {str(player['id']): {
                'acquired': sorted(set(player['owned_tech_ids']) - set(prior['owned_tech_ids'])),
                'target_before': prior['research_target'], 'target_after': player['research_target'],
            } for player, prior in zip(players, previous, strict=True)}
            require(changes == expected, 'Settled research differs from native players')
        require(stage['road_target'][1:3] == [21, 67], 'Settled road tile changed coordinates')
        previous = players
    for identity, receipt in zip(TERRAIN_STAGES, doc['terrain_order_native'], strict=True):
        stage = stages[identity]
        world = worlds[stage['world']]
        require(all(receipt[key] == stage['source'][key] for key in ('checkpoint_sha256', 'frame_sha256'))
                and (receipt['native_turn'], receipt['year'], receipt['modal'])
                == (stage['native']['turn'], stage['year'], stage['native']['modal'])
                and receipt['terrain_columns'][9] == 'items'
                and all(receipt['tiles'][key][1:3] == [x, 67] for key, x in (('19,67', 19), ('21,67', 21))),
                'Terrain receipt differs from its stage')
        actors = [{k: v for k, v in actor.items() if k != 'home_base_id'} for actor in receipt['actors']]
        require(actors == [actor for actor in world['native']['units'] if actor['prototype_id'] == 67],
                'Terrain receipt actor differs from its native stage')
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
    require([(r['completed_turns'], r['native_turn'], r['year'], r['filename']) for r in doc['save_receipts']]
            == [(530, 531, 2631, 'TRACE530.SAV'), (540, 541, 2641, 'TRACE540.SAV')]
            and all(r['byte_count'] > 0 and SHA256.fullmatch(r['sha256']) for r in doc['save_receipts']),
            'Invalid T530 or T540 save receipts')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original campaign bundle')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    args = parser.parse_args()
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(digest == ARCHIVE_SHA, 'Projected T540 normalized bytes differ from the accepted archive')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
