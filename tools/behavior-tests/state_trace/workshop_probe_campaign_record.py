#!/usr/bin/env python3
"""Normalize a played original Workshop Probe design through production and movement."""

import argparse
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from state_trace.lal_barter_campaign_record import action_projection, append_world, rectangles, source_point
from state_trace.lal_organic_council_record import validate_world
from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE, ORIGINAL_SOURCE, SHA256, sha, world_hash
from state_trace.original_campaign_verify import read, require


SOURCE_SAVE = 'aee5e3cfda30e00816d5b32cdaa2568f6b06331c22233eaf0449a43c031731d4'
STAGES = (
    ('stock-probe', 'campaign-250-stock-probe', 251),
    ('armor-picker', 'campaign-250-probe-armor-picker', 251),
    ('armored-draft', 'campaign-250-synthmetal-probe-draft', 251),
    ('design-applied', 'campaign-250-probe-applied', 251),
    ('capital-before', 'campaign-250-probe-capital-before', 251),
    ('production-picker', 'campaign-250-probe-production-picker', 251),
    ('production-highlight', 'campaign-250-probe-production-highlight', 251),
    ('production-selected', 'campaign-250-probe-queued', 251),
    ('hurry-offer', 'campaign-250-probe-hurry', 251),
    ('hurry-selected', 'campaign-250-probe-hurry-selected', 251),
    ('hurry-paid', 'campaign-250-probe-funded', 251),
    ('return-to-map', 'campaign-250-probe-map-before-turn', 251),
    ('completed-production', 'campaign-probe-birth-selected', 252),
    ('first-movement', 'campaign-probe-first-move', 252),
)
ACTIONS = {
    741: [205, 729], 742: [295, 402], 743: [400, 216], 744: [295, 499], 745: [295, 525],
    746: 'ctrl+b', 747: [206, 301], 748: [567, 354], 749: [187, 724], 750: [377, 219], 751: [561, 515],
    752: [187, 743], 753: [390, 407], 754: [512, 459], 755: 'Escape', 758: 'KP_Left',
}
DRAFTS = {'stock-probe': (6, 0), 'armored-draft': (6, 1), 'design-applied': (127, 1)}
CITY_PAINT = {'city-title': ('text', [401, 590, 623, 614]), 'change': ('button', [139, 714, 237, 734]),
              'hurry': ('button', [139, 736, 237, 756])}
ARMOR_CARD = [351, 172, 456, 263]
APPLY = [243, 489, 348, 509]
PRODUCTION_OK = [512, 505, 612, 525]
HURRY_OK = [212, 450, 809, 470]
HUD = [19, 642, 122, 657]


def element(identifier, label, role, bounds, **fields):
    return dict(id=identifier, label=label, role=role, bounds=bounds, **fields)


def measured(directory, name, frame_sha256):
    path = directory / name
    data = read(path)
    require(data['frame_sha256'] == frame_sha256, 'Original paint and stage frame provenance differ')
    return data, sha(path)


def extract_paint(directory, route):
    points = {row['id']: row for row in route}
    for key in DRAFTS:
        row = points[key]
        native, receipt = measured(directory, row['checkpoint'] + '.workshop.private.json', row['source']['frame_sha256'])
        name = {'stock-probe': 'armor', 'armored-draft': 'apply', 'design-applied': 'done'}[key]
        if key == 'design-applied':
            paint, paint_source = measured(directory, row['checkpoint'] + '.elements.private.json', row['source']['frame_sha256'])
            rectangle = paint[name]
            row['source']['paint_sha256'] = paint_source
        else:
            rectangle = native['measured_controls'][name]['painted_bounds']
        row['paint'] = [element(name, name.upper(), 'option' if name == 'armor' else 'button', rectangle)]
        row['draft'] = native['draft']
        row['source']['draft_sha256'] = receipt
    armor = points['armor-picker']
    native, receipt = measured(directory, armor['checkpoint'] + '.elements.private.json', armor['source']['frame_sha256'])
    chosen = next(cell for cell in native['cells'] if (cell['row'], cell['column']) == (0, 1))
    armor['paint'] = [element('armor-picker', 'Armor picker', 'panel', native['frame']),
                      element('synthmetal', 'SYNTHMETAL', 'option', chosen['bounds'])]
    armor['source']['paint_sha256'] = receipt
    glyph, glyph_proof = measured(directory, armor['checkpoint'] + '.synthmetal.private.json', armor['source']['frame_sha256'])
    armor['paint'].append(element('synthmetal-label', glyph['label'], 'text', glyph['bounds']))
    armor['source']['glyph_sha256'] = glyph_proof
    city_path = directory / 'campaign-250-probe-city-paint.elements.private.json'
    city = read(city_path)
    for key in ('capital-before', 'production-picker', 'production-highlight', 'production-selected', 'hurry-paid'):
        row = points[key]
        observed = city[row['checkpoint']]
        require(observed['frame_sha256'] == row['source']['frame_sha256'], 'Original picker and stage frame provenance differ')
        row['source']['paint_sha256'] = sha(city_path)
        if key in ('production-picker', 'production-highlight'):
            row['paint'] = [element('design-card', observed['label'], 'option', observed['bounds'],
                                    native_id=observed['id'], native_index=observed['native_catalogue_index'], selected=observed['selected']),
                            element('design-card-glyph', observed['label'], 'text', observed['glyph_bounds']),
                            element('production-ok', 'OK', 'button', observed['ok'])]
            if observed['selected']:
                row['paint'].append(element('focus', observed['label'], 'selection-highlight', observed['focus_bounds']))
        else:
            row['paint'] = [element('city-title', "GAIA'S LANDING", 'text', observed['title']),
                            element('change', 'CHANGE', 'button', observed['change']), element('hurry', 'HURRY', 'button', observed['hurry'])]
    for key in ('hurry-offer', 'hurry-selected'):
        quote = points[key]
        body, receipt = measured(directory, quote['checkpoint'] + '.elements.private.json', quote['source']['frame_sha256'])
        require('422' in body['choices'][1]['label'], 'Original Hurry cost missing from measured choice')
        labels = ('NEVER MIND.', 'SPEND 422 ENERGY CREDITS.', 'MAKE PARTIAL PAYMENT.')
        quote['paint'] = [element(f'hurry-option-{index}', label, 'option', data['bounds'], selected=data['selected'])
                          for index, (label, data) in enumerate(zip(labels, body['choices'], strict=True))]
        quote['paint'].append(element('hurry-ok', 'OK', 'button', body['ok']))
        quote['source']['paint_sha256'] = receipt
    hud_path = directory / 'campaign-probe-map-hud.elements.private.json'
    hud = read(hud_path)
    for key in ('completed-production', 'first-movement'):
        row = points[key]
        name = hud[row['checkpoint']]
        require(name['frame_sha256'] == row['source']['frame_sha256'], 'Original Probe HUD and stage frame provenance differ')
        row['paint'] = [element('probe-hud-label', name['label'], 'text', name['bounds'])]
        row['source']['paint_sha256'] = sha(hud_path)


def extract(root):
    require(root.stat().st_mode & 0o077 == 0, 'Original sources require owner-only storage')
    directory = root / 'campaign'
    worlds, route = {}, []
    for identity, stem, turn in STAGES:
        refs, payload = source_point(directory, stem)
        require(payload['native']['turn'] == turn, 'Private original native year differs')
        route.append(dict(id=identity, checkpoint=stem, native_turn=turn, year=2100 + turn, source=refs,
                          world=append_world(worlds, payload), active_selection=payload['active_selection'], paint=[]))
    extract_paint(directory, route)
    movement_path = directory / 'campaign-probe-first-move-study.private.json'
    receipt = read(movement_path)
    for proof, row in zip(receipt['source_hashes'], route[-2:], strict=True):
        require((proof['frame_sha256'], proof['native_source_sha256']) == (row['source']['frame_sha256'], row['source']['checkpoint_sha256']),
                'Private original Probe movement proof differs')
    catalog = directory / 'campaign-250-probe-production-picker.measured.private.json'
    listed = read(catalog)
    require(listed['source_sha256'] == route[5]['source']['frame_sha256'], 'Private original catalogue source differs')
    save_proof = read(directory / 'save-250.private.json')
    save = root / 'saves/TRACE250.SAV'
    require(save.stat().st_mode & 0o077 == 0 and sha(save) == save_proof['sha256'], 'Private original source save differs')
    journal = [json.loads(line) for line in (directory / 'actions.private.jsonl').read_text().splitlines()]
    finish, settled = journal[756:758]
    require(finish['action'] == 'turn-complete' and settled['action'] == 'settled', 'Private original turn action differs')
    session_file = directory / 'session.private.json'
    session = read(session_file)
    return dict(version=1, mode='one consecutive original campaign',
                session_provenance={key: session[key] for key in CAMPAIGN_PROVENANCE} | {'session_receipt_sha256': sha(session_file)},
                source_save={key: save_proof[key] for key in ('completed_turns', 'native_turn', 'year', 'byte_count', 'sha256')},
                coordinates={'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]},
                worlds=worlds, route=route, actions=[action_projection(directory, journal, index) for index in ACTIONS],
                production_catalogue={'visible_index': 6, 'native_design': listed['picker']['options'][6], 'source_sha256': sha(catalog)},
                round={'clicked': finish['point'], 'year_before_after': [finish['year'], settled['year']],
                       'completed_turns': settled['completed'], 'frame_sha256': sha(directory / Path(finish['frame']).name)},
                movement={'native_actor_before_after': receipt['actor_before_after'], 'source_sha256': sha(movement_path)})


def validate_paint(route):
    rows = {point['id']: {elt['id']: elt for elt in point['paint']} for point in route}
    expect_rectangles = {
        'stock-probe': {'armor': [243, 360, 348, 451]}, 'armor-picker': {'armor-picker': [239, 168, 784, 546], 'synthmetal': ARMOR_CARD,
                                                                     'synthmetal-label': [369, 176, 439, 183]},
        'armored-draft': {'apply': APPLY}, 'design-applied': {'done': [243, 515, 348, 535]},
        'hurry-offer': {'hurry-option-0': [212, 376, 809, 396], 'hurry-option-1': [212, 398, 809, 418],
                        'hurry-option-2': [212, 420, 809, 440], 'hurry-ok': HURRY_OK},
    }
    expect_rectangles['hurry-selected'] = expect_rectangles['hurry-offer']
    for name in ('capital-before', 'production-selected', 'hurry-paid'):
        expect_rectangles[name] = {key: rectangle for key, (_, rectangle) in CITY_PAINT.items()}
    for name in ('production-picker', 'production-highlight'):
        expect_rectangles[name] = {'design-card': [311, 177, 443, 282], 'design-card-glyph': [324, 184, 427, 193],
                                   'production-ok': PRODUCTION_OK}
    expect_rectangles['production-highlight']['focus'] = [312, 178, 442, 281]
    for name in ('completed-production', 'first-movement'):
        expect_rectangles[name] = {'probe-hud-label': HUD}
        require(rows[name].get('probe-hud-label', {}).get('label') == 'ROVER PROBE TEAM', 'Original deployed Probe HUD name differs')
    require(all(expected == {key: element['bounds'] for key, element in rows[name].items()}
                for name, expected in expect_rectangles.items()) and not rows['return-to-map'], 'Original Workshop/city painted geometry differs')
    for name, selected in (('production-picker', False), ('production-highlight', True)):
        card = rows[name]['design-card']
        require((card['native_id'], card['native_index'], card['label'], card['selected']) == (127, 6, 'ROVER PROBE TEAM', selected),
                'Original Probe card choice or focus differs')
    for name, selected in (('hurry-offer', 0), ('hurry-selected', 1)):
        require(rows[name]['hurry-option-1']['label'] == 'SPEND 422 ENERGY CREDITS.'
                and [index for index in range(3) if rows[name][f'hurry-option-{index}']['selected']] == [selected],
                'Original Hurry quote or selected option differs')


def validate_native(document, route):
    current = {row['id']: document['worlds'][row['world']] for row in route}
    stock, draft, applied = [current[key] for key in DRAFTS]
    prototypes = {design['slot']: design for design in applied['prototype_registry']}
    probe = dict(slot=127, name='Rover Probe Team', chassis=1, weapon=21, armor=1, reactor=1,
                 capacity=0, cost=6, abilities=0, obsolete=0, flags=261, prototyped=True)
    require(127 not in {design['slot'] for design in stock['prototype_registry']}
            and stock['prototype_registry'] == draft['prototype_registry'] and prototypes.get(127) == probe
            and [design for design in applied['prototype_registry'] if design['slot'] != 127] == stock['prototype_registry'],
            'Original Workshop design allocation differs')
    for row in route:
        key = row['id']
        if key in DRAFTS:
            expected_slot, armor = DRAFTS[key]
            require(row['draft'] == dict(slot=expected_slot, chassis_id=1, weapon_id=21, armor_id=armor, reactor_id=1,
                                          ability_flags=0, custom_name=''), 'Original draft component transition differs')
        if row['native_turn'] == 251:
            actual = current[key]['native']
            require(actual['players'] == stock['native']['players'] and actual['units'] == stock['native']['units'],
                    'Original same-year actor or faction changed before production')
    for name, project, minerals, energy in (
        ('capital-before', 0, 0, 508), ('production-selected', 127, 0, 508), ('hurry-offer', 127, 0, 508),
        ('hurry-selected', 127, 0, 508),
        ('hurry-paid', 127, 48, 86), ('return-to-map', 127, 48, 86), ('completed-production', 127, 0, 88),
    ):
        world = current[name]
        queue = world['queues'][0]
        require(queue == dict(base_slot=0, owner=1, tile=[19, 67], project=project, waiting=[], minerals=minerals)
                and world['relationships']['player:1']['energy'] == energy, 'Original capital project, funding or payment differs')
    before = current['return-to-map']['native']['units']
    birth = current['completed-production']['native']['units']
    moved = current['first-movement']['native']['units']
    have, had = Counter((unit['owner'], unit['prototype_id']) for unit in birth), Counter((unit['owner'], unit['prototype_id']) for unit in before)
    require(have - had == {(1, 127): 1} and had - have == {(5, 322): 1}
            and before[48]['owner'] == 0 and before[48]['prototype_id'] == 8,
            'Original unit identity birth or concurrent settled actor census differs')
    require(moved[:48] == birth[:48] and birth[48] == dict(runtime_id=48, owner=1, x=19, y=67,
            prototype_id=127, prototype_name='Rover Probe Team', damage=0, order_code=0, movement_spent=0, work=0)
            and moved[48] == birth[48] | {'x': 17, 'movement_spent': 3}, 'Original Probe birth or first tile movement differs')
    movement = document['movement']
    require(movement['native_actor_before_after'] == [birth[48], moved[48] | {'home_base_id': 0}]
            and SHA256.fullmatch(movement['source_sha256']) and all(row['active_selection'] == {'mode': 1, 'selected_native_slot': 48}
                for row in route[-2:]), 'Original deployed Probe home or selected identity differs')


def validate(document):
    require(document['version'] == 1 and document['mode'] == 'one consecutive original campaign'
            and document['coordinates'] == {'world': 'original-map-tile', 'paint': 'viewport-pixels-top-left', 'viewport_size': [1024, 768]},
            'Original record scope differs')
    provenance = document['session_provenance']
    require(all(provenance[key] == value for key, value in CAMPAIGN_PROVENANCE.items()) and sha(ORIGINAL_SOURCE) == provenance['source_sha256']
            and SHA256.fullmatch(provenance['session_receipt_sha256']), 'Original campaign source provenance differs')
    save = document['source_save']
    require((save['completed_turns'], save['native_turn'], save['year'], save['sha256']) == (250, 251, 2351, SOURCE_SAVE)
            and save['byte_count'] > 0, 'Original source save differs')
    worlds, route = document['worlds'], document['route']
    require(len(route) == len(STAGES) and set(worlds) == {row['world'] for row in route}, 'Original Workshop route census differs')
    for identity, world in worlds.items():
        validate_world(world)
        require(identity == world_hash(world), 'Original normalized world fingerprint differs')
    for row, (identity, stem, turn) in zip(route, STAGES, strict=True):
        require((row['id'], row['checkpoint'], row['native_turn'], row['year'], worlds[row['world']]['native']['turn'])
                == (identity, stem, turn, 2100 + turn, turn) and all(SHA256.fullmatch(value) for value in row['source'].values()),
                'Original stage calendar or provenance differs')
        rectangles(row['paint'])
    require([row['index'] for row in document['actions']] == list(ACTIONS), 'Original Workshop route inputs differ')
    for row in document['actions']:
        expected = ACTIONS[row['index']]
        kind = 'key' if isinstance(expected, str) else 'click'
        require(row['action'] == kind and row['native_year'] == (2352 if row['index'] == 758 else 2351)
                and row['key' if kind == 'key' else 'point'] == expected and SHA256.fullmatch(row['frame_sha256']),
                'Original Workshop route input location differs')
    round_trip = document['round']
    require(round_trip['clicked'] == [890, 584] and round_trip['year_before_after'] == [2351, 2352]
            and round_trip['completed_turns'] == 251 and SHA256.fullmatch(round_trip['frame_sha256']), 'Original production turn receipt differs')
    catalogue = document['production_catalogue']
    require(catalogue['visible_index'] == 6 and catalogue['native_design'] == {'native_id': 127, 'label': 'Rover Probe Team',
            'details': ['-No Minerals-', '0-2-2']} and SHA256.fullmatch(catalogue['source_sha256']), 'Original native production catalogue differs')
    validate_paint(route)
    validate_native(document, route)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    capture = commands.add_parser('extract')
    capture.add_argument('owner_only_root', type=Path)
    capture.add_argument('output', type=Path)
    audit = commands.add_parser('validate')
    audit.add_argument('record', type=Path)
    args = parser.parse_args()
    document = extract(args.owner_only_root) if args.command == 'extract' else read(args.record)
    validate(document)
    if args.command == 'extract':
        args.output.write_text(json.dumps(document, indent=2) + '\n')
    print('Validated original Workshop Probe design, ordinary production and first movement')


if __name__ == '__main__':
    main()
