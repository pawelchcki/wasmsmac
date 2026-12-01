#!/usr/bin/env python3
"""Observe an original researched Hive design and its first fielded unit."""

import argparse
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_opening_original as opening
from state_trace import ai_original_unit_design_original as designs
from state_trace import ai_production_original as production
from state_trace import ai_rival_pods_original as pods
from state_trace import original, save_load_original as persistence
from state_trace import original_campaign_extract as campaign_archive
from state_trace import original_campaign_longitudinal as campaign
from state_trace import original_campaign_research as research_paint
from state_trace import rendered_world_original as anchors
from state_trace import workshop_fuel_nanocells_original as measured_map
from ui import classic_hq_reports_original as hq
from ui import save_load_locations_original as paint
from ui import workshop_research_auto_design_original as workshop
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/ai-hive-researched-design.json'
DOCUMENT = HERE / 'ai-hive-researched-design-contract.md'
BASELINE = HERE / 'original-campaign-observations/citizen-gaian-farm-turn-280.json'
SIZE = [1024, 768]
HIVE, DESIGN, TECH, HOME = 2, 128, 1, 1
TILE = [1, 3]
YEAR = 2121
RULES_SHA = 'bb01e3ac23793da0a46713f4851d65e63b599c24aef8300ffe45e7e57b332c42'


def fingerprint():
    digest = hashlib.sha256(designs.fingerprint().encode('ascii'))
    dependencies = (original, persistence, campaign, campaign_archive, research_paint, production, anchors, hq, workshop)
    for path in (Path(__file__), CASES, DOCUMENT, *(Path(reader.__file__) for reader in dependencies)):
        digest.update(path.read_bytes())
    digest.update(measured_map.fingerprint().encode('ascii'))
    return digest.hexdigest()


def rules(game):
    path, = (item for item in game.iterdir() if item.name.casefold() == 'alphax.txt')
    if campaign.digest(path) != RULES_SHA:
        raise ProtocolError('Original Hive replay must use the recorded stock rules')
    sections, rows = {}, None
    for line in path.read_text(encoding='cp1252').splitlines():
        data = line.partition(';')[0].strip()
        if data.startswith('#'):
            rows = sections[data] = []
        elif data and rows is not None and ',' in data:
            rows.append([part.strip() for part in data.split(',')])
    technology = sections['#TECHNOLOGY'][TECH][:2]
    armor = sections['#DEFENSES'][1]
    chassis = sections['#CHASSIS'][0]
    weapon = sections['#WEAPONS'][0]
    reactor = sections['#REACTORS'][0]
    if (technology, armor[0], armor[5], chassis[0], weapon[0], reactor[:4]) != (
            ['Industrial Base', 'Indust'], 'Synthmetal Armor', 'Indust', 'Infantry', 'Hand Weapons',
            ['Fission Plant', 'Fission', '1', 'None']):
        raise ProtocolError('Original rules did not verify the observed Hive design prerequisite')
    return {'technology': {'native_id': TECH, 'name': technology[0], 'source_key': technology[1]},
            'chassis': {'native_id': 0, 'name': chassis[0]}, 'weapon': {'native_id': 0, 'name': weapon[0]},
            'armor': {'native_id': 1, 'name': armor[0], 'required_source_key': armor[5], 'required_technology_id': TECH},
            'reactor': {'native_id': 1, 'name': reactor[0]}}


def original_label(image, vision, identity, region, color, expected=None, parent=None):
    label = paint.text(image, region, color, vision.vision)
    if expected is not None and label != expected:
        raise VisionError(f'Original {identity} read {label!r}, expected {expected!r}')
    return paint.element(identity, 'text', label, paint.bounds(image, region, {color}), 'glyph-pixels', parent)


def load_paint(image, before, vision, filename, summary):
    if summary:
        search = (156, 237, 867, 566)
        caption, caption_ink, caption_color = 'DIFFICULTY LEVEL: CITIZEN', (398, 261, 627, 282), paint.BLUE
    else:
        search = (327, 131, 703, 565)
        caption, caption_ink, caption_color = 'LOAD', (478, 162, 545, 178), paint.TEAL
    window = paint.shell(image, before, search)
    items = [paint.element('dialog', 'dialog', caption, window, 'painted-composite-difference'),
             paint.element('visible-outline', 'frame', 'Visible outline', paint.outer_frame(image, window),
                           'contiguous-visible-frame', 'dialog'),
             original_label(image, vision, 'caption', caption_ink, caption_color, caption, 'visible-outline')]
    if summary:
        items.extend((paint.element('portrait', 'image', 'Leader portrait',
                                    paint.bounds(image, (196, 284, 335, 448), {(30, 53, 30)}),
                                    'painted-frame', 'visible-outline'),
                      original_label(image, vision, 'faction', (448, 290, 698, 309), paint.BLUE, parent='visible-outline'),
                      original_label(image, vision, 'load-year', (492, 308, 666, 329), paint.BLUE,
                                     f'MISSION YEAR {YEAR}', 'visible-outline')))
    else:
        filename_region = (366, 481, 452, 492)
        filename_ink = paint.bounds(image, filename_region, {paint.NAVY})
        for identity, top, label in (('parent', 186, '..'), ('auto', 208, 'AUTO'), ('file', 230, filename)):
            region = (382, top + 1, 476, top + 16)
            row = f'entry-{identity}'
            selected = image.getpixel((650, top + 6)) in paint.SELECTED_FILL
            if selected != (identity == 'file'):
                raise VisionError('Original Load selection has not settled on the requested file')
            color = paint.NAVY if selected else paint.BLUE
            icon = paint.bounds(image, (363, top - 1, 381, top + 17), paint.ICON)
            ink = paint.bounds(image, region, {color})
            position = (paint.bounds(image, (357, top - 2, 666, top + 18), paint.SELECTED_FILL)
                        if selected else paint.union([icon, ink]))
            if identity == 'auto':
                original_label(image, vision, row + '-label', region, color, label)
            if selected:
                left, right = (image.crop(box) for box in (ink, filename_ink))
                if left.size != right.size or any((a == color) != (b == color) for a, b in
                                                  zip(left.getdata(), right.getdata(), strict=True)):
                    raise VisionError('Original selected file and filename field paint differently')
            items.extend((paint.element(row, 'option', label, position,
                                        'painted-highlight' if selected else 'visible-content-union',
                                        'visible-outline', selected=selected),
                          paint.element(row + '-icon', 'image', None, icon, 'painted-icon', row),
                          paint.element(row + '-label', 'text', label, ink, 'glyph-pixels', row)))
        field = paint.bounds(image, (359, 473, 666, 498), {paint.BLUE})
        selected = paint.bounds(image, (364, 479, 456, 493), {paint.BLUE})
        items.extend((paint.element('filename', 'textbox', 'Filename', field, 'painted-frame', 'visible-outline'),
                      paint.element('filename-selection', 'text-selection', filename, selected, 'painted-highlight',
                                    'filename', selected=True),
                      paint.element('filename-ink', 'text', filename, filename_ink,
                                    'isolated-save-and-matching-glyphs', 'filename')))
    return items + paint.buttons(image, vision.vision, summary)


def breakthrough(image, vision):
    data = research_paint.breakthrough(image, vision.vision)
    if data['title']['painted_label'] != 'INDUSTRIAL BASE':
        raise VisionError('Original Gaian breakthrough has not settled')
    return [paint.element('report', 'dialog', 'Research breakthrough',
                          paint.bounds(image, (240, 87, 785, 682), {(73, 108, 61)}), 'painted-frame'),
            *(paint.element(identity, 'text', data[identity]['painted_label'], data[identity]['bounds'],
                            'glyph-pixels', 'report') for identity in ('headline', 'title')),
            paint.element('ok', 'button', 'OK', data['ok']['control_bounds'], 'painted-control', 'report'),
            paint.element('ok-label', 'text', 'OK', data['ok']['bounds'], 'glyph-pixels', 'ok')]


def next_research(image, vision):
    data = research_paint.chooser(image, vision.vision)
    items = [paint.element('research-caption', 'text', data['caption']['painted_label'],
                           data['caption']['bounds'], 'glyph-pixels')]
    for idx, card in enumerate(data['cards']):
        identity = f'goal-{idx}'
        title = card['title']
        x, y, _, _ = card['card_bounds']
        focused = image.getpixel((x + 5, y + 6)) in {(14, 34, 67), (27, 33, 31)}
        items.extend((paint.element(identity, 'option', title['painted_label'], card['card_bounds'],
                                    'painted-frame', selected=focused),
                      paint.element(identity + '-caption', 'text', title['painted_label'], title['bounds'],
                                    'glyph-pixels', identity)))
    if [row['label'] for row in items if row['role'] == 'option'] != [
            'DOCTRINE: FLEXIBILITY', 'PROGENITOR PSYCH', 'BIOGENETICS', 'SOCIAL PSYCH',
            'INDUSTRIAL ECONOMICS', 'HIGH ENERGY CHEMISTRY']:
        raise VisionError('Original next Gaian research options have not settled')
    return items


def milestone(image, vision, caption):
    items = [paint.element('monument-control', 'button', caption, workshop.monuments_control(image, caption)['bounds'],
                           'painted-control'),
             original_label(image, vision, 'monument-control-label', (885, 750, 965, 767), (0, 0, 0),
                            caption, 'monument-control')]
    if caption == 'BACK':
        region = (240, 126, 790, 146)
        line = workshop.glyph(image, vision.vision, 'milestone-caption', region, (16, 228, 0))
        line['label'] = line['label'].replace('¥', 'Y')
        if line['label'] != "M.Y. 2124: LADY DEIRDRE'S GAIAN ENGINEERS CONSTRUCT THE FIRST VEHICLE PROTOTYPE ON PLANET!":
            raise VisionError('Original Gaian vehicle prototype monument caption differs')
        items.append(line)
    return items


def map_paint(image, vision, state):
    items = measured_map.MEASURED.surface(image, state, vision)
    paint_year = next(row['label'] for row in items if row['id'] == 'mission-year')
    if paint_year != f'MISSION YEAR {state["year"]}':
        raise VisionError('Original Gaian mission year has not settled')
    teal = hq.hud.TEAL_TEXT
    caption = hq.text(image, vision.vision, (784, 740, 829, 756), {teal}, 'ENERGY:', 'ENEROY:')
    reserve = original_label(image, vision, 'treasury', (830, 742, 868, 756), teal,
                             str(state['all_factions'][0]['treasury_credits']))
    items.append(paint.element('treasury-label', 'text', caption['label'], caption['bounds'], 'glyph-pixels'))
    items.append(reserve)
    return items


def read_state(driver, game):
    native = game.raw()
    details = game.world(native)
    if game.raw() != native:
        raise VisionError('Original world changed during the measured checkpoint')
    production.read_home_bases(driver, native['units'])
    memory = original.NativeMemory(driver)
    try:
        camera = struct.unpack('<11i', memory.read(memory.address(anchors.MAP_CONSOLE + anchors.CAMERA_FIELDS), 44))
        names = {str(base['runtime_id']): memory.text(memory.address(
            anchors.BASES_ADDRESS + base['runtime_id'] * anchors.BASE_RECORD_BYTES + anchors.BASE_NAME_OFFSET))
                 for base in native['bases']}
    finally:
        memory.close()
    year = native['turn'] + 2100
    record = campaign_archive.project_turn({'state': details, 'native_turn': native['turn'], 'year': year,
                                            'completed_turns': native['turn'] - 1}, None, None, None)
    del record['provenance'], record['settled_hud']
    for faction in record['all_factions']:
        del faction['settled_activity']
    return {**record, 'map': native['map'], 'registry': details['prototype_registry'], 'base_names': names,
            'selection': details['active_selection'], 'camera': list(camera), 'pixel_origin_xy': list(camera[5:7]),
            'last_dialog_peer': details['all_faction_diplomacy']['peer_slot'],
            'modal': details['all_faction_diplomacy']['modal']}


def comparison(record, source):
    differences = {'factions': {}, 'actor_tiles': [], 'actor_fields': [], 'other': []}
    for current, prior in zip(record['all_factions'], source['all_factions'], strict=True):
        identity = current['id']
        fields = {key: {'campaign': prior[key], 'replay': current[key]} for key in current
                  if key != 'units' and current[key] != prior[key]}
        if fields:
            differences['factions'][str(identity)] = fields
        for new, old in zip(current['units'], prior['units'], strict=True):
            fields = {key: {'campaign': old[key], 'replay': new[key]} for key in old
                      if key not in ('x', 'y', 'tile', 'tile_visibility_mask') and new[key] != old[key]}
            if fields:
                differences['actor_fields'].append({'owner': identity, 'slot': new['runtime_id'], 'changes': fields})
            if (new['tile'], new['tile_visibility_mask']) != (old['tile'], old['tile_visibility_mask']):
                differences['actor_tiles'].append({'owner': identity, 'slot': new['runtime_id'], 'campaign_tile': old['tile'],
                                                   'replay_tile': new['tile'], 'campaign_visibility': old['tile_visibility_mask'],
                                                   'replay_visibility': new['tile_visibility_mask']})
    for name in ('world_tile_grid_sha256', 'prototype_registry_sha256', 'neutral_units'):
        value = record[name]
        if name == 'neutral_units':
            value = [{key: item for key, item in row.items() if key != 'home_base_id'} for row in value]
        if value != source[name]:
            differences['other'].append(name)
    return differences


def hive_observation(row):
    faction = row['all_factions'][HIVE - 1]
    city, = (base for base in faction['cities'] if base['runtime_id'] == HOME)
    prototype = next((p for p in row['registry'] if p['slot'] == DESIGN), None)
    units = [unit for unit in faction['units'] if unit['prototype_id'] == DESIGN]
    if city['tile'] != TILE or row['base_names'][str(HOME)] != 'The Hive' or faction['is_human']:
        raise ProtocolError('Original Hive subject must remain a computer faction at its starting city')
    return {'research_target': faction['research_target'], 'research_accumulated': faction['research_accumulated'],
            'technology_owners': [p['id'] for p in row['all_factions'] if TECH in p['owned_tech_ids']],
            'owns_industrial_base': TECH in faction['owned_tech_ids'], 'prototype': prototype, 'city': city, 'units': units}


def require_lifecycle(checkpoints):
    before, selected, stored, fielded = (row['hive'] for row in checkpoints)
    observed = [(row['research_target'], row['research_accumulated'], row['owns_industrial_base'], row['city']['project'],
                 row['city']['minerals'], row['city']['waiting']) for row in (before, selected, stored, fielded)]
    expected = [(1, 7, False, 2, 20, []), (3, 0, True, 128, 14, []), (3, 1, True, 128, 17, []), (3, 2, True, 0, 2, [])]
    if observed != expected:
        raise ProtocolError(f'Original Hive research and queue endpoints differ: {observed}')
    expected_prototype = {'slot': DESIGN, 'name': 'Synthmetal Sentinels', 'chassis': 0, 'weapon': 0, 'armor': 1,
                          'reactor': 1, 'capacity': 0, 'cost': 2, 'abilities': 0, 'obsolete': 0, 'flags': 197,
                          'prototyped': True}
    if before['prototype'] is not None or any(row['prototype'] != expected_prototype for row in (selected, stored, fielded)):
        raise ProtocolError('Original Hive design activation or physical recipe differs')
    if any(row['units'] for row in (before, selected, stored)) or len(fielded['units']) != 1:
        raise ProtocolError('Original Hive design did not first field a unit at the expected settled boundary')
    unit = fielded['units'][0]
    if (unit['runtime_id'], unit['owner'], unit['tile'], unit['home_base_id'], unit['damage'], unit['order_code'],
        unit['movement_spent'], unit['tile_visibility_mask'] & 2) != (19, HIVE, TILE, HOME, 0, 2, 3, 0):
        raise ProtocolError('Original Hive unit birth, source base or visibility differs')


def by_year(source, year):
    row = source['settled_turns'][year - 2101]
    if row['year'] != year:
        raise ProtocolError('Frozen primary campaign is missing an exact replay boundary')
    return row


def capture(args, fixture, source, directory):
    save = fixture['private_save']
    if (args.save.name != save['filename'] or args.save.stat().st_mode & 0o077 or
            args.save.stat().st_size != save['bytes'] or campaign.digest(args.save) != save['sha256']):
        raise ProtocolError('Original Hive fixture must be the unchanged owner-only MY2121 save')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Original Hive replay needs 4 GiB of disposable scratch')
    with ExitStack() as close:
        menu, vision = original.base.FactionVision(), campaign.CampaignVision()
        close.callback(menu.vision.close)
        close.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, directory)
        close.callback(driver.close)
        game = driver.work / 'game'
        loaded_rules = rules(game)
        saves = game / 'saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original Hive replay runtime has another save in the private selector')
        copied = saves / args.save.name
        shutil.copyfile(args.save, copied)
        copied.chmod(0o600)
        maps = game / 'maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        data = pods.farm_resource_map(campaign.SITES)
        (maps / 'PLANET.MP').write_bytes(data)
        map_sha = hashlib.sha256(data).hexdigest()
        if map_sha != source['provenance']['map_sha256']:
            raise ProtocolError('Original fresh setup differs from the frozen source map')
        workshop.setup(driver, menu, vision, directory, fixture['seed'])
        fresh_frame = directory / 'fresh-original-map.png'
        original.stable(driver, vision, fresh_frame, 45, 1)
        with vision.Image.open(fresh_frame) as png:
            initial = png.convert('RGB')
        driver_game = campaign.Campaign(driver, vision, directory, saves)
        trace = []

        def point(phase, year, modal, painter, compared=False):
            frame = directory / f'{phase}.png'
            deadline = time.monotonic() + 40
            prior, failure = None, None
            while time.monotonic() < deadline:
                try:
                    driver.snapshot(frame)
                    state = read_state(driver, driver_game)
                    if (state['year'] != year or state['modal'] != modal or
                            [player['id'] for player in state['all_factions']] != list(range(1, 8)) or
                            [player['id'] for player in state['all_factions'] if player['is_human']] != [1]):
                        raise VisionError(f'Original Hive context differs: year {state["year"]}, modal {state["modal"]}')
                    with vision.Image.open(frame) as shot:
                        image = shot.convert('RGB')
                        if list(image.size) != SIZE:
                            raise ProtocolError('Original Hive replay viewport differs')
                        row = {'phase': phase, **state, 'viewport_size': SIZE,
                               'locations': {'space': 'viewport-pixels-top-left', 'size': SIZE, 'elements': painter(image, state)}}
                    if state['year'] >= YEAR:
                        row['hive'] = hive_observation(state)
                    if compared:
                        row['comparison_to_primary_campaign'] = comparison(state, by_year(source, year))
                    if row == prior:
                        trace.append(row)
                        campaign.write_json(directory / 'hive-design-progress.json', trace)
                        return row
                    prior = row
                except (ProtocolError, VisionError, ValueError) as error:
                    prior, failure = None, error
                time.sleep(.25)
            raise ProtocolError(f'Original Hive {phase} did not settle: {failure}')

        def confirm(row):
            left, top, right, bottom = next(item['bounds'] for item in row['locations']['elements'] if item['id'] == 'ok')
            driver.click((left + right) // 2, (top + bottom) // 2)

        def map_view(phase, year):
            return point(phase, year, 0, lambda image, state: map_paint(image, vision, state), compared=True)

        def advance(year):
            stem = f'review-{year}'
            pods.stock.prepare_round(driver, vision, directory, stem)
            original.timing.hold_units(driver)
            opening.wait_turn_complete(driver, vision, directory / f'{stem}-turn-complete.png')
            driver.click(890, 584)

        original.base.raw_key(driver, 'ctrl+l')
        persistence.wait_text(driver, vision, directory / 'load-open.png', persistence.TITLE_BOX, 'LOAD')
        driver.click(425, 240)
        picker = point('load-selected', 2101, 1, lambda image, _state: load_paint(image, initial, vision, copied.name, False))
        confirm(picker)
        summary = point('load-summary', YEAR, 1, lambda image, _state: load_paint(image, initial, vision, copied.name, True))
        confirm(summary)
        loaded = map_view('reload-MY2121', YEAR)
        if any(loaded['comparison_to_primary_campaign'].values()) or loaded['last_dialog_peer'] != 0:
            raise ProtocolError('Original MY2121 reload did not preserve the source campaign world')
        advance(YEAR)
        awarded = point('gaian-industrial-base-report', 2122, 1, lambda image, _state: breakthrough(image, vision))
        confirm(awarded)
        point('gaian-next-research', 2122, 1, lambda image, _state: next_research(image, vision))
        driver.click(160, 510)
        selected = map_view('settled-MY2122', 2122)
        if selected['all_factions'][0]['research_target'] != 4:
            raise ProtocolError('Original Gaian replay lost its matching Social Psych selection')
        advance(2122)
        stored = map_view('settled-MY2123', 2123)
        advance(2123)
        point('gaian-prototype-monument', 2124, 1, lambda image, _state: milestone(image, vision, 'BACK'))
        driver.click(925, 759)
        point('gaian-prototype-gallery', 2124, 1, lambda image, _state: milestone(image, vision, 'CLOSE'))
        driver.click(925, 759)
        fielded = map_view('settled-MY2124', 2124)
        require_lifecycle((loaded, selected, stored, fielded))
        if any(campaign.digest(path) != save['sha256'] for path in (args.save, copied)):
            raise ProtocolError('Original Hive input save changed during its independent replay')
        metadata = dict(driver.metadata, map_sha256=map_sha, source_campaign_sha256=fixture['source_campaign_sha256'],
                        private_save_sha256=save['sha256'], rules_sha256=RULES_SHA, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256)
        output = {'source_save': save, 'rules': loaded_rules, 'trace': trace}
        campaign.write_json(directory / 'completed-case.json', {'reference': metadata, 'output': output})
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--save', type=Path, required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Undeclared original Hive research and design request')
    case, = request['cases']
    fixture = case['input']
    if campaign.digest(BASELINE) != fixture['source_campaign_sha256']:
        raise ProtocolError('Original Hive replay needs the exact earlier primary campaign record')
    source = read_json(BASELINE)
    declared, = (row for row in source['save_receipts'] if row['native_turn'] == fixture['private_save']['native_turn'])
    snapshot = fixture['private_save']
    if (declared['filename'], declared['byte_count'], declared['sha256']) != (snapshot['filename'], snapshot['bytes'], snapshot['sha256']):
        raise ProtocolError('Original Hive save metadata disagrees with the frozen primary campaign')
    initial = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True, mode=0o700)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original Hive replay requires owner-only artifacts')
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, fixture, source, directory)
    if fingerprint() != initial:
        raise ProtocolError('Original Hive replay source changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=initial),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError, subprocess.SubprocessError) as error:
        print(f'Original Hive researched design trace failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
