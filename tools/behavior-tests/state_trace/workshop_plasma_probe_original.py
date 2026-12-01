#!/usr/bin/env python3
"""Replay original TRACE580 Workshop authoring and first production of a Plasma infantry Probe Team."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_late_rover_formers_original as rover
from state_trace import ai_peacekeeper_maritime_original as source
from ui import workshop_component_locations_original as geometry
from ui import workshop_trace_original as design
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/workshop-plasma-probe.json'
DOCUMENT = HERE / 'workshop-plasma-probe-contract.md'
original, prior, replay, campaign, paint = source.original, source.prior, source.replay, source.campaign, source.paint
city, hud = rover.city, rover.hud
ROSTER_INK = (77, 156, 176)
PROBE_INK = (173, 196, 192)
UNIT_INK = (116, 156, 56)
VIEWPORT = [1024, 768]
SITE = [19, 67]
OLD_DESIGN = 127
NEW_DESIGN = 68
RECIPE_KEYS = ('chassis_id', 'weapon_id', 'armor_id', 'reactor_id', 'ability_flags')
ROVER = (1, 21, 1, 1, 0)
CHECKPOINTS = ('reloaded', 'workshop', 'rover-selected', 'chassis-picker', 'infantry-draft', 'armor-picker',
               'plasma-draft', 'applied', 'workshop-done', 'locator', 'capital', 'production-open',
               'production-focused', 'queued', 'ready-to-advance', 'asteroid-strike', 'born')
WORLD_CHECKPOINTS = {'reloaded', 'applied', 'queued', 'asteroid-strike', 'born'}


def fingerprint():
    digest = sha256((source.fingerprint() + rover.fingerprint() + geometry.fingerprint()).encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT):
        digest.update(path.read_bytes())
    return digest.hexdigest()


glyph = replay.glyph

def workshop_paint(image, vision, phase, draft):
    if phase == 'rover-selected':
        frames = sorted(box for box in rover.workshop.COAST.geometry.painted_cards(image.load()) if box[0] == 243)
        items = [paint.element(name, 'option', name.title(), list(box), 'painted-frame')
                 for name, box in zip(('chassis', 'equipment', 'armor'), frames, strict=True)]
        items.extend((
            glyph(image, vision, 'preview-name', (380, 197, 645, 226), design.WORKSHOP_TEXT, 'ROVER PROBE TEAM'),
            glyph(image, vision, 'material-quote', (380, 225, 640, 244), (255, 0, 0), 'COST: 48!'),
        ))
        render = {'preview_name': 'ROVER PROBE TEAM', 'cost_minerals': 48}
    else:
        render, items = rover.workshop.design_paint(image, vision, 'workshop', {'modal_state': 1, 'draft': draft})
    if phase == 'workshop':
        items.append(glyph(image, vision, 'roster-entry', (319, 708, 370, 719), ROSTER_INK, '64. ROVER'))
    items.extend((
        glyph(image, vision, 'workshop-title', (380, 580, 651, 616), design.WORKSHOP_TEXT, 'DESIGN WORKSHOP'),
        glyph(image, vision, 'draft-status', (286, 643, 744, 676), design.WORKSHOP_TEXT,
              design.read_label(design.label_mask(image, (286, 643, 744, 676), design.WORKSHOP_TEXT, vision.vision),
                                vision.vision)),
    ))
    if (render['preview_name'], render['cost_minerals']) != {
            'workshop': ('MISSILE SQUAD', 16), 'rover-selected': ('ROVER PROBE TEAM', 48),
            'infantry-draft': ('PROBE TEAM', 24), 'plasma-draft': ('PROBE TEAM', 32), 'applied': ('PROBE TEAM', 32),
    }[phase]:
        raise VisionError('Original Workshop preview and quote differ')
    return items, {'preview': {name: render[name] for name in ('preview_name', 'cost_minerals')}}


def picker_paint(image, vision, kind):
    pixels = image.load()
    frame = geometry.painted_frame(pixels)
    items = [paint.element('picker', 'panel', f'{kind.title()} picker', frame, 'painted-frame')]
    labels = ({(0, 0): ('INFANTRY',), (0, 1): ('SPEEDER',), (0, 3): ('FOIL',), (0, 4): ('CRUISER',)}
              if kind == 'chassis' else {
                  (0, 0): ('NO ARMOR',), (0, 1): ('SYNTHMETAL', 'ARMOR'), (0, 2): ('PLASMA STEEL', 'ARMOR')})
    for row, col, box in geometry.cell_frames(pixels, frame):
        left, top, right, bottom = box
        identity = f'cell-{row}-{col}'
        names = labels.get((row, col), ())
        items.append(paint.element(identity, 'option', ' '.join(names) or None, box, 'painted-frame',
                                   'picker', selected=pixels[left + 1, top] == (73, 108, 61), row=row, column=col))
        if names:
            for index, name in enumerate(names):
                y = top + 1 + index * 11
                alternate = {'SPEEDER': 'SPEECER', 'NO ARMOR': 'NG ARMOR'}.get(name)
                items.append(glyph(image, vision, f'{identity}-name-{index}', (left + 3, y, right - 2, y + 11),
                                   design.PICKER_LABEL, name, identity, alternate=alternate))
            for metric, region in (('metric', (left + 2, bottom - 18, right - 20, bottom - 2)),
                                   ('value', (right - 13, bottom - 18, right - 2, bottom - 2))):
                area = paint.bounds(image, region, {design.WORKSHOP_TEXT})
                items.append(paint.element(f'{identity}-{metric}', 'text', None, area, 'glyph-pixels', identity))
        else:
            region = (left + 3, top + 1, right - 2, top + 23)
            if any(pixel == design.PICKER_LABEL for pixel in image.crop(region).getdata()):
                items.append(paint.element(f'{identity}-title', 'text', None,
                                           paint.bounds(image, region, {design.PICKER_LABEL}), 'glyph-pixels', identity))
    return items, {'picker': kind}


def catalogue(image, vision, driver, expected_focus):
    options, selected, total = rover.native_catalogue(driver)
    if selected != expected_focus or options[5:11] != [67, 1, 5, OLD_DESIGN, 6, NEW_DESIGN]:
        raise VisionError('Original production page or selected Probe Team has not settled')
    items = []
    for index, native_id in enumerate(options):
        area = city.naval.native_cell_region(index)
        x, y, right, _ = area
        identity = f'option-{index}'
        label = 'Probe Team' if index == 10 else None
        ink = (x + 3, y + 5, right - 2, y + 23)
        items.append(paint.element(identity, 'option', label, paint.bounds(image, area, city.picker.CARD_EDGE),
                                   'painted-frame', native_id=native_id, selected=index == selected))
        if label:
            items.append(glyph(image, vision, 'plasma-probe-label', ink, PROBE_INK, 'PROBE TEAM',
                               identity, alternate='PROHE TEAM'))
        else:
            colors = city.picker.TITLE_COLORS | {(218, 134, 119)}
            items.append(paint.element(f'{identity}-label', 'text', None, paint.bounds(image, ink, colors),
                                       'glyph-pixels', identity))
    focus = paint.bounds(image, city.naval.native_cell_region(selected), {city.naval.WHITE})
    items.append(paint.element('focus-outline', 'selection-highlight', None, focus, 'painted-highlight',
                               f'option-{selected}'))
    for name, face in city.picker.FOOTER:
        x, y, right, bottom = face
        items.extend(city.control(image, vision, name, name.upper(), face, (x + 5, y + 3, right - 5, bottom - 2)))
    return items, {'catalogue': {'options': options, 'focus_index': selected, 'total_count': total}}


def city_paint(image, vision, queued):
    if not queued:
        return rover.city_view(image, vision, 'ROVER FORMERS')
    items = [
        glyph(image, vision, 'title', (394, 584, 632, 617), (16, 228, 0), 'GAIA’S LANDING',
              alternate="GAIA'S LANDING"),
        glyph(image, vision, 'current-project-label', (10, 638, 136, 653), (53, 61, 115), 'PROBE TEAM'),
        glyph(image, vision, 'intake-use', (450, 350, 525, 367), (144, 184, 228), '003 - 002'),
        glyph(image, vision, 'mineral-surplus', (723, 351, 757, 367), (176, 212, 235), '+001'),
    ]
    for name, y in (('change', 714), ('hurry', 736)):
        items.extend(city.control(image, vision, name, name.upper(), (137, y - 2, 239, y + 22),
                                  (148, y + 3, 228, y + 17)))
    return items, {}


def map_paint(image, vision, year, born=False):
    items = [
        glyph(image, vision, 'mission-year', (785, 725, 901, 741), hud.TEAL_TEXT, f'MISSION YEAR {year}'),
        paint.element('turn-complete', 'button', 'Turn Complete',
                      paint.bounds(image, (780, 569, 1019, 598), {hud.ORANGE_TEXT}), 'painted-outline'),
        glyph(image, vision, 'turn-complete-label', (835, 576, 966, 592), hud.ORANGE_TEXT, 'TURN COMPLETE',
              'turn-complete'),
    ]
    if born:
        for key, label, region, alternate in (
                ('unit-name', 'PROBE TEAM', (12, 640, 123, 652), 'PROHE TEAM'),
                ('unit-stats', '(0-3-1)', (12, 652, 123, 667), None),
                ('unit-morale', 'HARDENED', (12, 668, 123, 679), None),
                ('unit-home', "GAIA'S LANDING", (12, 681, 167, 695), None),
                ('unit-moves', 'MOVES: 1', (12, 696, 155, 707), None)):
            items.append(glyph(image, vision, key, region, UNIT_INK, label, alternate=alternate))
        items.append(paint.element('order-text', 'text', None,
                                   paint.bounds(image, (12, 710, 123, 720), {UNIT_INK}), 'glyph-pixels'))
    return items, {}


class ProbeVision(campaign.CampaignVision):
    def __init__(self, path):
        super().__init__()
        self.path = path
        self.controller = None
        self.trace = []

    def native_point(self, driver, identity, raw, expected_workshop):
        world = source.support.original_world(driver, self.controller, raw)
        with closing(original.NativeMemory(driver)) as memory:
            window = bool(memory.image_word(design.DESIGN_WINDOW + design.WINDOW_STATE) & 1)
            if window != expected_workshop:
                raise VisionError('Original Workshop visibility has not settled')
            draft = design.read_draft(memory, 1) if window else None
        context = self.controller.context()
        registry = {row['slot']: row for row in world['prototype_registry']}
        capital, = (row for row in world['queues'] if row['base_slot'] == 0)
        if (capital['owner'], capital['tile']) != (1, SITE):
            raise ProtocolError('Original Gaia capital slot and location disagree')
        units = [row for row in raw['units'] if (row['owner'], row['prototype_id']) == (1, NEW_DESIGN)]
        if len(units) > 1:
            raise ProtocolError('Original checkpoint has multiple new Probe Team actors')
        actor = None
        if units:
            unit, = units
            actor = {'native_slot': unit['runtime_id'], 'design_id': unit['prototype_id'], 'owner_slot': unit['owner'],
                     'home_base_slot': unit['home_base_id'], 'tile': [unit['x'], unit['y']],
                     'movement_spent': unit['movement_spent'], 'order_code': unit['order_code'],
                     'damage': unit['damage'],
                     'active_selection': context == {'mode': 1, 'selected_native_slot': unit['runtime_id']}}
        point = {'id': identity, 'native_turn': raw['turn'], 'modal': world['all_faction_diplomacy']['modal'],
                 'viewport_size': VIEWPORT, 'draft': draft, 'capital': capital, 'source_design': registry[OLD_DESIGN],
                 'plasma_design': registry.get(NEW_DESIGN), 'actor': actor, 'selection': context,
                 'all_faction_energy': city.energy.balances(driver)}
        if identity in WORLD_CHECKPOINTS:
            point['world'] = prior.traced_world(world)
        return point, world

    def measured(self, driver, identity, painter, workshop_open=False, modal=0):
        frame = self.path / f'{identity}.png'
        deadline, error = time.monotonic() + 22, None
        while time.monotonic() < deadline:
            driver.snapshot(frame)
            try:
                raw = original.native(driver)
                point, world = self.native_point(driver, identity, raw, workshop_open)
                if point['modal'] != modal:
                    raise VisionError('Original window mode has not settled')
                image = replay.screenshot(frame, self)
                items, details = painter(image, point)
                point.update(details, locations=prior.location_set(items))
                if identity in ('reloaded', 'workshop-done', 'ready-to-advance', 'born'):
                    point['camera'] = rover.map_camera.camera(driver)
                return self.store(point, world)
            except (VisionError, ValueError) as fault:
                error = fault
                time.sleep(.25)
        raise ProtocolError(f'Original {identity} did not settle: {error}')

    def store(self, point, world):
        self.trace.append(point)
        campaign.write_json(self.path / f"{point['id']}.private.json", {'state': world, 'observation': point})
        return point

    def close_known_prompt(self, driver, image):
        try:
            identity, items = source.notice_paint(image.convert('RGB'), self)
        except VisionError:
            return super().close_known_prompt(driver, image)
        if identity != 'asteroid-strike':
            raise ProtocolError('Original Plasma Probe replay reached an unexpected project notice')
        point, world = self.native_point(driver, identity, original.native(driver), False)
        if (point['native_turn'], point['modal']) != (582, 1):
            raise ProtocolError('Original asteroid prompt lacks its measured pending calendar')
        point['pending_year'] = 2682
        point['locations'] = prior.location_set(items)
        image.save(self.path / f'{identity}.png')
        target = source.support.center(items, 'ok')
        city.click(driver, point, 'ok', target)
        self.store(point, world)
        return True


def route(driver, vision):
    observe = vision.measured

    def workshop(phase):
        return observe(driver, phase, lambda image, point: workshop_paint(image, vision, phase, point['draft']),
                       workshop_open=True, modal=1)

    def picker(kind):
        return observe(driver, f'{kind}-picker', lambda image, point: picker_paint(image, vision, kind),
                       workshop_open=True, modal=2)

    def map_view(phase, year=2681, born=False):
        return observe(driver, phase, lambda image, point: map_paint(image, vision, year, born))

    map_view('reloaded')
    original.base.raw_key(driver, 'u')
    point = workshop('workshop')
    city.click(driver, point, 'roster-entry', (346, 714))
    point = workshop('rover-selected')
    city.click(driver, point, 'chassis', (295, 215))
    point = picker('chassis')
    city.click(driver, point, 'cell-0-0', (295, 216))
    point = workshop('infantry-draft')
    city.click(driver, point, 'armor', (295, 402))
    point = picker('armor')
    city.click(driver, point, 'cell-0-2', (511, 216))
    point = workshop('plasma-draft')
    city.click(driver, point, 'apply', (295, 499))
    point = workshop('applied')
    city.click(driver, point, 'done', (295, 525))
    map_view('workshop-done')
    original.base.raw_key(driver, 'ctrl+b')
    point = observe(driver, 'locator', lambda image, _: city.locator_view(image, vision), modal=1)
    if not next(item['selected'] for item in point['locations']['elements'] if item['id'] == 'gaia'):
        raise ProtocolError('Original locator did not select Gaia’s Landing')
    city.click(driver, point, 'zoom', (567, 354))
    point = observe(driver, 'capital', lambda image, _: city_paint(image, vision, False))
    city.click(driver, point, 'change', (187, 724))
    point = observe(driver, 'production-open', lambda image, _: catalogue(image, vision, driver, 5), modal=1)
    city.click(driver, point, 'option-10', (242, 337))
    point = observe(driver, 'production-focused', lambda image, _: catalogue(image, vision, driver, 10), modal=1)
    city.click(driver, point, 'ok', (561, 515))
    observe(driver, 'queued', lambda image, _: city_paint(image, vision, True))
    original.base.raw_key(driver, 'Escape')
    point = map_view('ready-to-advance')
    point['input'] = {'control': 'turn-complete', 'click_viewport_point': [890, 584]}
    _, acks = replay.advance(driver, vision, vision.path, vision.controller, 2682)
    if acks != 1:
        raise ProtocolError('Original Probe birth has a different acknowledgment count')
    map_view('born', 2682, True)
    return vision.trace


def validate_trace(trace):
    if tuple(point['id'] for point in trace) != CHECKPOINTS:
        raise ProtocolError('Original Probe design replay has a different checkpoint sequence')
    points = {point['id']: point for point in trace}
    baseline = points['reloaded']
    reference = baseline['source_design']
    for point in trace:
        if point['source_design'] != reference:
            raise ProtocolError('Existing original Rover Probe design changed')
        if sorted(point['all_faction_energy']) != [f'player:{i}' for i in range(1, 8)]:
            raise ProtocolError('Original energy scope lost a faction')
        if point['native_turn'] == 581 and point['all_faction_energy'] != baseline['all_faction_energy']:
            raise ProtocolError('Original design and queue controls altered the treasury')
    for key, slot, recipe in (
            ('rover-selected', OLD_DESIGN, ROVER), ('chassis-picker', OLD_DESIGN, ROVER),
            ('infantry-draft', NEW_DESIGN, (0, 21, 1, 1, 0)), ('armor-picker', NEW_DESIGN, (0, 21, 1, 1, 0)),
            ('plasma-draft', NEW_DESIGN, (0, 21, 2, 1, 0)), ('applied', NEW_DESIGN, (0, 21, 2, 1, 0))):
        draft = points[key]['draft']
        if (draft['slot'], tuple(draft[field] for field in RECIPE_KEYS)) != (slot, recipe):
            raise ProtocolError(f'Original Probe draft differs at {key}')
    applied = points['applied']['plasma_design']
    if (applied['name'], applied['chassis'], applied['weapon'], applied['armor'], applied['reactor'],
            applied['abilities'], applied['cost'], applied['prototyped']) != ('Probe Team', 0, 21, 2, 1, 0, 4, False):
        raise ProtocolError('Original Apply did not register the observed Plasma Infantry recipe')
    index_applied = CHECKPOINTS.index('applied')
    for point in trace[:index_applied]:
        if point['plasma_design'] is not None:
            raise ProtocolError('Original trial allocated a design before Apply')
    for point in trace[index_applied:-1]:
        if point['plasma_design'] != applied:
            raise ProtocolError('Original trial changed the applied design before birth')
    for point in trace[:CHECKPOINTS.index('queued')]:
        if point['capital'] != baseline['capital']:
            raise ProtocolError('Original capital project changed before explicit confirmation')
    gaia = baseline['world']['native']['players'][0]
    if (baseline['capital']['project'], baseline['capital']['minerals']) != (67, 31) or (
            gaia['id'] != 1 or not gaia['is_human'] or not {13, 32} <= set(gaia['owned_tech_ids'])):
        raise ProtocolError('Original loaded capital or owned component technology differs')
    queued = points['queued']['capital']
    if queued != {**baseline['capital'], 'project': NEW_DESIGN} or points['asteroid-strike']['capital'] != queued:
        raise ProtocolError('Original confirmed queue did not retain the pre-completion mineral stock')
    if any(point['actor'] is not None for point in trace[:-1]):
        raise ProtocolError('Original Probe Team appeared before the measured asteroid pause closed')
    born = points['born']
    actor = born['actor']
    if (born['native_turn'] != 582 or born['modal'] != 0 or actor is None or
            (actor['tile'], actor['home_base_slot'], actor['movement_spent'], actor['order_code'], actor['damage'],
             actor['active_selection']) != (SITE, 0, 0, 0, 0, True) or
            born['capital'] != {**queued, 'minerals': 0} or
            (applied['flags'], born['plasma_design']['flags'], born['plasma_design']['prototyped']) != (1, 5, True)):
        raise ProtocolError('Original settled map did not produce and select the authored Probe Team')
    if {key: value for key, value in born['plasma_design'].items() if key not in ('flags', 'prototyped')} != {
            key: value for key, value in applied.items() if key not in ('flags', 'prototyped')}:
        raise ProtocolError('Original production changed the authored design recipe')
    loaded_world = baseline['world']
    for key in ('applied', 'queued'):
        world = points[key]['world']
        expected = loaded_world['native']
        if key == 'queued':
            expected = {**expected, 'bases': [{**expected['bases'][0], 'project_id': NEW_DESIGN}, *expected['bases'][1:]]}
        if world['native'] != expected or world['entity_locations'] != loaded_world['entity_locations']:
            raise ProtocolError(f'Original {key} altered unrelated native actors or locations')
        expected_queue = loaded_world['queues'] if key == 'applied' else [queued, *loaded_world['queues'][1:]]
        if world['queues'] != expected_queue:
            raise ProtocolError(f'Original {key} altered unrelated production queues')
    return {'authored_design': applied, 'born_design': born['plasma_design'], 'actor': actor,
            'queued_capital': queued, 'settled_capital': born['capital']}


def capture(args, fixture, directory):
    source_case, = read_json(source.CASES)['cases']
    source_fixture = source_case['input']
    if (fixture['source_case'], fixture['save_sha256'], fixture['source_design'], fixture['new_design'],
            fixture['city_slot'], fixture['city_tile'], fixture['years']) != (
            source_case['id'], source_fixture['save']['sha256'], OLD_DESIGN, NEW_DESIGN, 0, SITE, [2681, 2682]):
        raise ProtocolError('Original Plasma Probe case differs from its declared source')
    save, session, references, _ = source.source_inputs(args.inputs, source_fixture)
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private scratch for a fresh original Plasma Probe replay')
    with ExitStack() as cleanup:
        menu, vision = original.base.FactionVision(), ProbeVision(directory)
        cleanup.callback(menu.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        if any(driver.metadata[key] != session[key] for key in ('assets_sha256', 'executable_sha256', 'engine_version')):
            raise ProtocolError('Original Plasma Probe replay runtime differs from its source')
        game = driver.work / 'game'
        rules = next(path for path in game.iterdir() if path.name.casefold() == 'alphax.txt')
        if campaign.digest(rules) != prior.hive_trace.RULES_SHA:
            raise ProtocolError('Original Plasma Probe replay requires the stock expansion rules')
        saves = game / 'saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original Plasma Probe replay has an unrelated save in its selector')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        copied.chmod(0o600)
        replay.private_source(copied, fixture['save_sha256'])
        maps = game / 'maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != session['map_sha256']:
            raise ProtocolError('Original Plasma Probe replay map differs from its sealed source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, menu, vision, directory, 1)
        _, loaded = prior.load(driver, vision, directory, copied, 2681)
        vision.controller = campaign.Campaign(driver, vision, directory, saves)
        raw = original.native(driver)
        native = source.support.original_world(driver, vision.controller, raw)
        loaded_world, primary_world = map(prior.traced_world, (native, references[2681]))
        match = {key: loaded_world[key] == primary_world[key] for key in loaded_world
                 if key not in ('native', 'diplomacy')}
        observed, primary = loaded_world['native'], primary_world['native']
        observed_units = [{key: value for key, value in unit.items() if key != 'home_base_id'}
                          for unit in observed['units']]
        match['native'] = {**observed, 'units': observed_units} == primary
        match['diplomacy'] = all(loaded_world['diplomacy'][key] == value for key, value in
                                 primary_world['diplomacy'].items() if key != 'peer_slot')
        if not all(match.values()):
            raise ProtocolError('Original Plasma Probe Load differs from its sealed native source')
        trace = route(driver, vision)
        outcome = validate_trace(trace)
        first = read_json(directory / 'reloaded.private.json')['state']['prototype_registry']
        applied = read_json(directory / 'applied.private.json')['state']['prototype_registry']
        queued = read_json(directory / 'queued.private.json')['state']['prototype_registry']
        if [row for row in applied if row['slot'] != NEW_DESIGN] != first or applied != queued:
            raise ProtocolError('Original Apply or City Change altered an unrelated design')
        for path in (copied, save):
            replay.private_source(path, fixture['save_sha256'])
        loaded['selector']['elements'] = [row for row in loaded['selector']['elements'] if row['id'] != 'filename-selection']
        output = {'load': loaded, 'trace': trace, 'outcome': outcome, 'source_comparison': match}
        metadata = dict(driver.metadata, source_save_sha256=fixture['save_sha256'], map_sha256=session['map_sha256'],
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
        raise ProtocolError('Undeclared original Plasma Probe replay request')
    case, = request['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original Plasma Probe replay needs owner-only artifacts')
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    if fingerprint() != before:
        raise ProtocolError('Original Plasma Probe replay adapter changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original Plasma Probe replay failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
