#!/usr/bin/env python3
"""Observe the original Merchant Exchange build and research around the same turn."""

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
from state_trace import ai_merchant_exchange_replay_contract as contract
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
    receipt = read_json(private(folder / 'save-380.private.json', save['receipt_sha256']))
    session = read_json(private(folder / 'session.private.json', source['session_sha256']))
    if (path.stat().st_size != save['byte_count'] or Path(receipt['path']).name != path.name or
            any(receipt[key] != save[key] for key in ('sha256', 'byte_count', 'native_turn')) or
            receipt['year'] != fixture['years'][0] or
            any(session[key] != source[key] for key in ('source_sha256', 'map_sha256', 'seed', 'viewport')) or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__))):
        raise ProtocolError('Original Merchant Exchange replay source differs from the sealed receipt')
    worlds = {year: read_json(private(folder / f'my{year}.private.json', fixture['primary_world_sha256'][str(year)]))['state']
              for year in fixture['years']}
    completion = read_json(private(folder / 'campaign-my2487-lal-merchant-completed.project.private.json',
                                   fixture['primary_completion_sha256']))
    return path, session, worlds, completion


def research_rows(state):
    return [{'owner_slot': player['id'], 'target_id': player['research_target'],
             'accumulated': player['research_accumulated'],
             'observed_owned_tech_ids': [tech for tech in player['owned_tech_ids'] if tech in (22, 39, 79)]}
            for player in state['native']['players']]


class MerchantVision(chain.ProjectVision):
    def record(self, driver, raw, identity, locations):
        state = super().record(driver, raw, identity, locations)
        point = self.trace[-1]
        point['research'] = [row for row in research_rows(state) if row['owner_slot'] in (1, 7)]
        with closing(original.NativeMemory(driver)) as memory:
            name = prior.opening.project_name(memory, point['city']['project'])
            if name != original.token(contract.PROJECTS[point['city']['project']]):
                raise ProtocolError('Original headquarters project name differs')
        return state

    def completion(self, driver, image):
        heading = (420, 204, 610, 228)
        build = (385, 451, 843, 477)
        try:
            self.require_text(image, heading, 'OPERATIONS DIRECTOR')
            result = paint.text(image, build, paint.BLUE, self.vision)
            if 'BUILDS THE MERCHANT EXCHANGE' not in result:
                return False
        except VisionError:
            return False
        elements = [prior.glyph(image, self, 'caption', heading, paint.BLUE, 'OPERATIONS DIRECTOR'),
                    prior.glyph(image, self, 'build-message', build, paint.BLUE, result),
                    paint.element('description', 'text', 'Project description',
                                  paint.bounds(image, (385, 242, 843, 450), {paint.BLUE}), 'glyph-pixels'),
                    paint.element('ok', 'button', 'OK', paint.bounds(image, (181, 485, 841, 514),
                                                                   paint.spatial.CONTROL_FILL), 'painted-control'),
                    prior.glyph(image, self, 'ok-label', (493, 492, 530, 505), paint.BLACK, 'OK')]
        self.notice_record(driver, image, 'merchant-completed', elements)
        prior.click(driver, elements, 'ok')
        return True

    def notice_record(self, driver, image, identity, elements):
        image.save(self.path / f'{identity}.png')
        self.record(driver, original.native(driver), identity, {'elements': elements})

    def close_known_prompt(self, driver, image):
        rgb = image.convert('RGB')
        if self.completion(driver, rgb):
            return True
        try:
            return campaign.CampaignVision.close_known_prompt(self, driver, rgb)
        except campaign.DecisionRequired as status:
            if str(status) == 'original human research breakthrough':
                elements = [prior.glyph(rgb, self, 'headline', (314, 97, 711, 126), research.work.BLUE,
                                        'OUR RESEARCHERS HAVE MADE A BREAKTHROUGH!'),
                            prior.glyph(rgb, self, 'title', (273, 129, 751, 174), (173, 196, 192), 'POLYMORPHIC SOFTWARE'),
                            paint.element('ok', 'button', 'OK', paint.bounds(rgb, (250, 648, 773, 670),
                                                                           paint.spatial.CONTROL_FILL), 'painted-control'),
                            prior.glyph(rgb, self, 'ok-label', (432, 652, 592, 666), paint.BLACK, 'OK')]
                self.notice_record(driver, rgb, 'research-breakthrough', elements)
                prior.click(driver, elements, 'ok')
                return True
            if str(status) != 'original directed research chooser':
                raise
        observed = research.chooser(rgb, self.vision)
        choice = self.fixture['research_choice']
        selected = [card for card in observed['cards'] if card['title']['painted_label'] == choice]
        if len(selected) != 1:
            raise ProtocolError('Original replay does not offer the declared research choice')
        elements = [paint.element('caption', 'text', 'SELECT RESEARCH GOAL', observed['caption']['bounds'], 'glyph-pixels')]
        for card in observed['cards']:
            identity = f"card-{card['row']}-{card['column']}"
            title = card['title']['painted_label']
            elements.append(paint.element(identity, 'option', title, card['card_bounds'], 'painted-frame', chosen=card is selected[0]))
            elements.append(paint.element(f'{identity}-label', 'text', title, card['title']['bounds'], 'glyph-pixels', identity))
        self.notice_record(driver, rgb, 'research-choice', elements)
        x, y, right, bottom = selected[0]['card_bounds']
        driver.click((x + right) // 2, (y + bottom) // 2)
        return True


def capture(args, fixture, folder):
    save, session, references, completion = load_inputs(args.inputs, fixture)
    with ExitStack() as cleanup:
        menu, vision = original.base.FactionVision(), MerchantVision(folder, fixture)
        cleanup.callback(menu.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[key] != session[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original Merchant Exchange runtime differs from its source')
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
        original_map = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(original_map).hexdigest() != fixture['campaign']['map_sha256']:
            raise ProtocolError('Original replay map differs from its source')
        (maps / 'PLANET.MP').write_bytes(original_map)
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
                raise ProtocolError('Original loaded native campaign differs from its source')
            comparisons[year] = {'comparison': comparison,
                                 'changed_tiles': shared.changed_tiles(references[year]['world_tiles'], state['world_tiles'])}
        campaign.write_json(folder / 'comparison.private.json', {'years': comparisons, 'primary_completion': completion})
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
        raise ProtocolError('Original Merchant Exchange replay requires declared owner-only inputs')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original Merchant Exchange replay')
    case, = request['cases']
    digest = adapter_sha256()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original replay artifacts must be owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original Merchant Exchange replay: {folder}', file=sys.stderr, flush=True)
    metadata, full = capture(args, case['input'], folder)
    if adapter_sha256() != digest:
        raise ProtocolError('Original Merchant Exchange replay source changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    uninterrupted_source=case['input']['campaign'])
    campaign.write_json(folder / 'full-project-and-research.private.json', full)
    output = contract.validate(full, case['input'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    write_response(metadata, [{'id': case['id'], 'output': output, 'status': 'ok'}])


if __name__ == '__main__':
    main()
