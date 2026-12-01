#!/usr/bin/env python3
"""Measure the original TRACE930 Commlink Escape and default-No return route."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import re
import shutil
import sys
import tempfile

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from compare import read_json
from protocol import ProtocolError, fingerprint as hash_record, load_request, probe_request, write_response
from state_trace import orbital_defense_zero_pod_replay_original as guard
from state_trace import sunspot_commlink_quit_replay_contract as contract
from ui import hive_diplomacy_locations_original as commlink, spatial
from ui.vision import VisionError

CASES = contract.CASES
orbital = guard.orbital
original, prior, campaign = guard.original, guard.prior, guard.campaign
paint, city, rover = guard.paint, guard.city, guard.rover
FACE = rover.hud.HUD_BUTTON | commlink.ORANGE_FACES
CHOICE_HIGHLIGHT = {(120, 164, 212), (104, 140, 196)}
CONTACT_BLUE = (0, 97, 235)
PANEL_LINE = {(14, 34, 67)}


def fingerprint():
    result = sha256((guard.fingerprint() + commlink.fingerprint()).encode())
    for path in (SOURCE, CASES, Path(contract.__file__)):
        result.update(path.read_bytes())
    return result.hexdigest()


def source_inputs(folder, fixture):
    private = prior.private_source
    save, source = (fixture[key] for key in ('save', 'campaign'))
    seal = fixture['source_seal']
    files = read_json(private(folder / seal['name'], seal['sha256']))['files']

    def sealed(name, digest):
        if files[name]['sha256'] != digest:
            raise ProtocolError('Original TRACE930 input differs from its sealed file')
        return private(folder / name, digest)

    path = sealed(save['name'], save['sha256'])
    receipt = read_json(sealed('save-930.private.json', save['receipt_sha256']))
    session = read_json(sealed('session.private.json', source['session_sha256']))
    direct, report = (fixture[key] for key in ('source_at_save', 'uninterrupted_audit'))
    world = read_json(sealed(direct['name'], direct['sha256']))
    audit = read_json(sealed(report['name'], report['sha256']))
    if (path.stat().st_size != save['byte_count'] or Path(receipt['path']).name != path.name or
            any(receipt[key] != save[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            [receipt[k] for k in ('completed_turns', 'year')] != [930, 3031] or
            any(session[key] != source[key] for key in ('source_sha256', 'map_sha256', 'seed', 'viewport')) or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__)) or
            (world['native_turn'], world['year']) != (save['native_turn'], 3031) or
            audit['quit_default'] != 'Oops, no, wait!' or
            audit['actual_quit_cancel'] != fixture['input_controls']['cancel-default-no'] or
            audit['actual_close_comm'] != fixture['input_controls']['commlink']):
        raise ProtocolError('Original TRACE930 save or earlier quit audit differs')
    return path, session, world['state'], audit


def commlink_registry(driver):
    lower, native = commlink.lower, commlink.native
    with closing(original.NativeMemory(driver)) as memory:
        root = memory.address(lower.HUD_ROOT)
        panel = memory.address(commlink.COMMLINK_LIST)
        council = memory.address(commlink.COUNCIL)
        button = root + lower.FLAT_BUTTONS_OFFSET + 4 * lower.FLAT_BUTTON_SIZE
        flat = memory.address(lower.FLAT_BUTTON_CLASS)
        if (memory.word(root) != memory.address(lower.HUD_CLASS) or memory.word(root + native.WIN_PARENT) or
                memory.word(panel) != memory.address(commlink.COMMLINK_LIST_CLASS) or memory.word(panel + native.WIN_PARENT) != root or
                memory.word(button) != flat or memory.word(button + native.WIN_PARENT) != root or memory.word(council) != flat):
            raise ProtocolError('Original Commlink registry has an unexpected class or parent')
        names = {panel: ('commlink-list', 'contacts-window'), council: ('council', 'flat-button')}
        nodes = native.collect(memory, panel, lambda address, parent, index: names.get(address))
        return [{'id': node['id'], 'viewport_bounds': node['viewport_bounds'], 'visible': node['subtree_visible']}
                for node in nodes]


def hud_view(image, vision):
    face = rover.hud.button_face(image, (898, 527, 1022, 551), (910, 540), FACE)
    highlighted = image.getpixel((910, 540)) in {(136, 69, 28), (161, 86, 15)}
    label = prior.glyph(image, vision, 'commlink-label', (919, 532, 1004, 547),
                        (0, 0, 0) if highlighted else rover.hud.ORANGE_TEXT, 'COMMLINK', 'commlink')
    return [paint.element('commlink', 'button', 'Commlink', face, 'painted-control', highlighted=highlighted), label]


def contacts_view(image, vision, nodes):
    panel, council = nodes
    if panel['id'] != 'commlink-list' or not panel['visible'] or council['id'] != 'council' or not council['visible']:
        raise VisionError('Original Commlink list and Council are not both visible')
    bounds = paint.bounds(image, (884, 354, 1024, 519), PANEL_LINE)
    row_area = (884, 360, 957, 395)
    contact = paint.text(image, row_area, CONTACT_BLUE, vision.vision)
    if not re.fullmatch(r'1\.?\s*YANG', contact):
        raise VisionError(f'Original Commlink contact differs: {contact!r}')
    status_area = (965, 361, 1021, 393)
    status = paint.text(image, status_area, CONTACT_BLUE, vision.vision)
    if status != 'TREATY':
        raise VisionError(f'Original Commlink relation label differs: {status!r}')
    lower_face = rover.hud.button_face(image, (893, 469, 1021, 495), (900, 482), commlink.ORANGE_FACES)
    votes_area = (904, 494, 1009, 512)
    votes = paint.text(image, votes_area, (255, 255, 255), vision.vision)
    count = re.fullmatch(r'VOTES:?\s*(\d+)', votes)
    if not count:
        raise VisionError(f'Original Commlink vote counter is unavailable: {votes!r}')
    items = [paint.element('contacts', 'panel', 'Commlink contact panel', bounds, 'painted-frame'),
             paint.element('yang', 'text', '1. YANG', paint.bounds(image, row_area, {CONTACT_BLUE}), 'glyph-pixels', 'contacts'),
             paint.element('relation', 'text', 'TREATY', paint.bounds(image, status_area, {CONTACT_BLUE}), 'glyph-pixels', 'contacts'),
             paint.element('council', 'button', 'Council', lower_face, 'painted-control', 'contacts'),
             prior.glyph(image, vision, 'council-label', (914, 475, 997, 492), rover.hud.ORANGE_TEXT, 'COUNCIL', 'council'),
             paint.element('votes', 'text', f'VOTES: {count[1]}', paint.bounds(image, votes_area, {(255, 255, 255)}),
                           'glyph-pixels', 'contacts')]
    return items, {'contact': 'Yang', 'relationship_label': status, 'council_votes': int(count[1])}


def quit_view(image, vision):
    choices = (('quit-no', 'OOPS, NO, WAIT!', 'OOPS, NO, WAITL', (181, 419, 841, 441), (186, 423, 420, 438), True),
               ('quit-yes', "YES, THAT'S AN ORDER MISTER!", 'YOS, THAT’S AN ORDER MISTER!',
                (181, 441, 841, 463), (186, 445, 433, 460), False))
    items = [prior.glyph(image, vision, 'quit-title', (394, 260, 631, 283), paint.BLUE,
                         "SID MEIER'S ALPHA CENTAURI", alternate='SID MEIER’S ALPHA CENTAURI'),
             prior.glyph(image, vision, 'quit-question', (382, 287, 848, 315), paint.BLUE, 'DO YOU REALLY WANT TO QUIT?')]
    for identity, label, alternate, face, box, selected in choices:
        if (image.getpixel((811, face[1] + 9)) in CHOICE_HIGHLIGHT) != selected:
            raise VisionError('Original Quit default No is not explicitly selected')
        raw = paint.text(image, box, (0, 0, 0), vision.vision)
        if raw.replace('’', "'") not in (label, alternate.replace('’', "'")):
            raise VisionError(f'Original Quit choice has unexpected measured text: {raw!r}')
        items.extend((paint.element(identity, 'option', label, paint.bounds(image, face, spatial.CONTROL_FILL),
                                    'painted-control', selected=selected),
                      paint.element(identity + '-label', 'text', label, paint.bounds(image, box, {(0, 0, 0)}),
                                    'glyph-pixels', identity)))
    items.extend(city.control(image, vision, 'ok', 'OK', (179, 469, 843, 496), (486, 475, 539, 491)))
    return items


class Trace(orbital.Trace):
    def __init__(self, path, fixture, reader):
        super().__init__(path, fixture, {}, {}, reader)
        self.initial, self.summary = None, None

    def record(self, driver, key, items, details):
        controller = campaign.Campaign(driver, self, self.path, self.path)
        raw = controller.raw()
        world = controller.world(raw)
        modal = world['all_faction_diplomacy']['modal']
        if modal != int(key == 'quit-default-no'):
            raise VisionError(f'Original native Commlink phase {key} has pending modal {modal}')
        guard.hydro.shared.validate_world(guard.hydro.shared.comparable_world(world), 3031, self.fixture)
        camera = rover.map_camera.camera(driver)
        credits = city.energy.balances(driver)
        dust, intakes = orbital.aero.route.dust.native_values(driver, raw)
        projects = orbital.aero.route.projects.projects.project_registry(driver)
        if controller.raw() != raw or city.energy.balances(driver) != credits:
            raise VisionError('Original Commlink native snapshot has not settled')
        stable_world = guard.ground(world)
        additional = {'camera': camera, 'faction_credits': credits, 'dust_word': dust, 'city_intakes': intakes,
                      'project_registry_locations': list(projects)}
        if self.initial is None:
            self.initial = stable_world, additional
            sites, _ = orbital.aero.route.census.city_roster(driver, raw)
            self.summary = {'native_payload_sha256': hash_record(stable_world), 'camera': camera, 'faction_credits': credits,
                            'native_turn': raw['turn'], 'dust_word': dust, 'all_city_intakes_sha256': hash_record(intakes),
                            'project_registry_locations': list(projects),
                            'bases': [{'runtime_id': row['native_slot'], 'owner': row['owner_slot'], 'name': row['name'],
                                       'x': row['tile_xy'][0], 'y': row['tile_xy'][1], 'population': row['population']}
                                      for row in sites],
                            'units': [{'runtime_id': row['runtime_id'], 'owner': row['owner'], 'x': row['x'], 'y': row['y'],
                                       'design_id': row['prototype_id']} for row in raw['units']],
                            'native_selection': world['active_selection'],
                            'research': orbital.aero.route.route.research.research_rows(raw),
                            'native_counts': {'factions': len(raw['players']), 'cities': len(raw['bases']),
                                              'actors': len(raw['units']), 'tiles': len(world['world_tiles']['tiles'])}}
        if (stable_world, additional) != self.initial:
            raise ProtocolError(f'Original Commlink ground state differs at {key}')
        state = world['all_faction_diplomacy']
        point = {'id': key, 'native_turn': raw['turn'], 'modal': modal,
                 'diplomacy_controls': {name: state[name] for name in ('commlink', 'session', 'peer_slot')},
                 'ground_sha256': hash_record(stable_world), 'locations': {'elements': items}, **details}
        campaign.write_json(self.path / f'{key}.private.json', {'state': world, 'point': point, **additional})
        self.trace.append(point)
        return point

    def valid_view(self, driver, key, required=None):
        def measure(image):
            nodes = commlink_registry(driver)
            showing = nodes[0]['visible']
            if required is not None and required != showing:
                raise VisionError('Original Commlink visibility has not settled')
            items = hud_view(image, self)
            details = {'contacts_visible': showing, 'contact_widgets': nodes}
            if showing:
                controls, data = contacts_view(image, self, nodes)
                items.extend(controls)
                details.update(data)
            if key == 'quit-default-no':
                items.extend(quit_view(image, self))
                details['quit_default'] = 'quit-no'
            else:
                landmarks, _ = orbital.aero.earth.map_view(image, self, 3031)
                items.extend(landmarks)
            return items, details
        return self.measured(driver, key, measure)

    def run(self, driver):
        point = self.valid_view(driver, 'loaded-map', False)
        xy = self.fixture['input_controls']['commlink']
        orbital.pointer(driver, point, 'commlink', xy)
        point = self.valid_view(driver, 'commlink-open', True)
        point['key_input'] = {'key': 'Escape'}
        original.base.raw_key(driver, 'Escape')
        point = self.valid_view(driver, 'quit-default-no')
        orbital.pointer(driver, point, 'ok', self.fixture['input_controls']['cancel-default-no'])
        point = self.valid_view(driver, 'quit-canceled')
        if not point['contacts_visible']:
            return
        orbital.pointer(driver, point, 'commlink', xy)
        self.valid_view(driver, 'returned-map', False)


def capture(args, fixture, folder):
    save, session, source, audit = source_inputs(args.inputs, fixture)
    with ExitStack() as cleanup:
        setup, reader = original.base.FactionVision(), rover.menus.glyphs.IngameMenuVision()
        trace = Trace(folder, fixture, reader)
        for observer in (setup, reader, trace):
            cleanup.callback(observer.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[k] != session[k] for k in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE930 runtime differs from its source')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original TRACE930 private directory already contains a save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != fixture['campaign']['map_sha256']:
            raise ProtocolError('Original TRACE930 startup map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, setup, trace, folder, fixture['campaign']['seed'])
        raw, loaded = orbital.load(driver, trace, folder, save, fixture)
        if raw != source['native']:
            raise ProtocolError('Original TRACE930 restored a different native world')
        trace.run(driver)
        prior.private_source(copied, fixture['save']['sha256'])
        historical_phases = [row for row in audit['phases'] if 'commlink' in row['label']]
        fresh = trace.initial[0]
        historical, loaded_diplomacy = (point['all_faction_diplomacy'] for point in (source, fresh))
        diplomacy_matches = all(value == loaded_diplomacy[key] for key, value in historical.items()
                                if key not in ('modal', 'peer_slot'))
        source_delta = {'changed_tiles': guard.hydro.shared.changed_tiles(source['world_tiles'], fresh['world_tiles']),
                        'diplomacy_peer_slots': [historical['peer_slot'], loaded_diplomacy['peer_slot']],
                        'other_ground_matches': diplomacy_matches and
                        all(value == fresh[key] for key, value in source.items() if key not in ('world_tiles', 'all_faction_diplomacy'))}
        return dict(driver.metadata, ocr_version=trace.vision.version, ocr_model_sha256=trace.vision.model_sha256), {
            'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'], 'load': loaded,
            'trace': trace.trace, 'ground': trace.summary, 'uninterrupted_ground_comparison': source_delta,
            'uninterrupted_earlier_route': [{key: phase[key] for key in ('label', 'turn', 'modal')} for phase in historical_phases]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)) or args.inputs.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE930 replay requires the owner-only recorded input fixture')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original TRACE930 replay')
    case, = request['cases']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE930 captures must remain owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original Commlink Quit replay: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if fingerprint() != digest:
        raise ProtocolError('Original TRACE930 observer changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    source_seal=case['input']['source_seal'], uninterrupted_audit=case['input']['uninterrupted_audit'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    contract.validate(output, case['input'])
    write_response(metadata, [{'id': case['id'], 'output': output, 'status': 'ok'}])


if __name__ == '__main__':
    main()
