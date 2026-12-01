#!/usr/bin/env python3
"""Measure the original Workshop with a cityless faction loaded from BR636."""

import argparse
from collections import Counter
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
from state_trace import workshop_plasma_probe_original as accepted
from ui import workshop_nested_locations_original as roster_geometry, workshop_trace_original as design
from ui.vision import VisionError

original, prior, replay, campaign, paint = accepted.original, accepted.prior, accepted.replay, accepted.campaign, accepted.paint
HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/workshop-cityless.json'
DOCUMENT = HERE / 'workshop-cityless-contract.md'
VIEWPORT = [1024, 768]
NATIVE_TURN = 637
YEAR = 2737
SAVE = 'BR636.SAV'
SITE = [5, 29]
OWNER = 1
OLD_SLOTS = [64, 65, 66, 67, 127]


def fingerprint():
    digest = sha256((accepted.fingerprint() + roster_geometry.fingerprint()).encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def faction_stack(world):
    return [row for row in world['native']['units'] if row['owner'] == OWNER]


def require_cityless(world, expected_counts):
    raw = world['native']
    stack = faction_stack(world)
    if (raw['turn'] != NATIVE_TURN or
            [player['id'] for player in raw['players'] if player['is_human']] != [OWNER] or
            any(city['owner'] == OWNER for city in raw['bases']) or
            any(queue['owner'] == OWNER for queue in world['queues']) or
            Counter(str(unit['prototype_id']) for unit in stack) != expected_counts or
            not all([unit['x'], unit['y']] == SITE for unit in stack)):
        raise ProtocolError('Original cityless Gaian save differs from the nine-unit site')
    return stack


def source_inputs(folder, fixture):
    if folder.stat().st_mode & 0o077:
        raise ProtocolError('Original cityless Workshop needs owner-only input files')
    private = replay.private_source
    sources = {name: read_json(private(folder / name, digest)) for name, digest in fixture['source_receipts'].items()}
    want = fixture['save']
    path = private(folder / want['filename'], want['sha256'])
    receipt = sources['resettlement-636-save.private.json']
    world = sources['resettlement-636-save-confirmed.private.json']
    manifest = sources['save-manifest.private.json']
    session = sources['session.private.json']
    if (path.stat().st_size != want['byte_count'] or Path(receipt['path']).name != SAVE or
            any(receipt[key] != want[key] for key in ('sha256', 'byte_count')) or
            (receipt['native_turn'], receipt['year'], receipt['completed_turns']) != (NATIVE_TURN, YEAR, 636) or
            any(manifest[name] != digest for name, digest in (
                (SAVE, want['sha256']), ('resettlement-636-save.private.json',
                                        fixture['source_receipts']['resettlement-636-save.private.json']),
                ('resettlement-636-save-confirmed.private.json',
                 fixture['source_receipts']['resettlement-636-save-confirmed.private.json']))) or
            session['seed'] != 1 or session['source_sha256'] != campaign.digest(Path(campaign.__file__))):
        raise ProtocolError('Original cityless Workshop provenance differs from the sealed BR636 save')
    if (fixture['owner_slot'], fixture['native_turn'], fixture['mission_year'], fixture['stack_tile'],
            fixture['existing_designs']) != (OWNER, NATIVE_TURN, YEAR, SITE, OLD_SLOTS):
        raise ProtocolError('Original cityless Workshop case differs from the declared native site')
    require_cityless(world, fixture['stack_design_counts'])
    return path, session, world



def selected_file(image, before, vision):
    color = paint.NAVY
    # These separate search areas exclude the edit caret and surrounding fill.
    row_ink = paint.bounds(image, (384, 233, 448, 244), {color})
    field_ink = paint.bounds(image, (366, 481, 430, 492), {color})
    row, field = image.crop(row_ink), image.crop(field_ink)
    if row.size != field.size or any((a == color) != (b == color) for a, b in
                                    zip(row.getdata(), field.getdata(), strict=True)):
        raise VisionError('Original BR636 row and filename field do not have matching glyphs')
    if image.getpixel((650, 236)) not in paint.SELECTED_FILL:
        raise VisionError('Original BR636 file row is not selected')
    if paint.text(image, (382, 234, 430, 243), color, vision.vision) != 'BR636.5':
        raise VisionError('Original selected file does not show the BR636 prefix')
    shell = paint.shell(image, before, (327, 131, 703, 565))
    return [
        paint.element('selector', 'dialog', 'Load', shell, 'painted-composite-difference'),
        paint.element('visible-outline', 'frame', 'Visible outline', paint.outer_frame(image, shell),
                      'contiguous-visible-frame', 'selector'),
        replay.glyph(image, vision, 'selector-title', (478, 162, 545, 178), paint.TEAL, 'LOAD', 'selector'),
        paint.element('file-row', 'option', SAVE, paint.bounds(image, (357, 228, 666, 248), paint.SELECTED_FILL),
                      'painted-highlight', 'selector', selected=True),
        paint.element('file-row-glyph', 'text', SAVE, row_ink, 'glyph-pixels', 'file-row'),
        paint.element('filename-field', 'textbox', 'Filename', paint.bounds(image, (359, 473, 666, 498), {paint.BLUE}),
                      'painted-frame', 'selector'),
        paint.element('filename-glyph', 'text', SAVE, field_ink, 'glyph-pixels', 'filename-field'),
        *paint.buttons(image, vision.vision, False),
    ]


def load(driver, vision, directory):
    fresh = directory / 'fresh-original-map.png'
    original.stable(driver, vision, fresh, 45, 1)
    before = replay.screenshot(fresh, vision)
    original.base.raw_key(driver, 'ctrl+l')
    frame = directory / 'load-open.png'
    prior.persistence.wait_text(driver, vision, frame, prior.persistence.TITLE_BOX, 'LOAD')
    driver.click(425, 240)
    selected = vision.wait(driver, lambda image: selected_file(image.convert('RGB'), before, vision),
                           directory / 'load-selected.png', 25)
    replay.click(driver, selected, 'ok')
    summary_path = directory / 'load-summary.png'
    prior.persistence.wait_text(driver, vision, summary_path, (375, 260, 655, 282), 'DIFFICULTY LEVEL: CITIZEN')
    summary = paint.locate(replay.screenshot(summary_path, vision), before, 'load-summary', vision.vision)['elements']
    if (original.native(driver)['turn'] != NATIVE_TURN or
            next(row['label'] for row in summary if row['id'] == 'mission-year') != f'MISSION YEAR {YEAR}'):
        raise ProtocolError('Original BR636 summary differs from its verified calendar')
    replay.click(driver, summary, 'ok')
    raw = original.stable(driver, vision, directory / 'reloaded-map.png', 45, NATIVE_TURN)
    return raw, {'initial_native_turn': 1, 'summary_native_turn': NATIVE_TURN, 'original_file': SAVE,
                 'selector': prior.location_set(selected), 'summary': prior.location_set(summary)}


PHASES = ('loaded-map', 'workshop-open', 'laser-penetrator', 'rover-formers', 'recon-rover',
          'armor-picker', 'plasma-draft', 'applied', 'workshop-done', 'workshop-reopen',
          'plasma-reselected', 'final-map')
DRAFTS = {
    'workshop-open': (68, 0, 4, 0),
    'laser-penetrator': (66, 5, 1, 0),
    'rover-formers': (67, 1, 18, 0),
    'recon-rover': (65, 1, 1, 1),
    'armor-picker': (65, 1, 1, 1),
    'plasma-draft': (68, 1, 1, 2),
    'applied': (68, 1, 1, 2),
    'workshop-reopen': (69, 0, 4, 0),
    'plasma-reselected': (68, 1, 1, 2),
}
PREVIEWS = {
    'workshop-open': ('MISSILE SQUAD', 16, False, 'DESIGNING NEW UNIT (SLOT #5)'),
    'laser-penetrator': ('LASER PENETRATOR', 16, False, 'EXAMINING PREVIOUS DESIGN'),
    'rover-formers': ('ROVER FORMERS', 40, False, 'EXAMINING PREVIOUS DESIGN'),
    'recon-rover': ('RECON ROVER', 32, True, 'EXAMINING PREVIOUS DESIGN'),
    'plasma-draft': ('PLASMA DEFENSIVE', 40, True, 'NEW DESIGN BASED ON OLD'),
    'applied': ('PLASMA DEFENSIVE', 40, True, 'EXAMINING PREVIOUS DESIGN'),
    'workshop-reopen': ('MISSILE SQUAD', 16, False, 'DESIGNING NEW UNIT (SLOT #6)'),
    'plasma-reselected': ('PLASMA DEFENSIVE', 40, True, 'EXAMINING PREVIOUS DESIGN'),
}
FRESH_DESIGN = {'slot': 68, 'name': 'Plasma Defensive', 'chassis': 1, 'weapon': 1, 'armor': 2, 'reactor': 1,
                'capacity': 0, 'cost': 5, 'abilities': 0, 'obsolete': 0, 'flags': 1, 'prototyped': False}


def tutorial_paint(image, vision):
    tip = 'founding-advice'
    scope = (11, 626, 639, 756)
    panel = paint.bounds(image, scope, {(13, 18, 15)})
    labels = [paint.element(tip, 'panel', 'Colony Pod placement advice', panel, 'painted-surface')]
    first = accepted.glyph(image, vision, 'tip-first-line', (25, 657, 622, 671), paint.BLUE,
                           'BECAUSE OF ITS PROXIMITY TO FERTILE LAND AND OTHER RESOURCES, THIS WOULD BE AN EXCELLENT',
                           tip)
    labels.append(first)
    for i, area in enumerate(((24, 676, 619, 692), (24, 695, 231, 711)), 2):
        labels.append(paint.element(f'tip-line-{i}', 'text', None, paint.bounds(image, area, {paint.BLUE}),
                                    'glyph-pixels', tip))
    for identity, label, face, box in (
            ('dont-show', 'DON’T SHOW AGAIN', (22, 723, 322, 747), (80, 728, 264, 743)),
            ('close-tip', 'CLOSE', (325, 723, 626, 747), (370, 728, 576, 743))):
        labels.extend((
            paint.element(identity, 'button', label, paint.bounds(image, face, paint.spatial.CONTROL_FILL),
                          'painted-control', tip),
            accepted.glyph(image, vision, identity + '-label', box, paint.BLACK, label, identity),
        ))
    return labels


def map_paint(image, vision, initial):
    items, _ = accepted.map_paint(image, vision, YEAR)
    menu = accepted.hud.button_face(image, (8, 528, 120, 548), (20, 536), accepted.hud.HUD_BUTTON)
    items.extend((
        paint.element('menu', 'button', 'Menu', menu, 'painted-control'),
        accepted.glyph(image, vision, 'menu-label', (28, 532, 88, 545), accepted.hud.ORANGE_TEXT, 'MENU', 'menu'),
    ))
    if initial:
        items.extend(tutorial_paint(image, vision))
    else:
        for key, label, region, alternate in (
                ('unit-name', 'COLONY POD', (30, 640, 111, 651), 'COLONY POX'),
                ('unit-stats', '(0-1-1)', (12, 652, 123, 667), None),
                ('unit-home', 'INDEPENDENT', (12, 668, 112, 679), 'INDEOENDENT'),
                ('unit-moves', 'MOVES: 1', (12, 681, 112, 695), None),
                ('unit-orders', 'NO ORDERS', (12, 696, 112, 708), None),
        ):
            items.append(accepted.glyph(image, vision, key, region, accepted.UNIT_INK, label, alternate=alternate))
    return items, {'visible_founding_advice': initial}


def fitted_roster(image, vision):
    elements, visible = [], []
    for row in roster_geometry.roster_cells(image, image.load()):
        col = row['column']
        left, top, right, _ = row['bounds']
        area = (left + 1, top + 2, right - 1, top + 12)
        ink = paint.bounds(image, area, {accepted.ROSTER_INK})
        label = paint.text(image, area, accepted.ROSTER_INK, vision.vision)
        key = f'roster-{col}'
        elements.extend((
            paint.element(key, 'option', label, row['bounds'], 'painted-frame', selected=row['highlighted'], column=col),
            paint.element(key + '-label', 'text', label, ink, 'glyph-pixels', key),
        ))
        visible.append(label)
    return elements, visible


def workshop_paint(image, vision, phase):
    name, cost, red, status = PREVIEWS[phase]
    quote = f'COST: {cost}' + ('!' if red else '')
    color = (255, 0, 0) if red else design.WORKSHOP_TEXT
    items, roster = fitted_roster(image, vision)
    frames = sorted(box for box in accepted.rover.workshop.COAST.geometry.painted_cards(image.load()) if box[0] == 243)
    items.extend(paint.element(key, 'option', key.title(), list(box), 'painted-frame')
                 for key, box in zip(('chassis', 'equipment', 'armor'), frames, strict=True))
    for identity, box, label, ink in (
            ('workshop-title', (380, 580, 651, 616), 'DESIGN WORKSHOP', design.WORKSHOP_TEXT),
            ('draft-status', (286, 643, 744, 676), status, design.WORKSHOP_TEXT),
            ('preview-name', (380, 197, 645, 226), name, design.WORKSHOP_TEXT),
            ('material-quote', (380, 225, 640, 244), quote, color),
    ):
        items.append(accepted.glyph(image, vision, identity, box, ink, label))
    for key, area in (('apply', (242, 488, 349, 510)), ('done', (242, 514, 349, 536))):
        items.extend(accepted.rover.workshop.painted_button(image, vision.vision, key, area))
    return items, {'visible_roster': roster, 'preview': {'name': name, 'cost_minerals': cost, 'red_quote': red,
                                                         'status': status}}


def armor_paint(image, vision):
    items, details = accepted.picker_paint(image, vision, 'armor')
    return items, details


def loaded_comparison(observed, primary):
    native = observed['native']
    units = [{key: value for key, value in unit.items() if key != 'home_base_id'} for unit in native['units']]
    observed_dip, primary_dip = observed['all_faction_diplomacy'], primary['all_faction_diplomacy']
    exact = {key: observed[key] == primary[key] for key in primary if key not in ('native', 'all_faction_diplomacy')}
    exact['native'] = {**native, 'units': units} == primary['native']
    exact['diplomacy'] = all(observed_dip[key] == value for key, value in primary_dip.items() if key != 'peer_slot')
    if not all(exact.values()):
        raise ProtocolError('Original BR636 native Load does not match the sealed world')
    return {'matched_scopes': exact, 'idle_peer_slot': {'sealed': primary_dip['peer_slot'], 'reloaded': observed_dip['peer_slot']}}


class CitylessVision(campaign.CampaignVision):
    def __init__(self, path, driver, saves, fixture):
        super().__init__()
        self.path = path
        self.driver = driver
        self.controller = campaign.Campaign(driver, self, path, saves)
        self.fixture = fixture
        self.trace = []
        self.native_baseline = None
        self.energy_baseline = None

    def observe(self, phase):
        frame = self.path / f'{phase}.png'
        deadline, error = time.monotonic() + 22, None
        # The Workshop scrolls its visible row after selection.
        time.sleep(.65)
        while time.monotonic() < deadline:
            self.driver.snapshot(frame)
            try:
                return self.read_checkpoint(phase, frame)
            except (VisionError, ValueError) as fault:
                error = fault
                time.sleep(.25)
        raise ProtocolError(f'Original cityless Workshop {phase} did not settle: {error}')

    def read_checkpoint(self, phase, frame):
        raw = original.native(self.driver)
        world = accepted.source.support.original_world(self.driver, self.controller, raw)
        phase_slot = DRAFTS.get(phase)
        modal = 2 if phase == 'armor-picker' else int(phase_slot is not None)
        if world['all_faction_diplomacy']['modal'] != modal:
            raise VisionError('Original cityless Workshop modal is still settling')
        with closing(original.NativeMemory(self.driver)) as memory:
            opened = bool(memory.image_word(design.DESIGN_WINDOW + design.WINDOW_STATE) & 1)
            if opened != (phase_slot is not None):
                raise VisionError('Original cityless Workshop open state is still settling')
            draft = design.read_draft(memory, OWNER) if opened else None
        if opened and (tuple(draft[key] for key in ('slot', 'chassis_id', 'weapon_id', 'armor_id')) != phase_slot or
                       (draft['reactor_id'], draft['ability_flags'], draft['custom_name']) != (1, 0, '')):
            raise VisionError('Original cityless Workshop draft readback is still settling')
        energy = accepted.city.energy.balances(self.driver)
        stack = require_cityless(world, self.fixture['stack_design_counts'])
        if (world['active_selection'] != {'mode': 1, 'selected_native_slot': 139} or
                any(actor['home_base_id'] != -1 for actor in stack)):
            raise ProtocolError('Original cityless stack lost its independent Colony Pod selection or home scope')
        if self.native_baseline is None:
            self.native_baseline, self.energy_baseline = world, energy
        expected = self.native_baseline
        for key in ('native', 'queues', 'world_tiles', 'entity_locations', 'active_selection'):
            if world[key] != expected[key]:
                raise ProtocolError(f'Original same-year Workshop inputs altered {key}')
        if energy != self.energy_baseline or sorted(energy) != [f'player:{i}' for i in range(1, 8)]:
            raise ProtocolError('Original cityless Workshop inputs altered faction treasuries')
        old_dip, new_dip = expected['all_faction_diplomacy'], world['all_faction_diplomacy']
        if {**new_dip, 'modal': old_dip['modal']} != old_dip:
            raise ProtocolError('Original Workshop input changed diplomacy outside its modal mode')
        by_slot = {row['slot']: row for row in world['prototype_registry']}
        authored = by_slot.get(68)
        expected_design = FRESH_DESIGN if PHASES.index(phase) >= PHASES.index('applied') else None
        if authored != expected_design:
            raise VisionError('Original Plasma Defensive registry entry is still settling')
        retained = [row for row in world['prototype_registry'] if row['slot'] != 68]
        if retained != expected['prototype_registry']:
            raise ProtocolError('Original cityless Workshop altered another faction or existing design')
        image = replay.screenshot(frame, self)
        if list(image.size) != VIEWPORT:
            raise ProtocolError('Original cityless Workshop viewport is not physical 1024 by 768')
        if phase == 'armor-picker':
            items, details = armor_paint(image, self)
        elif opened:
            items, details = workshop_paint(image, self, phase)
        else:
            items, details = map_paint(image, self, phase == 'loaded-map')
        point = {'id': phase, 'native_turn': raw['turn'], 'modal': modal, 'draft': draft, 'new_design': authored,
                 'all_faction_energy': energy, 'gaian_city_count': 0, 'gaian_unit_count': len(stack),
                 'selected_actor': stack[-1], 'viewport_size': VIEWPORT, 'locations': prior.location_set(items), **details}
        if not opened:
            point['camera'] = accepted.rover.map_camera.camera(self.driver)
            point['world'] = prior.traced_world(world)
        if phase == 'applied':
            point['world'] = prior.traced_world(world)
        campaign.write_json(self.path / f'{phase}.private.json', {'state': world, 'observation': point})
        self.trace.append(point)
        return point


def click_roster(driver, point, label):
    choices = [item for item in point['locations']['elements'] if item['role'] == 'option' and item['label'] == label]
    if len(choices) != 1:
        raise ProtocolError(f'Original Workshop did not show one roster entry for {label}')
    choice, = choices
    # Aim at the original painted label core, independently of native slot identity.
    ink, = (item for item in point['locations']['elements'] if item['id'] == choice['id'] + '-label')
    left, top, right, bottom = ink['bounds']
    accepted.city.click(driver, point, choice['id'], ((left + right) // 2, (top + bottom) // 2))


def route(driver, vision):
    observe = vision.observe
    point = observe('loaded-map')
    point['input_key'] = 'u'
    original.base.raw_key(driver, 'u')
    point = observe('workshop-open')
    click_roster(driver, point, '3. LASER')
    point = observe('laser-penetrator')
    click_roster(driver, point, '4. ROVER')
    point = observe('rover-formers')
    click_roster(driver, point, '2. RECON')
    point = observe('recon-rover')
    accepted.city.click(driver, point, 'armor', (295, 402))
    point = observe('armor-picker')
    accepted.city.click(driver, point, 'cell-0-2', (511, 216))
    point = observe('plasma-draft')
    accepted.city.click(driver, point, 'apply', (295, 499))
    point = observe('applied')
    accepted.city.click(driver, point, 'done', (295, 525))
    point = observe('workshop-done')
    point['input_key'] = 'u'
    original.base.raw_key(driver, 'u')
    point = observe('workshop-reopen')
    click_roster(driver, point, '5. PLASMA')
    point = observe('plasma-reselected')
    accepted.city.click(driver, point, 'done', (295, 525))
    observe('final-map')
    if tuple(point['id'] for point in vision.trace) != PHASES:
        raise ProtocolError('Original cityless Workshop changed the checkpoint sequence')
    return vision.trace


def capture(args, fixture, directory):
    save, session, expected = source_inputs(args.inputs, fixture)
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private scratch for a fresh original cityless Workshop replay')
    with ExitStack() as cleanup:
        menu = original.base.FactionVision()
        cleanup.callback(menu.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        if any(driver.metadata[key] != session[key] for key in ('assets_sha256', 'executable_sha256', 'engine_version')):
            raise ProtocolError('Original cityless Workshop runtime differs from its source')
        game = driver.work / 'game'
        rules = next(path for path in game.iterdir() if path.name.casefold() == 'alphax.txt')
        if campaign.digest(rules) != prior.hive_trace.RULES_SHA:
            raise ProtocolError('Original cityless Workshop replay requires the stock expansion rules')
        saves = game / 'saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original cityless Workshop replay has an unrelated slot in its selector')
        copied = saves / SAVE
        shutil.copyfile(save, copied)
        copied.chmod(0o600)
        replay.private_source(copied, fixture['save']['sha256'])
        maps = game / 'maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != session['map_sha256']:
            raise ProtocolError('Original cityless Workshop initial map differs from its sealed source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        vision = CitylessVision(directory, driver, saves, fixture)
        cleanup.callback(vision.vision.close)
        prior.workshop.setup(driver, menu, vision, directory, 1)
        raw, loaded = load(driver, vision, directory)
        initial = accepted.source.support.original_world(driver, vision.controller, raw)
        comparison = loaded_comparison(initial, expected)
        trace = route(driver, vision)
        for path in (save, copied):
            replay.private_source(path, fixture['save']['sha256'])
        owned_slots = [row for row in initial['prototype_registry'] if row['slot'] in OLD_SLOTS]
        if [row['slot'] for row in owned_slots] != OLD_SLOTS:
            raise ProtocolError('Original cityless Workshop registry does not contain its declared older designs')
        outcome = {'gaian_designs_before': owned_slots, 'new_design': trace[-1]['new_design'],
                   'stack_tile': SITE, 'stack_design_counts': fixture['stack_design_counts'],
                   'gaian_units': faction_stack(initial), 'gaian_city_count': 0}
        output = {'load': loaded, 'source_comparison': comparison, 'trace': trace, 'outcome': outcome}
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
        raise ProtocolError('Undeclared original cityless Workshop request')
    case, = request['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original cityless Workshop requires owner-only artifacts')
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    if fingerprint() != before:
        raise ProtocolError('Original cityless Workshop adapter changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original cityless Workshop replay failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
