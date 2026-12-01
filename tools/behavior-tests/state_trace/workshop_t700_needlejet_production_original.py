#!/usr/bin/env python3
"""Observe an original Laser Needlejet build in the former Recon Rover design slot."""

import argparse
from collections import Counter
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import struct
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import workshop_fusion_acquisition_original as fusion
from state_trace import workshop_plasma_probe_original as probe
from state_trace import workshop_t700_paid_upgrade_original as paid
from ui import energy_market_original as market
from ui.vision import VisionError

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases/workshop-t700-needlejet-production.json'
DOCUMENT = HERE / 'workshop-t700-needlejet-production-contract.md'
PAID_ARCHIVE = HERE / 'observations/smacx-gog-2.0-workshop-t700-paid-upgrade.json'
original, prior, replay, campaign, paint = paid.original, paid.prior, paid.replay, paid.campaign, paid.paint
city, glyph, picker = paid.city, paid.glyph, paid.city.picker
free = paid.free
OAK, CITY, DESIGN, BORN = [4, 38], 46, 65, 106
DEADLINE = 2826


def fingerprint():
    digest = sha256((paid.fingerprint() + fusion.fingerprint() + probe.fingerprint() + market.fingerprint()).encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, PAID_ARCHIVE):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, spec):
    suite = read_json(paid.CASES)
    case, = suite['cases']
    if (spec['paid_case'], spec['paid_archive_sha256'], spec['save_sha256'], spec['starting_native_turn'],
            spec['ending_native_turn'], spec['research_target'], spec['production_city_slot'],
            spec['production_city_tile'], spec['aircraft_design'], spec['market_deadline_year']) != (
            case['id'], campaign.digest(PAID_ARCHIVE), case['input']['save_sha256'], 705, 707, 12, CITY,
            OAK, DESIGN, DEADLINE):
        raise ProtocolError('Original Needlejet production does not match the declared paid source')
    archived = read_json(PAID_ARCHIVE)
    reference = validate_observations(archived, suite)[case['id']]
    if archived['repeat'] != 2:
        raise ProtocolError('Original Needlejet production requires the exact paid refit source')
    refusal, originals = paid.sources(folder, case['input'])
    return reference, refusal, originals


def research_goals(image, vision):
    colors = fusion.research.NESTED.FRAME
    items = [glyph(image, vision, 'research-title', (392, 132, 632, 153), fusion.research.CARD_BLUE,
                   'SELECT RESEARCH GOAL')]
    for identity, caption, area, title in (
            ('progenitor-psych', 'PROGENITOR PSYCH', (32, 155, 349, 638), (95, 165, 280, 189)),
            ('advanced-subatomic-theory', 'ADVANCED SUBATOMIC THEORY', (350, 155, 671, 638), (385, 165, 633, 189)),
            ('secrets-human-brain', 'SECRETS OF THE HUMAN BRAIN', (672, 155, 993, 638), (706, 165, 956, 189))):
        items.extend((paint.element(identity, 'option', caption, paint.bounds(image, area, colors), 'painted-frame'),
                      glyph(image, vision, identity + '-label', title, fusion.research.TEAL, caption, identity)))
    return items


def locator_view(image, vision, selected):
    items = [glyph(image, vision, 'locator-title', city.locator.TITLE_BOX, paint.BLUE, 'SELECT BASE TO FIND')]
    for identity, label, top in (('children', 'CHILDREN OF EARTH', 291), ('oak', 'RESPLENDENT OAK', 311)):
        current = image.getpixel((499, top + 10)) in city.locator.SELECTED
        if current != (selected == identity):
            raise VisionError('Original Base Locator selection has not settled')
        items.extend((paint.element(identity, 'option', label,
                                    paint.bounds(image, (146, top - 1, 877, top + 19), paint.spatial.CONTROL_FILL),
                                    'painted-control', selected=current),
                      glyph(image, vision, identity + '-label', (154, top + 2, 360, top + 18),
                            paint.BLACK, label, identity)))
        area = (775, top + 2, 873, top + 18)
        items.append(paint.element(identity + '-distance', 'text', paint.text(image, area, paint.BLACK, vision.vision),
                                   paint.bounds(image, area, {paint.BLACK}), 'glyph-pixels', identity))
    for identity, x, label in city.locator.BUTTONS:
        items.extend(city.control(image, vision, identity, label, (x, 341, x + 120, 370), (x + 6, 343, x + 115, 362)))
    return items


def city_view(image, vision, aircraft):
    label = 'LASER NEEDLEJET' if aircraft else 'RECON SPEEDER'
    items = [
        glyph(image, vision, 'city-title', (330, 584, 695, 617), (16, 228, 0), 'RESPLENDENT OAK'),
        glyph(image, vision, 'current-project', (10, 639, 136, 654), (53, 61, 115), label),
        glyph(image, vision, 'project-turns', (30, 726, 116, 741), (68, 100, 160), 'TURNS: 2'),
        glyph(image, vision, 'mineral-intake', (450, 350, 525, 367), (144, 184, 228), '001 - 000'),
        glyph(image, vision, 'mineral-surplus', (723, 351, 757, 367), (176, 212, 235), '+001'),
    ]
    for identity, y in (('change', 714), ('hurry', 736)):
        items.extend(city.control(image, vision, identity, identity.upper(), (137, y - 2, 239, y + 22),
                                  (148, y + 3, 228, y + 17)))
    items.extend(city.control(image, vision, 'close-city', 'OK', (526, 511, 771, 536), (622, 514, 672, 532)))
    return items


def native_options(driver):
    with closing(original.NativeMemory(driver)) as memory:
        root = memory.address(picker.PICKER_WINDOW)
        if (memory.word(root) != memory.address(picker.PICKER_CLASS) or
                not memory.word(root + city.widgets.WIN_VISIBLE) & 1 or
                memory.word(root + city.widgets.WIN_PARENT) != memory.address(picker.BASE_WINDOW)):
            raise VisionError('Original Resplendent Oak production picker is still opening')
        owner, active, selected, _, first = struct.unpack('<iIiii', memory.read(root + picker.PICKER_OWNER, 20))
        cols, rows, count, width, height, _, _, visible = struct.unpack('<8i', memory.read(root + picker.PICKER_GRID, 32))
        address = memory.address(picker.anchors.BASES_ADDRESS + CITY * picker.anchors.BASE_RECORD_BYTES)
        if (owner, active, cols, rows, width, height, first, visible, count) != (1, address, 5, 4, 135, 108, 0, 20, 27):
            raise ProtocolError('Original production picker does not have the measured city, layout or full list')
        node, _, length = struct.unpack('<IIi', memory.read(root + picker.PICKER_FIRST_LIST + 8, 12))
        if count != length:
            raise ProtocolError('Original production picker linked list length differs from its grid')
        options, visited = [], set()
        for _ in range(count):
            if not node or node in visited:
                raise ProtocolError('Original production picker list ended before its native count')
            visited.add(node)
            identity, data, node = struct.unpack('<iII', memory.read(node + 4, 12))
            options.append((identity, memory.text(memory.word(data + 4))))
    if options[1] != (DESIGN, 'Laser Needlejet') or not 0 <= selected < visible:
        raise ProtocolError('Original production picker lacks the verified aircraft card and in-page focus')
    return {'focus': selected, 'first': first, 'visible': visible,
            'options': [{'native_id': identity, 'label': label} for identity, label in options]}


def catalogue(image, vision, driver, expected):
    state = native_options(driver)
    if state['focus'] != expected:
        raise VisionError('Original production picker native focus has not settled')
    items = []
    for index, option in enumerate(state['options'][:state['visible']]):
        area = city.naval.native_cell_region(index)
        x, y, right, _ = area
        identity = f'option-{index}'
        caption = (x + 3, y + 5, right - 2, y + (35 if index in (7, 9) else 23))
        items.extend((
            paint.element(identity, 'option', option['label'], paint.bounds(image, area, picker.CARD_EDGE),
                          'painted-frame', native_id=option['native_id'], selected=index == expected),
            paint.element(identity + '-label', 'text', option['label'],
                          paint.bounds(image, caption, picker.TITLE_COLORS | {(218, 134, 119)}),
                          'glyph-pixels', identity),
        ))
        first = (x + 2, y + 81, right - 2, y + 94)
        second = (x + 2, y + 94, right - 2, y + 107)
        if index == 1:
            items.extend((glyph(image, vision, 'needlejet-turns', first, picker.DETAIL_COLOR, '2 TURNS', identity),
                          glyph(image, vision, 'needlejet-stats', second, picker.DETAIL_COLOR, '2-1-12*2', identity,
                                alternate='2-1-1272')))
        else:
            for i, area in enumerate((first, second), 1):
                items.append(paint.element(f'{identity}-detail-{i}', 'text', None,
                                           paint.bounds(image, area, {picker.DETAIL_COLOR}), 'glyph-pixels', identity))
    area = city.naval.native_cell_region(expected)
    items.append(paint.element('focus-outline', 'selection-highlight', state['options'][expected]['label'],
                               paint.bounds(image, area, {picker.FOCUS_COLOR}), 'painted-highlight', f'option-{expected}'))
    for identity, face in picker.FOOTER:
        x, y, right, bottom = face
        items.extend(city.control(image, vision, identity, identity.upper(), face, (x + 5, y + 3, right - 5, bottom - 2)))
    track = {(28, 80, 99)}
    arrows = {(53, 61, 115)}
    for identity, rect, colors in (('scroll-track', (860, 84, 891, 505), track),
                                    ('scroll-up', (865, 88, 887, 109), arrows),
                                    ('scroll-thumb', (865, 111, 887, 134), arrows),
                                    ('scroll-down', (865, 476, 887, 502), arrows)):
        items.append(paint.element(identity, 'scrollbar' if identity == 'scroll-track' else 'button', None,
                                   paint.bounds(image, rect, colors), 'painted-control'))
    return items


def market_view(image, vision):
    items = [
        glyph(image, vision, 'market-title', market.ECONOMIST_TITLE, paint.BLUE, 'CHIEF ECONOMIST'),
        paint.element('market-panel', 'dialog', 'Chief Economist',
                      paint.bounds(image, (173, 255, 850, 286), market.PANEL_OUTLINE), 'painted-frame'),
    ]
    for index, y, text in (
            (1, 289, 'CHAIRMAN YANG OF THE HIVE HAS LAUNCHED A PLAN TO CORNER THE'),
            (2, 310, 'GLOBAL ENERGY MARKET. IF WE CANNOT CAPTURE THE HIVE HEADQUARTERS'),
            (3, 330, 'BEFORE M.Y. 2826, WE WILL BE FORCE TO CAPITULATE!')):
        items.append(glyph(image, vision, f'market-message-{index}', (385, y, 844, y + 20), paint.BLUE,
                           text, alternate=text.replace('BE FORCE TO', 'BE FORCED TO')))
    items.extend(city.control(image, vision, 'ok', 'OK', (178, 418, 845, 445), (487, 424, 536, 440)))
    return items


def map_view(image, vision, year):
    items, _ = probe.map_paint(image, vision, year)
    if year != 2807:
        return items
    for identity, area, color, label, alternate in (
            ('unit-name', (12, 640, 123, 653), probe.UNIT_INK, 'LASER NEEDLEJET', 'LASER NEEXILEJET'),
            ('unit-stats', (12, 653, 123, 668), probe.UNIT_INK, '(2-1-12*2)', None),
            ('unit-morale', (12, 667, 123, 681), probe.UNIT_INK, 'VERY GREEN (+)', 'VERY GREEN (4+)'),
            ('unit-home', (12, 680, 165, 694), probe.UNIT_INK, 'RESPLENDENT OAK', None),
            ('unit-moves', (12, 695, 160, 709), probe.UNIT_INK, 'MOVES: 12', None),
            ('unit-fuel-caption', (12, 709, 41, 723), probe.UNIT_INK, 'FUEL:', None),
            ('unit-fuel', (41, 709, 81, 723), (0, 255, 0), '24/24', '24124'),
            ('unit-orders', (12, 723, 153, 739), probe.UNIT_INK, 'NO ORDERS', None),
            ('build-notice', (290, 584, 555, 602), probe.hud.TEAL_TEXT, 'RESPLENDENT OAK BUILDS LASER NEEDLEJET.', None),
            ('city-map-name', (480, 328, 579, 342), (16, 228, 0), 'RESPLENDENT OAK', None),
            ('city-map-project', (480, 343, 579, 357), (16, 228, 0), '(LASER NEEDLEJET)', None)):
        items.append(glyph(image, vision, identity, area, color, label, alternate=alternate))
    return items


class ProductionVision(campaign.CampaignVision):
    def __init__(self, directory):
        super().__init__()
        self.directory = directory
        self.controller = None
        self.trace = []
        self.market_expected = False

    def observe(self, driver, label, painter, turn=705, modal=0):
        point = free.native_point(driver, self, self.directory, self.controller, label, painter, turn, modal)
        point['aircraft'] = point.pop('old_rovers')
        point['standing_speeders'] = [row for row in point['world']['native']['units']
                                     if (row['owner'], row['prototype_id']) == (1, 64)]
        self.trace.append(point)
        return point

    def close_known_prompt(self, driver, picture):
        try:
            title = paint.text(picture.convert('RGB'), market.ECONOMIST_TITLE, paint.BLUE, self.vision)
        except VisionError:
            return False
        if title != 'CHIEF ECONOMIST':
            return False
        if not self.market_expected or self.controller.raw()['turn'] != 706:
            raise ProtocolError('Original Chief Economist notice arrived outside its measured pending year')
        point = self.observe(driver, 'market-attempt', lambda image: market_view(image, self), turn=706, modal=1)
        point['market_notice'] = {'faction_slot': 2, 'deadline_year': DEADLINE, 'pending_year': 2807}
        if point['aircraft'] or point['cities']['oak']['minerals'] != 23:
            raise ProtocolError('Original aircraft appeared before the measured market acknowledgment')
        city.click(driver, point, 'ok', (511, 432))
        self.market_expected = False
        return True


def route(driver, vision, controller):
    def mark(label, painter, turn=705, modal=0):
        return vision.observe(driver, label, painter, turn, modal)

    def picker_point(label, focus):
        point = mark(label, lambda image: catalogue(image, vision, driver, focus), modal=1)
        point['production_picker'] = native_options(driver)
        if point['production_picker']['focus'] != focus:
            raise ProtocolError('Original native production focus and painted focus disagree')
        return point

    def map_point(label, turn):
        point = mark(label, lambda image: map_view(image, vision, 2100 + turn), turn=turn)
        if 'camera' not in point:
            point['camera'] = free.source.rover.map_camera.camera(driver)
        return point

    point = mark('engineer-before-ack', lambda image: free.engineer_notice(image, vision), modal=1)
    city.click(driver, point, 'ok', (511, 332))
    point = mark('fusion-breakthrough', lambda image: fusion.breakthrough(image, vision), modal=1)
    city.click(driver, point, 'breakthrough-ok', (511, 658))
    point = mark('next-research', lambda image: research_goals(image, vision), modal=1)
    city.click(driver, point, 'advanced-subatomic-theory', (510, 239))
    point = map_point('MY2805', 705)
    original.base.raw_key(driver, 'ctrl+b')
    point['input'] = {'key': 'ctrl+b', 'control': 'base-locator'}
    point = mark('locator-open', lambda image: locator_view(image, vision, 'children'), modal=1)
    city.click(driver, point, 'oak', (260, 320))
    point = mark('locator-oak-selected', lambda image: locator_view(image, vision, 'oak'), modal=1)
    city.click(driver, point, 'zoom', (567, 354))
    point = mark('oak-city', lambda image: city_view(image, vision, False))
    city.click(driver, point, 'change', (187, 724))
    point = picker_point('catalogue-open', 2)
    city.click(driver, point, 'option-1', (377, 119))
    point = picker_point('needlejet-focused', 1)
    city.click(driver, point, 'ok', (561, 515))
    point = mark('needlejet-queued', lambda image: city_view(image, vision, True))
    city.click(driver, point, 'close-city', (648, 524))
    point = map_point('ready-for-2806', 705)
    for turn, acks in ((706, 0), (707, 1)):
        point['input'] = {'control': 'turn-complete', 'click_viewport_point': [890, 584]}
        vision.market_expected = acks > 0
        _, observed_acks = replay.advance(driver, vision, vision.directory, controller, 2100 + turn)
        if observed_acks != acks or vision.market_expected:
            raise ProtocolError('Original Needlejet production has a different acknowledgment sequence')
        point = map_point(f'MY{2100 + turn}', turn)
    return vision.trace


def verify_trace(trace, source):
    points = {row['id']: row for row in trace}
    engineer = points['engineer-before-ack']
    if any(engineer[key] != source[key] for key in ('world', 'cities', 'native_design_registry', 'all_faction_energy')):
        raise ProtocolError('Original repeated Chief Engineer checkpoint has changed')
    settled, offered, focused, queued, first, market_point, end = [points[key] for key in (
        'MY2805', 'catalogue-open', 'needlejet-focused', 'needlejet-queued', 'MY2806', 'market-attempt', 'MY2807')]
    gaia = 'player:1'
    expected = [(64, 22, 188), (64, 22, 188), (64, 22, 188), (65, 22, 188),
                (65, 23, 193), (65, 23, 193), (65, 0, 198)]
    for row, want in zip((settled, offered, focused, queued, first, market_point, end), expected, strict=True):
        oak = row['cities']['oak']
        if ((oak['project'], oak['minerals'], row['all_faction_energy'][gaia]) != want or oak['waiting'] or
                row['cities']['children'] != settled['cities']['children'] or
                row['gaian_research']['research_target'] != 12):
            raise ProtocolError('Original Oak minerals, queue, research or treasury differ from the observed route')
    if ({**offered['production_picker'], 'focus': 1} != focused['production_picker'] or
            any(offered[key] != focused[key] for key in ('world', 'cities', 'native_design_registry', 'all_faction_energy'))):
        raise ProtocolError('Original Needlejet card focus changes more than the selection')
    before, after = offered['world'], queued['world']
    native = before['native']
    expected_base_rows = [{**row, 'project_id': DESIGN} if row['runtime_id'] == CITY else row for row in native['bases']]
    expected_queues = [queued['cities']['oak'] if row['base_slot'] == CITY else row for row in before['queues']]
    if (after['queues'] != expected_queues or after['native'] != {**native, 'bases': expected_base_rows} or
            any(after[key] != before[key] for key in ('tiles', 'entity_locations', 'selection')) or
            after['diplomacy'] != {**before['diplomacy'], 'modal': 0} or
            queued['all_faction_energy'] != offered['all_faction_energy']):
        raise ProtocolError('Original production confirmation changed more than Oak’s active project')
    if any(row['native_design_registry'] != source['native_design_registry'] for row in trace):
        raise ProtocolError('Original Needlejet production unexpectedly changed the design registry')
    design, = [row for row in end['native_design_registry'] if row['slot'] == DESIGN]
    if tuple(design[key] for key in ('name', 'chassis', 'weapon', 'armor', 'reactor', 'abilities', 'cost', 'flags',
                                    'obsolete', 'prototyped')) != ('Laser Needlejet', 5, 1, 0, 2, 0, 3, 197, 0, True):
        raise ProtocolError('Original Laser Needlejet production has a different design recipe')
    if any(row['aircraft'] for row in trace[:-1]) or len(end['aircraft']) != 1:
        raise ProtocolError('Original aircraft did not first appear at settled MY2807')
    air, = end['aircraft']
    expected_air = {'runtime_id': BORN, 'owner': 1, 'x': OAK[0], 'y': OAK[1], 'prototype_id': DESIGN,
                    'prototype_name': 'Laser Needlejet', 'damage': 0, 'order_code': 0, 'movement_spent': 0,
                    'work': 0, 'home_base_id': CITY}
    if air != expected_air or end['world']['selection'] != {'mode': 1, 'selected_native_slot': BORN}:
        raise ProtocolError('Original Needlejet is not the measured native aircraft and active selection')
    if (market_point['all_faction_energy']['player:2'] != 129 or first['all_faction_energy']['player:2'] != 982 or
            market_point['all_faction_energy']['player:1'] != first['all_faction_energy']['player:1']):
        raise ProtocolError('Original market notice does not match the measured faction reserves')
    actor_groups = {}
    for row in trace:
        actors = row['standing_speeders']
        fields = Counter(tuple(sorted((key, value) for key, value in unit.items() if key != 'runtime_id')) for unit in actors)
        expected_group = Counter(tuple(sorted((key, value) for key, value in unit.items() if key != 'runtime_id'))
                                 for unit in source['refitted_actors'])
        if fields != expected_group:
            raise ProtocolError('Original production route lost its five previously refitted Recon Speeders')
        actor_groups[row['id']] = [unit['runtime_id'] for unit in actors]
    return {'new_aircraft': air, 'design': design, 'committed_oak': queued['cities']['oak'],
            'oak_before_market_ack': market_point['cities']['oak'], 'oak_after_birth': end['cities']['oak'],
            'standing_speeder_slots': actor_groups, 'market_notice': market_point['market_notice'],
            'production_confirmed_without_debit': True, 'normal_turns': 2}


def capture(args, spec, directory):
    reference, refusal, originals = sources(args.inputs, spec)
    save, session, primary_worlds, _ = originals
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private scratch for a fresh original Needlejet replay')
    with ExitStack() as cleanup:
        menu, vision = original.base.FactionVision(), ProductionVision(directory)
        cleanup.callback(menu.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        if any(driver.metadata[key] != session[key] for key in ('assets_sha256', 'executable_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE700 Needlejet runtime differs from its sealed source')
        game = driver.work / 'game'
        rules = next(path for path in game.iterdir() if path.name.casefold() == 'alphax.txt')
        if campaign.digest(rules) != prior.hive_trace.RULES_SHA:
            raise ProtocolError('Original Needlejet replay requires stock expansion rules')
        saves = game / 'saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original replay has an unrelated slot in its selector')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        copied.chmod(0o600)
        replay.private_source(copied, spec['save_sha256'])
        maps = game / 'maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != session['map_sha256']:
            raise ProtocolError('Original initial map differs from its sealed source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, menu, vision, directory, 1)
        raw, loaded = prior.load(driver, vision, directory, copied, 2801)
        controller = campaign.Campaign(driver, vision, directory, saves)
        vision.controller = controller
        actual = free.source.accepted.source.support.original_world(driver, controller, raw)
        compared = free.source.cityless.loaded_comparison(actual, primary_worlds[2801])
        loaded['selector']['elements'] = [el for el in loaded['selector']['elements'] if el['id'] != 'filename-selection']
        if loaded != refusal['load'] or compared != reference['verified_opening']['source_comparison']:
            raise ProtocolError('Original Needlejet replay did not reproduce the exact Load')
        opening = paid.opening_trace(driver, vision, directory, controller, refusal['trace'])
        prefix = paid.field_route(driver, vision, directory, controller, opening)
        outcome = paid.verify_result(prefix, refusal['uninterrupted']['trace'][-1])
        if prefix != reference['trace'] or outcome != reference['outcome']:
            raise ProtocolError('Original Needlejet replay did not reproduce the complete paid route')
        trace = route(driver, vision, controller)
        outcome = verify_trace(trace, prefix[-1])
        for path in (save, copied):
            replay.private_source(path, spec['save_sha256'])
        result = {'verified_paid_prefix': {'phases': [point['id'] for point in prefix],
                                            'archive_sha256': spec['paid_archive_sha256']},
                  'trace': trace, 'outcome': outcome}
        metadata = dict(driver.metadata, source_save_sha256=spec['save_sha256'], map_sha256=session['map_sha256'],
                        original_rules_sha256=prior.hive_trace.RULES_SHA, ocr_version=vision.vision.version,
                        ocr_model_sha256=vision.vision.model_sha256)
        campaign.write_json(directory / 'completed-case.json', {'reference': metadata, 'output': result})
        return metadata, result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--inputs', type=Path, required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        raise ProtocolError('Undeclared original TRACE700 Needlejet production request')
    case, = request['cases']
    before = fingerprint()
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE700 replay needs owner-only artifacts')
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    metadata, output = capture(args, case['input'], directory)
    if fingerprint() != before:
        raise ProtocolError('Original TRACE700 Needlejet adapter changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, ProtocolError, VisionError) as error:
        print(f'Original TRACE700 Needlejet production failed: {error}', file=sys.stderr, flush=True)
        raise SystemExit(1) from error
