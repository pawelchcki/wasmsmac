#!/usr/bin/env python3
"""Observe the original AI Believer eradication after a fresh MY2541 Load."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import tempfile

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from compare import read_json
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import ai_believer_elimination_replay_contract as contract
from state_trace import ai_project_chain_replay_original as chain, original_campaign_research as research
from ui.vision import VisionError


original, prior, campaign, paint, shared = chain.original, chain.prior, chain.campaign, chain.paint, chain.shared



def adapter_sha256():
    value = sha256(chain.adapter_sha256().encode())
    for path in (SOURCE, Path(contract.__file__), contract.CASES, Path(research.__file__)):
        value.update(path.read_bytes())
    return value.hexdigest()


def load_inputs(folder, fixture):
    save, source = fixture['save'], fixture['campaign']
    private = prior.private_source
    path = private(folder / save['name'], save['sha256'])
    receipt = read_json(private(folder / 'save-440.private.json', save['receipt_sha256']))
    session = read_json(private(folder / 'session.private.json', source['session_sha256']))
    if (path.stat().st_size != save['byte_count'] or Path(receipt['path']).name != path.name or
            any(receipt[key] != save[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            receipt['year'] != fixture['years'][0] or
            any(session[key] != source[key] for key in ('source_sha256', 'map_sha256', 'seed', 'viewport')) or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__))):
        raise ProtocolError('Original Believer elimination replay source differs from its sealed receipt')
    worlds = {year: read_json(private(folder / f'my{year}.private.json', fixture['primary_world_sha256'][str(year)]))['state']
              for year in fixture['years']}
    modals = {name: read_json(private(folder / name, digest))
              for name, digest in fixture['primary_modal_receipts'].items()}
    return path, session, worlds, modals


def two_card_picker(image, vision):
    work = research.work
    caption = prior.glyph(image, vision, 'caption', (391, 119, 633, 136), work.CARD_BLUE, 'SELECT RESEARCH GOAL')
    pixels = image.load()
    strokes = []
    for y in range(caption['bounds'][3] + 1, 660):
        edges = list(work.NESTED.runs(range(34, 990), lambda x: pixels[x, y] in work.NESTED.FRAME, (300, 370)))
        if len(edges) == 2:
            strokes.append((y, edges))
    if len(strokes) != 2 or strokes[0][1] != strokes[1][1]:
        raise VisionError('Original two-card research chooser has no matching painted card borders')
    (top, cards), (bottom, _) = strokes
    elements = [caption]
    for index, (left, right) in enumerate(cards):
        area = (left + 5, top + 5, right - 4, top + 33)
        card = f'card-{index}'
        title = paint.text(image, area, work.TEAL, vision.vision)
        elements.extend((paint.element(card, 'option', title, [left, top, right, bottom + 1], 'painted-frame'),
                         prior.glyph(image, vision, f'{card}-label', area, work.TEAL, title, card)))
    return elements


class EliminationVision(campaign.CampaignVision):
    def __init__(self, path, fixture):
        super().__init__()
        self.path, self.fixture = path, fixture
        self.pending_toward = None
        self.trace = []

    def record(self, driver, raw, identity, locations, input_control=None):
        controller = campaign.Campaign(driver, self, self.path, self.path)
        state = controller.world(raw)
        if controller.raw() != raw:
            raise ProtocolError('Original world changed while sampled')
        year = 2100 + raw['turn']
        focus = contract.native_focus(state, year, self.fixture)
        with closing(original.NativeMemory(driver)) as memory:
            base_record = memory.address(0x0097D040) + 308 * focus['city']['native_slot']
            focus['city']['name'] = memory.text(base_record + 19)
        point = {'id': identity, 'pending_toward': self.pending_toward, **focus, 'locations': locations}
        if input_control:
            left, top, right, bottom = input_control['bounds']
            point['acknowledgment'] = {'control': input_control['id'], 'click_viewport_point': [(left + right) // 2, (top + bottom) // 2]}
        campaign.write_json(self.path / f'{identity}.private.json', {'state': state, 'observation': point})
        self.trace.append(point)
        return state

    def elimination_notice(self, driver, image):
        rgb = image.convert('RGB')
        title = (420, 259, 610, 283)
        first_line, second_line = (384, 291, 843, 311), (384, 311, 843, 332)
        try:
            self.require_text(rgb, title, 'SECURITY CHIEF')
            header = paint.text(rgb, first_line, paint.BLUE, self.vision)
            if 'THE SPARTANS HAVE ERADICATED THE BELIEVERS!' not in header:
                raise VisionError('Original Security Chief notice addresses another event')
        except VisionError:
            return False
        elements = [prior.glyph(rgb, self, 'caption', title, paint.BLUE, 'SECURITY CHIEF'),
                    prior.glyph(rgb, self, 'message', first_line, paint.BLUE, header),
                    prior.glyph(rgb, self, 'message-continuation', second_line, paint.BLUE,
                                'BEEN CAPTURED AND INTERROGATED.'),
                    paint.element('ok', 'button', 'OK', paint.bounds(rgb, (181, 419, 841, 448),
                                                                   paint.spatial.CONTROL_FILL), 'painted-control'),
                    prior.glyph(rgb, self, 'ok-label', (493, 426, 530, 439), paint.BLACK, 'OK')]
        identity = 'believers-eliminated'
        rgb.save(self.path / f'{identity}.png')
        self.record(driver, original.native(driver), identity, {'elements': elements}, elements[-2])
        prior.click(driver, elements, 'ok')
        return True


    def research_prompt(self, driver, image, kind):
        if kind == 'original human research breakthrough':
            observed = research.breakthrough(image, self.vision)
            if observed['title']['painted_label'] != 'ADAPTIVE DOCTRINE':
                raise ProtocolError('Original replay encountered a different Gaian breakthrough')
            elements = [paint.element(key, 'text', observed[key]['painted_label'], observed[key]['bounds'], 'glyph-pixels')
                        for key in ('headline', 'title')]
            control = paint.element('ok', 'button', 'OK', observed['ok']['control_bounds'], 'painted-control')
            elements.extend((control, paint.element('ok-label', 'text', 'OK', observed['ok']['bounds'], 'glyph-pixels')))
            identity = 'research-breakthrough'
        elif kind == 'original directed research chooser':
            elements = two_card_picker(image, self)
            choices = [item for item in elements if item['role'] == 'option' and item['label'] == self.fixture['research_choice']]
            if len(choices) != 1:
                raise ProtocolError('Original replay does not offer the sealed user research selection')
            control, = choices
            identity = 'research-choice'
        else:
            raise ProtocolError(f'Original replay requires an undeclared decision: {kind}')
        image.save(self.path / f'{identity}.png')
        self.record(driver, original.native(driver), identity, {'elements': elements}, control)
        prior.click(driver, elements, control['id'])
        return True

    def close_known_prompt(self, driver, image):
        rgb = image.convert('RGB')
        if self.elimination_notice(driver, rgb):
            return True
        try:
            picker = paint.text(rgb, (391, 119, 633, 136), research.work.CARD_BLUE, self.vision)
        except VisionError:
            picker = None
        if picker == 'SELECT RESEARCH GOAL':
            return self.research_prompt(driver, rgb, 'original directed research chooser')
        try:
            return super().close_known_prompt(driver, rgb)
        except campaign.DecisionRequired as status:
            return self.research_prompt(driver, rgb, str(status))


def capture(args, fixture, folder):
    save, session, references, modals = load_inputs(args.inputs, fixture)
    with ExitStack() as cleanup:
        menu, vision = original.base.FactionVision(), EliminationVision(folder, fixture)
        cleanup.callback(menu.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[key] != session[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original Believer elimination runtime differs from its source')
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
            raise ProtocolError('Original Believer elimination replay map differs from its source')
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
        campaign.write_json(folder / 'comparison.private.json', {'years': comparisons, 'primary_modals': modals})
        for path in (copied, save):
            prior.private_source(path, fixture['save']['sha256'])
        output = {'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'], 'load': loaded, 'trace': vision.trace}
        metadata = dict(driver.metadata, ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256)
        return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(contract.CASES)) or args.inputs.stat().st_mode & 0o077:
        raise ProtocolError('Original Believer elimination replay requires declared owner-only inputs')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original Believer elimination replay')
    case, = request['cases']
    digest = adapter_sha256()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original replay artifacts must be owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original Believer elimination replay: {folder}', file=sys.stderr, flush=True)
    metadata, full = capture(args, case['input'], folder)
    if adapter_sha256() != digest:
        raise ProtocolError('Original Believer elimination replay source changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    uninterrupted_source=case['input']['campaign'])
    campaign.write_json(folder / 'full-elimination-trace.private.json', full)
    output = contract.validate(full, case['input'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    write_response(metadata, [{'id': case['id'], 'output': output, 'status': 'ok'}])


if __name__ == '__main__':
    main()
