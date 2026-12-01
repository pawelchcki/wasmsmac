#!/usr/bin/env python3
"""Observe an original Peacekeeper Chaos Needlejet in consecutive ordinary rounds."""

import argparse
from contextlib import ExitStack, closing
import hashlib
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_spartan_air_dispatch_original as launch
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
HELPER = HERE / 'ai_peacekeeper_air_sortie_win.py'
CASES = HERE / 'cases/ai-peacekeeper-air-sortie.json'
DOCUMENT = HERE / 'ai-peacekeeper-air-sortie-contract.md'
original, campaign, replay = launch.original, launch.campaign, launch.replay
prior = launch.prior
paint = prior.paint
OWNER, SLOT = 7, 458
PATH = [[12, 48], [10, 48], [9, 49], [8, 50], [7, 51], [6, 52], [5, 53], [4, 54]]
PROTOTYPE = {'slot': SLOT, 'name': 'Chaos Needlejet', 'chassis': 5, 'weapon': 5, 'armor': 0, 'reactor': 2,
             'capacity': 0, 'cost': 3, 'abilities': 2, 'obsolete': 0, 'flags': 5, 'prototyped': True}


def fingerprint():
    digest = hashlib.sha256(launch.fingerprint().encode('ascii'))
    for path in (Path(__file__), HELPER, CASES, DOCUMENT):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def rules(game):
    components = prior.rules(game)
    stock, = (item for item in game.iterdir() if item.name.casefold() == 'alphax.txt')
    sections, rows = {}, None
    for line in stock.read_text(encoding='cp1252').splitlines():
        field = line.partition(';')[0].strip()
        if field.startswith('#'):
            rows = sections[field] = []
        elif field and rows is not None and ',' in field:
            rows.append([value.strip() for value in field.split(',')])
    reactor = sections['#REACTORS'][1][:4]
    ability = sections['#ABILITIES'][1][:3]
    fusion = sections['#TECHNOLOGY'][10][:2]
    radar = sections['#TECHNOLOGY'][17][:2]
    if (reactor, ability, fusion, radar) != (
            ['Fusion Reactor', 'Fusion', '2', 'Fusion'], ['Deep Radar', '0', 'MilAlg'],
            ['Fusion Power', 'Fusion'], ['Advanced Military Algorithms', 'MilAlg']):
        raise ProtocolError('Original Peacekeeper aircraft reactor or radar prerequisites differ')
    components['reactor'] = {'native_id': 2, 'name': reactor[0], 'required_technology_id': 10, 'required_source_key': reactor[3]}
    components['ability'] = {'native_flag': 2, 'name': ability[0], 'required_technology_id': 17, 'required_source_key': ability[2]}
    components['technologies'].extend({'native_id': i, 'name': name, 'source_key': key}
                                     for i, (name, key) in ((10, fusion), (17, radar)))
    return components


class SortieDriver(launch.AircraftDriver):
    def reset(self):
        game = self.work / 'game'
        (game / 'Alpha Centauri.Ini').write_text(
            '[Alpha Centauri]\nDirectDraw=0\nds3d=0\neax=0\nDisableOpeningMovie=1\nVideo Mode=1024\n'
            '[PREFERENCES]\nForceOldVoxelAlgorithm=1\n')
        command = [str(self.wine), str(original.transport.runtime / 'pythonw.exe')]
        command.extend(map(original.transport.winpath, (HELPER, game / 'terranx.exe', self.events, self.arm, self.stop)))
        self.process = subprocess.Popen(command, cwd=game, env=self.env, stdout=self.log, stderr=self.log)


def contact_paint(image, vision):
    title = replay.glyph(image, vision, 'contact-title', (401, 216, 622, 240), paint.BLUE,
                        'COMMUNICATIONS OFFICER', 'contact')
    paragraph = prior.hive_trace.original_label(image, vision, 'contact-message', (315, 245, 843, 270),
                                                  paint.BLUE, parent='contact')
    if 'CHAIRMAN YANG OF THE HIVE ON CHANNEL 9' not in paragraph['label']:
        raise VisionError('Original call does not name Chairman Yang on Channel 9')
    items = [paint.element('contact', 'dialog', 'Communications Officer',
                           paint.bounds(image, (161, 210, 858, 552), {(73, 108, 61)}), 'painted-frame'),
             paint.element('portrait', 'image', 'Chairman Yang', paint.bounds(image, (176, 243, 310, 404), {(30, 53, 30)}),
                           'painted-frame', 'contact'), title, paragraph]
    for index, name in enumerate(('YES, SWITCH TO MAIN VIEWSCREEN.', 'NO, CLOSE THE CHANNEL.', 'DISPLAY FACTION LEADER PROFILE.')):
        y = 414 + 22 * index
        key = f'option-{index}'
        selected = image.getpixel((824, y + 9)) in paint.SELECTED_FILL
        label = replay.glyph(image, vision, key + '-label', (184, y + 2, 540, y + 18), paint.BLACK, name, key,
                             alternate='YOS, SWITCH TO MAIN VIEWSCREEN.' if index == 0 else None)
        items.extend((paint.element(key, 'option', name, paint.bounds(image, (180, y, 840, y + 20), paint.spatial.CONTROL_FILL),
                                    'painted-control', 'contact', selected=selected), label))
    items.extend((paint.element('ok', 'button', 'OK', paint.bounds(image, (180, 486, 840, 511), paint.spatial.CONTROL_FILL),
                                'painted-control', 'contact'),
                  replay.glyph(image, vision, 'ok-label', (487, 488, 535, 507), paint.BLACK, 'OK', 'ok')))
    return items


class SortieVision(campaign.CampaignVision):
    def __init__(self, path):
        super().__init__()
        self.path, self.events = path, []

    def close_known_prompt(self, driver, image):
        rgb = image.convert('RGB')
        try:
            contact = contact_paint(rgb, self)
        except VisionError:
            contact = None
        if contact is not None:
            year = original.native(driver)['turn']
            if [item['id'] for item in contact if item.get('selected')] != ['option-0']:
                raise VisionError('Original incoming contact has a different default focus')
            self.events.append({'id': 'hive-call', 'native_turn': year, 'locations': prior.location_set(contact)})
            rgb.save(self.path / 'hive-contact.png')
            driver.click(350, 446)

            def declined(frame):
                items = contact_paint(frame.convert('RGB'), self)
                if [item['id'] for item in items if item.get('selected')] != ['option-1']:
                    raise VisionError('Original Close the Channel focus has not settled')
                return items

            focused = self.wait(driver, declined, self.path / 'hive-call-decline.png', 20)
            if original.native(driver)['turn'] != year:
                raise ProtocolError('Original contact focus advanced the native year')
            self.events.append({'id': 'hive-call-decline', 'native_turn': year, 'locations': prior.location_set(focused)})
            driver.key('Enter')
            return True
        try:
            title = replay.glyph(rgb, self, 'title', (390, 257, 651, 283), paint.BLUE, 'NETFLASH!', 'dialog')
            lines = [prior.hive_trace.original_label(rgb, self, f'message-{index}', (382, y, 846, y + 20),
                                                     paint.BLUE, parent='dialog') for index, y in enumerate((290, 310))]
        except VisionError:
            return super().close_known_prompt(driver, rgb)
        if 'THE HUMAN GENOME PROJECT' not in lines[1]['label'] or 'CHAIRMAN YANG OF THE HIVE' not in lines[0]['label']:
            return super().close_known_prompt(driver, rgb)
        area = paint.bounds(rgb, (180, 419, 842, 445), paint.spatial.CONTROL_FILL)
        items = [paint.element('dialog', 'dialog', 'Netflash!', paint.bounds(rgb, (150, 251, 872, 548), {(73, 108, 61)}),
                               'painted-frame'), title, *lines,
                 paint.element('ok', 'button', 'OK', area, 'painted-control', 'dialog'),
                 replay.glyph(rgb, self, 'ok-label', (494, 424, 529, 438), paint.BLACK, 'OK', 'ok')]
        raw = original.native(driver)
        self.events.append({'id': 'hive-project-notice', 'native_turn': raw['turn'], 'locations': prior.location_set(items)})
        rgb.save(self.path / f'notice-{len(self.events)}.png')
        replay.click(driver, items, 'ok')
        return True


def inputs(folder, fixture):
    if folder.stat().st_mode & 0o077:
        raise ProtocolError('Original Peacekeeper sortie needs owner-only input files')
    content = {name: read_json(replay.private_source(folder / name, digest)) for name, digest in fixture['source_files'].items()}
    declared = fixture['save']
    save = replay.private_source(folder / declared['filename'], declared['sha256'])
    record = content['save-450.private.json']
    if (record['native_turn'], record['year'], record['byte_count'], record['sha256'], Path(record['path']).name) != (
            declared['native_turn'], fixture['years'][0], declared['byte_count'], declared['sha256'], declared['filename']) or (
            save.stat().st_size != declared['byte_count']):
        raise ProtocolError('Original Peacekeeper replay requires the exact sealed T450 save')
    session = content['session.private.json']
    if session['source_sha256'] != campaign.digest(Path(campaign.__file__)) or session['seed'] != 1:
        raise ProtocolError('Original Peacekeeper replay setup differs from its campaign source')
    return save, session, {year: content[f'my{year}.private.json']['state'] for year in fixture['years']}


def focus(state):
    native = state['native']
    player = native['players'][OWNER - 1]
    proto, = (design for design in state['prototype_registry'] if design['slot'] == SLOT)
    aircraft = []
    visibility = {row['native_slot']: row['tile_visibility_mask'] for row in state['entity_locations']['units']}
    for unit in native['units']:
        if (unit['owner'], unit['prototype_id']) == (OWNER, SLOT):
            aircraft.append({**unit, 'tile': [unit['x'], unit['y']], 'tile_visibility_mask': visibility[unit['runtime_id']]})
    return {'owner': OWNER, 'human': player['is_human'], 'owned_tech_ids': player['owned_tech_ids'],
            'prototype': proto, 'aircraft': aircraft}


def point(driver, vision, directory, controller, raw, year):
    observed = controller.world(raw)
    if controller.raw() != raw or observed['all_faction_diplomacy']['modal']:
        raise ProtocolError('Original Peacekeeper world is not settled')
    prior.production.read_home_bases(driver, raw['units'])
    anchors = prior.anchors
    with closing(original.NativeMemory(driver)) as memory:
        camera = list(struct.unpack('<11i', memory.read(memory.address(anchors.MAP_CONSOLE + anchors.CAMERA_FIELDS), 44)))
        names = {str(base['runtime_id']): memory.text(memory.address(
            anchors.BASES_ADDRESS + base['runtime_id'] * anchors.BASE_RECORD_BYTES + anchors.BASE_NAME_OFFSET))
                 for base in raw['bases'] if base['owner'] == OWNER}
    frame = controller.screen(f'my{year}-map')
    items = prior.hive_trace.measured_map.MEASURED.surface(replay.screenshot(frame, vision), {}, vision)
    if next(row['label'] for row in items if row['id'] == 'mission-year') != f'MISSION YEAR {year}':
        raise ProtocolError('Original Peacekeeper paint and native dates differ')
    campaign.write_json(directory / f'my{year}.private.json', observed)
    return {'id': f'MY{year}', 'year': year, 'native_turn': raw['turn'], 'peacekeepers': focus(observed),
            'world': prior.traced_world(observed), 'base_names': names, 'camera': camera,
            'pixel_origin_xy': camera[5:7], 'locations': prior.location_set(items)}


def validate_route(points, events, notices, references):
    expected_readings = [(PATH[0], 36, 0, 2), (PATH[-1], 39, 1, 24), (PATH[0], 36, 0, 0)]
    for point, expected in zip(points, expected_readings, strict=True):
        faction = point['peacekeepers']
        actor, = faction['aircraft']
        if (faction['prototype'] != PROTOTYPE or faction['human'] or
                not {10, 16, 17, 39}.issubset(faction['owned_tech_ids']) or
                [actor[key] for key in ('runtime_id', 'owner', 'prototype_id', 'home_base_id', 'damage')] != [47, 7, SLOT, 6, 0] or
                tuple(actor[key] for key in ('tile', 'movement_spent', 'work', 'order_code')) != expected):
            raise ProtocolError('Original Peacekeeper aircraft or its measured state differs from the verified route')
        from_primary = focus(references[point['year']])['aircraft']
        if from_primary != [{key: value for key, value in actor.items() if key != 'home_base_id'}]:
            raise ProtocolError('Original Peacekeeper aircraft does not match the primary at the watched years')
        bases = {queue['base_slot']: queue for queue in point['world']['queues']}
        if any((bases[i]['owner'], bases[i]['tile'], point['base_names'][str(i)]) != wanted for i, wanted in (
                (6, (7, [14, 60], 'U.N. Headquarters')), (11, (7, PATH[0], 'U.N. Information Agency')))):
            raise ProtocolError('Original Peacekeeper home or departure base has changed')
    if any(event['kind'] not in ('aircraft-action-entry', 'aircraft-action-return', 'aircraft-coordinate-write',
                                 'aircraft-battle-compute') or event['active'] != OWNER or event['turn'] not in (451, 452)
           for event in events):
        raise ProtocolError('Original Peacekeeper bridge includes an unverified scope or slot-removal event')
    routes = []
    for year, path, count in ((2551, PATH, 8), (2552, PATH[::-1], 7)):
        seen = [row for row in events if row['turn'] == year - 2100]
        calls = [row for row in seen if row['kind'] in ('aircraft-action-entry', 'aircraft-action-return')]
        if [row['kind'] for row in calls] != ['aircraft-action-entry', 'aircraft-action-return'] * count:
            raise ProtocolError('Original Peacekeeper dispatch entries and returns are incomplete')
        writes = [row for row in seen if row['kind'] == 'aircraft-coordinate-write']
        tiles = [row['actor']['tile'] for row in writes if row['write'] == 'drop-y' and 'tile' in row['actor']]
        if tiles != path[1:] or any(row['actor']['slot'] != 47 or row['actor']['home_base_id'] != 6
                                   for row in (*writes, *calls)):
            raise ProtocolError('Original Peacekeeper aircraft lost continuous native slot identity or route')
        routes.append({'native_year': year, 'start_tile': path[0], 'completed_tiles': [{'tile': tile} for tile in tiles],
                       'dispatch_count': count, 'coordinate_writes': len(writes),
                       'battle_compute_count': sum(row['kind'] == 'aircraft-battle-compute' for row in seen)})
    if [(row['id'], row['native_turn']) for row in notices] != [
            ('hive-project-notice', 451), ('hive-call', 452), ('hive-call-decline', 452)]:
        raise ProtocolError('Original Peacekeeper round has a different human acknowledgment sequence')
    return routes


def capture(args, directory, fixture):
    source, session, references = inputs(args.inputs, fixture)
    save_sha = fixture['save']['sha256']
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Original Peacekeeper replay needs 4 GiB of disposable scratch')
    with ExitStack() as cleanup:
        menu, vision = original.base.FactionVision(), SortieVision(directory)
        cleanup.callback(menu.vision.close)
        cleanup.callback(vision.vision.close)
        driver = SortieDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        if any(driver.metadata[key] != session[key] for key in ('assets_sha256', 'executable_sha256', 'engine_version')):
            raise ProtocolError('Original Peacekeeper replay runtime differs from its campaign')
        game = driver.work / 'game'
        components = rules(game)
        saves = game / 'saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original Peacekeeper replay has an unrelated save in its selector')
        copied = saves / source.name
        shutil.copyfile(source, copied)
        copied.chmod(0o600)
        replay.private_source(copied, save_sha)
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if hashlib.sha256(terrain).hexdigest() != session['map_sha256']:
            raise ProtocolError('Original Peacekeeper replay preview map differs')
        maps = game / 'maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, menu, vision, directory, 1)
        raw, loaded = prior.load(driver, vision, directory, copied, 2551)
        controller = campaign.Campaign(driver, vision, directory, saves)
        points = []
        for year in references:
            if year != 2551:
                raw, _ = replay.advance(driver, vision, directory, controller, year)
            observed = point(driver, vision, directory, controller, raw, year)
            compared = launch.comparison(observed, references[year])
            observed['comparison_to_primary_campaign'] = compared
            points.append(observed)
            campaign.write_json(directory / 'sortie-progress.json', {'trace': points, 'notices': vision.events})
            if year == 2551:
                if not all(compared['native_exact'].values()):
                    raise ProtocolError('Original Peacekeeper Load did not restore its sealed native world')
                actor, = observed['peacekeepers']['aircraft']
                driver.arm_after_hold(actor['runtime_id'])
        events = driver.finish()
        routes = validate_route(points, events, vision.events, references)
        measured = [{key: value for key, value in event.items() if key != 'instruction'} for event in events]
        for path in (copied, source):
            replay.private_source(path, save_sha)
        # The Load filename caret can share an edge with its highlight. The
        # measured file row, field and ink establish the stable selected file.
        loaded['selector']['elements'] = [row for row in loaded['selector']['elements'] if row['id'] != 'filename-selection']
        output = {'load': loaded, 'trace': points, 'events': measured, 'notices': vision.events,
                  'sorties': routes, 'rules': components}
        metadata = dict(driver.metadata, source_save_sha256=save_sha, map_sha256=session['map_sha256'],
                        original_rules_sha256=prior.hive_trace.RULES_SHA, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256)
        campaign.write_json(directory / 'completed-case.json', {'reference': metadata, 'output': output})
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--inputs', type=Path, required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Undeclared original Peacekeeper aircraft request')
    case, = request['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original Peacekeeper replay requires owner-only artifacts')
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, directory, case['input'])
    if fingerprint() != before:
        raise ProtocolError('Original Peacekeeper recorder changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError, subprocess.SubprocessError) as error:
        print(f'Original Peacekeeper sortie failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
