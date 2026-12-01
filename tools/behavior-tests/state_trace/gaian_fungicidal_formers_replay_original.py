#!/usr/bin/env python3
"""Measure a fresh original TRACE780 production route through its first interruption."""

import argparse
from collections import Counter
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import re
import shutil
import sys
import tempfile
import time

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import gaian_fungicidal_formers_replay_contract as contract
from state_trace import manufacturing_warrens_epidemic_replay_original as previous
from ui.vision import VisionError

CASES = contract.CASES
route, original, prior = previous.route, previous.original, previous.prior
campaign = previous.campaign
rover, paint, city, shared = previous.rover, previous.paint, previous.city, previous.shared


def fingerprint():
    digest = sha256(previous.fingerprint().encode())
    for path in (SOURCE, CASES, Path(contract.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sources(folder, fixture):
    private = prior.private_source
    seal = fixture['primary_seal']
    manifest = read_json(private(folder / seal['name'], seal['sha256']))['files']

    def sealed(name, digest):
        if manifest[name]['sha256'] != digest:
            raise ProtocolError('Original TRACE780 file differs from its campaign seal')
        return private(folder / name, digest)

    source = fixture['save']
    save = sealed(source['name'], source['sha256'])
    receipt = read_json(sealed('save-780.private.json', source['receipt_sha256']))
    session = read_json(sealed('session.private.json', fixture['campaign']['session_sha256']))
    if (save.stat().st_size != source['byte_count'] or Path(receipt['path']).name != save.name or
            any(receipt[key] != source[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            receipt['completed_turns'] != 780 or receipt['year'] != 2881 or
            any(session[key] != fixture['campaign'][key] for key in ('source_sha256', 'map_sha256', 'seed', 'viewport')) or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__))):
        raise ProtocolError('Original TRACE780 save or session receipt differs')
    worlds = {key: read_json(sealed(row['name'], row['sha256'])) for key, row in fixture['world_sources'].items()}
    item = fixture['birth_receipt']
    birth = read_json(sealed(item['name'], item['sha256']))
    stage = fixture['birth_stage']
    stage_world = read_json(sealed(stage['name'], stage['sha256']))
    if (birth['checkpoint_sha256'] != stage['sha256'] or birth['native_turn'] != 786 or
            stage_world['native'] != worlds['MY2886']['state']['native']):
        raise ProtocolError('Original primary Formers birth and settled source do not bind')
    return save, session, worlds, birth


def load(driver, vision, folder, save, fixture):
    frame = folder / 'fresh-original-map.png'
    fresh = original.stable(driver, vision, frame, 45, 1)
    backdrop = prior.screenshot(frame, vision)
    original.base.raw_key(driver, 'ctrl+l')
    frame = folder / 'load-selector.png'
    prior.persistence.wait_text(driver, vision, frame, prior.persistence.TITLE_BOX, 'LOAD')
    driver.click(425, 240)
    driver.snapshot(frame)
    image = prior.screenshot(frame, vision)
    prefix = paint.text(image, (382, 231, 423, 246), paint.NAVY, vision.vision, compact=True)
    suffix = paint.text(image, (423, 231, 453, 246), paint.NAVY, vision.vision, compact=True)
    digits, separator, _ = suffix.partition('.')
    if not separator or prefix + digits != save.stem or image.getpixel((650, 236)) not in paint.SELECTED_FILL:
        raise VisionError('Original Load does not visibly select TRACE780.SAV')
    shell = paint.shell(image, backdrop, (327, 131, 703, 565))
    selected = [paint.element('selector', 'dialog', 'Load', shell, 'painted-composite-difference'),
                prior.glyph(image, vision, 'selector-title', (478, 162, 545, 178), paint.TEAL, 'LOAD'),
                paint.element('visible-outline', 'frame', 'Visible outline', paint.outer_frame(image, shell),
                              'contiguous-visible-frame', 'selector'),
                paint.element('file-row', 'option', save.name, paint.bounds(image, (357, 228, 666, 248), paint.SELECTED_FILL),
                              'painted-highlight', 'selector', selected=True),
                paint.element('filename', 'text', save.name, paint.bounds(image, (382, 231, 485, 245), {paint.NAVY}),
                              'glyph-pixels', 'file-row'), *paint.buttons(image, vision.vision, False)]
    prior.click(driver, selected, 'ok')
    summary_path = folder / 'load-summary.png'
    prior.persistence.wait_text(driver, vision, summary_path, (375, 260, 655, 282), 'DIFFICULTY LEVEL: CITIZEN')
    summary = paint.locate(prior.screenshot(summary_path, vision), backdrop, 'load-summary', vision.vision)['elements']
    year = fixture['years'][0]
    if next(item['label'] for item in summary if item['id'] == 'mission-year') != f'MISSION YEAR {year}':
        raise ProtocolError('Original Load Summary does not show the sealed TRACE780 date')
    prior.click(driver, summary, 'ok')
    state = original.stable(driver, vision, folder / 'reloaded-map.png', 45, fixture['save']['native_turn'])
    return state, {'fresh_native_turn': fresh['turn'], 'requested_year': year,
                   'selector': {'id': 'load-selected', 'locations': {'elements': selected}},
                   'summary': {'id': 'load-summary', 'locations': {'elements': summary}}}


HUD = (116, 156, 56)


def formers_hud(image, vision):
    fields = [
        ('design-name-line-1', (12, 637, 134, 655), 'FUNGICIDAL FUSION'),
        ('design-name-line-2', (12, 654, 134, 669), 'FORMERS'),
        ('unit-stats', (12, 669, 142, 683), '(0-1-2*2, FUNGICIDAL)'),
        ('home-base', (12, 683, 134, 696), 'CHILDREN OF EARTH'),
        ('moves', (12, 696, 134, 709), 'MOVES: 2'),
        ('orders', (12, 709, 135, 725), 'NO ORDERS'),
    ]
    return [prior.glyph(image, vision, identity, box, HUD, label) for identity, box, label in fields]


NOTICE_TEXT = re.compile(
    r"PROMETHEUS VIRUS EPIDEMIC BREAKS OUT AT (?P<name>.+?)! ALL BASES WITHIN "
    r"(?P<radius>\d{1,2}) SQUARES OF (?P=name) AFFECTED, EXCEPT THOSE WITH HOSPITALS OR OTHER ADVANCED "
    r"MEDICAL FACILITIES! \(RADIUS OF EFFECT EQUALS HALF BASE[’']S POPULATION\)\."
)


def epidemic_notice(image, vision):
    areas = [(383, top, 848, top + 22) for top in (289, 310, 331, 351)]
    lines = [paint.text(image, area, paint.BLUE, vision.vision) for area in areas]
    text = NOTICE_TEXT.fullmatch(' '.join(lines))
    if text is None:
        raise VisionError('Original TRACE780 modal is not a verified epidemic notice')
    elements = [prior.glyph(image, vision, 'title', (415, 259, 608, 280), paint.BLUE, 'OPERATIONS DIRECTOR')]
    elements.extend(prior.glyph(image, vision, f'message-line-{index}', area, paint.BLUE, label)
                    for index, (area, label) in enumerate(zip(areas, lines, strict=True), 1))
    elements.extend(city.control(image, vision, 'ok', 'OK', (179, 418, 845, 446), (485, 424, 539, 439)))
    return elements, text['name'], int(text['radius'])


def former_records(driver, raw, fixture):
    design = fixture['design']
    formers = [dict(row) for row in raw['units'] if row['owner'] == 1 and row['prototype_id'] == design['prototype_id']]
    rover.production.read_home_bases(driver, formers)
    return [{'native_slot': row['runtime_id'], 'owner_slot': row['owner'], 'tile_xy': [row['x'], row['y']],
             'design_id': row['prototype_id'], 'name': row['prototype_name'], 'home_base_slot': row['home_base_id'],
             'order': row['order_code'], 'movement_spent': row['movement_spent']} for row in formers]


class Trace:
    def __init__(self, driver, vision, folder, saves, fixture, references, primary_birth):
        self.driver, self.vision, self.folder, self.fixture = driver, vision, folder, fixture
        self.controller = campaign.Campaign(driver, vision, folder, saves)
        self.references, self.primary_birth, self.points = references, primary_birth, []

    def record(self, identity, raw, frame, elements):
        world = self.controller.world(raw)
        shared.validate_world(shared.comparable_world(world), 2100 + raw['turn'], self.fixture)
        sites, facilities = previous.city_roster(self.driver, raw)
        focus = self.fixture['city']
        origin, = (row for row in sites if row['native_slot'] == focus['native_slot'])
        if len(sites) != 46 or any(origin[key] != value for key, value in focus.items()):
            raise ProtocolError('Original TRACE780 city census or Children of Earth identity differs')
        queue, = (row for row in world['queues'] if row['base_slot'] == focus['native_slot'])
        formers = former_records(self.driver, raw, self.fixture)
        with closing(original.NativeMemory(self.driver)) as memory:
            design = self.fixture['design']
            if prior.opening.project_name(memory, design['prototype_id']) != original.token(design['name']):
                raise ProtocolError('Original TRACE780 Formers design name differs')
        camera = rover.map_camera.camera(self.driver)
        credits = city.energy.balances(self.driver)
        if self.controller.raw() != raw or city.energy.balances(self.driver) != credits:
            raise ProtocolError('Original TRACE780 world changed during readback')
        counts = Counter(unit['owner'] for unit in raw['units'])
        selection = world['active_selection']
        selected = any(row['native_slot'] == selection['selected_native_slot'] for row in formers)
        if selected and identity.startswith('MY'):
            elements = elements + formers_hud(prior.screenshot(frame, self.vision), self.vision)
        point = {'id': identity, 'native_turn': raw['turn'], 'modal': world['all_faction_diplomacy']['modal'],
                 'camera': camera, 'selection': selection, 'faction_credits': credits,
                 'faction_research': route.research_rows(raw),
                 'playable_actor_counts': {str(slot): counts[slot] for slot in range(1, 8)},
                 'cities': sites, 'origin': origin,
                 'origin_queue': {key: queue[key] for key in ('project', 'minerals', 'waiting')},
                 'formers': formers, 'locations': {'elements': elements}}
        receipt = {'state': world, 'point': point, 'installed_facilities': facilities,
                   'native_actor_counts': dict(counts), 'actor_positions': route.positions(raw)}
        ref = self.references.get(identity)
        if ref is not None:
            base = ref.get('state', ref)
            receipt['uninterrupted_comparison'] = shared.comparison(shared.comparable_world(base), shared.comparable_world(world))
            receipt['uninterrupted_tile_changes'] = shared.changed_tiles(base['world_tiles'], world['world_tiles'])
            old = {row['runtime_id']: row for row in base['native']['bases']}
            same = len(old) == len(sites) and all(row['native_slot'] in old and
                (old[row['native_slot']]['owner'], [old[row['native_slot']]['x'], old[row['native_slot']]['y']]) ==
                (row['owner_slot'], row['tile_xy']) for row in sites)
            previous_queue, = (row for row in base['queues'] if row['base_slot'] == focus['native_slot'])
            point['uninterrupted_focus'] = {'queue': {key: previous_queue[key] for key in ('project', 'minerals', 'waiting')},
                                            'same_city_sites': same,
                                            'different_population_slots': [
                                                row['native_slot'] for row in sites if row['native_slot'] in old and
                                                row['population'] != old[row['native_slot']]['population']]}
        if identity == 'MY2886':
            receipt['uninterrupted_birth'] = self.primary_birth
            witness, = (row for row in self.primary_birth['gaian_actors_with_original_home']
                        if row['prototype_id'] == self.fixture['design']['prototype_id'])
            point['uninterrupted_birth_actor'] = {
                'native_slot': witness['runtime_id'], 'owner_slot': witness['owner'],
                'tile_xy': [witness['x'], witness['y']], 'design_id': witness['prototype_id'],
                'home_base_slot': witness['home_base_id'], 'order': witness['order_code'],
                'movement_spent': witness['movement_spent']}
        shutil.copyfile(frame, self.folder / (identity + '.png'))
        campaign.write_json(self.folder / f'{identity}.private.json', receipt)
        self.points.append(point)
        return point

    def map_point(self, identity, raw, frame):
        elements = self.controller.hud(frame, 2100 + raw['turn'])['elements']
        if not any(item['id'] == 'turn-complete' for item in elements):
            raise VisionError('Original TRACE780 map does not show the current Turn Complete label')
        return self.record(identity, raw, frame, elements)

    def hold_selected_former(self):
        driver = self.driver
        selection = self.controller.context()
        if selection == {'mode': 0, 'selected_native_slot': -1}:
            return True
        point = self.points[-1]
        candidates = [row for row in point['formers'] if row['native_slot'] == selection['selected_native_slot']]
        if (selection['mode'] != 1 or len(candidates) != 1 or
                (candidates[0]['home_base_slot'], candidates[0]['order']) != (self.fixture['city']['native_slot'], 0)):
            return False
        actor, = candidates
        original.base.raw_key(driver, 'h')
        time.sleep(.35)
        after, = (row for row in former_records(driver, self.controller.raw(), self.fixture)
                  if row['native_slot'] == actor['native_slot'])
        if self.controller.context() != {'mode': 0, 'selected_native_slot': -1} or after != {**actor, 'order': 2}:
            raise ProtocolError('Original TRACE780 selected Formers Hold transition differs')
        point['hold_command'] = {'key': 'h', 'actor': actor, 'new_order': after['order']}
        return True

    def advance(self, target):
        driver, vision = self.driver, self.vision
        if prior.diplomacy.native_diplomacy(driver)['modal'] or not self.hold_selected_former():
            return 'unrelated-interruption'
        ready = self.folder / f'advance-{target}-ready.png'
        prior.opening.wait_turn_complete(driver, vision, ready)
        elements = self.controller.hud(ready, 2099 + target)['elements']
        label, = (item for item in elements if item['id'] == 'turn-complete')
        click = self.fixture['end_turn_click']
        left, top, right, bottom = label['bounds']
        if not (left <= click[0] < right and top <= click[1] < bottom):
            raise VisionError('Original TRACE780 Turn Complete misses its measured label')
        self.points[-1]['turn_input'] = {'control': label['id'], 'click_viewport_point': click, 'toward_native_turn': target}
        driver.click(*click)
        poll = self.folder / f'advance-{target}-poll.png'
        deadline, prior_world, prior_modal, acknowledged = time.monotonic() + 55, None, None, False
        while time.monotonic() < deadline:
            driver.snapshot(poll)
            try:
                raw = self.controller.raw()
                modal = prior.diplomacy.native_diplomacy(driver)['modal']
            except ProtocolError as fault:
                if str(fault) != 'invalid position':
                    raise
                time.sleep(.25)
                continue
            if raw['turn'] > target:
                raise ProtocolError('Original TRACE780 advanced too far')
            if modal:
                prior_world = None
                if prior_modal is None:
                    prior_modal = time.monotonic()
                if not acknowledged and raw['turn'] in (target - 1, target):
                    try:
                        controls, origin, radius = epidemic_notice(prior.screenshot(poll, vision), vision)
                    except VisionError:
                        pass
                    else:
                        point = self.record('epidemic-notice', raw, poll, controls)
                        match = [row for row in point['cities'] if row['name'].upper() == origin]
                        if point['modal'] != 1 or len(match) != 1:
                            raise ProtocolError('Original epidemic notice does not bind to one live native city')
                        point['epidemic_origin'], point['painted_radius_squares'] = match[0], radius
                        city.click(driver, point, 'ok', (511, 432))
                        point['acknowledgment'] = point.pop('input')
                        acknowledged = True
                        prior_modal = None
                if prior_modal is not None and time.monotonic() - prior_modal > 6:
                    self.record('unrelated-interruption', raw, poll, [])
                    return 'unrelated-interruption'
            elif raw['turn'] == target:
                prior_modal = None
                if acknowledged and prior_world is None:
                    try:
                        self.map_point('after-epidemic', raw, poll)
                    except VisionError:
                        time.sleep(.3)
                        continue
                if raw == prior_world:
                    try:
                        self.map_point(f'MY{2100 + target}', raw, poll)
                    except VisionError:
                        time.sleep(.3)
                        continue
                    return 'epidemic' if acknowledged else None
                prior_world = raw
            time.sleep(.3)
        stalled = self.controller.raw()
        campaign.write_json(self.folder / f'advance-{target}-halted.private.json',
                            {'state': self.controller.world(stalled), 'city_roster': previous.city_roster(driver, stalled)})
        raise ProtocolError('Original TRACE780 stopped at an unstable world')


def capture(args, fixture, folder):
    save, session, references, birth = sources(args.inputs, fixture)
    with ExitStack() as cleanup:
        menu, vision = original.base.FactionVision(), campaign.CampaignVision()
        cleanup.callback(menu.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[k] != session[k] for k in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE780 runtime differs from its sealed original')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(p.is_file() and p.suffix.casefold() == '.sav' for p in saves.iterdir()):
            raise ProtocolError('Original TRACE780 private fixture already has a visible save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != fixture['campaign']['map_sha256']:
            raise ProtocolError('Original TRACE780 setup map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, menu, vision, folder, fixture['campaign']['seed'])
        raw, loaded = load(driver, vision, folder, save, fixture)
        trace = Trace(driver, vision, folder, saves, fixture, references, birth)
        trace.map_point('MY2881', raw, folder / 'reloaded-map.png')
        if raw != references['MY2881']['state']['native']:
            raise ProtocolError('Original TRACE780 loaded native world differs from the original Save prefix')
        end = 'MY2888'
        for year in fixture['years'][1:]:
            stop = trace.advance(year - 2100)
            if stop is not None:
                end = stop
                break
        prior.private_source(copied, fixture['save']['sha256'])
        metadata = dict(driver.metadata, ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
        return metadata, {'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'],
                          'load': loaded, 'end': end, 'trace': trace.points}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)) or args.inputs.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE780 replay requires the owner-only recorded input fixture')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original TRACE780 replay')
    case, = request['cases']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE780 captures must remain owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original Fungicidal Fusion Formers replay: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if fingerprint() != digest:
        raise ProtocolError('Original TRACE780 observer changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    primary_seal=case['input']['primary_seal'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    write_response(metadata, [{'id': case['id'], 'output': contract.validate(output, case['input']), 'status': 'ok'}])


if __name__ == '__main__':
    main()
