#!/usr/bin/env python3
"""Observe an original AI-authored Needlejet recipe and its later fielding."""

import argparse
from contextlib import ExitStack, closing
import hashlib
from pathlib import Path
import shutil
import struct
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_believer_reload_contract as shared
from state_trace import ai_believer_reload_original as replay
from state_trace import ai_hive_researched_design_original as hive_trace
from state_trace import ai_opening_original as opening
from state_trace import ai_production_original as production
from state_trace import ai_rival_pods_original as pods
from state_trace import original, save_load_original as persistence
from state_trace import original_campaign_longitudinal as campaign
from state_trace import rendered_world_original as anchors
from ui import save_load_locations_original as paint
from ui import workshop_research_auto_design_original as workshop
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/ai-spartan-air-production.json'
DOCUMENT = HERE / 'ai-spartan-air-production-contract.md'
SIZE = [1024, 768]
OWNER, SLOT, BASE = 5, 327, 2
TILE = [12, 8]
AIR_POWER, SUPERSTRING = 39, 16
PROTOTYPE = {'slot': SLOT, 'name': 'Chaos Penetrator', 'chassis': 5, 'weapon': 5, 'armor': 0, 'reactor': 1,
             'capacity': 0, 'cost': 5, 'abilities': 0, 'obsolete': 0, 'flags': 197, 'prototyped': True}


def fingerprint():
    digest = hashlib.sha256(hive_trace.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, Path(replay.__file__), Path(shared.__file__), Path(pods.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def rules(game):
    path, = (item for item in game.iterdir() if item.name.casefold() == 'alphax.txt')
    if campaign.digest(path) != hive_trace.RULES_SHA:
        raise ProtocolError('Original Spartan replay must load the stock expansion rules')
    sections, rows = {}, None
    for line in path.read_text(encoding='cp1252').splitlines():
        data = line.partition(';')[0].strip()
        if data.startswith('#'):
            rows = sections[data] = []
        elif data and rows is not None and ',' in data:
            rows.append([value.strip() for value in data.split(',')])
    chassis = sections['#CHASSIS'][5]
    weapon = sections['#WEAPONS'][5]
    first = sections['#TECHNOLOGY'][AIR_POWER][:2]
    second = sections['#TECHNOLOGY'][SUPERSTRING][:2]
    if (chassis[0], chassis[9], chassis[14], weapon[0], weapon[6], first, second) != (
            'Needlejet', '2', 'DocAir', 'Chaos Gun', 'String', ['Doctrine: Air Power', 'DocAir'], ['Superstring Theory', 'String']):
        raise ProtocolError('Original Spartan aircraft component requirements differ')
    return {'chassis': {'native_id': 5, 'name': chassis[0], 'domain': int(chassis[9]),
                        'required_technology_id': AIR_POWER, 'required_source_key': chassis[14]},
            'weapon': {'native_id': 5, 'name': weapon[0], 'required_technology_id': SUPERSTRING,
                       'required_source_key': weapon[6]},
            'technologies': [{'native_id': identity, 'name': name, 'source_key': source_key}
                             for identity, (name, source_key) in ((AIR_POWER, first), (SUPERSTRING, second))]}


def subject(state):
    raw = state['native']
    player = raw['players'][OWNER - 1]
    if player['id'] != OWNER or player['is_human'] or player['faction_filename'] != 'SPARTANS':
        raise ProtocolError('Original air subject has the wrong faction')
    queue, = (row for row in state['queues'] if row['base_slot'] == BASE)
    if queue['tile'] != TILE or queue['owner'] != OWNER:
        raise ProtocolError('Original Spartan subject base is displaced or belongs to the wrong faction')
    unit_points = {row['native_slot']: row for row in state['entity_locations']['units']}
    actors = [row | {'tile': unit_points[row['runtime_id']]['tile'],
                     'tile_visibility_mask': unit_points[row['runtime_id']]['tile_visibility_mask']}
              for row in raw['units'] if (row['prototype_id'], row['owner']) == (SLOT, OWNER)]
    return {'owner': OWNER, 'owns_air_power': AIR_POWER in player['owned_tech_ids'],
            'owns_superstring_theory': SUPERSTRING in player['owned_tech_ids'],
            'research_target': player['research_target'], 'research_accumulated': player['research_accumulated'],
            'design': next((row for row in state['prototype_registry'] if row['slot'] == SLOT), None),
            'base': queue, 'aircraft': actors}


def read_inputs(folder, fixture):
    if folder.stat().st_mode & 0o077:
        raise ProtocolError('Original Spartan replay needs owner-only input files')
    documents = {name: read_json(replay.private_source(folder / name, digest))
                 for name, digest in fixture['source_files'].items()}
    save = fixture['save']
    path = replay.private_source(folder / save['filename'], save['sha256'])
    receipt, session = (documents[name] for name in ('save-370.private.json', 'session.private.json'))
    if (path.stat().st_size != save['byte_count'] or
            tuple(receipt[key] for key in ('sha256', 'byte_count', 'native_turn')) !=
            tuple(save[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            Path(receipt['path']).name != save['filename'] or receipt['year'] != fixture['years'][0] or
            session['seed'] != fixture['seed'] or session['viewport'] != SIZE or not session['stock_factions'] or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__))):
        raise ProtocolError('Original Spartan replay fixture does not match the source campaign save')
    reference, historical = {}, []
    for name in fixture['source_files']:
        if not name.startswith(('primary-', 'replay-')):
            continue
        label, date = name.split('.')[0].rsplit('-', 1)
        year = int(date)
        record = documents[name]
        if record['state']['native']['turn'] != year - 2100:
            raise ProtocolError('Original Spartan source receipt has the wrong native year')
        state = record['state']
        focus = subject(state)
        if label == 'primary':
            reference[year] = state
        if year <= 2462:
            historical.append({'source': label, 'year': year, 'receipt_sha256': fixture['source_files'][name], 'sparta': focus})
    for row in historical:
        focus = row['sparta']
        if focus['owns_air_power'] != (row['year'] >= 2459) or not focus['owns_superstring_theory']:
            raise ProtocolError('Original historical Spartan technology ownership differs')
        if row['year'] == 2458:
            if (focus['research_target'], focus['research_accumulated'], focus['design']) != (AIR_POWER, 404, None):
                raise ProtocolError('Original historical Spartan Air Power research boundary differs')
        elif focus['design'] != PROTOTYPE:
            raise ProtocolError('Original historical design differs from the later authored Spartan recipe')
    chosen, = (row for row in historical if row['year'] == 2462)
    if (chosen['sparta']['base']['project'], chosen['sparta']['base']['minerals']) != (SLOT, 21):
        raise ProtocolError('Original primary year 2462 did not select the Spartan air design')
    return path, session, reference, historical


def traced_world(state):
    return {**shared.comparable_world(state), 'entity_locations': state['entity_locations']}


def location_set(items):
    return {'space': 'viewport-pixels-top-left', 'size': SIZE, 'elements': items}


def load(driver, vision, directory, source, requested):
    fresh_frame = directory / 'fresh-original-map.png'
    original.stable(driver, vision, fresh_frame, 45, 1)
    before = replay.screenshot(fresh_frame, vision)
    original.base.raw_key(driver, 'ctrl+l')
    frame = directory / 'load-open.png'
    persistence.wait_text(driver, vision, frame, persistence.TITLE_BOX, 'LOAD')
    driver.click(425, 240)
    selected = vision.wait(driver, lambda image: hive_trace.load_paint(image.convert('RGB'), before, vision, source.name, False),
                           directory / 'load-selected.png', 25)
    replay.click(driver, selected, 'ok')
    frame = directory / 'load-summary.png'
    persistence.wait_text(driver, vision, frame, (375, 260, 655, 282), 'DIFFICULTY LEVEL: CITIZEN')
    summary = paint.locate(replay.screenshot(frame, vision), before, 'load-summary', vision.vision)['elements']
    if next(row['label'] for row in summary if row['id'] == 'mission-year') != f'MISSION YEAR {requested}':
        raise ProtocolError('Original Spartan replay has the wrong file confirmation year')
    native_summary = original.native(driver)['turn']
    if native_summary != requested - 2100:
        raise ProtocolError('Original Spartan Load summary and loaded native year disagree')
    replay.click(driver, summary, 'ok')
    raw = original.stable(driver, vision, directory / 'reloaded-map.png', 45, requested - 2100)
    return raw, {'initial_native_turn': 1, 'summary_native_turn': native_summary, 'original_file': source.name,
                 'selector': location_set(selected), 'summary': location_set(summary)}


def notice(image, vision):
    for identity, heading, title_scope, body, y, button_y in (
        ('project-progress', 'SECURITY CHIEF', (377, 257, 650, 283), 'NEARING A MAJOR BREAKTHROUGH!', 311, 422),
        ('project-completed', 'OPERATIONS DIRECTOR', (390, 205, 651, 231), 'BUILDS THE WEATHER PARADIGM.', 456, 488),
        ('new-project', 'NETFLASH!', (390, 257, 651, 283), 'THE MERCHANT EXCHANGE', 311, 422),
    ):
        try:
            title = replay.glyph(image, vision, 'notice-caption', title_scope, paint.BLUE, heading, 'dialog')
            line = paint.text(image, (382, y, 846, y + 22), paint.BLUE, vision.vision)
        except VisionError:
            continue
        if body not in line:
            continue
        top = 198 if identity == 'project-completed' else 251
        items = [paint.element('dialog', 'dialog', heading, paint.bounds(image, (150, top, 872, 548), {(73, 108, 61)}),
                               'painted-frame'), title]
        regions = ((382, 291, 846, 309), (382, 311, 846, 332))
        if identity == 'project-completed':
            regions = tuple((384, a, 847, a + 19) for a in range(236, 350, 20)) + (
                (404, 375, 807, 397), (385, 421, 446, 431), (382, 456, 846, 477),
            )
        for index, region in enumerate(regions):
            ink = paint.bounds(image, region, {paint.BLUE})
            try:
                caption = paint.text(image, region, paint.BLUE, vision.vision)
            except VisionError:
                caption = None
            items.append(paint.element(f'notice-line-{index}', 'text', caption, ink, 'glyph-pixels', 'dialog'))
        y = button_y
        ok = paint.bounds(image, (180, y - 3, 842, y + 23), paint.spatial.CONTROL_FILL)
        items.extend((paint.element('ok', 'button', 'OK', ok, 'painted-control', 'dialog'),
                      replay.glyph(image, vision, 'ok-label', (494, y + 2, 529, y + 16), paint.BLACK, 'OK', 'ok')))
        return identity, location_set(items)
    return None


class ProductionVision(campaign.CampaignVision):
    def __init__(self, path):
        super().__init__()
        self.path, self.events = path, []

    def close_known_prompt(self, driver, image):
        rgb = image.convert('RGB')
        event = notice(rgb, self)
        if event is None:
            return super().close_known_prompt(driver, rgb)
        identity, locations = event
        raw = original.native(driver)
        world = campaign.Campaign(driver, self, self.path, self.path).world(raw)
        if original.native(driver) != raw:
            raise ProtocolError('Original Spartan notice world changed before acknowledgment')
        stem = f'{len(self.events)}-{identity}'
        rgb.save(self.path / f'{stem}.png')
        campaign.write_json(self.path / f'{stem}.private.json', world)
        focus = subject(world)
        del focus['research_target'], focus['research_accumulated']
        self.events.append({'id': identity, 'native_turn': raw['turn'], 'locations': locations, 'sparta': focus,
                            'world': traced_world(world)})
        replay.click(driver, locations['elements'], 'ok')
        return True


def require_lifecycle(points, events):
    sequence = [(row['sparta']['base']['project'], row['sparta']['base']['minerals']) for row in points]
    if sequence != [(SLOT, 47), (SLOT, 50), (SLOT, 53), (-6, 1)]:
        raise ProtocolError(f'Original Spartan aircraft project or stock differs: {sequence}')
    if any(row['sparta']['design'] != PROTOTYPE or not row['sparta']['owns_air_power'] or
           not row['sparta']['owns_superstring_theory'] or row['sparta']['base']['waiting'] for row in points):
        raise ProtocolError('Original Spartan replay diverged in technology, design or waiting projects')
    if any(row['sparta']['aircraft'] for row in points[:-1]) or len(points[-1]['sparta']['aircraft']) != 1:
        raise ProtocolError('Original Spartan aircraft did not first appear at the final settled boundary')
    actor = points[-1]['sparta']['aircraft'][0]
    fields = ('runtime_id', 'owner', 'tile', 'prototype_id', 'home_base_id', 'damage', 'order_code', 'movement_spent', 'work')
    if tuple(actor[key] for key in fields) != (45, OWNER, TILE, SLOT, BASE, 0, 2, 30, 0):
        raise ProtocolError(f'Original Spartan aircraft record differs: {actor}')
    if actor['tile_visibility_mask'] & 2:
        raise ProtocolError('Original aircraft visibility and scoped Gaian observations disagree')
    if [(event['id'], event['native_turn']) for event in events] != [
            ('project-progress', 371), ('project-completed', 372), ('new-project', 372)]:
        raise ProtocolError('Original human acknowledgment route differs')


def capture(args, fixture, directory):
    source, session, references, historical = read_inputs(args.inputs, fixture)
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Original Spartan replay needs 4 GiB of disposable scratch')
    with ExitStack() as cleanup:
        menu, vision = original.base.FactionVision(), ProductionVision(directory)
        cleanup.callback(menu.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        if any(driver.metadata[key] != session[key] for key in ('assets_sha256', 'executable_sha256', 'engine_version')):
            raise ProtocolError('Original Spartan replay executable, assets or Wine differ from the campaign')
        game = driver.work / 'game'
        loaded_rules = rules(game)
        saves = game / 'saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original private Load selector already contains another saved game')
        copied = saves / source.name
        shutil.copyfile(source, copied)
        copied.chmod(0o600)
        replay.private_source(copied, fixture['save']['sha256'])
        maps = game / 'maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = pods.farm_resource_map(campaign.SITES)
        if hashlib.sha256(terrain).hexdigest() != session['map_sha256']:
            raise ProtocolError('Original Spartan preview map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        workshop.setup(driver, menu, vision, directory, fixture['seed'])
        raw, loaded = load(driver, vision, directory, copied, fixture['years'][0])
        controller = campaign.Campaign(driver, vision, directory, saves)
        points, source_birth = [], None
        for index, year in enumerate(fixture['years']):
            if index:
                raw, _ = replay.advance(driver, vision, directory, controller, year)
            observed = controller.world(raw)
            if controller.raw() != raw or observed['all_faction_diplomacy']['modal']:
                raise ProtocolError('Original Spartan world is not settled for the named year')
            factions = [{key: row[key] for key in ('id', 'faction_filename', 'alive', 'is_human')} for row in raw['players']]
            if [row['id'] for row in factions] != list(range(1, 8)) or [row['id'] for row in factions if row['is_human']] != [1]:
                raise ProtocolError('Original Spartan replay lost a declared faction slot or human seat')
            frame = controller.screen(f'my{year}-map')
            before_source = references[year]
            before, fresh = map(shared.comparable_world, (before_source, observed))
            differences = shared.comparison(before, fresh)
            if index == 0:
                verified = ('queues', 'prototypes', 'tiles', 'entity_locations_sha256')
                if (not all(differences['native_exact'].values()) or
                        any(not differences['other_exact'][key] for key in verified)):
                    raise ProtocolError('Original MY2471 Load did not restore its complete source world')
            production.read_home_bases(driver, raw['units'])
            focus = subject(observed)
            prior_focus = subject(before_source)
            source_actor_shape = [{k: v for k, v in row.items() if k != 'home_base_id'} for row in focus['aircraft']]
            matching_fields = ('base', 'design', 'owns_air_power', 'owns_superstring_theory')
            if any(focus[key] != prior_focus[key] for key in matching_fields) or source_actor_shape != prior_focus['aircraft']:
                raise ProtocolError('Original Spartan aircraft or its city does not match the primary source endpoint')
            if focus['aircraft']:
                source_birth = prior_focus['aircraft']
            with closing(original.NativeMemory(driver)) as memory:
                camera = list(struct.unpack('<11i', memory.read(memory.address(anchors.MAP_CONSOLE + anchors.CAMERA_FIELDS), 44)))
                address = anchors.BASES_ADDRESS + BASE * anchors.BASE_RECORD_BYTES + anchors.BASE_NAME_OFFSET
                base_name = memory.text(memory.address(address))
                project = opening.project_name(memory, focus['base']['project'])
            del focus['research_accumulated'], focus['research_target']
            image = replay.screenshot(frame, vision)
            painted = hive_trace.measured_map.MEASURED.surface(image, {}, vision)
            if next(row['label'] for row in painted if row['id'] == 'mission-year') != f'MISSION YEAR {year}':
                raise ProtocolError('Original Spartan year paint differs from the native boundary')
            tile_changes = shared.changed_tiles(before_source['world_tiles'], observed['world_tiles'])
            points.append({'id': f'MY{year}', 'year': year, 'native_turn': raw['turn'], 'factions': factions,
                           'sparta': focus, 'base_name': base_name, 'project_name': project, 'camera': camera,
                           'pixel_origin_xy': camera[5:7], 'locations': location_set(painted),
                           'world': traced_world(observed), 'comparison_to_primary_campaign': differences,
                           'changed_tiles': tile_changes})
            campaign.write_json(directory / f'my{year}.private.json', {'state': observed, 'comparison': differences,
                               'changed_tiles': tile_changes})
            campaign.write_json(directory / 'spartan-production-progress.json', {'trace': points, 'events': vision.events})
        require_lifecycle(points, vision.events)
        for path in (source, copied):
            replay.private_source(path, fixture['save']['sha256'])
        if source_birth is None:
            raise ProtocolError('Original primary campaign had no matching new Spartan aircraft')
        output = {'historical_context': historical, 'primary_fielded_actors': source_birth, 'rules': loaded_rules,
                  'load': loaded, 'trace': points, 'events': vision.events}
        metadata = dict(driver.metadata, source_save_sha256=fixture['save']['sha256'], map_sha256=session['map_sha256'],
                        original_rules_sha256=hive_trace.RULES_SHA, ocr_version=vision.vision.version,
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
        raise ProtocolError('Undeclared original Spartan aircraft request')
    case, = request['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original Spartan replay requires owner-only artifacts')
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    if fingerprint() != before:
        raise ProtocolError('Original Spartan aircraft recorder changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original Spartan aircraft replay failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
