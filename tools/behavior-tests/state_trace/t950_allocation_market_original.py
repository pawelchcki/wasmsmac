#!/usr/bin/env python3
"""Observe original TRACE950 Labs allocation and its contemporaneous Hive notices."""

import argparse
from contextlib import ExitStack, closing
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import tempfile
import time

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from compare import read_json
from original import EXECUTABLE_SHA256
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import t940_labs_allocation_original as labs
from state_trace import t950_hive_energy_grid_original as grid
from state_trace import t950_allocation_market_contract as contract
from ui import energy_market_original as market
from ui.vision import VisionError

original, prior, campaign = grid.original, grid.prior, grid.campaign
orbital, paint, city, rover = grid.orbital, grid.paint, grid.city, grid.rover
budget, tree = labs.budget, labs.budget.tree
GRID_RECORD = SOURCE.with_name('observations') / 'smacx-gog-2.0-t950-hive-energy-grid.json'


def fingerprint():
    digest = sha256((grid.fingerprint() + market.fingerprint()).encode())
    for path in (SOURCE, contract.CASES, Path(contract.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def source_comparisons(folder, fixture):
    paths = {key: prior.private_source(folder / data['name'], data['sha256'])
             for key, data in fixture['uninterrupted'].items()}
    audit, witness = (read_json(paths[key]) for key in ('social_audit', 'market_witness'))
    if (witness['checkpoint_sha256'] != fixture['uninterrupted']['market_world']['sha256'] or
            witness['frame_sha256'] != fixture['uninterrupted']['market_frame']['sha256'] or
            witness['session_sha256'] != fixture['campaign']['session_sha256'] or witness['native_turn'] != 952 or
            witness['original_executable_sha256'] != EXECUTABLE_SHA256 or
            sha256(GRID_RECORD.read_bytes()).hexdigest() != fixture['grid_reference_sha256']):
        raise ProtocolError('Original TRACE950 allocation comparison sources differ')
    untouched, = read_json(GRID_RECORD)['observations']
    comparison = {'lab_rates': [row['rendered_lab_rate'] for row in audit['original_report_rate_pair']],
                  'first_native_credit': audit['actual_first_research_credit'],
                  'hive_policy': audit['original_concurrent_hive_policy'], 'market_turn': witness['native_turn'],
                  'market_slots': witness['faction_market_native_fields'],
                  'market_treasuries': witness['faction_energy'],
                  'market_context': witness['actual_diplomacy_context']}
    return untouched['output']['trace'], comparison


def allocation_widgets(driver):
    """Use the original binding locations, checking the late map registration live."""
    with closing(original.NativeMemory(driver)) as memory:
        native, lower, social = tree.native, tree.lower, tree.social
        root = memory.address(social.SOCIAL_WINDOW)
        map_root = memory.address(tree.map_gui.MAP_ROOT)
        lower_root = memory.address(lower.HUD_ROOT)
        if (memory.word(root) != memory.address(tree.SOCIAL_CLASS) or memory.word(root + native.WIN_PARENT) != map_root or
                memory.word(lower_root) != memory.address(lower.HUD_CLASS) or memory.word(lower_root + native.WIN_PARENT)):
            raise ProtocolError('Original late allocation window or HUD registry owner differs')
        count = memory.word(map_root + native.WIN_CHILD_COUNT)
        if count not in (10, 11) or sum(memory.word(map_root + native.WIN_CHILDREN + 4 * offset) == root
                                       for offset in range(count)) != 1:
            raise ProtocolError('Original late allocation native map registry is unrecognized')
        footer, allocations = tree.bindings(root)
        locks = {}

        def button(address, _parent, _index):
            if address == root:
                return 'social-engineering', 'social-window'
            if footer.get(address) not in ('ok', 'reset', 'cancel'):
                return None
            if memory.word(address) != memory.address(lower.FLAT_BUTTON_CLASS):
                raise ProtocolError('Original late allocation footer class differs')
            return footer[address], 'flat-button'

        def lane(address, _parent, _index):
            if address == lower_root:
                return 'main-interface', 'main-interface'
            if address not in allocations:
                return None
            identity, kind, expected_class = allocations[address]
            if memory.word(address) != memory.address(expected_class):
                raise ProtocolError('Original late allocation lane class differs')
            if kind == 'check-button':
                lock = memory.word(address + 0xA14)
                if lock not in (0, 1):
                    raise ProtocolError('Original late allocation lock value differs')
                locks[identity.removesuffix('-lock')] = bool(lock)
            return identity, kind

        footer_widgets = [row for row in native.collect(memory, root, button) if row['id'] in ('ok', 'reset', 'cancel')]
        lane_widgets = [row for row in native.collect(memory, lower_root, lane)
                        if row['id'] in tree.contract.ALLOCATION_BUTTONS]
        if len(footer_widgets) != 3 or len(lane_widgets) != 9 or set(locks) != {'economy', 'psych', 'labs'}:
            raise ProtocolError('Original late allocation controls were not fully bound')
        return count, footer_widgets, lane_widgets, locks


def modal_view(image, vision):
    try:
        items, details, ack = grid.hab.build_notice(image, vision)
    except VisionError:
        items = [prior.glyph(image, vision, 'market-title', (406, 258, 648, 281), paint.BLUE, 'CHIEF ECONOMIST'),
                 prior.glyph(image, vision, 'market-notice', (382, 288, 844, 313), paint.BLUE,
                             'CHAIRMAN YANG OF THE HIVE HAS LAUNCHED A PLAN TO CORNER THE')]
        items.extend(city.control(image, vision, 'ok', 'OK', (179, 418, 845, 446), (485, 424, 539, 439)))
        left, top, right, bottom = next(item['bounds'] for item in items if item['id'] == 'ok')
        return items, {'notice_kind': 'hive-energy-market'}, [(left + right) // 2, (top + bottom) // 2]
    title_box = (400, 184, 649, 212) if details['notice_style'] == 'project' else (400, 258, 649, 281)
    items.insert(0, prior.glyph(image, vision, 'title', title_box, paint.BLUE, 'OPERATIONS DIRECTOR'))
    return items, {'notice_kind': 'hive-build', **details}, ack


class Trace(grid.Trace):
    open_hq = labs.Trace.open_hq
    show_labs = labs.Trace.show_labs

    def __init__(self, path, fixture, reader, laboratory):
        super().__init__(path, fixture, reader)
        self.laboratory = laboratory

    def report(self, image, year):
        scope = labs.labs
        values = self.laboratory.report(image)
        caption, bounds = scope.text_from_palette(image, self.vision, (405, 581, 704, 603),
                                                  {scope.BLUE}, (3, 5, 7))
        if caption != f'GAIAN LABORATORY SUMMARY, M.Y. {year}':
            raise VisionError(f'Original late Laboratory Summary calendar is unverified: {caption!r}')
        items = [paint.element('title', 'text', caption, bounds, 'glyph-pixels')]
        items.extend(city.control(image, self, 'close', 'CLOSE', (512, 508, 762, 534), (605, 511, 667, 529)))
        items.append(paint.element('lab-values', 'text', 'Laboratory values',
                                   paint.bounds(image, (386, 600, 730, 622), {scope.GREEN}), 'glyph-pixels'))
        return items, {'estimate': values}

    def record(self, driver, key, elements, details):
        context, draft, policies = budget.SOCIAL.read_social(driver)
        rates, slots = budget.allocations(driver), market.market_slots(driver)
        raw = campaign.Campaign(driver, self, self.path, self.path).raw()
        city_labs = labs.city_labs(driver, raw)
        diplomacy = prior.diplomacy.native_diplomacy(driver)
        extra = {'social_visible': context, 'social_draft': draft, 'allocations': rates, 'policies': policies,
                 'market_slots': slots, 'diplomacy_context': {key: diplomacy[key] for key in ('modal', 'commlink', 'session', 'peer_slot')},
                 'gaian_city_labs': [row for row in city_labs if row['owner_slot'] == 1]}
        point = super().record(driver, key, elements, {**details, **extra})
        if (raw != self.worlds[-1]['native'] or rates != budget.allocations(driver) or slots != market.market_slots(driver) or
                (context, draft, policies) != budget.SOCIAL.read_social(driver)):
            self.trace.pop()
            self.worlds.pop()
            raise VisionError('Original late policy or market state was still settling')
        same_world = deepcopy(self.worlds[-1])
        same_world['native']['players'][0].pop('research_accumulated')
        same_world['all_faction_diplomacy']['relationships']['player:1'].pop('energy')
        point['world_sha256_without_gaian_labs_and_treasury'] = grid.extract.world_hash(same_world)
        if 'estimate' in point and point['estimate']['accumulated'] != point['research'][0]['accumulated']:
            raise ProtocolError('Original painted Laboratory stock and native research differ')
        if point.get('notice_kind') == 'hive-energy-market' and (
                slots['player:2']['stake'] <= 0 or slots['player:2']['deadline_turn'] <= point['native_turn'] or
                diplomacy['peer_slot'] != 2):
            raise ProtocolError('Original Hive market notice has no corresponding native Hive entry')
        campaign.write_json(self.path / f'{key}.labs.private.json', {'all_city_labs': city_labs, **extra})
        return point

    def social(self, driver, key):
        def measure(image):
            opened, draft, _ = budget.SOCIAL.read_social(driver)
            if not opened or draft is None:
                raise VisionError('Original Social Engineering allocation is not open')
            count, footer, controls, locks = allocation_widgets(driver)
            rows = budget.painted_allocations(image, self, {'percentages': budget.allocations(driver), 'locks': locks})
            elements = []
            for widget in controls:
                lane, part = widget['id'].split('-', 1)
                row = rows[lane]
                if not widget['subtree_visible'] or widget['viewport_bounds'] != row[part]:
                    raise VisionError('Original painted and native allocation locations differ')
                selected = row['locked'] if part == 'lock' else part in row['highlighted_arrows']
                elements.append(paint.element(widget['id'], 'check-button' if part == 'lock' else 'button',
                                              f'{lane} {part}', row[part], 'painted-control', selected=selected))
            for lane, row in rows.items():
                for item in ('bar_track', 'bar_fill'):
                    if row[item]:
                        elements.append(paint.element(f'{lane}-{item}', 'bar', lane, row[item], 'painted-control'))
                caption = row['caption']
                elements.append(paint.element(f'{lane}-caption', 'text', caption['text'], caption['bounds'], 'glyph-pixels'))
            for widget in footer:
                identity = widget['id']
                box = tree.button_search()[identity]
                left, top, right, bottom = box
                items = city.control(image, self, identity, identity.upper(), box,
                                     (left + 3, top + 3, right - 3, bottom - 3))
                if not widget['subtree_visible'] or widget['viewport_bounds'] != items[0]['bounds']:
                    raise VisionError('Original painted and native allocation footer differ')
                elements.extend(items)
            return elements, {'lanes': rows, 'map_registration_count': count}
        return self.measured(driver, key, measure)

    def advance_one(self, driver, point, target):
        if (point['modal'] != 0 or point['native_turn'] != target - 1 or
                point['selection'] != {'mode': 0, 'selected_native_slot': -1}):
            raise ProtocolError('Original late allocation route is not on the expected idle map')
        orbital.pointer(driver, point, 'turn-complete-label', self.fixture['end_turn_click'])
        controller = campaign.Campaign(driver, self, self.path, self.path)
        frame = self.path / f'advance-{target}-poll.png'
        deadline, pending, stable = time.monotonic() + 85, None, None
        seen = set()
        while time.monotonic() < deadline:
            driver.snapshot(frame)
            try:
                raw, modal = controller.raw(), prior.diplomacy.native_diplomacy(driver)['modal']
            except ProtocolError as fault:
                if str(fault) != 'invalid position':
                    raise
                time.sleep(.28)
                continue
            if raw['turn'] > target:
                raise ProtocolError('Original late allocation route advanced beyond the requested turn')
            if modal:
                pending = pending or time.monotonic()
                try:
                    items, details, ack = modal_view(prior.screenshot(frame, self), self)
                    identity = (details['notice_kind'], details.get('aisite'), details.get('ai_project'))
                    if identity in seen:
                        raise VisionError('Original notice already acknowledged')
                    key = f'notice-{target}-{len(seen) + 1}'
                    shutil.copyfile(frame, self.path / f'{key}.png')
                    notice = self.record(driver, key, items, {'toward_native_turn': target, **details})
                except VisionError:
                    if time.monotonic() - pending > 6:
                        key = f'unknown-pending-{target}'
                        shutil.copyfile(frame, self.path / f'{key}.png')
                        self.record(driver, key, [], {'toward_native_turn': target})
                        return None
                    time.sleep(.28)
                    continue
                if notice['modal'] != 1:
                    raise ProtocolError('Original recognized notice is no longer a live modal')
                seen.add(identity)
                self.events.append(key)
                orbital.pointer(driver, notice, 'ok', ack)
                time.sleep(.45)
                pending, stable = None, None
            elif raw['turn'] == target:
                if stable == raw:
                    return self.ready_map(driver, f'MY{2100 + target}', 2100 + target)
                stable = raw
            time.sleep(.28)
        raise ProtocolError('Original next turn did not settle')


def run_route(driver, trace, fixture):
    point = trace.ready_map(driver, 'MY3051', 3051)
    if fixture['variant'] == 'apply':
        point = trace.show_labs(driver, point, 'lab-before')
        trace.open_hq(driver, point, 'social', 'SOCIAL ENGINEERING...')
        opened = trace.social(driver, 'social-opened')
        orbital.pointer(driver, opened, 'labs-increase', (748, 719))
        draft = trace.social(driver, 'labs-focused')
        labs.contract.check_increase(opened, draft)
        orbital.pointer(driver, draft, 'ok', (346, 525))
        point = trace.ready_map(driver, 'allocation-applied', 3051)
        if point['allocations'] != draft['allocations']:
            raise ProtocolError('Original Social Engineering OK did not retain the selected rate')
        point = trace.show_labs(driver, point, 'lab-applied')
    for year in fixture['years'][1:]:
        point = trace.advance_one(driver, point, year - 2100)
        if point is None:
            return 'unrelated-interruption'
    if fixture['variant'] == 'apply':
        trace.show_labs(driver, point, 'lab-settled')
    return 'settled'


def capture(args, fixture, folder):
    save, session, source = grid.sources(args.inputs, fixture)
    baseline, uninterrupted = source_comparisons(args.inputs, fixture)
    with ExitStack() as cleanup:
        setup, reader = original.base.FactionVision(), rover.menus.glyphs.IngameMenuVision()
        laboratory = labs.labs.research.ProgressVision()
        trace = Trace(folder, fixture, reader, laboratory)
        for observer in (setup, reader, laboratory, trace):
            cleanup.callback(observer.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[k] != session[k] for k in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE950 runtime differs from its source')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original private game copy already contains a save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != fixture['campaign']['map_sha256']:
            raise ProtocolError('Original TRACE950 startup map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, setup, trace, folder, fixture['campaign']['seed'])
        raw, loaded = orbital.load(driver, trace, folder, save, fixture)
        if raw != source['native']:
            raise ProtocolError('Original TRACE950 restored a different native world')
        end = run_route(driver, trace, fixture)
        prior.private_source(copied, fixture['save']['sha256'])
        def comparison_key(point):
            if point['id'].startswith('MY'):
                return (point['id'],)
            if 'aisite' in point:
                return (point['toward_native_turn'], point['aisite'], point['ai_project'])
            return None

        frozen = {comparison_key(row): row for row in baseline}
        comparison = {}
        for point in trace.trace:
            matched = frozen.get(comparison_key(point))
            if matched:
                comparison[point['id']] = {'frozen_id': matched['id'],
                                           'native_world_identical': point['world_sha256'] == matched['world_sha256'],
                                           'frozen_city_stock': matched['city']['minerals']}

        return dict(driver.metadata, ocr_version=trace.vision.version, ocr_model_sha256=trace.vision.model_sha256), {
            'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'], 'load': loaded, 'variant': fixture['variant'],
            'trace': trace.trace, 'events': trace.events, 'end': end, 'uninterrupted': uninterrupted, 'frozen_grid': comparison}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    args = parser.parse_args()
    suite = read_json(contract.CASES)
    if args.inputs.stat().st_mode & 0o077 or load_request() != probe_request(suite):
        raise ProtocolError('Original TRACE950 allocation replay requires its owner-only fixture')
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE950 captures must remain owner-only')
    reference, results = None, []
    for case in suite['cases']:
        fixture = case['input']
        if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
            raise ProtocolError('Insufficient private space for a fresh original TRACE950 replay')
        folder = Path(tempfile.mkdtemp(prefix=fixture['variant'] + '-', dir=args.artifacts))
        print(f'Private original TRACE950 allocation replay: {folder}', file=sys.stderr, flush=True)
        metadata, output = capture(args, fixture, folder)
        if fingerprint() != digest:
            raise ProtocolError('Original TRACE950 observer changed during capture')
        metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=fixture['save'],
                        source_seal=fixture['source_seal'], uninterrupted=fixture['uninterrupted'],
                        grid_reference_sha256=fixture['grid_reference_sha256'])
        if reference not in (None, metadata):
            raise ProtocolError('Original paired allocation branches used different source runtimes')
        reference = metadata
        campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
        contract.validate(output, fixture)
        results.append({'id': case['id'], 'output': output, 'status': 'ok'})
    write_response(reference, results)


if __name__ == '__main__':
    main()
