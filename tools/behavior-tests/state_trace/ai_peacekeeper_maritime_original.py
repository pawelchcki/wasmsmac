#!/usr/bin/env python3
"""Replay the original Peacekeeper Maritime Control Center installation from TRACE580."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import struct
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_project_chain_replay_original as projects
from state_trace import workshop_late_support_loss_original as support
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/ai-peacekeeper-maritime.json'
DOCUMENT = HERE / 'ai-peacekeeper-maritime-contract.md'
original, prior, replay, campaign, paint = support.original, support.prior, support.replay, support.campaign, support.paint
SITE = [4, 76]
CITY = 'Morgan Antimatter'
MARITIME = -80
INDEX = 10
ASTEROID = 'campaign-my2682-asteroid-strike-announcement'
COMPLETION = 'campaign-my2685-maritime-control-center-completion'
PRIMARY = {'load': 'campaign-my2681-t580-verified-map.maritime.private.json',
           'completion': COMPLETION + '.maritime.private.json',
           'settled': 'campaign-my2685-maritime-settled-map.maritime.private.json'}


def fingerprint():
    digest = sha256((support.fingerprint() + projects.adapter_sha256()).encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def source_inputs(folder, fixture):
    if folder.stat().st_mode & 0o077:
        raise ProtocolError('Original Maritime replay needs owner-only input files')
    private = replay.private_source
    files = {name: read_json(private(folder / name, digest)) for name, digest in fixture['source_files'].items()}
    want = fixture['save']
    path = private(folder / want['filename'], want['sha256'])
    receipt = files['save-580.private.json']
    session = files['session.private.json']
    follow_on = files['post-retirement-follow-on-590.private.json']
    if (path.stat().st_size != want['byte_count'] or Path(receipt['path']).name != path.name or
            any(receipt[key] != want[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            receipt['year'] != 2681 or session['seed'] != 1 or session['source_sha256'] != campaign.digest(Path(campaign.__file__)) or
            follow_on['sources_saves']['580']['save']['sha256'] != want['sha256']):
        raise ProtocolError('Original Maritime replay differs from the sealed T580 save or campaign')
    expected = {key: files[name] for key, name in PRIMARY.items()}
    for key, stem in (('completion', COMPLETION), ('settled', 'campaign-my2685-maritime-settled-map')):
        if expected[key]['checkpoint_sha256'] != fixture['source_files'][stem + '.private.json']:
            raise ProtocolError('Original Maritime registry receipt is disconnected from the primary native checkpoint')
    sealed_stages = {row['source']: row['sha256'] for row in follow_on['additional_observed_stages']}
    for name in (ASTEROID + '.private.json', ASTEROID + '.planetologist-elements.private.json',
                 COMPLETION + '.private.json', PRIMARY['completion'], PRIMARY['settled']):
        if sealed_stages[name] != fixture['source_files'][name]:
            raise ProtocolError('Original Maritime replay modal or registry receipt differs from the primary seal')
    expected['asteroid_city'] = subject(files[ASTEROID + '.private.json'])
    return path, session, {year: files[f'my{year}.private.json']['state'] for year in fixture['years']}, expected


def subject(state):
    city, = (row for row in state['queues'] if row['tile'] == SITE)
    if city['owner'] != 7:
        raise ProtocolError('Original Maritime site does not belong to the Peacekeepers')
    return city


def native_point(driver, controller, raw):
    native = support.original_world(driver, controller, raw)
    city = subject(native)
    slots = list(projects.project_registry(driver))
    anchors = prior.anchors
    named_cities = []
    with closing(original.NativeMemory(driver)) as memory:
        if prior.opening.project_name(memory, MARITIME) != 'the-maritime-control-center':
            raise ProtocolError('Original Maritime project definition differs')
        project_name = prior.opening.project_name(memory, city['project'])
        camera = list(struct.unpack('<11i', memory.read(memory.address(anchors.MAP_CONSOLE + anchors.CAMERA_FIELDS), 44)))
        for base in raw['bases']:
            slot = base['runtime_id']
            address = memory.address(anchors.BASES_ADDRESS + slot * anchors.BASE_RECORD_BYTES + anchors.BASE_NAME_OFFSET)
            named_cities.append({'slot': slot, 'owner': base['owner'], 'tile': [base['x'], base['y']],
                                 'name': memory.text(address)})
    watched = named_cities[city['base_slot']]
    if (watched['slot'], watched['owner'], watched['tile'], watched['name']) != (city['base_slot'], 7, SITE, CITY):
        raise ProtocolError('Original Maritime city slot, owner and physical site no longer agree')
    if list(projects.project_registry(driver)) != slots or original.native(driver)['bases'] != raw['bases']:
        raise ProtocolError('Original Maritime registry or cities changed while being observed')
    return native, {'city': city, 'city_name': watched['name'], 'city_project_name': project_name,
                    'project_registry': slots, 'maritime_assigned_slot': slots[INDEX], 'named_cities': named_cities,
                    'camera': camera, 'pixel_origin_xy': camera[5:7]}


def notice_paint(image, vision):
    try:
        title = replay.glyph(image, vision, 'title', (395, 254, 631, 282), paint.BLUE,
                             'CHIEF PLANETOLOGIST', 'dialog')
    except VisionError:
        title = replay.glyph(image, vision, 'title', (395, 181, 631, 207), paint.BLUE,
                             'OPERATIONS DIRECTOR', 'dialog')
        lines = [prior.hive_trace.original_label(image, vision, f'message-{i}', area, paint.BLUE, parent='dialog')
                 for i, area in enumerate(((384, 434, 848, 456), (384, 455, 848, 476)), 1)]
        if ('MORGAN ANTIMATTER' not in lines[0]['label'] or 'BUILDS THE MARITIME CONTROL' not in lines[0]['label'] or
                'CENTER' not in lines[1]['label']):
            raise VisionError('Original completion text is outside this Maritime route')
        quotation = paint.bounds(image, (384, 214, 843, 357), {paint.BLUE})
        frame, area = (150, 175, 873, 590), (180, 485, 842, 511)
        labels = [title, paint.element('quotation', 'text', 'Project quotation', quotation, 'glyph-pixels', 'dialog'), *lines]
        notice_id, heading = 'maritime-completion', 'Operations Director'
    else:
        lines = [prior.hive_trace.original_label(image, vision, f'message-{i}', (384, y, 848, y + 20), paint.BLUE,
                                                 parent='dialog') for i, y in enumerate((290, 310, 331), 1)]
        if ('MAJOR ASTEROID STRIKE' not in lines[0]['label'] or 'DUST CLOUDS WILL REDUCE' not in lines[1]['label']):
            raise VisionError('Original planetologist notice is outside the monitored asteroid route')
        frame, area = (150, 251, 872, 548), (180, 418, 842, 446)
        labels = [title, *lines]
        notice_id, heading = 'asteroid-strike', 'Chief Planetologist'
    bounds = paint.bounds(image, area, paint.spatial.CONTROL_FILL)
    labels.insert(0, paint.element('dialog', 'dialog', heading, paint.bounds(image, frame, {(73, 108, 61)}), 'painted-frame'))
    _, top, _, bottom = bounds
    labels.extend((paint.element('ok', 'button', 'OK', bounds, 'painted-control', 'dialog'),
                   replay.glyph(image, vision, 'ok-label', (494, top + 2, 531, bottom - 2), paint.BLACK, 'OK', 'ok')))
    return notice_id, labels


class MaritimeVision(campaign.CampaignVision):
    def __init__(self, path):
        super().__init__()
        self.path = path
        self.controller = None
        self.pending_year = None
        self.notices = []

    def close_known_prompt(self, driver, image):
        rgb = image.convert('RGB')
        try:
            identity, items = notice_paint(rgb, self)
        except VisionError:
            return super().close_known_prompt(driver, rgb)
        raw = original.native(driver)
        native, focus = native_point(driver, self.controller, raw)
        if native['all_faction_diplomacy']['modal'] != 1:
            raise ProtocolError('Original Maritime notice was sampled outside a native pause')
        event = {'id': identity, 'native_turn': raw['turn'], 'pending_year': self.pending_year,
                 'world': prior.traced_world(native), **focus, 'locations': prior.location_set(items),
                 'input_viewport_point': support.center(items, 'ok'), 'viewport_size': [1024, 768]}
        self.notices.append(event)
        rgb.save(self.path / f'{identity}.png')
        campaign.write_json(self.path / f'{identity}.private.json', {'state': native, 'observation': event})
        campaign.write_json(self.path / 'maritime-notices.json', self.notices)
        driver.click(*event['input_viewport_point'])
        return True


def changes(before, after):
    return [{'index': i, 'before': old, 'after': new}
            for i, (old, new) in enumerate(zip(before, after, strict=True)) if old != new]


def removals(before, after):
    def keyed(items):
        return {(row['owner'], row['name'], tuple(row['tile'])): row for row in items}

    original, remaining = keyed(before), keyed(after)
    if not remaining.keys() <= original.keys() or len(original) != len(before) or len(remaining) != len(after):
        raise ProtocolError('Original asteroid city inventory has an unverified entrant or identity')
    removed = sorted((original[key] for key in original.keys() - remaining.keys()), key=lambda row: row['slot'])
    for identity, city in remaining.items():
        old_slot = original[identity]['slot']
        expected_slot = old_slot - sum(row['slot'] < old_slot for row in removed)
        if city['slot'] != expected_slot:
            raise ProtocolError('Original asteroid city roster does not retain earlier-slot compaction')
    return removed


def validate_installation(points, modals, primary):
    if [(row['id'], row['native_turn'], row['pending_year']) for row in modals] != [
            ('asteroid-strike', 582, 2682), ('maritime-completion', 584, 2685)]:
        raise ProtocolError('Original Maritime notices have different lifecycle or calendar')
    asteroid, completion = modals
    for point, expected in zip(points, ((8, -80, 338, -1), (7, -80, 348, -1), (7, -80, 358, -1),
                                       (7, -80, 358, -1), (7, -11, 6, 7)), strict=True):
        city = point['city']
        if (city['base_slot'], city['project'], city['minerals'], point['maritime_assigned_slot']) != expected or (
                city != point['primary_city'] or city['waiting']):
            raise ProtocolError('Original Maritime site or project assignment settles differently')
    if (asteroid['city'] != primary['asteroid_city'] or asteroid['city'] != points[1]['city'] or
            asteroid['maritime_assigned_slot'] != -1):
        raise ProtocolError('Original asteroid pause lacks the independently verified city state')
    for key, point in (('load', points[0]), ('completion', completion), ('settled', points[-1])):
        reference = primary[key]
        if (point['project_registry'], point['city'], point['native_turn'], point['maritime_assigned_slot']) != (
                reference['raw_location_slots'], reference['project_city_queue'], reference['native_turn'],
                reference['project_location_slot']):
            raise ProtocolError('Original Maritime registry or queue differs from its sealed primary receipt')
    lost = removals(points[0]['named_cities'], asteroid['named_cities'])
    if lost != [
            {'slot': 2, 'owner': 2, 'name': 'University Base', 'tile': [12, 8]},
            {'slot': 30, 'owner': 2, 'name': 'Fellowship City', 'tile': [15, 5]},
            {'slot': 33, 'owner': 2, 'name': 'Great Collective', 'tile': [8, 8]},
            {'slot': 35, 'owner': 2, 'name': 'Communal Nexus', 'tile': [13, 13]},
    ]:
        raise ProtocolError('Original asteroid removal and compaction identities differ')
    remap = changes(points[0]['project_registry'], asteroid['project_registry'])
    install = changes(points[-2]['project_registry'], completion['project_registry'])
    if (remap != [{'index': i, 'before': a, 'after': b}
                  for i, a, b in ((0, 2, -2), (2, 6, 5), (3, 6, 5), (6, 2, -2), (7, 6, 5))] or
            install != [{'index': INDEX, 'before': -1, 'after': 7}] or
            completion['project_registry'] != points[-1]['project_registry'] or
            any(point['project_registry'] != asteroid['project_registry'] for point in points[1:-1])):
        raise ProtocolError('Original Maritime registry remapping or installation differs')
    return {'native_project_id': MARITIME, 'registry_index': INDEX, 'city_name': CITY, 'tile': SITE,
            'city_slot_before_asteroid': 8, 'city_slot_after_asteroid': 7, 'removed_cities': lost,
            'asteroid_registry_remap': remap, 'completion_registry_change': install,
            'project_after_settle': points[-1]['city']['project']}


def capture(args, fixture, directory):
    save, session, references, primary = source_inputs(args.inputs, fixture)
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private scratch for a fresh original Maritime replay')
    with ExitStack() as cleanup:
        menu, vision = original.base.FactionVision(), MaritimeVision(directory)
        cleanup.callback(menu.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        if any(driver.metadata[k] != session[k] for k in ('assets_sha256', 'executable_sha256', 'engine_version')):
            raise ProtocolError('Original Maritime replay runtime differs from its source')
        game = driver.work / 'game'
        if campaign.digest(next(path for path in game.iterdir() if path.name.casefold() == 'alphax.txt')) != prior.hive_trace.RULES_SHA:
            raise ProtocolError('Original Maritime replay requires the stock expansion rules')
        saves = game / 'saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original Maritime replay has an unrelated save in its selector')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        copied.chmod(0o600)
        replay.private_source(copied, fixture['save']['sha256'])
        maps = game / 'maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != session['map_sha256']:
            raise ProtocolError('Original Maritime replay map differs from its sealed source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, menu, vision, directory, 1)
        raw, loaded = prior.load(driver, vision, directory, copied, 2681)
        controller = campaign.Campaign(driver, vision, directory, saves)
        vision.controller = controller
        points = []
        for year in references:
            if year != 2681:
                vision.pending_year = year
                raw, acknowledgments = replay.advance(driver, vision, directory, controller, year)
                if acknowledgments != (1 if year in (2682, 2685) else 0):
                    raise ProtocolError('Original Maritime replay has different neighboring windows')
            native, focus = native_point(driver, controller, raw)
            frame = controller.screen(f'my{year}-map')
            campaign.write_json(directory / f'my{year}.private.json', {'state': native, 'focus': focus})
            items = prior.hive_trace.measured_map.MEASURED.surface(replay.screenshot(frame, vision), {}, vision)
            if (next(row['label'] for row in items if row['id'] == 'mission-year') != f'MISSION YEAR {year}' or
                    native['all_faction_diplomacy']['modal']):
                raise ProtocolError('Original Maritime painted and native map do not establish the settled year')
            point = {'id': f'MY{year}', 'year': year, 'native_turn': raw['turn'], 'world': prior.traced_world(native), **focus,
                     'primary_city': subject(references[year]), 'locations': prior.location_set(items)}
            point['comparison_to_primary_campaign'] = support.aircraft.launch.comparison(point, references[year])
            if year == 2681 and not all(point['comparison_to_primary_campaign']['native_exact'].values()):
                raise ProtocolError('Original Maritime Load differs from its sealed native world')
            points.append(point)
            campaign.write_json(directory / 'maritime-progress.json', {'trace': points, 'notices': vision.notices})
        for path in (copied, save):
            replay.private_source(path, fixture['save']['sha256'])
        loaded['selector']['elements'] = [row for row in loaded['selector']['elements'] if row['id'] != 'filename-selection']
        outcome = validate_installation(points, vision.notices, primary)
        output = {'load': loaded, 'trace': points, 'notices': vision.notices, 'outcome': outcome, 'primary': primary}
        metadata = dict(driver.metadata, source_save_sha256=fixture['save']['sha256'], map_sha256=session['map_sha256'],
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
        raise ProtocolError('Undeclared original Maritime replay request')
    case, = request['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original Maritime replay needs owner-only artifacts')
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    if fingerprint() != before:
        raise ProtocolError('Original Maritime replay adapter changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original Maritime replay failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
