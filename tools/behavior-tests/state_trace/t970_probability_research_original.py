#!/usr/bin/env python3
"""Measure the original TRACE970 research award and an alternate research choice."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import tempfile
import time

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_technology_original as technology
from state_trace import original_campaign_research as science
from state_trace import t960_maintenance_original as upkeep
from state_trace import t970_oak_sale_original as loaded_save
from state_trace import t970_probability_research_contract as contract
from ui.vision import VisionError

CASES = contract.CASES
original, prior, campaign = upkeep.original, upkeep.prior, upkeep.campaign
orbital, paint, rover = upkeep.orbital, upkeep.paint, upkeep.rover


def fingerprint():
    digest = sha256(upkeep.fingerprint().encode())
    for path in (SOURCE, CASES, *(Path(m.__file__) for m in (technology, science, loaded_save, contract))):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def award(image, vision, expected):
    read = science.breakthrough(image, vision.vision)
    if read['title']['painted_label'] != expected.upper():
        raise VisionError('Original award names a different technology')
    items = [paint.element('headline', 'text', read['headline']['painted_label'],
                           read['headline']['bounds'], 'glyph-pixels'),
             prior.glyph(image, vision, 'title', (273, 129, 751, 185), (232, 212, 140), expected.upper())]
    items.extend((paint.element('ok', 'button', 'OK', read['ok']['control_bounds'], 'painted-control'),
                  paint.element('ok-label', 'text', 'OK', read['ok']['bounds'], 'glyph-pixels', 'ok')))
    for ident, region, text in (('tachyon-field', (245, 363, 360, 393), 'TACHYON FIELD'),
                                ('probability-sheath', (245, 466, 401, 495), 'PROBABILITY SHEATH (6)'),
                                ('nanometallurgy-unlock', (507, 363, 628, 393), 'NANOMETALLURGY')):
        items.append(prior.glyph(image, vision, ident, region, (104, 140, 196), text))
    return items


def chooser(image, vision):
    read = science.chooser(image, vision.vision)
    cap = read['caption']
    items = [paint.element('title', 'text', cap['painted_label'], cap['bounds'], 'glyph-pixels')]
    cards = []
    for row in read['cards']:
        key = f"card-{row['row']}-{row['column']}"
        name, bounds = row['title']['painted_label'], row['card_bounds']
        if not name:
            raise VisionError('Original research option text did not settle')
        left, top, right, bottom = bounds
        border = image.getpixel((left + 5, top))
        if border not in ((35, 59, 34), (73, 108, 61)):
            raise VisionError('Original research card border palette differs')
        border_bounds = paint.bounds(image, (left - 1, top, right + 1, bottom), {border})
        selected = border == (73, 108, 61)
        items.extend((paint.element(key, 'option', name, border_bounds, 'painted-card-frame', highlighted=selected),
                      paint.element(key + '-label', 'text', name, row['title']['bounds'], 'glyph-pixels', key)))
        cards.append((key, name))
    if sum(row.get('highlighted', False) for row in items) != 1:
        raise VisionError('Original card chooser focus did not settle')
    return items, cards


def technology_names(driver):
    with closing(original.NativeMemory(driver)) as memory:
        names = {}
        for tech in range(89):
            address = technology.TECH_DEFINITIONS + tech * technology.TECH_STRIDE + 4
            name = memory.text(memory.image_word(address))
            names[name.upper()] = tech
        return names


def uninterrupted(folder, fixture):
    pin = fixture['uninterrupted_witness']
    audit = read_json(prior.private_source(folder / pin['name'], pin['sha256']))
    _, award, _, _, _ = audit['all_original_worlds']
    raw = read_json(prior.private_source(folder / award['name'], award['sha256']))['native']
    choice = fixture['verified_uninterrupted_choice']
    if (audit['new_owned_technology_id'] != fixture['award']['id'] or
            audit['chooser']['next_native_technology'] != choice['id'] or
            audit['target_and_labs_by_stage'][-1][0] != choice['id'] or
            fixture['award']['id'] not in raw['players'][0]['owned_tech_ids']):
        raise ProtocolError('Original uninterrupted research witness differs')
    return {'choice': choice, 'initial_labs': audit['target_and_labs_by_stage'][-1][1],
            'award_native_turn': raw['turn'], 'award_actor_count': len(raw['units'])}


class Trace(upkeep.Trace):
    def __init__(self, path, fixture, reader):
        super().__init__(path, fixture, reader)
        self.research_stage = 0

    def record(self, driver, key, elements, details):
        if details.get('notice_kind') != 'hive-energy-market':
            return super().record(driver, key, elements, details)
        # Isolate the year glyphs so the notice’s wrapping text cannot obscure a digit.
        image = prior.screenshot(self.path / f'{key}.png', self)
        box = (474, 332, 507, 346)
        year = paint.text(image, box, paint.BLUE, self.vision)
        active = upkeep.market.market_slots(driver)['player:2']
        if not year.isdecimal() or int(year) != 2100 + active['deadline_turn']:
            raise VisionError('Original market notice’s printed year differs from its native deadline')
        hq = prior.glyph(image, self, 'market-hq-reference', (383, 309, 849, 332), paint.BLUE,
                         'GLOBAL ENERGY MARKET. IF WE CANNOT CAPTURE THE HIVE HEADQUARTERS')
        number = paint.element('market-deadline', 'text', f'Mission Year {year}',
                               paint.bounds(image, box, {paint.BLUE}), 'glyph-pixels')
        measured = {k: v for k, v in details.items() if k != 'notice_kind'}
        point = super().record(driver, key, [*elements, hq, number], {**measured, 'painted_deadline_year': int(year)})
        if (point['market_slots']['player:2'] != active or active['stake'] <= 0 or
                active['deadline_turn'] <= point['native_turn'] or point['diplomacy_context']['peer_slot'] != 2):
            raise ProtocolError('Original market acknowledgement does not have a live matching Hive entry')
        point['notice_kind'] = details['notice_kind']
        return point

    def observe_modal(self, driver, source, target, raw, index):
        image = prior.screenshot(source, self)
        player = raw['players'][0]
        learned = self.fixture['award']
        if self.research_stage == 0 and learned['id'] in player['owned_tech_ids'] and player['research_target'] == -1:
            try:
                items = award(image, self, learned['name'])
            except VisionError:
                pass
            else:
                return ('probability-mechanics-award', items,
                        {'notice_kind': 'research-award', 'technology': learned}, 'ok', (512, 658))
        if self.research_stage == 1 and player['research_target'] == -1:
            try:
                items, cards = chooser(image, self)
            except VisionError:
                pass
            else:
                names = technology_names(driver)
                if any(name not in names for _, name in cards):
                    raise ProtocolError('Original painted choice did not match a native technology definition')
                offered = [{'control': control, 'name': name, 'technology_id': names[name]} for control, name in cards]
                target_card = next((row for row in offered if row['name'] == self.fixture['alternate_choice'].upper()), None)
                if target_card is None:
                    return ('research-chooser', items, {'notice_kind': 'research-chooser', 'offers': offered}, None, None)
                self.next_tech = target_card['technology_id']
                x, y, right, bottom = next(row['bounds'] for row in items if row['id'] == target_card['control'])
                return ('research-chooser', items, {'notice_kind': 'research-chooser', 'offers': offered},
                        target_card['control'], ((x + right) // 2, min(y + 106, bottom - 1)))
        items, details, ack = upkeep.notice_view(image, self)
        if details['notice_kind'] == 'gaian-riots':
            if details['notice_focus'] != 'zoom':
                raise VisionError('Original Children of Earth riot focus differs')
            return f'notice-{target}-{index}', items, details, 'proceed', (510, 452)
        return f'notice-{target}-{index}', items, details, 'ok', ack

    def advance_one(self, driver, point, target):
        if (point['modal'] != 0 or point['native_turn'] != target - 1 or
                point['selection'] != {'mode': 0, 'selected_native_slot': -1}):
            raise ProtocolError('Original research replay needs the expected idle map')
        orbital.pointer(driver, point, 'turn-complete-label', self.fixture['end_turn_click'])
        controller = upkeep.LateCampaign(driver, self, self.path, self.path)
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
                raise ProtocolError('Original research replay advanced past the requested turn')
            if modal:
                pending = pending or time.monotonic()
                try:
                    key, items, details, control, xy = self.observe_modal(driver, frame, target, raw, len(seen) + 1)
                    ident = (details['notice_kind'], details.get('aisite'), details.get('ai_project'))
                    if ident in seen:
                        raise VisionError('Already acknowledged this original notice')
                    shutil.copyfile(frame, self.path / f'{key}.png')
                    notice = self.record(driver, key, items, {'toward_native_turn': target, **details})
                except VisionError:
                    if time.monotonic() - pending > 10:
                        key = f'unknown-pending-{target}'
                        shutil.copyfile(frame, self.path / f'{key}.png')
                        self.record(driver, key, [], {'toward_native_turn': target})
                        return None
                    time.sleep(.28)
                    continue
                if notice['modal'] != 1:
                    raise ProtocolError('Recognized original research route no longer has a live modal')
                seen.add(ident)
                self.events.append(key)
                if not control:
                    return None
                original_view = details['notice_kind']
                orbital.pointer(driver, notice, control, xy)
                if original_view in ('research-award', 'research-chooser'):
                    self.research_stage += 1
                elif original_view == 'gaian-riots':
                    def selected(image):
                        items, details, _ = upkeep.riot_view(image, self)
                        if details['notice_focus'] != 'proceed':
                            raise VisionError('Original riot Proceed is still focusing')
                        return items, {'toward_native_turn': target, **details}
                    notice = self.measured(driver, key + '-proceed', selected)
                    orbital.pointer(driver, notice, 'ok', (676, 482))
                time.sleep(.45)
                pending, stable = None, None
            elif raw['turn'] == target:
                if stable == raw:
                    mapped = self.ready_map(driver, f'MY{2100 + target}', 2100 + target)
                    if self.research_stage == 2 and mapped['research'][0]['target_id'] != self.next_tech:
                        raise ProtocolError('Original selected target did not match its painted card and definition')
                    return mapped
                stable = raw
            time.sleep(.28)
        raise ProtocolError('Original next turn did not settle')


def capture(args, fixture, folder):
    save, session, source = loaded_save.sources(args.inputs, fixture)
    previous = uninterrupted(args.inputs, fixture)
    with ExitStack() as cleanup:
        setup, reader = original.base.FactionVision(), rover.menus.glyphs.IngameMenuVision()
        trace = Trace(folder, fixture, reader)
        for observer in (setup, reader, trace):
            cleanup.callback(observer.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[k] != session[k] for k in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE970 runtime differs from its sealed source')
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
            raise ProtocolError('Original TRACE970 startup map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, setup, trace, folder, fixture['campaign']['seed'])
        raw, loaded = orbital.load(driver, trace, folder, save, fixture)
        if raw != source['native']:
            raise ProtocolError('Original TRACE970 restored a different native world')
        point = trace.ready_map(driver, 'MY3071', 3071, world_map=True)
        last = fixture['years'][-1]
        for year in fixture['years'][1:]:
            point = trace.advance_one(driver, point, year - 2100)
            if point is None:
                break
        prior.private_source(copied, fixture['save']['sha256'])
        return dict(driver.metadata, ocr_version=trace.vision.version, ocr_model_sha256=trace.vision.model_sha256), {
            'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'], 'load': loaded,
            'trace': trace.trace, 'events': trace.events, 'uninterrupted': previous,
            'end': f'MY{last}' if point else 'first-unhandled-modal'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    parser.add_argument('--pilot', action='store_true')
    args = parser.parse_args()
    suite = read_json(CASES)
    if args.inputs.stat().st_mode & 0o077 or (not args.pilot and load_request() != probe_request(suite)):
        raise ProtocolError('Original TRACE970 research requires its owner-only fixture')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original TRACE970 replay')
    case, = suite['cases']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE970 captures must remain owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original TRACE970 research: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if fingerprint() != digest:
        raise ProtocolError('Original TRACE970 research reader changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    source_seal=case['input']['source_seal'], source_world=case['input']['source_world'],
                    uninterrupted_witness=case['input']['uninterrupted_witness'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    if not args.pilot:
        contract.validate(output, case['input'])
    write_response(metadata, [{'id': case['id'], 'output': output, 'status': 'ok'}])


if __name__ == '__main__':
    main()
