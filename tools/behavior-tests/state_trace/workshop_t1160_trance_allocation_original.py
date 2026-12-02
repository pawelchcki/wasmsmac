#!/usr/bin/env python3
"""Trace protected original Oak production with and without one prior disband."""

import argparse
from collections import Counter
from contextlib import ExitStack, closing
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json
from protocol import ProtocolError, fingerprint as typed_digest, load_request, probe_request, write_response
from state_trace import ai_city_growth_original as grew
from state_trace import ai_turn_order_original as debug
from state_trace import workshop_t1070_dome_queue_original as dome
from state_trace import workshop_t1160_trance_allocation_load as protected
from ui import ingame_menu_locations_original as menus
from ui import workshop_heavy_artillery_original as artillery
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
STEM = 'workshop-t1160-trance-allocation'
CASES = HERE / 'cases' / f'{STEM}.json'
DOCUMENT = HERE / f'{STEM}-contract.md'
WIN_OBSERVER = HERE / 'workshop_t1160_trance_allocation_win.py'
TURN, CITY, TARGET, SITE, CAPITAL = 1161, 36, 72, [4, 38], [0, 38]
original, prior, replay, campaign, paint, require = dome.original, dome.prior, dome.replay, dome.campaign, dome.paint, dome.require
support = dome.former.free.source.accepted.source.support
probe = dome.former.earlier.probe
SIZE = [1024, 768]


def fingerprint():
    digest = sha256((dome.fingerprint() + debug.fingerprint()).encode('ascii'))
    for path in (Path(__file__), Path(protected.__file__), Path(menus.__file__), Path(menus.glyphs.__file__), Path(artillery.__file__),
                 WIN_OBSERVER, HERE / 'ai_base_decisions_win.py', HERE / 'ai_morgan_rollover_win.py',
                 HERE / 'ai_spartan_colony_population_win.py', HERE / 'ai_spartan_completion_gate_win.py',
                 CASES, DOCUMENT):
        digest.update(path.read_bytes())
    return digest.hexdigest()


class Driver(debug.DebugDriver):
    def reset(self):
        game = self.work / 'game'
        (game / 'Alpha Centauri.Ini').write_text(
            '[Alpha Centauri]\nDirectDraw=0\nds3d=0\neax=0\nDisableOpeningMovie=1\nVideo Mode=1024\n'
            '[PREFERENCES]\nForceOldVoxelAlgorithm=1\n')
        paths = (WIN_OBSERVER, game / 'terranx.exe', self.events, self.arm, self.stop)
        command = [str(self.wine), str(original.transport.runtime / 'pythonw.exe'),
                   *map(original.transport.winpath, paths)]
        self.process = subprocess.Popen(command, cwd=game, env=self.env, stdout=self.log, stderr=self.log)

    def finish(self):
        self.stop.touch()
        require(self.process.wait(timeout=15) == 0, 'Original Oak observer did not finish cleanly')
        traces = [json.loads(line) for line in self.events.read_text().splitlines()]
        require(traces[:2] == [{'kind': 'started'}, {'kind': 'ready'}] and traces[-1] == {'kind': 'finished'},
                'Original Oak observer missed its armed boundary')
        return traces[2:-1]


def sources(folder, spec):
    save = spec['save']
    source = replay.private_source(folder / 'saves' / save['name'], save['sha256'])
    session, receipt = (read_json(replay.private_source(folder / name, spec[key])) for name, key in (
        ('session.private.json', 'session_sha256'), ('save-1160.private.json', 'save_receipt_sha256')))
    require(source.stat().st_size == save['byte_count'] and session['seed'] == 1 and session['viewport'] == SIZE and
            all(receipt[key] == save[key] for key in ('sha256', 'byte_count', 'native_turn')),
            'Original read-only TRACE1160 provenance differs')
    return source, session


def raw_point(driver, vision, identity):
    native = original.native(driver)
    world = support.original_world(driver, vision.controller, native)
    cities = {}
    with closing(original.NativeMemory(driver)) as memory:
        for name, site, slot in (('oak', SITE, CITY), ('capital', CAPITAL, 35)):
            queue, = (row for row in world['queues'] if row['owner'] == 1 and row['tile'] == site)
            require(queue['base_slot'] == slot, 'Original city slot identity differs')
            at = memory.address(grew.BASE_TABLE + queue['base_slot'] * grew.BASE_STRIDE)
            resources = grew.contract.decode_base(memory.read(at, grew.BASE_STRIDE))
            require((resources['owner'], resources['x'], resources['y'], resources['minerals_stored']) ==
                    (1, *site, queue['minerals']), 'Independent original city and queue readbacks differ')
            cities[name] = {'queue': queue, 'resources': resources}
    frame = vision.path / f'{identity}.png'
    driver.snapshot(frame)
    vehicles = world['native']['units']
    counts = Counter(unit['owner'] for unit in vehicles)
    factions = [{'native_slot': p['id'], 'alive': p['alive'], 'is_human': p['is_human'],
                 'vehicle_count': counts[p['id']]} for p in native['players']]
    require([p['native_slot'] for p in factions] == list(range(1, 8)) and len(vehicles) == len(native['units']),
            'Original all-faction/vehicle census differs')
    registry, = (record for record in world['prototype_registry'] if record['slot'] == TARGET)
    native_turn = native['turn']
    row = {'id': identity, 'native_turn': native_turn, 'year': 2100 + native_turn,
           'modal': world['all_faction_diplomacy']['modal'], 'viewport_size': SIZE, 'cities': cities,
           'camera': dome.former.free.source.rover.map_camera.camera(driver), 'native_unit_count': len(vehicles),
           'highest_slot_actor': vehicles[-1],
           'prototype': registry, 'all_faction_energy': dome.city.energy.balances(driver), 'factions': factions,
           'd72': [unit for unit in vehicles if unit['owner'] == 1 and unit['prototype_id'] == TARGET],
           'selection': world['active_selection']}
    campaign.write_json(vision.path / f'{identity}.private.json', {'state': world, 'observation': row})
    return row, world, replay.screenshot(frame, vision)


def map_controls(image, vision, year):
    elements, _ = probe.map_paint(image, vision, year)
    ink = (16, 228, 0)
    for identity, area, label in (
            ('capital-label', (468, 328, 584, 343), 'Children of Earth'),
            ('oak-label', (663, 328, 789, 344), 'Resplendent Oak'),
            ('oak-project-label', (649, 344, 795, 358), 'Trance Scout Infantry')):
        elements.append(paint.element(identity, 'text', label, paint.bounds(image, area, {ink}), 'glyph-pixels'))
    return elements


def market_view(image, vision, name):
    title = 'CHIEF ECONOMIST'
    elements = [paint.element('notice', 'dialog', title, paint.bounds(image, (168, 251, 856, 548), {(73, 108, 61)}),
                              'painted-outline'),
                dome.glyph(image, vision, 'notice-title', (397, 260, 631, 282), paint.BLUE, title, 'notice')]
    for index, label in enumerate(('CHAIRMAN YANG OF THE HIVE HAS LAUNCHED A PLAN TO CORNER THE',
                                   'GLOBAL ENERGY MARKET. IF WE CANNOT CAPTURE THE HIVE HEADQUARTERS')):
        top = 289 + index * 20
        elements.append(dome.glyph(image, vision, f'market-line-{index}', (384, top, 846, top + 23),
                                   paint.BLUE, label, 'notice'))
    region = (384, 329, 846, 352)
    observed = paint.text(image, region, paint.BLUE, vision.vision)
    require(observed in {f'BEFORE M.Y. {year}, WE WILL BE {word} TO CAPITULATE!' for year in (3281, 3282)
                         for word in ('FORCE', 'FORCED')}, 'Original market deadline or message differs')
    measured = paint.bounds(image, region, {paint.BLUE})
    campaign.write_json(vision.path / f'{name}-deadline.private.json', {'ocr': observed, 'bounds': measured})
    elements.append(paint.element('market-deadline-line', 'text', 'Market deadline line', measured, 'glyph-pixels', 'notice'))
    elements.extend(dome.city.control(image, vision, 'ok', 'OK', (178, 419, 843, 445), (485, 422, 536, 441), parent='notice'))
    return elements


def wait_state(driver, vision, name, turn, modal):
    deadline = time.monotonic() + 70
    last = None
    while time.monotonic() < deadline:
        native = original.native(driver)
        state = support.original_world(driver, vision.controller, native)
        actual = (native['turn'], state['all_faction_diplomacy']['modal'])
        if actual == (turn, modal) and actual == last:
            time.sleep(.8)
            return raw_point(driver, vision, name)
        last = actual
        time.sleep(.35)
    raw_point(driver, vision, name + '-stop')
    raise ProtocolError(f'Original {name} did not reach {(turn, modal)}, last observed {last}')


def controls(driver, row, elements, target=None, xy=None):
    row['locations'] = prior.location_set(elements)
    if target is not None:
        index = driver.message_sequence
        row['input'] = dome.click_object(driver, elements, target, xy)
        receipt = read_json(driver.events.parent / f'control-message-{index}.json')
        require((receipt['ok'], receipt['point'], receipt['messages'], receipt['target']['origin'], receipt['target']['title']) ==
                (True, list(xy), [512, 513, 514], [0, 0], "Sid Meier's Alpha Centauri"),
                'Original TRACE1160 input delivery receipt differs')
        row['input'].update(messages=receipt['messages'], window_title=receipt['target']['title'])


def centre(box):
    left, top, right, bottom = box
    return [(left + right) // 2, (top + bottom) // 2]


def disband_view(image, vision, focused):
    title = 'CONFIRM DISBAND'
    elements = [paint.element('disband-dialog', 'dialog', title,
                              paint.bounds(image, (168, 251, 856, 548), {(73, 108, 61)}), 'painted-outline'),
                dome.glyph(image, vision, 'disband-title', (394, 260, 634, 280), paint.BLUE, title, 'disband-dialog'),
                dome.glyph(image, vision, 'disband-question', (384, 289, 843, 314), paint.BLUE,
                           'REALLY DISBAND RECON ROVER?', 'disband-dialog')]
    for identity, label, y in (('never-mind', 'NEVER MIND.', 420), ('confirmed', 'CONFIRMED.', 442)):
        selected = image.getpixel((800, y + 8)) in paint.SELECTED_FILL
        require(selected == (identity == focused), 'Original Disband confirmation focus differs')
        elements.extend(dome.city.control(image, vision, identity, label, (178, y - 1, 843, y + 22),
                                          (184, y + 2, 330, y + 18), parent='disband-dialog', selected=selected))
    elements.extend(dome.city.control(image, vision, 'ok', 'OK', (178, 469, 843, 494), (485, 474, 536, 490),
                                      parent='disband-dialog'))
    return elements


def menu_geometry(panel):
    elements = [paint.element('main-menu', 'panel', 'Menu', panel['menu_bounds'], 'painted-frame')]
    for row in panel['headers']:
        name = 'action' if row['label'] == 'ACTION' else f"menu-{row['index']}"
        elements.extend((paint.element(name, 'option', row['label'], row['bounds'], 'painted-control', 'main-menu',
                                       selected=row['active']),
                         paint.element(f'{name}-label', 'text', row['label'], row['glyph_bounds'], 'glyph-pixels', name)))
    submenu = panel['child']
    if submenu:
        elements.append(paint.element('action-submenu', 'panel', 'Action', submenu['bounds'], 'painted-control', 'action'))
        for row in submenu['rows']:
            label = row.get('label')
            name = 'disband-unit' if label == 'DISBAND UNIT' else f"action-{row['index']}"
            if label is None:
                elements.append(paint.element(name, 'separator', None, row['bounds'], 'painted-control', 'action-submenu'))
                continue
            elements.extend((paint.element(name, 'option', label, row['bounds'], 'painted-control', 'action-submenu',
                                           enabled=row['tone'] == 'light'),
                             paint.element(f'{name}-label', 'text', label, row['glyph_bounds'], 'glyph-pixels', name)))
            if row['right_glyph_bounds']:
                elements.append(paint.element(f'{name}-shortcut', 'text', None, row['right_glyph_bounds'], 'glyph-pixels', name))
    return elements


def map_locations(row, world):
    width = world['native']['map']['width']
    points = {'capital': CAPITAL, 'oak': SITE}
    row['city_projection'] = {
        name: {'tile_xy': tile, 'tile_viewport_point': dome.known.flight.projection(tile, row['camera'], width)}
        for name, tile in points.items()
    }


def disband(driver, vision, take, before, image):
    row, world = before
    flag = paint.bounds(image, (408, 707, 464, 743), {(0, 255, 0), (0, 235, 0)})
    require(flag == [414, 713, 430, 736], 'Original capital Recon Rover flag moved')
    flag_items = [paint.element('rover-stack-flag', 'unit-stack-member', 'Recon Rover', flag, 'glyph-pixels')]
    controls(driver, row, [*map_controls(image, vision, 3262), *flag_items], 'rover-stack-flag', centre(flag))
    selected, selected_world, image = take(raw_point(driver, vision, 'my3262-disband-rover-selected'))
    require(selected['selection'] == {'mode': 1, 'selected_native_slot': 14}, 'Original Recon Rover selection differs')
    actor, = (unit for unit in selected_world['native']['units'] if unit['runtime_id'] == 14)
    require((actor['owner'], actor['prototype_id'], actor['x'], actor['y'], actor['home_base_id'], actor['order_code']) ==
            (1, 65, *CAPITAL, -1, 0), 'Original candidate is outside the authorized expendable fork choice')
    selected['disband_actor'] = actor
    original_actors = world['native']['units']
    require(original_actors[14] == {**actor, 'order_code': 2}, 'Original roster selection did not match held actor')
    awakened = [*original_actors[:14], actor, *original_actors[15:]]
    require({**world, 'native': {**world['native'], 'units': awakened}, 'active_selection': selected['selection']} == selected_world,
            'Original roster selection changed more than the chosen held actor')
    require((selected['cities'], selected['all_faction_energy']) == (row['cities'], row['all_faction_energy']),
            'Original roster selection changed the city or energy readback')
    ink = probe.UNIT_INK
    unit = [dome.glyph(image, vision, 'rover-hud', (10, 638, 138, 655), ink, 'RECON ROVER'),
            dome.glyph(image, vision, 'rover-independent', (10, 681, 138, 695), ink, 'INDEPENDENT')]
    for identity, region in (('rover-moves', (10, 695, 138, 708)), ('rover-orders', (10, 708, 138, 720))):
        unit.append(paint.element(identity, 'text', None, paint.bounds(image, region, {ink}), 'glyph-pixels'))
    menu = artillery.menu_button(image, vision.vision)
    controls(driver, selected, [*unit, *menu], 'map-menu', [60, 540])
    reader = menus.glyphs.IngameMenuVision()
    try:
        root = menus.settled(driver, reader, vision, vision.path / 'my3262-disband-menu.png', 'menu')
        root_row, root_world, _ = take(raw_point(driver, vision, 'my3262-disband-menu'))
        action, = (item for item in root['headers'] if item['label'] == 'ACTION')
        controls(driver, root_row, menu_geometry(root), 'action', centre(action['bounds']))
        submenu = menus.settled(driver, reader, vision, vision.path / 'my3262-disband-action.png', action['index'])
        submenu_row, submenu_world, _ = take(raw_point(driver, vision, 'my3262-disband-action'))
        option, = (item for item in submenu['child']['rows'] if item.get('label') == 'DISBAND UNIT' and item['tone'] == 'light')
        require((option['bounds'], root_world['native'], submenu_world['native']) ==
                ([140, 41, 418, 61], selected_world['native'], selected_world['native']), 'Original menu row or selection differs')
        controls(driver, submenu_row, menu_geometry(submenu), 'disband-unit', centre(option['bounds']))
    finally:
        reader.close()
    dialog, dialog_world, image = take(wait_state(driver, vision, 'my3262-disband-dialog', 1162, 1))
    require(dialog_world['native'] == selected_world['native'] and dialog['selection'] == selected['selection'],
            'Original confirmation open changed the guarded candidate or army')
    controls(driver, dialog, disband_view(image, vision, 'never-mind'), 'confirmed', [221, 452])
    focus, focus_world, image = take(wait_state(driver, vision, 'my3262-disband-focused', 1162, 1))
    require(focus_world == dialog_world and focus['cities'] == dialog['cities'] and
            focus['all_faction_energy'] == dialog['all_faction_energy'], 'Original Confirmed choice changed state before OK')
    controls(driver, focus, disband_view(image, vision, 'confirmed'), 'ok', [511, 482])
    result, result_world, image = take(wait_state(driver, vision, 'my3262-disband-confirmed', 1162, 0))
    capital = row['cities']['capital']
    require(capital['queue']['minerals'] == capital['resources']['minerals_stored'] == 0,
            'Original comparison started with unexpected capital minerals')
    expected_cities = {**row['cities'], 'capital': {
        'queue': {**capital['queue'], 'minerals': 16},
        'resources': {**capital['resources'], 'minerals_stored': 16},
    }}
    require((result['cities'], result['all_faction_energy'], result['native_unit_count']) ==
            (expected_cities, row['all_faction_energy'], row['native_unit_count'] - 1),
            'Original confirmation differs from the measured capital mineral change, stable energy and one-unit deletion')
    remaining = [{**u, 'runtime_id': u['runtime_id'] - (u['runtime_id'] > actor['runtime_id'])}
                 for u in awakened if u['runtime_id'] != actor['runtime_id']]
    require(remaining == result_world['native']['units'], 'Original confirmation changed a surviving actor')
    result['d65_independent_capital_count'] = sum(u['owner'] == 1 and u['prototype_id'] == 65 and
                                                [u['x'], u['y']] == CAPITAL and u['home_base_id'] == -1 for u in remaining)
    return result, result_world, image


def route(driver, vision, spec):
    trace = []
    full_worlds = {}

    def take(sample):
        row, world, image = sample
        row['native_world_sha256'] = typed_digest(world)
        trace.append(row)
        full_worlds[row['id']] = world
        return row, world, image

    row, world, image = take(raw_point(driver, vision, 'my3261-ordinary'))
    oak = row['cities']['oak']['queue']
    require((oak['project'], oak['minerals'], row['native_unit_count'], row['d72']) == (TARGET, 5, 2048, []),
            'Original loaded Oak/actor boundary differs')
    driver.arm_after_hold(CITY)
    for count in (1, 2):
        if count == 2 and spec['route'] == 'one-disband':
            row, world, image = disband(driver, vision, take, (row, world), image)
        map_locations(row, world)
        year = 3261 + count
        controls(driver, row, map_controls(image, vision, year - 1), 'turn-complete', [890, 583])
        old_turn = TURN + count - 1
        name = f'my{year}-market'
        row, world, image = take(wait_state(driver, vision, name, old_turn, 1))
        controls(driver, row, market_view(image, vision, name), 'ok', [511, 432])
        row, world, image = take(wait_state(driver, vision, f'my{year}-riot', old_turn + 1, 1))
        riot, _ = dome.notice_view(image, vision, 'riot')
        controls(driver, row, riot, 'proceed', [221, 452])
        row, world, image = take(wait_state(driver, vision, f'my{year}-riot-selected', old_turn + 1, 1))
        riot, _ = dome.notice_view(image, vision, 'riot-proceed')
        controls(driver, row, riot, 'ok', [676, 482])
        row, world, image = take(wait_state(driver, vision, f'my{year}-ordinary', old_turn + 1, 0))
    map_locations(row, world)
    controls(driver, row, map_controls(image, vision, row['year']))
    return trace, full_worlds, driver.finish()


def verify(trace, events, spec):
    by_id = {row['id']: row for row in trace}
    years = [by_id[f'my{year}-ordinary'] for year in (3261, 3262, 3263)]
    compare = [event for event in events if event['kind'] == 'oak-mineral-compare']
    debit = [event for event in events if event['kind'] == 'oak-mineral-debit-entry']
    alloc, = (event for event in events if event['kind'] == 'oak-allocation-entry')
    result, = (event for event in events if event['kind'] == 'oak-allocation-return')
    require([(r['native_turn'], r['cities']['oak']['queue']['minerals'], r['d72']) for r in years] ==
            [(1161, 5, []), (1162, 7, []), (1163, 1, [])], 'Original settled Oak rollover differs')
    require([(e['turn'], e['minerals'], e['required']) for e in compare + debit] ==
            [(1162, 7, 8), (1163, 9, 8), (1163, 9, 8)] and
            (alloc['turn'], alloc['minerals'], alloc['requested_design'], alloc['requested_tile'], alloc['unit_count']) ==
            (1163, 1, TARGET, SITE, 2048) and
            (result['turn'], result['minerals'], result['result'], result['actor'], result['unit_count']) ==
            (1163, 1, -1, None, 2048), 'Original Oak allocation did not match its observed full census and negative return')
    require(all(row['cities']['oak']['queue']['project'] == TARGET for row in trace),
            'Original Oak project changed during the bounded observation')
    outcome = {'native_city_slot': CITY, 'tile_xy': SITE, 'native_project': TARGET, 'settled_stocks': [5, 7, 1],
               'oak_allocation_result': result['result'], 'settled_native_units': years[-1]['native_unit_count'],
               'settled_design72_actors': len(years[-1]['d72']), 'disband_count': 0, 'disbanded_actor': None}
    hive_returns = [e for e in events if e['kind'] == 'hive-allocation-return']
    if spec['route'] == 'one-disband':
        confirmed = by_id['my3262-disband-confirmed']
        pending = by_id['my3263-market']
        new = pending['highest_slot_actor']
        require((confirmed['native_unit_count'], pending['native_unit_count'], new['runtime_id'], new['owner'],
                 new['prototype_id'], new['x'], new['y'], new['home_base_id']) ==
                (2047, 2048, 2047, 2, 162, 1, 3, 0), 'Original single-unit comparison did not show the observed Hive refill')
        matching, = (e for e in hive_returns if e['result'] >= 0)
        fresh = matching['actor']
        require((matching['result'], fresh['slot'], fresh['design'], fresh['owner'], fresh['tile']) ==
                (2047, 2047, 162, 2, [1, 3]) and events.index(matching) < events.index(alloc),
                'Original witnessed Hive allocation edge differs from the later census or Oak ordering')
        outcome.update(disband_count=1, disbanded_actor=by_id['my3262-disband-rover-selected']['disband_actor'],
                       capital_minerals_after_disband=confirmed['cities']['capital']['queue']['minerals'],
                       hive_refill_before_oak=new)
    else:
        require(all(e['result'] == -1 for e in hive_returns), 'Original ordinary replay unexpectedly observed a Hive allocation success')
    return outcome


def capture(args, spec, directory):
    source, session = sources(args.inputs, spec)
    require(shutil.disk_usage(tempfile.gettempdir()).free >= 4 * (2**30), 'Insufficient isolated original scratch')
    with ExitStack() as cleanup:
        setup, vision = original.base.FactionVision(), dome.DomeVision(directory)
        cleanup.callback(setup.vision.close)
        cleanup.callback(vision.vision.close)
        driver = Driver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        require(all(driver.metadata[key] == session[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')),
                'Actual installed original runtime differs from its source')
        isolation = protected.verify_wine_mapping(driver, source, spec)
        local = dome.protect_saves(driver, source)
        game = driver.work / 'game'
        rules = next(path for path in game.iterdir() if path.name.casefold() == 'alphax.txt')
        require(campaign.digest(rules) == prior.hive_trace.RULES_SHA, 'Original stock rules differ')
        maps = game / 'maps'
        for path in maps.iterdir():
            if path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        require(sha256(terrain).hexdigest() == session['map_sha256'], 'Original start map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, setup, vision, directory, 1)
        loaded = protected.load_read_only(driver, vision, directory, source)
        vision.controller = campaign.Campaign(driver, vision, directory, local)
        trace, worlds, events = route(driver, vision, spec)
        output = {'load': loaded, 'isolation': isolation, 'trace': trace, 'hardware_observations': events,
                  'outcome': verify(trace, events, spec)}
        require(protected.verify_wine_mapping(driver, source, spec) == isolation and list(local.iterdir()) == [local / source.name]
                and campaign.digest(source) == spec['save']['sha256'], 'Original protected save inventory was changed')
        metadata = dict(driver.metadata, source_save_sha256=spec['save']['sha256'], map_sha256=session['map_sha256'],
                        original_rules_sha256=prior.hive_trace.RULES_SHA, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256)
        campaign.write_json(directory / 'completed-case.json', {'reference': metadata, 'output': output})
        campaign.write_json(directory / 'full-typed-worlds.private.json', worlds)
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{name}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    require(request == probe_request(read_json(CASES)), 'Undeclared protected TRACE1160 case')
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    require(not args.artifacts.stat().st_mode & 0o077, 'Original TRACE1160 artifacts require owner-only permissions')
    before = fingerprint()
    rows = []
    metadata = None
    for case in request['cases']:
        directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
        reference, output = capture(args, case['input'], directory)
        require(metadata is None or metadata == reference, 'Original stock runtime changed across routes')
        metadata = reference
        rows.append({'id': case['id'], 'status': 'ok', 'output': output})
    require(fingerprint() == before, 'Original TRACE1160 source changed during capture')
    write_response(dict(metadata, adapter_sha256=before, contract='reference.workshop_t1160_trance_allocation.v1'), rows)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE1160 production allocation failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
