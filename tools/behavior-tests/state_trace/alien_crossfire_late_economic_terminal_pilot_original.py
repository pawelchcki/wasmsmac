#!/usr/bin/env python3
"""Read a sealed original Alien Crossfire save and stop at the first new decision."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
import os
from pathlib import Path
import re
import shutil
import stat
import struct
import tempfile
import time

from compare import read_json
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from state_trace import original
from state_trace import original_campaign_longitudinal as campaign
from state_trace import original_campaign_research as research
from state_trace import ai_opening_original as opening
from state_trace import ai_facility_maintenance_original as facilities
from state_trace import ai_hive_probe_hunter_seeker_original as projects
from ui import crossfire_first_contact_viewport_original as camera
from ui import datalinks_locations_original as bands
from ui import energy_market_ending_original as ending
from ui import save_load_locations_original as paint
from ui.vision import VisionError


CASES = Path(__file__).with_name('cases') / 'alien-crossfire-late-economic-terminal-pilot.json'
market = ending.victory.market
runtime_keys = ('executable_sha256', 'assets_sha256', 'engine_version')
SLOTS = set(range(1, 8))
READY = {'mode': 0, 'selected_native_slot': -1}


def fail(message):
    raise ProtocolError(message)


def validate_manifest(value, spec):
    fields = {'version', 'save_name', 'byte_count', 'sha256', 'native_turn', 'base_count', 'market', 'runtime'}
    if not isinstance(value, dict) or set(value) != fields:
        fail('Expected the declared private TRACE720 manifest fields')
    exact = {'version': 1, 'save_name': spec['save_name'], 'native_turn': spec['start_turn']}
    if any(type(value[key]) is not type(expected) or value[key] != expected for key, expected in exact.items()):
        fail('Private manifest must pin authentic TRACE720 at native turn 721')
    if (type(value['byte_count']) is not int or value['byte_count'] <= 0
            or type(value['base_count']) is not int or not 1 <= value['base_count'] <= 512):
        fail('Private manifest save size or base count is invalid')
    expected_market = {'owner_slot': 2, 'deadline_turn': 726, 'stake': 1000, 'hq_base_slot': 0, 'hq_tile_xy': [1, 3]}
    if canonical(value['market']) != canonical(expected_market):
        fail('Private manifest market witness differs from the declared Hive boundary')
    runtime = value['runtime']
    if (not isinstance(runtime, dict) or set(runtime) != set(runtime_keys)
            or not isinstance(runtime['engine_version'], str) or not re.fullmatch(r'wine-[\w.+-]+', runtime['engine_version'])):
        fail('Private manifest requires the verified original runtime metadata')
    for digest in (value['sha256'], runtime['assets_sha256'], runtime['executable_sha256']):
        if not isinstance(digest, str) or not re.fullmatch(r'[0-9a-f]{64}', digest):
            fail('Private manifest requires exact lowercase SHA-256 pins')
    return value


def private(path, directory=False):
    mode = path.lstat()
    expected = stat.S_ISDIR if directory else stat.S_ISREG
    if not expected(mode.st_mode) or mode.st_uid != os.getuid() or mode.st_mode & 0o077:
        fail('Expected an owner-only private regular file or directory')
    return path


def verify_save(path, manifest):
    if path.stat().st_size != manifest['byte_count'] or campaign.digest(path) != manifest['sha256']:
        fail('Original TRACE720 size or SHA-256 differs from the operator manifest')


def native_guard(raw, context, selection, markets):
    players = raw['players']
    if len(players) != 7 or {p['id'] for p in players} != SLOTS or [p['id'] for p in players if p['is_human']] != [1]:
        fail('Original all-seven or Gaian human slot guard failed')
    if ({p['id']: p['faction_filename'].upper() for p in players} != opening.ROSTER
            or set(markets) != {f'player:{slot}' for slot in SLOTS} or context['turn'] != raw['turn']):
        fail('Original roster, market table or turn readbacks disagree')
    alive_mask = sum(1 << p['id'] for p in players if p['alive'])
    if context['human_mask'] != 2 or context['alive_mask'] & 0xfe != alive_mask:
        fail('Original faction masks disagree with measured slots')
    return context['modal_flag'] == 0 and selection == READY


def start_guard(raw, context, selection, markets, hq_bits, manifest):
    if (not native_guard(raw, context, selection, markets) or raw['turn'] != manifest['native_turn']
            or len(raw['bases']) != manifest['base_count'] or {p['id'] for p in raw['players'] if p['alive']} != {1, 2}):
        fail('Original TRACE720 opening turn, roster, phase or base count differs')
    witness = manifest['market']
    active = {slot: row for slot, row in markets.items() if row['deadline_turn'] > 0 and row['stake'] > 0}
    if active != {'player:2': {key: witness[key] for key in ('deadline_turn', 'stake')}}:
        fail('Original TRACE720 sole live Hive market differs')
    hq = [base for base in raw['bases'] if base['runtime_id'] == witness['hq_base_slot']]
    if (len(hq) != 1 or hq[0]['owner'] != witness['owner_slot']
            or [hq[0]['x'], hq[0]['y']] != witness['hq_tile_xy'] or not hq_bits & 0x02):
        fail('Original TRACE720 Hive headquarters differs')


def contains(bounds, point):
    left, top, right, bottom = bounds
    x, y = point
    return left <= x < right and top <= y < bottom


def picture(driver, vision, path):
    driver.snapshot(path)
    with vision.Image.open(path) as source:
        if source.size != (1024, 768):
            fail('Original capture requires physical 1024×768')
        return source.convert('RGB')


def click_ok(driver, controls):
    ok, = [entry for entry in controls if entry['id'] == 'ok']
    left, top, right, bottom = ok['bounds']
    point = [(left + right) // 2, (top + bottom) // 2]
    driver.click(*point)
    return {'control': 'ok', 'click_viewport_point': point, 'control_bounds': ok['bounds']}


def title_dialog_controls(image, vision, summary):
    offset = 8
    controls = paint.buttons(image.crop((0, offset, 1024, 768)), vision.vision, summary)
    return [row | {'bounds': [value + offset if i % 2 else value for i, value in enumerate(row['bounds'])]}
            for row in controls]


def load_original(driver, menu, vision, directory, copied, spec, manifest):
    driver.reset()
    original.base.choose(driver, menu, 'LOAD GAME', directory / 'title.png', 45, startup=True)
    selector = directory / 'load-selector.png'
    campaign.persistence.wait_text(driver, vision, selector, campaign.persistence.TITLE_BOX, 'LOAD')
    driver.click(430, 247)
    image = picture(driver, vision, directory / 'load-selected.png')
    filename_region = (382, 242, 500, 254)
    crop = image.crop(filename_region).convert('L').point(lambda value: 0 if value < 35 else 255)
    ink = vision.vision.ImageOps.invert(crop).getbbox()
    if ink is None:
        fail('Original title Load selected filename has no measured ink')
    sample = vision.vision.ImageOps.expand(crop.crop(ink), 8, 255)
    observed = vision.vision.text(sample.resize((sample.width * 2, sample.height * 2),
                                                vision.Image.Resampling.LANCZOS))
    if (paint.text(image, (478, 167, 545, 190), paint.TEAL, vision.vision) != 'LOAD'
            or image.getpixel((650, 248)) not in paint.SELECTED_FILL
            or observed.split()[-1:] != [spec['save_name']]):
        fail('Original title Load did not visibly select the exact private TRACE720.SAV')
    selected_bounds = paint.bounds(image, (392, 242, 500, 254), {paint.NAVY})
    controls = title_dialog_controls(image, vision, False)
    verify_save(copied, manifest)
    selected = click_ok(driver, controls)
    summary = directory / 'load-summary.png'
    campaign.persistence.wait_text(driver, vision, summary, (375, 265, 655, 300), 'DIFFICULTY LEVEL: CITIZEN')
    image = picture(driver, vision, summary)
    year_region = (490, 319, 680, 338)
    year = paint.text(image, year_region, paint.BLUE, vision.vision)
    if year != f'MISSION YEAR {2100 + spec["start_turn"]}':
        fail('Original Load Summary does not identify native turn 721')
    summary_ok = click_ok(driver, title_dialog_controls(image, vision, True))
    time.sleep(1)  # Bound the summary-to-map observer handoff.
    return {'selected_save': spec['save_name'], 'filename_bounds': selected_bounds, 'selector_input': selected,
            'summary': {'label': year, 'bounds': paint.bounds(image, year_region, {paint.BLUE}),
                        'input': summary_ok}}


def context_at(driver):
    with closing(original.NativeMemory(driver)) as memory:
        # Keep out-of-family modal values visible so they stop the input loop.
        view = ending.ARCHIVE
        return {'turn': memory.image_word(view.YEAR, signed=True),
                'modal_flag': memory.image_word(view.MODAL_STATE, signed=True),
                'human_mask': memory.read(memory.address(view.HUMAN_MASK), 1)[0],
                'alive_mask': memory.read(memory.address(view.ALIVE_MASK), 1)[0]}


def ready_paint(image, vision, turn, point):
    ocr = vision.vision
    turn_label = market.glyph(image, ocr, (835, 576, 966, 592), {(228, 104, 24)})
    menu = market.glyph(image, ocr, (16, 526, 105, 551), {(228, 104, 24)})
    year = market.glyph(image, ocr, (785, 725, 901, 741), {market.hud.TEAL_TEXT})
    if (turn_label['label'] != 'TURN COMPLETE' or menu['label'] != 'MENU'
            or year['label'] != f'MISSION YEAR {2100 + turn}' or not contains(turn_label['glyph_bounds'], point)):
        raise VisionError('Original ready-map paint is incomplete')
    return {'turn_complete': turn_label, 'menu': menu, 'mission_year': year}


def boundary_paint(image, vision):
    # Similar caption/body geometry to the observed human notice. Preserve
    # only actual palette bands and OCR, with no winner or dialog claim.
    scope = (180, 90, 844, 670)
    rows = []
    for bounds in bands.color_bands(image, scope, market.DIALOG_INK, minimum_width=5):
        if not 4 <= bounds[3] - bounds[1] <= 25 or bounds[2] - bounds[0] < 12:
            continue
        try:
            row = market.glyph(image, vision.vision, bounds)
        except VisionError:
            row = {'label': None, 'glyph_bounds': bounds}
        rows.append(row)
        if len(rows) == 12:
            break
    return {'measurement': 'bounded-blue-palette-text', 'search_bounds': list(scope), 'observed_rows': rows}


def read_boundary(driver, vision, controller, directory, frame, context, reason):
    image = picture(driver, vision, directory / f'{frame}.png')
    result = {'status': reason, 'native_context': context, 'paint': boundary_paint(image, vision)}
    try:
        raw = controller.raw()
        full = controller.world(raw)
        current = context_at(driver)
        if current == context and controller.raw() == raw:
            result.update(camera=camera.camera(driver), markets=market.market_slots(driver),
                          players=raw['players'], actors=full['entity_locations'],
                          base_projects=base_projects(raw))
            campaign.write_json(directory / f'{frame}-world.private.json', full)
        else:
            result['world_status'] = 'native-state-changed-during-sample'
    except (ProtocolError, VisionError, OSError, ValueError, struct.error) as error:
        result['world_status'] = 'full-readback-unavailable'
        campaign.write_json(directory / f'{frame}-diagnostic.private.json', {'error': str(error), 'context': context})
    campaign.write_json(directory / f'{frame}-boundary.private.json', result)
    return result


def wait_ready(driver, vision, controller, directory, wanted, point):
    frame = directory / f'toward-{wanted}.png'
    previous = None
    deadline = time.monotonic() + 50
    while time.monotonic() < deadline:
        image = picture(driver, vision, frame)
        context = context_at(driver)
        if context['modal_flag'] != 0:
            return None, read_boundary(driver, vision, controller, directory, f'modal-{wanted}', context,
                                       'native-modal-observed')
        if context['turn'] > wanted:
            return None, read_boundary(driver, vision, controller, directory, f'turn-jump-{wanted}', context,
                                       'native-turn-past-boundary')
        if context['turn'] == wanted and controller.context() == READY:
            try:
                paint_read = ready_paint(image, vision, wanted, point)
            except VisionError:
                previous = None
            else:
                raw = controller.raw()
                candidate = (raw, context, paint_read)
                if raw['turn'] == wanted and candidate == previous:
                    return candidate, None
                previous = candidate
        else:
            previous = None
        time.sleep(.4)
    return None, read_boundary(driver, vision, controller, directory, f'unresolved-{wanted}', context_at(driver),
                               'ready-map-not-observed-within-window')


AWARD_POINT = [512, 658]
AWARD_OK = [252, 649, 772, 669]
CHOICE = [606, 206, 785, 587]
CHOICE_LINES = [[627, 216, 752, 235], [646, 240, 740, 258]]
CHOICE_POINT = [696, 275]


def award_paint(image, ocr):
    headline = research.glyph(image, ocr, (314, 97, 711, 126), research.work.BLUE, required=True)
    if headline['painted_label'] != 'OUR RESEARCHERS HAVE MADE A BREAKTHROUGH!':
        raise VisionError('Original Applied Relativity announcement caption differs')
    title = research.glyph(image, ocr, (273, 129, 751, 174), (173, 196, 192), required=True)
    bounds = paint.bounds(image, (250, 648, 773, 670), research.spatial.CONTROL_FILL)
    ok = research.glyph(image, ocr, (440, 652, 585, 666), paint.BLACK, required=True)
    return {'view': 'breakthrough', 'headline': headline, 'title': title,
            'ok': ok | {'control_bounds': bounds}}


def award_input(painted):
    title, ok = painted['title'], painted['ok']
    if (title['painted_label'] != 'APPLIED RELATIVITY' or ok['painted_label'] != 'OK'
            or ok['control_bounds'] != AWARD_OK or not contains(ok['control_bounds'], AWARD_POINT)):
        raise VisionError('Original Applied Relativity award or its exact OK face is unverified')
    return {'control': 'award-ok', 'click_viewport_point': AWARD_POINT, 'control_bounds': ok['control_bounds']}


def chooser_paint(image, ocr):
    result = research.chooser(image, ocr)
    matching = [card for card in result['cards'] if card['card_bounds'] == CHOICE]
    if len(matching) != 1:
        raise VisionError('Original directed research chooser lacks the measured card border')
    card, = matching
    # The generic second-line crop closes above the observed lower glyphs.
    card['title'] = {'lines': [
        research.glyph(image, ocr, area, research.work.TEAL, required=True)
        for area in ((613, 211, 778, 237), (613, 238, 778, 258))
    ]}
    return result


def chooser_input(painted):
    matches = []
    for card in painted['cards']:
        lines = card['title'].get('lines', [])
        if (card['card_bounds'] == CHOICE and len(lines) == 2
                and [line['bounds'] for line in lines] == CHOICE_LINES
                and lines[0]['painted_label'] == 'ADV. ECOLOGICAL'
                and lines[1]['painted_label'] == 'ENGINEERING'):
            matches.append(card)
    if painted['caption']['painted_label'] != 'SELECT RESEARCH GOAL' or len(matches) != 1:
        raise VisionError('Original advanced ecological engineering card is unverified')
    if not contains(matches[0]['card_bounds'], CHOICE_POINT):
        raise VisionError('Original ecology choice point missed the live card')
    return {'control': 'adv-ecological-engineering-card', 'control_bounds': matches[0]['card_bounds'],
            'click_viewport_point': CHOICE_POINT}


def research_guard(raw, context, selection, markets, headquarters, chosen):
    ready = native_guard(raw, context, selection, markets)
    alive = [row['id'] for row in raw['players'] if row['alive']]
    gaian, = [row for row in raw['players'] if row['id'] == 1]
    active = {key: value for key, value in markets.items() if value['deadline_turn'] > 0 and value['stake'] > 0}
    if (context['turn'] != 726 or context['modal_flag'] != (0 if chosen else 1) or (chosen and not ready)
            or sorted(alive) != [1, 2] or active != {'player:2': {'deadline_turn': 726, 'stake': 1000}}
            or sorted(row['owner_slot'] for row in headquarters) != [1, 2]
            or {'owner_slot': 2, 'base_slot': 0, 'tile_xy': [1, 3]} not in headquarters):
        fail('Original n726 research phase, living slots, market or headquarters differs')
    if (9 not in gaian['owned_tech_ids'] or gaian['research_target'] != (62 if chosen else -1)
            or (chosen and gaian['research_accumulated'] != 0)):
        fail('Original Gaian technology award or directed research fields differ')
    return {'headquarters': headquarters, 'gaian_has_tech_9': True,
            'gaian_research_target': gaian['research_target'], 'gaian_labs': gaian['research_accumulated']}


def headquarters_at(driver, raw):
    found = []
    with closing(original.NativeMemory(driver)) as memory:
        for base in raw['bases']:
            if base['owner'] not in (1, 2):
                continue
            slot = base['runtime_id']
            address = facilities.production.BASE_TABLE + slot * facilities.production.BASE_STRIDE
            if memory.read(memory.address(address + facilities.FACILITY_OFFSET), 1)[0] & 0x02:
                found.append({'owner_slot': base['owner'], 'base_slot': slot, 'tile_xy': [base['x'], base['y']]})
    return found


def observed_research(driver, vision, controller, directory, source, copied, manifest, events):
    for stage, read, select in (
        ('applied-relativity-award', award_paint, award_input),
        ('advanced-ecological-engineering-chooser', chooser_paint, chooser_input),
    ):
        def sample(image):
            context = context_at(driver)
            raw = controller.raw()
            selection, markets = controller.context(), market.market_slots(driver)
            guard = research_guard(raw, context, selection, markets, headquarters_at(driver, raw), False)
            measured = read(image, vision.vision)
            return context, raw, selection, markets, guard, measured, select(measured)

        previous = None
        deadline = time.monotonic() + 18
        while time.monotonic() < deadline:
            image = picture(driver, vision, directory / f'{stage}.png')
            try:
                current = sample(image)
                if current == previous:
                    break
                previous = current
            except (VisionError, ProtocolError) as error:
                previous = None
                campaign.write_json(directory / f'{stage}-rejection.private.json', {'reason': str(error), 'context': context_at(driver)})
            time.sleep(.4)
        else:
            return read_boundary(driver, vision, controller, directory, f'{stage}-boundary', context_at(driver),
                                 f'{stage}-unverified')
        context, raw, selection, markets, guard, measured, action = current
        campaign.write_json(directory / f'{stage}-world.private.json', {
            'world': controller.world(raw), 'modal_context': context, 'camera': camera.camera(driver),
            'market_slots': markets, 'guard': guard, 'paint': measured,
        })
        try:
            image = picture(driver, vision, directory / f'{stage}-pre-input.png')
            if sample(image) != current:
                raise VisionError('Original research checkpoint changed before input')
        except (VisionError, ProtocolError):
            return read_boundary(driver, vision, controller, directory, f'{stage}-boundary', context_at(driver),
                                 f'{stage}-changed-before-input')
        for path in (source, copied):
            verify_save(path, manifest)
        event = {'stage': stage, 'modal_context': context, 'guard': guard, 'paint': measured, 'input': action}
        campaign.write_json(directory / f'{stage}-guarded-input.private.json', event)
        if context_at(driver) != context:
            return read_boundary(driver, vision, controller, directory, f'{stage}-boundary', context_at(driver),
                                 f'{stage}-changed-before-input')
        driver.click(*action['click_viewport_point'])
        events.append(event)
        campaign.write_json(directory / 'research-events.private.json', events)
        time.sleep(1)
    return None


def base_projects(raw):
    return [{'base_slot': base['runtime_id'], 'owner_slot': base['owner'],
             'tile_xy': [base['x'], base['y']], 'project_id': base['project_id']}
            for base in raw['bases']]


def ready_record(driver, controller, directory, observed, manifest, start):
    raw, context, painted = observed
    selection = controller.context()
    markets = market.market_slots(driver)
    with closing(original.NativeMemory(driver)) as memory:
        city0 = memory.address(facilities.production.BASE_TABLE + facilities.FACILITY_OFFSET)
        hq_bits = memory.read(city0, 1)[0]
        project_slots = list(struct.unpack(f'<{projects.CAPACITY}i', memory.read(
            memory.address(projects.PROJECT_LOCATIONS), 4 * projects.CAPACITY)))
    if start:
        start_guard(raw, context, selection, markets, hq_bits, manifest)
    if not native_guard(raw, context, selection, markets):
        fail('Original normal Turn Complete phase was lost')
    full = controller.world(raw)
    camera_read = camera.camera(driver)
    if (context_at(driver) != context or controller.context() != selection or controller.raw() != raw
            or market.market_slots(driver) != markets):
        fail('Original state changed during the ready checkpoint readback')
    turn = raw['turn']
    campaign.write_json(directory / f'turn-{turn}-world.private.json', {
        'world': full, 'modal_context': context, 'camera': camera_read,
        'market_slots': markets, 'project_native_slots': project_slots,
    })
    return {'native_turn': turn, 'modal_context': context, 'selection': selection, 'camera': camera_read,
            'players': raw['players'], 'markets': markets, 'actors': full['entity_locations'],
            'base_projects': base_projects(raw),
            'built_project_slot_table': project_slots, 'controls': painted}


def capture(args, spec, directory, source, manifest):
    with ExitStack() as cleanup:
        menu, vision = original.base.FactionVision(), campaign.CampaignVision()
        cleanup.callback(menu.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, directory)
        cleanup.callback(driver.close)
        if any(driver.metadata[key] != manifest['runtime'][key] for key in runtime_keys):
            fail('Original private runtime differs from the verified operator manifest')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            fail('Original copied game directory contains an unrelated save')
        copied = saves / spec['save_name']
        with source.open('rb') as incoming, copied.open('xb') as outgoing:
            shutil.copyfileobj(incoming, outgoing)
        copied.chmod(0o400)
        verify_save(copied, manifest)
        controller = campaign.Campaign(driver, vision, directory, saves)
        load = load_original(driver, menu, vision, directory, copied, spec, manifest)
        trace, research_events, terminal = [], [], None
        for wanted in range(spec['start_turn'], spec['turn_limit'] + 1):
            observed, terminal = wait_ready(driver, vision, controller, directory, wanted, spec['turn_complete_point'])
            if (wanted == 726 and terminal is not None and terminal['status'] == 'native-modal-observed'
                    and terminal['native_context']['turn'] == 726 and terminal['native_context']['modal_flag'] == 1):
                terminal = observed_research(driver, vision, controller, directory, source, copied, manifest,
                                             research_events)
                if terminal is None:
                    observed, terminal = wait_ready(driver, vision, controller, directory, wanted, spec['turn_complete_point'])
            if terminal is not None:
                break
            research_result = None
            if wanted == 726:
                try:
                    if len(research_events) != 2:
                        fail('Original n726 reached ready without both guarded research inputs')
                    raw, context, _ = observed
                    research_result = research_guard(raw, context, controller.context(), market.market_slots(driver),
                                                     headquarters_at(driver, raw), True)
                except ProtocolError as error:
                    campaign.write_json(directory / 'ready-726-research-rejection.private.json', {'reason': str(error)})
                    terminal = read_boundary(driver, vision, controller, directory, 'ready-726-research-boundary',
                                             context_at(driver), 'n726-research-result-unverified')
                    break
            checkpoint = ready_record(driver, controller, directory, observed, manifest, wanted == spec['start_turn'])
            if research_result is not None:
                checkpoint['research_result'] = research_result
            trace.append(checkpoint)
            campaign.write_json(directory / 'progress.private.json', {'load': load, 'trace': trace})
            if wanted == spec['turn_limit']:
                break
            # Recheck the live phase and exact painted label after the extensive native read.
            image = picture(driver, vision, directory / f'turn-{wanted}-pre-input.png')
            readback = ready_paint(image, vision, wanted, spec['turn_complete_point'])
            if (context_at(driver) != observed[1] or controller.context() != READY
                    or controller.raw() != observed[0] or readback != checkpoint['controls']):
                fail('Original ready checkpoint changed before the click')
            if wanted == 726:
                try:
                    guard = research_guard(observed[0], context_at(driver), controller.context(),
                                           market.market_slots(driver), headquarters_at(driver, observed[0]), True)
                    if guard != research_result:
                        fail('Original n726 research and HQ witnesses changed before Turn Complete')
                except ProtocolError as error:
                    campaign.write_json(directory / 'pre-727-rejection.private.json', {'reason': str(error)})
                    terminal = read_boundary(driver, vision, controller, directory, 'pre-727-boundary',
                                             context_at(driver), 'n726-research-result-unverified')
                    break
            for path in (source, copied):
                verify_save(path, manifest)
            action = {'control': 'turn-complete', 'click_viewport_point': spec['turn_complete_point'],
                      'control_glyph_bounds': readback['turn_complete']['glyph_bounds'], 'from_native_turn': wanted}
            campaign.write_json(directory / f'turn-{wanted}-guarded-input.private.json', action)
            current = context_at(driver)
            if current != observed[1] or controller.context() != READY:
                terminal = read_boundary(driver, vision, controller, directory, f'late-boundary-{wanted}', current,
                                         'ready-phase-changed-before-input')
                break
            driver.click(*action['click_viewport_point'])
            checkpoint['input'] = action
            campaign.write_json(directory / 'progress.private.json', {'load': load, 'trace': trace})
        for path in (source, copied):
            verify_save(path, manifest)
        metadata = dict(driver.metadata, ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
        output = {'space': 'viewport-pixels-top-left', 'size': spec['viewport'], 'load': load, 'trace': trace,
                  'input_bytes_preserved': True, 'opening_guard_verified': bool(trace),
                  'research_events': research_events,
                  'stop': terminal['status'] if terminal else 'native-turn-limit-reached', 'boundary': terminal}
        return metadata, output


def fingerprint():
    digest = sha256(ending.fingerprint().encode() + original.fingerprint().encode())
    for path in (Path(__file__), CASES, Path(campaign.__file__), Path(camera.__file__),
                 Path(projects.__file__), Path(facilities.__file__), Path(paint.__file__), Path(research.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def repeat_projection(full):
    """Retain the guarded route and boundary while keeping ambient state private."""
    def stage(row):
        return {key: value for key, value in row.items()
                if key not in ('actors', 'base_projects', 'built_project_slot_table', 'players')}

    points = []
    for row in full['trace']:
        point = stage(row)
        point['faction_slots'] = [{key: value[key] for key in ('id', 'alive', 'is_human')}
                                  for value in row['players']]
        points.append(point)
    boundary = full['boundary']
    if boundary is not None:
        projected = stage(boundary)
        if 'players' in boundary:
            projected['faction_slots'] = [{key: row[key] for key in ('id', 'alive', 'is_human')}
                                          for row in boundary['players']]
        boundary = projected
    return {**full, 'trace': points, 'boundary': boundary}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)):
        fail('Expected only the declared original TRACE720 pilot')
    case, = request['cases']
    spec = case['input']
    inputs = private(args.inputs, directory=True)
    manifest = validate_manifest(read_json(private(inputs / 'manifest.json')), spec)
    source = private(inputs / spec['save_name'])
    verify_save(source, manifest)
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    private(args.artifacts, directory=True)
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * 2**30:
        fail('Insufficient private scratch for original TRACE720 replay')
    directory = Path(tempfile.mkdtemp(prefix='trace720-economic-terminal-', dir=args.artifacts))
    campaign.write_json(directory / 'verified-input.private.json', manifest)
    adapter = fingerprint()
    metadata, output = capture(args, spec, directory, source, manifest)
    if fingerprint() != adapter:
        fail('Original TRACE720 pilot source changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=adapter)
    campaign.write_json(directory / 'observation.private.json', {'reference': metadata, 'output': output})
    write_response(metadata, [{'id': case['id'], 'output': repeat_projection(output), 'status': 'ok'}])


if __name__ == '__main__':
    main()
