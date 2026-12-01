#!/usr/bin/env python3
"""Observe the original late Council, Spartan transfer and warning after a fresh MY2571 Load."""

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
from state_trace import ai_late_governor_warning_replay_contract as contract
from state_trace import ai_project_chain_replay_original as chain, original_campaign_research as research
from ui import planetary_governor_vote_original as vote
from ui.vision import VisionError


original, prior, campaign, paint, shared = chain.original, chain.prior, chain.campaign, chain.paint, chain.shared

NOTICES = (
    ('yang-council-convened', 'PROTOCOL DIRECTOR', 'CHAIRMAN YANG CONVENES THE PLANETARY COUNCIL',
     ((384, 289, 843, 311), (384, 329, 843, 352), (384, 369, 843, 392)), 419),
    ('spartans-eliminated', 'SECURITY CHIEF', 'THE HIVE HAS ERADICATED THE SPARTANS!',
     ((384, 289, 843, 311), (384, 311, 843, 332)), 419),
    ('garden-nutrients-expired', 'CHIEF PLANETOLOGIST', 'NUTRIENTS RESOURCE PETERS OUT NEAR GARDEN OF PARADISE',
     ((384, 289, 843, 311),), 419),
    ('virtual-world-authorized', 'NETFLASH!', 'CHAIRMAN YANG OF THE HIVE HAS AUTHORIZED A SECRET PROJECT',
     ((384, 289, 843, 311), (384, 311, 843, 332)), 419),
    ('retirement-warning', 'END OF GAME', 'MANDATORY RETIREMENT YEAR',
     ((372, 310, 650, 329), (365, 350, 659, 370)), 399),
)
COUNCIL_COLORS = {'yang': (0, 97, 235), 'lal': (164, 176, 232)}



def adapter_sha256():
    value = sha256(chain.adapter_sha256().encode())
    for path in (SOURCE, Path(contract.__file__), contract.CASES, Path(research.__file__),
                 Path(vote.__file__), Path(vote.council.__file__)):
        value.update(path.read_bytes())
    return value.hexdigest()


def load_inputs(folder, fixture):
    save, source = fixture['save'], fixture['campaign']
    private = prior.private_source
    path = private(folder / save['name'], save['sha256'])
    receipt = read_json(private(folder / 'save-470.private.json', save['receipt_sha256']))
    session = read_json(private(folder / 'session.private.json', source['session_sha256']))
    if (path.stat().st_size != save['byte_count'] or Path(receipt['path']).name != path.name or
            any(receipt[key] != save[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            receipt['year'] != fixture['years'][0] or
            any(session[key] != source[key] for key in ('source_sha256', 'map_sha256', 'seed', 'viewport')) or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__))):
        raise ProtocolError('Original late Council and warning replay source differs from its sealed receipt')
    worlds = {year: read_json(private(folder / f'my{year}.private.json', fixture['primary_world_sha256'][str(year)]))['state']
              for year in fixture['years']}
    modals = {name: read_json(private(folder / name, digest))
              for name, digest in fixture['primary_modal_receipts'].items()}
    return path, session, worlds, modals


class LateVision(campaign.CampaignVision):
    def __init__(self, path, fixture):
        super().__init__()
        self.path, self.fixture = path, fixture
        self.pending_toward = None
        self.trace = []

    def record(self, driver, raw, identity, locations, input_control=None, council_data=None):
        controller = campaign.Campaign(driver, self, self.path, self.path)
        state = controller.world(raw)
        if controller.raw() != raw:
            raise ProtocolError('Original world changed while sampled')
        year = 2100 + raw['turn']
        focus = contract.native_focus(state, year, self.fixture)
        with closing(original.NativeMemory(driver)) as memory:
            focus['governor'] = memory.image_word(vote.council.GOVERNOR, signed=True)
            for city in (focus['city'],):
                base_record = memory.address(0x0097D040) + 308 * city['native_slot']
                city['name'] = memory.text(base_record + 19)
        point = {'id': identity, 'pending_toward': self.pending_toward, **focus, 'locations': locations}
        if council_data is not None:
            point['council'] = council_data
        if input_control:
            left, top, right, bottom = input_control['bounds']
            point['acknowledgment'] = {'control': input_control['id'], 'click_viewport_point': [(left + right) // 2, (top + bottom) // 2]}
        campaign.write_json(self.path / f'{identity}.private.json', {'state': state, 'observation': point})
        self.trace.append(point)
        return state

    def notice(self, driver, image, identity, elements, control, council=None):
        image.save(self.path / f'{identity}.png')
        self.record(driver, original.native(driver), identity, {'elements': elements}, control, council)
        prior.click(driver, elements, control['id'])
        return True

    def simple_notice(self, driver, image):
        heading = (420, 259, 610, 283)
        for identity, caption, expected, message, button in NOTICES:
            try:
                self.require_text(image, heading, caption)
                if expected not in paint.text(image, message[0], paint.BLUE, self.vision):
                    continue
            except VisionError:
                continue
            elements = [prior.glyph(image, self, 'caption', heading, paint.BLUE, caption)]
            for number, line in enumerate(message, 1):
                label = paint.text(image, line, paint.BLUE, self.vision)
                if number == 1 and identity in ('yang-council-convened', 'retirement-warning'):
                    elements.append(paint.element(f'message-{number}', 'text', expected,
                                                  paint.bounds(image, line, {paint.BLUE}), 'glyph-pixels'))
                else:
                    elements.append(prior.glyph(image, self, f'message-{number}', line, paint.BLUE, label))
            control = paint.element('ok', 'button', 'OK', paint.bounds(image, (179, button, 843, button + 29),
                                                                       paint.spatial.CONTROL_FILL), 'painted-control')
            if identity == 'retirement-warning' and elements[-1]['label'] != 'GAME WILL END IN M.Y. 2600':
                raise VisionError('Original retirement warning does not name its observed year')
            elements.extend((control, prior.glyph(image, self, 'ok-label', (493, button + 7, 530, button + 20), paint.BLACK, 'OK')))
            return self.notice(driver, image, identity, elements, control)
        return False

    def research_prompt(self, driver, image, kind):
        if kind == 'original human research breakthrough':
            observed = research.breakthrough(image, self.vision)
            if observed['title']['painted_label'] != 'DOCTRINE: INITIATIVE':
                raise ProtocolError('Original replay encountered a different Gaian breakthrough')
            elements = [paint.element(key, 'text', observed[key]['painted_label'], observed[key]['bounds'], 'glyph-pixels')
                        for key in ('headline', 'title')]
            control = paint.element('ok', 'button', 'OK', observed['ok']['control_bounds'], 'painted-control')
            elements.extend((control, paint.element('ok-label', 'text', 'OK', observed['ok']['bounds'], 'glyph-pixels')))
            identity = 'research-breakthrough'
        elif kind == 'original directed research chooser':
            observed = research.chooser(image, self.vision)
            elements = [paint.element('caption', 'text', 'SELECT RESEARCH GOAL', observed['caption']['bounds'], 'glyph-pixels')]
            for card in observed['cards']:
                identity = f"card-{card['row']}-{card['column']}"
                title = card['title']['painted_label']
                elements.extend((paint.element(identity, 'option', title, card['card_bounds'], 'painted-frame'),
                                 paint.element(f'{identity}-label', 'text', title, card['title']['bounds'], 'glyph-pixels', identity)))
            choices = [item for item in elements if item['role'] == 'option' and item['label'] == self.fixture['research_choice']]
            if len(choices) != 1:
                raise ProtocolError('Original replay does not offer the sealed user research selection')
            control, = choices
            identity = 'research-choice'
        else:
            raise ProtocolError(f'Original replay requires an undeclared decision: {kind}')
        return self.notice(driver, image, identity, elements, control)

    def council_picker(self, driver, image):
        title = (411, 259, 614, 283)
        try:
            caption = prior.glyph(image, self, 'caption', title, paint.BLUE, 'ELIGIBLE CANDIDATES')
        except VisionError:
            return False
        elements = [caption]
        for index, name in enumerate(('ABSTAIN', 'YANG', 'LAL')):
            y = 410 + 22 * index
            identity = name.lower()
            bounds = paint.bounds(image, (180, y - 1, 841, y + 21), paint.spatial.CONTROL_FILL)
            elements.append(paint.element(identity, 'option', name, bounds, 'painted-control',
                                          selected=image.getpixel((785, y + 10)) in vote.DIP.SELECTION_FACE))
            elements.append(prior.glyph(image, self, identity + '-label', (185, y + 2, 276, y + 19), paint.BLACK, name))
        for identity, area, glyphs in (('ok', (181, 487, 510, 512), (313, 492, 379, 508)),
                                        ('cancel', (512, 487, 841, 512), (639, 492, 706, 508))):
            elements.append(paint.element(identity, 'button', identity.upper(),
                                          paint.bounds(image, area, paint.spatial.CONTROL_FILL), 'painted-control'))
            elements.append(prior.glyph(image, self, identity + '-label', glyphs, paint.BLACK, identity.upper()))
        selected = [item for item in elements if item.get('selected')]
        if len(selected) != 1:
            raise VisionError('Original Council candidate focus is not unique')
        option, = [item for item in elements if item['role'] == 'option' and item['label'] == self.fixture['council_choice']]
        active = option is selected[0]
        control = next(item for item in elements if item['id'] == 'ok') if active else option
        root, session = vote.council_state(driver)
        return self.notice(driver, image, 'submit-lal' if active else 'select-lal', elements, control,
                           {'window': root, 'session': session})

    def council_board(self, driver, image):
        try:
            proposal = prior.glyph(image, self, 'proposal', (392, 597, 635, 625), (71, 144, 161), 'ELECT PLANETARY GOVERNOR')
            label = paint.text(image, (484, 660, 539, 674), paint.BLACK, self.vision)
        except VisionError:
            return False
        if label not in ('VOTE', 'OK'):
            return False
        root, session = vote.council_state(driver)
        elements = [proposal, prior.glyph(image, self, 'proposal-heading', (400, 576, 630, 601), (71, 144, 161), 'PROPOSAL')]
        totals = {}
        for name, owner in (('yang', 2), ('lal', 7)):
            count = sum(weight for cast, weight in zip(session['faction_votes'], session['vote_weights'], strict=True) if cast == owner)
            totals[name] = count
            elements.append(prior.glyph(image, self, f'{name}-tally', (260, 620, 760, 655), COUNCIL_COLORS[name],
                                        f'{name.upper()}: {count}'))
        if label == 'OK':
            winner = {2: 'yang', 7: 'lal'}[session['governor']]
            elements.append(prior.glyph(image, self, 'winner', (370, 515, 660, 540), COUNCIL_COLORS[winner],
                                        f'{winner.upper()} ELECTED'))
        control = paint.element(label.lower(), 'button', label,
                                paint.bounds(image, (267, 654, 758, 680), paint.spatial.CONTROL_FILL), 'painted-control')
        elements.extend((control, prior.glyph(image, self, label.lower() + '-label', (484, 659, 539, 674), paint.BLACK, label)))
        identity = 'council-result' if label == 'OK' else 'council-ballot'
        return self.notice(driver, image, identity, elements, control, {'window': root, 'session': session, 'totals': totals})

    def close_known_prompt(self, driver, image):
        rgb = image.convert('RGB')
        if self.simple_notice(driver, rgb) or self.council_picker(driver, rgb) or self.council_board(driver, rgb):
            return True
        try:
            picker = paint.text(rgb, (390, 181, 639, 199), research.work.CARD_BLUE, self.vision)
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
        menu, vision = original.base.FactionVision(), LateVision(folder, fixture)
        cleanup.callback(menu.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[key] != session[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original late Council and warning runtime differs from its source')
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
            raise ProtocolError('Original late Council and warning replay map differs from its source')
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
        raise ProtocolError('Original late Council and warning replay requires declared owner-only inputs')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original late Council and warning replay')
    case, = request['cases']
    digest = adapter_sha256()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original replay artifacts must be owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original late Council and warning replay: {folder}', file=sys.stderr, flush=True)
    metadata, full = capture(args, case['input'], folder)
    if adapter_sha256() != digest:
        raise ProtocolError('Original late Council and warning replay source changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    uninterrupted_source=case['input']['campaign'])
    campaign.write_json(folder / 'full-late-council-trace.private.json', full)
    output = contract.validate(full, case['input'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    write_response(metadata, [{'id': case['id'], 'output': output, 'status': 'ok'}])


if __name__ == '__main__':
    main()
