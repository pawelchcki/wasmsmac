#!/usr/bin/env python3
"""Replay the original Gaia's Landing late support warnings from sealed TRACE510."""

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
from state_trace import ai_peacekeeper_air_sortie_original as aircraft
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/workshop-late-support-loss.json'
DOCUMENT = HERE / 'workshop-late-support-loss-contract.md'
original, prior, replay, campaign, paint = aircraft.original, aircraft.prior, aircraft.replay, aircraft.campaign, aircraft.paint
GAIA = [19, 67]
SUBJECTS = ((0, 'colony-pod', 'COLONY POD UNIT'), (66, 'laser-penetrator', 'LASER PENETRATOR UNIT'))
SOURCE = 'campaign-my2616-post-retirement-gaia-'
SOURCE_MODAL = {'industrial-collapse': SOURCE + 'industrial-collapse', 'colony-pod-warning': SOURCE + 'colony-pod-support',
                'laser-penetrator-warning': SOURCE + 'laser-penatrator-support'}


def fingerprint():
    digest = sha256(aircraft.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def source_inputs(folder, fixture):
    if folder.stat().st_mode & 0o077:
        raise ProtocolError('Original support replay needs owner-only input files')
    private = replay.private_source
    files = {name: read_json(private(folder / name, digest)) for name, digest in fixture['source_files'].items()}
    want = fixture['save']
    path = private(folder / want['filename'], want['sha256'])
    receipt = files['save-510.private.json']
    session = files['session.private.json']
    if (path.stat().st_size != want['byte_count'] or Path(receipt['path']).name != path.name or
            any(receipt[key] != want[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            receipt['year'] != fixture['years'][0] or session['seed'] != 1 or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__))):
        raise ProtocolError('Original late support replay source differs from its sealed receipt')
    references = {year: files[f'my{year}.private.json']['state'] for year in fixture['years']}
    primary_modals = {key: files[name + '.private.json'] for key, name in SOURCE_MODAL.items()}
    follow_on = files['post-retirement-follow-on-520.private.json']
    geometry_name = 'my2616-post-retirement-industrial-collapse.elements.private.json'
    geometry = files[geometry_name]
    if (follow_on['source_save_sha256']['start'] != want['sha256']
            or follow_on['industrial_collapse_and_support_geometry_sha256'] != fixture['source_files'][geometry_name]
            or follow_on['industrial_collapse_and_support_sources'] != geometry
            or any(entry['checkpoint_sha256'] != fixture['source_files'][name + '.private.json'] for name, entry in geometry.items())):
        raise ProtocolError('Original late support primary proof is not linked to its save, worlds and paint')
    return path, session, references, primary_modals


def glyph(image, vision, key, box, color, label, parent=None, alternate=None):
    return replay.glyph(image, vision, key, box, color, label, parent, alternate=alternate)


def support_paint(image, vision):
    caption = glyph(image, vision, 'title', (395, 257, 631, 282), paint.BLUE, 'OPERATIONS DIRECTOR', 'dialog')
    lines = [prior.hive_trace.original_label(image, vision, f'message-{i}', area, paint.BLUE, parent='dialog')
             for i, area in enumerate(((384, 290, 848, 310), (384, 310, 848, 330)), 1)]
    message, detail = (row['label'] for row in lines)
    frame = paint.element('dialog', 'dialog', 'Operations Director',
                          paint.bounds(image, (150, 251, 872, 548), {(73, 108, 61)}), 'painted-frame')
    items = [frame, caption, *lines]
    if 'INDUSTRIAL COLLAPSE AT GAIA' in message and '-1 MINERALS IN EVERY' in message and 'NEXT 10 YEARS' in detail:
        bounds = paint.bounds(image, (180, 418, 842, 446), paint.spatial.CONTROL_FILL)
        items.extend((paint.element('ok', 'button', 'OK', bounds, 'painted-control', 'dialog'),
                      glyph(image, vision, 'ok-label', (494, 422, 531, 442), paint.BLACK, 'OK', 'ok')))
        return 'industrial-collapse', None, items
    if 'NOT SUFFICIENT TO SUPPORT' not in message or 'GAIA' not in message or 'HAS BEEN DISBANDED' not in detail:
        raise VisionError('Original Operations Director dialog is outside the support replay')
    matches = [(unit, key) for unit, key, label in SUBJECTS if label in detail]
    if len(matches) != 1:
        raise ProtocolError(f'Original support warning names an unrecognized actor: {detail}')
    prototype, identity = matches[0]
    for index, (key, name) in enumerate((('zoom', 'ZOOM TO BASE CONTROL'), ('proceed', 'PROCEED'))):
        top = 420 + 22 * index
        area = (180, top, 842, top + 20)
        bounds = paint.bounds(image, area, paint.spatial.CONTROL_FILL)
        active = image.getpixel((824, top + 9)) in paint.SELECTED_FILL
        items.extend((paint.element(key, 'option', name, bounds, 'painted-control', 'dialog', selected=active),
                      glyph(image, vision, key + '-label', (184, top + 2, 530, top + 19), paint.BLACK, name, key)))
    for key, name, area, text_area in (
        ('suppress', "DON'T SHOW AS POPUP", (181, 470, 510, 494), (210, 474, 480, 491)),
        ('ok', 'OK', (512, 470, 842, 494), (657, 475, 695, 491)),
    ):
        bounds = paint.bounds(image, area, paint.spatial.CONTROL_FILL)
        items.extend((paint.element(key, 'button', name, bounds, 'painted-control', 'dialog'),
                      glyph(image, vision, key + '-label', text_area, paint.BLACK, name, key,
                            alternate='DON’T SHOW AS POPUP' if key == 'suppress' else None)))
    return identity + '-warning', prototype, items


def peacekeeper_contact(image, vision):
    caption = prior.hive_trace.original_label(image, vision, 'contact-message', (315, 245, 843, 266),
                                                paint.BLUE, parent='contact')
    if 'BROTHER LAL OF THE PEACEKEEPERS ON CHANNEL 4' not in caption['label']:
        raise VisionError('Original incoming call is outside the measured Peacekeeper context')
    items = [
        paint.element('contact', 'dialog', 'Communications Officer',
                      paint.bounds(image, (161, 210, 858, 552), {(73, 108, 61)}), 'painted-frame'),
        paint.element('portrait', 'image', 'Brother Lal',
                      paint.bounds(image, (176, 243, 310, 404), {(30, 53, 30)}), 'painted-frame', 'contact'),
        glyph(image, vision, 'title', (401, 216, 622, 240), paint.BLUE, 'COMMUNICATIONS OFFICER', 'contact'),
        caption, glyph(image, vision, 'contact-last-line', (315, 266, 843, 285), paint.BLUE, 'THROUGH?', 'contact'),
    ]
    for index, name in enumerate(('YES, SWITCH TO MAIN VIEWSCREEN.', 'NO, CLOSE THE CHANNEL.', 'DISPLAY FACTION LEADER PROFILE.')):
        y = 414 + 22 * index
        key = f'option-{index}'
        selected = image.getpixel((824, y + 9)) in paint.SELECTED_FILL
        label = glyph(image, vision, key + '-label', (184, y + 2, 540, y + 18), paint.BLACK, name, key,
                      alternate='YOS, SWITCH TO MAIN VIEWSCREEN.' if index == 0 else None)
        items.extend((paint.element(key, 'option', name, paint.bounds(image, (180, y, 840, y + 20), paint.spatial.CONTROL_FILL),
                                    'painted-control', 'contact', selected=selected), label))
    items.extend((paint.element('ok', 'button', 'OK', paint.bounds(image, (180, 486, 840, 511), paint.spatial.CONTROL_FILL),
                                'painted-control', 'contact'),
                  glyph(image, vision, 'ok-label', (487, 488, 535, 507), paint.BLACK, 'OK', 'ok')))
    return items


def tutorial_paint(image, vision):
    tutorial = 'colony-expansion-tip'
    body = [prior.hive_trace.original_label(image, vision, f'tip-line-{i}', (540, y, 1002, y + 20),
                                           paint.BLUE, parent=tutorial)
            for i, y in enumerate((633, 653, 673, 693), 1)]
    if not body[0]['label'].startswith('YOUR COLONY GROWS BY EXPANDING TO NEW BASES') or body[-1]['label'] != 'NEW COLONY POD.':
        raise VisionError('Original post-support map does not show the observed Colony Pod tutorial')
    pane = paint.bounds(image, (536, 617, 1011, 754), {(13, 18, 15)})
    fill = paint.bounds(image, (537, 722, 1012, 748), paint.spatial.CONTROL_FILL)
    labels = [
        paint.element(tutorial, 'panel', 'Colony expansion tutorial', pane, 'painted-surface'),
        *body,
        paint.element('tip-close', 'button', 'CLOSE', fill, 'painted-control', tutorial),
        glyph(image, vision, 'tip-close-label', (731, 726, 818, 744), paint.BLACK, 'CLOSE', 'tip-close'),
    ]
    color = (228, 104, 24)
    labels.extend((
        paint.element('turn-complete', 'button', 'TURN COMPLETE', paint.bounds(image, (780, 569, 1019, 598), {color}),
                      'painted-outline'),
        glyph(image, vision, 'turn-label', (835, 576, 966, 592), color, 'TURN COMPLETE', 'turn-complete'),
    ))
    return labels


def center(items, identity):
    item, = (row for row in items if row['id'] == identity)
    left, top, right, bottom = item['bounds']
    return [(left + right) // 2, (top + bottom) // 2]


def human_subject(state):
    native = state['native']
    actor_points = {row['native_slot']: row for row in state['entity_locations']['units']}
    actors = [{**row, 'tile': actor_points[row['runtime_id']]['tile']}
              for row in native['units'] if row['owner'] == 1]
    city, = (row for row in state['queues'] if row['base_slot'] == 0)
    unit_design, = (row for row in state['prototype_registry'] if row['slot'] == 66)
    return {'actors': actors, 'capital': city, 'laser_design': unit_design}


def original_world(driver, controller, raw):
    world = controller.world(raw)
    if controller.raw() != raw:
        raise ProtocolError('Original support world changed during native observation')
    prior.production.read_home_bases(driver, raw['units'])
    return world


class SupportVision(aircraft.SortieVision):
    def __init__(self, path):
        super().__init__(path)
        self.support = []
        self.controller = None

    def support_point(self, driver, image, identity, items, next_control):
        raw = original.native(driver)
        native = original_world(driver, self.controller, raw)
        if (raw['turn'], native['all_faction_diplomacy']['modal']) != (516, 1):
            raise ProtocolError('Original support dialog does not have the observed paused calendar/mode')
        self.support.append({'id': identity, 'native_turn': raw['turn'], 'locations': prior.location_set(items),
                             'world': prior.traced_world(native), 'gaia': human_subject(native),
                             'input_control': next_control, 'input_viewport_point': center(items, next_control),
                             'viewport_size': [1024, 768]})
        image.save(self.path / f'{identity}.png')
        campaign.write_json(self.path / f'{identity}.private.json', native)
        campaign.write_json(self.path / 'support-progress.json', self.support)

    def close_known_prompt(self, driver, image):
        rgb = image.convert('RGB')
        try:
            identity, prototype, items = support_paint(rgb, self)
        except VisionError:
            return self.close_contact_or_known(driver, rgb)
        if self.controller is None:
            raise ProtocolError('Original late support UI appeared before the sealed save loaded')
        if prototype is None:
            self.support_point(driver, rgb, identity, items, 'ok')
            driver.click(*center(items, 'ok'))
            return True
        self.support_point(driver, rgb, identity, items, 'proceed')
        driver.click(*center(items, 'proceed'))

        def focused(frame):
            what, from_slot, elements = support_paint(frame.convert('RGB'), self)
            if (what, from_slot) != (identity, prototype) or [row['id'] for row in elements if row.get('selected')] != ['proceed']:
                raise VisionError('Original support Proceed selection has not settled')
            return elements

        focused_frame = self.path / f'{identity}-focus.png'
        selected = self.wait(driver, focused, focused_frame, 20)
        self.support_point(driver, replay.screenshot(focused_frame, self), identity + '-proceed', selected, 'ok')
        driver.click(*center(selected, 'ok'))
        return True


    def close_contact_or_known(self, driver, image):
        try:
            contact = peacekeeper_contact(image, self)
        except VisionError:
            return super().close_known_prompt(driver, image)
        raw = original.native(driver)
        if raw['turn'] not in (512, 513) or [item['id'] for item in contact if item.get('selected')] != ['option-0']:
            raise ProtocolError('Original late support Peacekeeper call differs from its observed boundary')
        self.events.append({'id': 'peacekeeper-call', 'native_turn': raw['turn'], 'locations': prior.location_set(contact),
                            'input_viewport_point': [350, 446], 'viewport_size': [1024, 768]})
        image.save(self.path / 'peacekeeper-call.png')
        driver.click(350, 446)

        def declined(frame):
            items = peacekeeper_contact(frame.convert('RGB'), self)
            if [item['id'] for item in items if item.get('selected')] != ['option-1']:
                raise VisionError('Original Close the Channel focus has not settled')
            return items

        focused = self.wait(driver, declined, self.path / 'peacekeeper-call-decline.png', 20)
        if original.native(driver) != raw:
            raise ProtocolError('Original Peacekeeper call focus changed the native world')
        self.events.append({'id': 'peacekeeper-call-decline', 'native_turn': raw['turn'], 'locations': prior.location_set(focused),
                            'input_key': 'Enter'})
        driver.key('Enter')
        return True


def checkpoint(driver, vision, directory, controller, raw, year, primary):
    world = original_world(driver, controller, raw)
    if world['all_faction_diplomacy']['modal']:
        raise ProtocolError('Original support settled checkpoint still has an open modal')
    anchors = prior.anchors
    with closing(original.NativeMemory(driver)) as memory:
        address = memory.address(anchors.BASES_ADDRESS + anchors.BASE_NAME_OFFSET)
        capital = memory.text(address)
        camera = list(struct.unpack('<11i', memory.read(memory.address(anchors.MAP_CONSOLE + anchors.CAMERA_FIELDS), 44)))
    campaign.write_json(directory / f'my{year}.private.json', world)
    frame = controller.screen(f'my{year}-map')
    image = replay.screenshot(frame, vision)
    if year == 2616:
        items = tutorial_paint(image, vision)
    else:
        items = prior.hive_trace.measured_map.MEASURED.surface(image, {}, vision)
        if next(row['label'] for row in items if row['id'] == 'mission-year') != f'MISSION YEAR {year}':
            raise ProtocolError('Original support native and painted years differ')
    node = {'id': f'MY{year}', 'year': year, 'native_turn': raw['turn'], 'world': prior.traced_world(world),
            'gaia': human_subject(world), 'capital_name': capital, 'camera': camera, 'pixel_origin_xy': camera[5:7],
            'locations': prior.location_set(items)}
    node['comparison_to_primary_campaign'] = aircraft.launch.comparison(node, primary)
    return node


def removed_subjects(points, modals, primary_modals):
    expected = ['industrial-collapse', 'colony-pod-warning', 'colony-pod-warning-proceed',
                'laser-penetrator-warning', 'laser-penetrator-warning-proceed']
    if [row['id'] for row in modals] != expected:
        raise ProtocolError('Original support replay did not observe the three known dialogs and two Proceed selections')

    def subjects(checkpoint):
        return [(row['runtime_id'], row['prototype_id'], row['tile'])
                for row in checkpoint['gaia']['actors'] if row['prototype_id'] in (0, 66)]

    initial = [(4, 0, GAIA), (14, 66, GAIA)]
    after_colony = [(13, 66, GAIA)]
    if [subjects(row) for row in points] != [initial] * 5 + [[], []] or (
            [subjects(row) for row in modals] != [initial] * 3 + [after_colony] * 2):
        raise ProtocolError('Original support native subjects changed outside their observed OK inputs')
    for warning, selected in ((modals[1], modals[2]), (modals[3], modals[4])):
        if warning['gaia'] != selected['gaia'] or warning['world'] != selected['world']:
            raise ProtocolError('Original support Proceed selection changed the paused world')
        for modal, focused in ((warning, 'zoom'), (selected, 'proceed')):
            if [row['id'] for row in modal['locations']['elements'] if row.get('selected')] != [focused]:
                raise ProtocolError('Original support selected control differs from its rendered focus')
    _, colony, _, laser, _ = modals
    for identity, replayed in ((modals[0]['id'], modals[0]), (colony['id'], colony), (laser['id'], laser)):
        source = human_subject(primary_modals[identity])
        if subjects(replayed) != subjects({'gaia': source}):
            raise ProtocolError('Original fresh support warning changed the sealed primary focal actors')
    city = {'base_slot': 0, 'owner': 1, 'tile': GAIA, 'project': 66, 'waiting': [], 'minerals': 0}
    design = points[0]['gaia']['laser_design']
    for point in points + modals:
        if point['gaia']['capital'] != city or point['gaia']['laser_design'] != design:
            raise ProtocolError('Original support loss changed the active capital project or design recipe')
    if design != {'slot': 66, 'name': 'Laser Penetrator', 'chassis': 5, 'weapon': 1, 'armor': 0, 'reactor': 1,
                  'capacity': 0, 'cost': 2, 'abilities': 0, 'obsolete': 0, 'flags': 5, 'prototyped': True}:
        raise ProtocolError('Original support loss has an unverified human Workshop recipe')
    return {'losses': [{'prototype': 0, 'runtime_id_before_ok': 4, 'tile': GAIA},
                       {'prototype': 66, 'runtime_id_before_ok': 13, 'tile': GAIA}],
            'remaining_city_project': 66, 'remaining_design': design}


def capture(args, fixture, directory):
    save, session, references, primary_modals = source_inputs(args.inputs, fixture)
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private scratch for a fresh original support replay')
    with ExitStack() as cleanup:
        menu, vision = original.base.FactionVision(), SupportVision(directory)
        cleanup.callback(menu.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        if any(driver.metadata[k] != session[k] for k in ('assets_sha256', 'executable_sha256', 'engine_version')):
            raise ProtocolError('Original late support replay runtime differs from its source')
        game = driver.work / 'game'
        saves = game / 'saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original support replay has an unrelated save in its selector')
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
            raise ProtocolError('Original late support replay map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, menu, vision, directory, 1)
        raw, loaded = prior.load(driver, vision, directory, copied, 2611)
        controller = campaign.Campaign(driver, vision, directory, saves)
        vision.controller = controller
        points = []
        for year in references:
            if year != 2611:
                raw, acknowledgments = replay.advance(driver, vision, directory, controller, year)
                if acknowledgments != {2613: 1, 2616: 3}.get(year, 0):
                    raise ProtocolError('Original late support replay encountered a different adjacent prompt sequence')
            observed = checkpoint(driver, vision, directory, controller, raw, year, references[year])
            points.append(observed)
            if year == 2611 and not all(observed['comparison_to_primary_campaign']['native_exact'].values()):
                raise ProtocolError('Original fresh Load did not restore the sealed T510 native campaign')
            campaign.write_json(directory / 'late-support-progress.json', {'trace': points, 'notices': vision.events,
                                                                          'support': vision.support})
        for path in (copied, save):
            replay.private_source(path, fixture['save']['sha256'])
        if [row['id'] for row in vision.events] != ['peacekeeper-call', 'peacekeeper-call-decline']:
            raise ProtocolError('Original late support replay missed the measured Peacekeeper call or focus')
        loaded['selector']['elements'] = [row for row in loaded['selector']['elements'] if row['id'] != 'filename-selection']
        action_trace = removed_subjects(points, vision.support, primary_modals)
        output = {'load': loaded, 'trace': points, 'notices': vision.events, 'support': vision.support, 'outcome': action_trace,
                  'primary': {key: human_subject(value) for key, value in primary_modals.items()}}
        metadata = dict(driver.metadata, source_save_sha256=fixture['save']['sha256'], map_sha256=session['map_sha256'],
                        ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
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
        raise ProtocolError('Undeclared original late support request')
    case, = request['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original late support replay requires owner-only artifacts')
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    if fingerprint() != before:
        raise ProtocolError('Original late support adapter changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original late support replay failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
