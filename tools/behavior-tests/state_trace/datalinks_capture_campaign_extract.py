"""Project the original Planetary Datalinks and Morgan Industries notices."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import stat

from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, SHA256, world_hash
from state_trace.original_campaign_grid import TILE_COLUMNS
from state_trace.original_campaign_verify import require
from state_trace.post_retirement_t510_extract import native_tile, read, row, state_reference
from state_trace.post_retirement_t520_extract import measured


ARCHIVE_SHA = '4c766f08b89eeb72c36e26204cc79a1a3bd02fa3649d53a24a85ca0d7cd0844f'
SESSION_SHA = '9640403d1475ff82f1a76a35454953b23857ed83894a7e723ea33addc8c48090'
DATALINKS = 'campaign-my2746-hive-planetary-datalinks-completion'
CAPTURE = 'campaign-my2746-hive-seizes-morgan-industries'
STAGES = (
    ('MY2745', 'my2745', '213d6c9f6cbcf0c4940c868bd2a51a691cfa2ef0d23ceb3dab957fa86ff4add5',
     '51ea0f912c32705680e2307385563bf115debb752447771a31724b3b15a3e819'),
    ('datalinks-completion', DATALINKS, '970702c945d30d71d644ec91ffcbf284b094fe9eec6899358929d7494d340894',
     '42048dbb95a96215b13021c01a377b6794a2a14c7a2fcc3582f04fe0360e7bb6'),
    ('morgan-industries-seizure', CAPTURE, '42b4f1e63c54d87a118d2ba623677128ec45a7ff9e549240494d0ebafca3ad6a',
     '2d6d1a0ef734a195d8116dd82e5d8d34596fc5eea0eb49326c6450465513d110'),
    ('MY2746', 'my2746', '5097098c8645adbbe89eb866b12c181796b6c759384b838fb85ecec2d5c6494b',
     '04e03dc62e5be307bc1715db2c18cf18babfaeffc446e794008a94fc7c94ada5'),
)
OCR = {
    DATALINKS: (1911, 1912, '98f8e890af4ff83da11d5eb595b7da490b8fa01db1e9c414e9321b7b617b6597'),
    CAPTURE: (1913, 1914, 'a6ab39b7eee714696fcbd3cd12def920f742f1454574595c290a2fa141bd8538'),
}
PROJECT = {
    DATALINKS: '52805de36ec430b729c7ca04d7524e2698faaf537409218337181bb63ff6beee',
    'my2746': '748836803d6fcfa437b810f4bfaa4d4511f120b849328898271b653e8893818d',
}
POSITIONS = ([1, 3], [37, 53])


def project(root):
    campaign = root / 'campaign'
    for directory in (root, campaign):
        mode = directory.lstat()
        require(stat.S_ISDIR(mode.st_mode) and mode.st_uid == os.geteuid() and not mode.st_mode & 0o077,
                f'Expected owner-only directory: {directory.name}')
    session = read(campaign / 'session.private.json', SESSION_SHA)
    require(all(session[key] == value for key, value in CAMPAIGN_PROVENANCE.items()), 'Original session differs')
    journal = [json.loads(line) for line in read(campaign / 'actions.private.jsonl', binary=True).splitlines()]
    actions = {entry['index']: entry for entry in journal}
    require(len(actions) == len(journal), 'Duplicate original journal entry')
    worlds, route = {}, []
    for identity, stem, checkpoint_sha, frame_sha in STAGES:
        settled = stem.startswith('my')
        frame = stem + ('-map.png' if settled else '.png')
        document = read(campaign / (stem + '.private.json'), checkpoint_sha)
        frame_data = read(campaign / frame, frame_sha, binary=True)
        state = document['state'] if settled else document
        source = {'checkpoint_sha256': checkpoint_sha, 'frame_sha256': frame_sha}
        paint, action, project_state = [], None, None
        if settled:
            paint = document['hud']['elements']
        else:
            pending, input_index, ocr_sha = OCR[stem]
            receipt = read(campaign / f'pending-{pending}.ocr.private.json', ocr_sha)
            sample = read(campaign / f'pending-{pending}.png', receipt['frame_sha256'], binary=True)
            source.update(paint_source_sha256=ocr_sha, paint_frame_sha256=receipt['frame_sha256'])
            paint = modal_paint(frame_data, sample, receipt)
            action = {key: actions[input_index][key] for key in ('index', 'action', 'native_year', 'point')}
        if stem in PROJECT:
            witness = read(campaign / f'{stem}.planetary-datalinks.private.json', PROJECT[stem])
            require(witness['checkpoint_sha256'] == checkpoint_sha and witness['frame_sha256'] == frame_sha
                    and witness['project_city_queue'] in state['queues'], 'Original Datalinks direct witness differs')
            source['project_source_sha256'] = PROJECT[stem]
            project_state = {key: witness[key] for key in ('project_name', 'project_location_slot', 'raw_location_slots',
                                                            'project_city_queue')}
        tiles = [next(row for row in state['world_tiles']['tiles'] if row[1:3] == xy) for xy in POSITIONS]
        route.append({
            'id': identity, 'year': 2745 if identity == 'MY2745' else 2746, 'source': source, 'paint': paint,
            'original_acknowledgment': action, 'project_witness': project_state, 'scoped_tiles': tiles,
            **state_reference(state, worlds),
        })
    doc = {
        'version': 1, 'mode': 'one consecutive original campaign',
        'coordinates': {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]},
        'provenance': CAMPAIGN_PROVENANCE | {'original_session_sha256': SESSION_SHA},
        'tile_columns': state['world_tiles']['tile_columns'], 'route': route, 'worlds': worlds,
    }
    validate(doc)
    return doc


def modal_paint(frame_data, sample, receipt):
    """Bind the OCR regions to equal RGB bytes in the named original frame."""
    from PIL import Image

    paint = []
    with Image.open(BytesIO(frame_data)) as reference, Image.open(BytesIO(sample)) as sampled:
        require(reference.size == sampled.size == (1024, 768), 'Original modal viewport differs')
        native_view, sampled_view = reference.convert('RGB'), sampled.convert('RGB')
        for category, identifier in (('blocks', 'notice'), ('measured_controls', 'ok')):
            for bounds, label in receipt[category]:
                element = measured(identifier, label, bounds)
                data = sampled_view.crop(bounds).tobytes()
                require(native_view.crop(bounds).tobytes() == data, 'Original modal measured crop differs')
                paint.append(element | {'crop_rgb_sha256': sha256(data).hexdigest()})
    return paint


ACTIONS = {
    DATALINKS: (2745, [511, 498], [182, 488, 840, 508]),
    CAPTURE: (2746, [511, 432], [182, 422, 840, 442]),
}
PAINT_FRAMES = {
    DATALINKS: '3b9c0af4ad15830bd601d879901d1bb9327b8484ce553e5c0fce8e4f00ec284b',
    CAPTURE: '768549ed0ec070ab68ec1ffaa5894b10de9e3f9c5bac75dc77a6e2a9ddcc3abc',
}


def validate(doc):
    """Check normalized Datalinks and capture evidence without private inputs."""
    require(doc['version'] == 1 and doc['mode'] == 'one consecutive original campaign'
            and doc['provenance'] == CAMPAIGN_PROVENANCE | {'original_session_sha256': SESSION_SHA}
            and doc['coordinates'] == {
                'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]}
            and doc['tile_columns'] == TILE_COLUMNS, 'Datalinks provenance or coordinate scope differs')
    route, worlds = doc['route'], doc['worlds']
    require(len(route) == len(worlds) == 4 and {stage['world'] for stage in route} == worlds.keys(),
            'Unexpected Datalinks stage or native world inventory')
    for i, (stage, spec) in enumerate(zip(route, STAGES, strict=True)):
        identity, stem, checkpoint_sha, frame_sha = spec
        source = {'checkpoint_sha256': checkpoint_sha, 'frame_sha256': frame_sha}
        modal = stem in OCR
        if modal:
            source.update(paint_source_sha256=OCR[stem][2], paint_frame_sha256=PAINT_FRAMES[stem])
        if stem in PROJECT:
            source['project_source_sha256'] = PROJECT[stem]
        world = worlds[stage['world']]
        native = world['native']
        turn = 645 if i < 3 else 646
        require(stage['id'] == identity and stage['year'] == (2745 if i == 0 else 2746)
                and stage['source'] == source and turn == native['turn']
                and stage['native'] == {'turn': turn, 'modal': int(modal), 'base_count': len(native['bases']),
                                        'unit_count': len(native['units'])}, 'Original Datalinks stage differs')
        paint = stage['paint']
        require([item['id'] for item in paint] == (['notice', 'ok'] if modal else ['turn-complete']),
                'Measured paint inventory differs')
        for element in paint:
            row(element['id'], element['label'], element['bounds'])
        if modal:
            native_year, point, bounds = ACTIONS[stem]
            require(stage['original_acknowledgment'] == {
                'index': OCR[stem][1], 'action': 'click', 'native_year': native_year, 'point': point}
                and paint[-1]['label'] == 'OK' and paint[-1]['bounds'] == bounds
                and source['paint_frame_sha256'] != frame_sha
                and all(SHA256.fullmatch(item['crop_rgb_sha256']) for item in paint),
                'Acknowledgment or regional RGB proof differs')
        else:
            require(stage['original_acknowledgment'] is None, 'Unrecorded Datalinks input')
        hive, = [q for q in world['queues'] if q['base_slot'] == 0]
        require((hive['owner'], hive['tile'], hive['project'], hive['minerals'])
                == (2, [1, 3], *[(-81, 293), (-81, 1), (145, 2), (145, 2)][i]), 'Hive queue differs')
        city, = [b for b in native['bases'] if b['runtime_id'] == 1]
        occupants = [(u['runtime_id'], u['owner'], u['prototype_name']) for u in native['units']
                     if [u['x'], u['y']] == [37, 53]]
        expected_city = (7, 37, 53, 15, 449) if i < 2 else (2, 37, 53, 14, 148)
        require((city['owner'], city['x'], city['y'], city['population'], city['project_id']) == expected_city
                and occupants == ([] if i < 2 else [(89, 2, 'Tachyon Squad Mk2')]),
                'Morgan Industries city or native occupants differ')
        witness = stage['project_witness']
        if stem in PROJECT:
            require(witness['project_name'] == 'The Planetary Datalinks'
                    and len(witness['raw_location_slots']) == 64
                    and witness['raw_location_slots'][11] == witness['project_location_slot'] == 0
                    and witness['project_city_queue'] == hive, 'Direct Datalinks registry differs')
        else:
            require(witness is None, 'Unmeasured Datalinks registry')
        tiles = stage['scoped_tiles']
        require(tuple(tile[1:3] for tile in tiles) == POSITIONS
                and all(len(tile) == len(TILE_COLUMNS) for tile in tiles)
                and [tile[7] for tile in tiles] == [2, 7 if i < 2 else 2], 'Scoped Datalinks terrain differs')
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
    parser.add_argument('--root', type=Path, required=True, help='Owner-only original campaign root')
    parser.add_argument('--out', type=Path, required=True, help='New normalized JSON file')
    args = parser.parse_args()
    data = (json.dumps(project(args.root), indent=2) + '\n').encode('utf-8')
    digest = sha256(data).hexdigest()
    require(digest == ARCHIVE_SHA, 'Projected Datalinks and capture normalized bytes differ from the accepted archive')
    with args.out.open('xb') as file:
        file.write(data)
    print(digest)


if __name__ == '__main__':
    main()
