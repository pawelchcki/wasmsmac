#!/usr/bin/env python3
"""Observe the original mandatory retirement modal after a fresh MY2591 Load."""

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
from state_trace import ai_mandatory_retirement_replay_contract as contract
from state_trace import ai_project_chain_replay_original as chain
from ui import highest_score_original as high, resign_locations_original as resign
from ui.vision import VisionError


original, prior, campaign, paint, shared = chain.original, chain.prior, chain.campaign, chain.paint, chain.shared

class TerminalReached(RuntimeError):
    """The original modal is observed before its only acknowledgment."""



def adapter_sha256():
    value = sha256(chain.adapter_sha256().encode())
    for path in (SOURCE, Path(contract.__file__), contract.CASES, Path(high.__file__), Path(resign.__file__)):
        value.update(path.read_bytes())
    return value.hexdigest()


def load_inputs(folder, fixture):
    save, source = fixture['save'], fixture['campaign']
    private = prior.private_source
    path = private(folder / save['name'], save['sha256'])
    receipt = read_json(private(folder / 'save-490.private.json', save['receipt_sha256']))
    session = read_json(private(folder / 'session.private.json', source['session_sha256']))
    if (path.stat().st_size != save['byte_count'] or Path(receipt['path']).name != path.name or
            any(receipt[key] != save[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            receipt['year'] != fixture['years'][0] or
            any(session[key] != source[key] for key in ('source_sha256', 'map_sha256', 'seed', 'viewport')) or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__))):
        raise ProtocolError('Original mandatory retirement replay source differs from its sealed receipt')
    worlds = {year: read_json(private(folder / f'my{year}.private.json', fixture['primary_world_sha256'][str(year)]))['state']
              for year in fixture['years']}
    modals = {name: read_json(private(folder / name, digest))
              for name, digest in fixture['primary_modal_receipts'].items()}
    return path, session, worlds, modals


class RetirementVision(campaign.CampaignVision):
    def __init__(self, path, fixture):
        super().__init__()
        self.path, self.fixture = path, fixture
        self.pending_toward = None
        self.trace = []
        self.support_notices = 0

    def record(self, driver, raw, identity, locations, input_control=None):
        controller = campaign.Campaign(driver, self, self.path, self.path)
        state = controller.world(raw)
        if controller.raw() != raw:
            raise ProtocolError('Original world changed while sampled')
        year = 2100 + raw['turn']
        focus = contract.native_focus(state, year, self.fixture)
        with closing(original.NativeMemory(driver)) as memory:
            for city in focus['gaian_cities']:
                base_record = memory.address(0x0097D040) + 308 * city['native_slot']
                city['name'] = memory.text(base_record + 19)
        point = {'id': identity, 'pending_toward': self.pending_toward, **focus, 'locations': locations}
        if input_control:
            left, top, right, bottom = input_control['bounds']
            point['acknowledgment'] = {'control': input_control['id'], 'click_viewport_point': [(left + right) // 2, (top + bottom) // 2]}
        campaign.write_json(self.path / f'{identity}.private.json', {'state': state, 'observation': point})
        self.trace.append(point)
        return state

    def notice(self, driver, image, identity, elements, control=None):
        image.save(self.path / f'{identity}.png')
        self.record(driver, original.native(driver), identity, {'elements': elements}, control)
        if control is not None:
            prior.click(driver, elements, control['id'])
        return True

    def terminal(self, driver, image):
        try:
            heading = prior.glyph(image, self, 'caption', (420, 259, 610, 283), paint.BLUE, 'END OF GAME')
        except VisionError:
            return False
        title = (372, 310, 650, 329)
        if 'MANDATORY RETIREMENT YEAR' not in paint.text(image, title, paint.BLUE, self.vision):
            raise VisionError('Original reached a different terminal condition')
        elements = [heading, paint.element('reason', 'text', 'MANDATORY RETIREMENT YEAR',
                                           paint.bounds(image, title, {paint.BLUE}), 'glyph-pixels'),
                    prior.glyph(image, self, 'retirement-year', (365, 350, 659, 370), paint.BLUE, 'M.Y. 2600', alternate='M.¥. 2600'),
                    prior.glyph(image, self, 'ending', (365, 390, 659, 410), paint.BLUE, 'END OF GAME'),
                    paint.element('ok', 'button', 'OK', paint.bounds(image, (179, 438, 843, 464),
                                                                   paint.spatial.CONTROL_FILL), 'painted-control'),
                    prior.glyph(image, self, 'ok-label', (493, 446, 530, 459), paint.BLACK, 'OK')]
        self.notice(driver, image, 'mandatory-retirement', elements)
        raise TerminalReached

    def support_prompt(self, driver, image):
        title, first, second = (420, 259, 610, 283), (384, 289, 843, 311), (384, 311, 843, 332)
        try:
            caption = prior.glyph(image, self, 'caption', title, paint.BLUE, 'OPERATIONS DIRECTOR')
            message = paint.text(image, first, paint.BLUE, self.vision)
            if 'THE MINERALS OUTPUT OF GARDEN OF PARADISE' not in message:
                return False
        except VisionError:
            return False
        elements = [caption, prior.glyph(image, self, 'message-1', first, paint.BLUE, message),
                    prior.glyph(image, self, 'message-2', second, paint.BLUE, 'SUPPORT RECON ROVER UNIT. THE UNIT HAS BEEN DISBANDED.')]
        for identity, label, y in (('zoom', 'ZOOM TO BASE CONTROL', 420), ('proceed', 'PROCEED', 442)):
            elements.append(paint.element(identity, 'option', label,
                                          paint.bounds(image, (181, y - 1, 841, y + 22), paint.spatial.CONTROL_FILL),
                                          'painted-control', selected=image.getpixel((785, y + 10)) in paint.SELECTED_FILL))
            elements.append(prior.glyph(image, self, f'{identity}-label', (185, y + 2, 421, y + 18), paint.BLACK, label))
        elements.append(prior.glyph(image, self, 'popup-label', (193, 474, 505, 490), paint.BLACK, 'DON’T SHOW AS POPUP'))
        ok = paint.element('ok', 'button', 'OK', paint.bounds(image, (513, 470, 840, 494), paint.spatial.CONTROL_FILL), 'painted-control')
        elements.extend((ok, prior.glyph(image, self, 'ok-label', (651, 475, 699, 489), paint.BLACK, 'OK')))
        point = next(element for element in elements if element['id'] == 'proceed')
        if point['selected']:
            identity = f'confirm-support-warning-{self.support_notices + 1}'
            self.support_notices += 1
            return self.notice(driver, image, identity, elements, ok)
        return self.notice(driver, image, f'select-proceed-{self.support_notices + 1}', elements, point)

    def project_prompt(self, driver, image):
        for identity, title, heading, body, expected, button in (
                ('virtual-world-nearing', 'SECURITY CHIEF', (420, 259, 610, 283), (384, 311, 843, 332), 'BREAKTHROUGH!', 419),
                ('virtual-world-completed', 'OPERATIONS DIRECTOR', (420, 205, 610, 229), (384, 451, 843, 477), 'BUILDS THE VIRTUAL WORLD.', 485)):
            try:
                self.require_text(image, heading, title)
                content = paint.text(image, body, paint.BLUE, self.vision)
                if expected not in content:
                    continue
            except VisionError:
                continue
            elements = [prior.glyph(image, self, 'caption', heading, paint.BLUE, title),
                        prior.glyph(image, self, 'message', body, paint.BLUE, content)]
            area = (384, 290, 843, 311) if identity.endswith('nearing') else (384, 234, 843, 431)
            elements.append(paint.element('context', 'text', 'Project description', paint.bounds(image, area, {paint.BLUE}), 'glyph-pixels'))
            ok = paint.element('ok', 'button', 'OK', paint.bounds(image, (179, button, 843, button + 29),
                                                                 paint.spatial.CONTROL_FILL), 'painted-control')
            elements.extend((ok, prior.glyph(image, self, 'ok-label', (493, button + 7, 530, button + 20), paint.BLACK, 'OK')))
            return self.notice(driver, image, identity, elements, ok)
        return False

    def close_known_prompt(self, driver, image):
        rgb = image.convert('RGB')
        if self.terminal(driver, rgb) or self.support_prompt(driver, rgb) or self.project_prompt(driver, rgb):
            return True
        return super().close_known_prompt(driver, rgb)



def report_control(image, vision, identity, area, label, colors=resign.NORMAL):
    observed = resign.control(image, vision.vision, area, label, identity.upper(), colors)
    return (paint.element(identity, 'button', observed['label'], observed['bounds'], 'painted-control'),
            paint.element(f'{identity}-label', 'text', observed['label'], observed['glyph_bounds'], 'glyph-pixels', identity))


def score_report(image, vision):
    elements = [prior.glyph(image, vision, 'title', (382, 8, 651, 27), resign.SCORE_BLUE, 'GAIAN ALPHA CENTAURI SCORE'),
                prior.glyph(image, vision, 'hud-caption', (405, 580, 693, 602), resign.SCORE_BLUE,
                            'GAIAN ALPHA CENTAURI SCORE, M.Y. 2600'),
                paint.element('frame', 'panel', 'Score panel', paint.bounds(image, (190, 6, 833, 507), {(59, 90, 51)}),
                              'painted-frame')]
    for key, name, y, color in (('population', 'POPULATION', 34, resign.GREEN), ('commerce', 'COMMERCE', 48, resign.GREEN),
                                ('technology', 'TECHNOLOGY', 62, resign.GREEN), ('rare-life', 'RARE LIFE FORMS -25%', 76, resign.GREEN),
                                ('total', 'ALPHA CENTAURI SCORE', 104, resign.BRIGHT_GREEN)):
        elements.append(prior.glyph(image, vision, key, (192, y, 720, y + 14), color, name))
        box = (735, y, 830, y + 14)
        value = paint.text(image, box, color, vision.vision, compact=True)
        if not value.lstrip('+-').isdecimal():
            raise VisionError('Original score value is not a measured number')
        elements.append(prior.glyph(image, vision, key + '-value', box, color, value, compact=True))
    elements.extend(report_control(image, vision, 'datalinks', (259, 505, 512, 533), (280, 512, 485, 527)))
    close = report_control(image, vision, 'close', (512, 505, 765, 533), (540, 512, 720, 527))
    elements.extend(close)
    return elements, close[0]


def archives_report(image, vision):
    elements = [prior.glyph(image, vision, 'welcome', (192, 107, 370, 134), resign.WHITE, 'WELCOME TO THE'),
                prior.glyph(image, vision, 'title', (185, 136, 376, 169), resign.WHITE, 'PLANETARY ARCHIVES')]
    for field, region, prefix in (('work-title', (420, 624, 751, 646), 'LADY DEIRDRE'),
                                  ('rating', (420, 645, 746, 674), 'ALPHA CENTAURI RATING:')):
        actual = paint.text(image, region, resign.WHITE, vision.vision)
        if not actual.startswith(prefix):
            raise VisionError('Original Planetary Archives caption differs')
        elements.append(prior.glyph(image, vision, field, region, resign.WHITE, actual))
    close = report_control(image, vision, 'close', (758, 643, 895, 678), (784, 652, 866, 666),
                           {(32, 8, 6), (136, 12, 12)})
    elements.extend(close)
    return elements, close[0]


def highest_score_report(image, vision):
    elements = [prior.glyph(image, vision, 'title', (431, 92, 607, 118), high.GOLD, 'HIGHEST SCORE')]
    for key, name, left, right in (('ranks', 'TOP 5 SCORES', 144, 415), ('world-map', 'WORLD MAP', 418, 665),
                                    ('analysis', 'SCORE ANALYSIS', 667, 885)):
        search = (left, 316, right, 349)
        recorded = high.ink(image, vision.vision, search, high.GOLD, name)
        elements.append(paint.element(key, 'text', recorded['label'], recorded['bounds'], 'glyph-pixels'))
    for group, centers, top, bottom, radius in (('category', high.CATEGORY_CENTERS, 124, 196, 44),
                                               ('faction', high.FACTION_CENTERS, 225, 307, 46)):
        for item in high.icon_row(image, centers, top, bottom, radius):
            elements.append(paint.element(f'{group}-icon-{item["index"]}', 'graphic', f'{group.capitalize()} icon',
                                          item['paint_bounds'], 'measured-color-pixels'))
    for index, (top, bottom) in enumerate(((349, 409), (412, 471), (475, 534), (538, 598), (601, 662)), 1):
        elements.append(paint.element(f'rank-{index}', 'panel', f'Rank {index}',
                                      paint.bounds(image, (145, top - 1, 414, bottom + 1), {high.ORANGE}), 'painted-frame'))
    for key, name, region in (('leader', 'LADY DEIRDRE', (172, 351, 385, 368)), ('faction', 'GAIANS', (172, 368, 385, 385))):
        elements.append(prior.glyph(image, vision, key, region, resign.WHITE, name))
    region = (170, 386, 385, 404)
    rank = paint.text(image, region, resign.WHITE, vision.vision).replace('¥', 'Y')
    if '2600' not in rank or '%' not in rank:
        raise VisionError('Original Highest Score shows no retirement-year rank')
    elements.append(paint.element('rank-date-and-rating', 'text', rank, paint.bounds(image, region, {resign.WHITE}), 'glyph-pixels'))
    close = report_control(image, vision, 'close', (667, 632, 885, 665), (731, 638, 815, 655), {(32, 8, 6), (136, 12, 12)})
    elements.extend(close)
    return elements, None


def score_sequence(driver, vision, folder):
    observed_terminal = vision.trace[-1]
    elements = observed_terminal['locations']['elements']
    ok, = (element for element in elements if element['id'] == 'ok')
    left, top, right, bottom = ok['bounds']
    input_point = {'control': 'ok', 'click_viewport_point': [(left + right) // 2, (top + bottom) // 2]}
    prior.click(driver, elements, 'ok')
    terminal = read_json(folder / 'mandatory-retirement.private.json')['state']
    for identity, measure in (('score', score_report), ('archives', archives_report), ('highest-score', highest_score_report)):
        path = folder / f'{identity}.png'
        deadline, latest = time.monotonic() + 40, None
        while time.monotonic() < deadline:
            driver.snapshot(path)
            image = prior.screenshot(path, vision)
            try:
                paint_record, control = measure(image, vision)
            except VisionError as fault:
                latest = fault
                time.sleep(.25)
                continue
            state = vision.record(driver, original.native(driver), identity, {'elements': paint_record}, control)
            if state['native'] != terminal['native']:
                raise ProtocolError('Original campaign world differs through the measured score presentation')
            if control is not None:
                prior.click(driver, paint_record, control['id'])
            break
        else:
            raise ProtocolError(f'Original terminal score presentation did not settle at {identity}: {latest}')
    return input_point


def capture(args, fixture, folder):
    save, session, references, modals = load_inputs(args.inputs, fixture)
    with ExitStack() as cleanup:
        menu, vision = original.base.FactionVision(), RetirementVision(folder, fixture)
        cleanup.callback(menu.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[key] != session[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original mandatory retirement runtime differs from its source')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original private save directory already has an unrelated save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != fixture['campaign']['map_sha256']:
            raise ProtocolError('Original mandatory retirement replay map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, menu, vision, folder, fixture['campaign']['seed'])
        raw, loaded = chain.load(driver, vision, folder, save, fixture)
        controller = campaign.Campaign(driver, vision, folder, saves)
        comparisons = {}
        for index, year in enumerate(fixture['years']):
            if index:
                vision.pending_toward = year
                raw, _ = prior.advance(driver, vision, folder, controller, year)
                vision.pending_toward = None
            hud = prior.map_hud(controller.screen(f'my{year}-map'), vision, year)
            state = vision.record(driver, raw, f'MY{year}', hud)
            comparison = shared.comparison(shared.comparable_world(references[year]), shared.comparable_world(state))
            if index == 0 and not all(comparison['native_exact'].values()):
                raise ProtocolError('Original loaded native campaign differs from its sealed source')
            comparisons[year] = {'comparison': comparison,
                                 'changed_tiles': shared.changed_tiles(references[year]['world_tiles'], state['world_tiles'])}
        vision.pending_toward = 2600
        try:
            prior.advance(driver, vision, folder, controller, 2600)
        except TerminalReached:
            ending_input = score_sequence(driver, vision, folder)
        else:
            raise ProtocolError('Original reached MY2600 without the mandatory retirement modal')
        campaign.write_json(folder / 'comparison.private.json', {'years': comparisons, 'primary_modals': modals})
        for path in (copied, save):
            prior.private_source(path, fixture['save']['sha256'])
        output = {'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'], 'load': loaded,
                  'terminal_acknowledgment': ending_input, 'trace': vision.trace}
        metadata = dict(driver.metadata, ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(contract.CASES)) or args.inputs.stat().st_mode & 0o077:
        raise ProtocolError('Original mandatory retirement replay requires declared owner-only inputs')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original mandatory retirement replay')
    case, = request['cases']
    digest = adapter_sha256()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original replay artifacts must be owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original mandatory retirement replay: {folder}', file=sys.stderr, flush=True)
    metadata, full = capture(args, case['input'], folder)
    if adapter_sha256() != digest:
        raise ProtocolError('Original mandatory retirement replay source changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    uninterrupted_source=case['input']['campaign'])
    campaign.write_json(folder / 'full-retirement-trace.private.json', full)
    output = contract.validate(contract.public_scope(full), case['input'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    write_response(metadata, [{'id': case['id'], 'output': output, 'status': 'ok'}])


if __name__ == '__main__':
    main()
