#!/usr/bin/env python3
"""Replay the sealed MY2451 original save through ordinary late campaign turns."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import tempfile

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from compare import read_json
from protocol import ProtocolError, fingerprint, load_request, probe_request, write_response
from state_trace import ai_believer_reload_original as prior
from state_trace import ai_late_campaign_replay_contract as contract, original_campaign_research as research
from ui.vision import VisionError


original, paint, campaign, shared = prior.original, prior.paint, prior.campaign, prior.contract


def source_hash():
    digest = sha256(prior.adapter_sha256().encode())
    for path in (SOURCE, Path(contract.__file__), contract.CASES, Path(research.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def inputs(folder, fixture):
    save = fixture['save']
    private = prior.private_source
    receipt = read_json(private(folder / 'save-350.private.json', save['receipt_sha256']))
    session = read_json(private(folder / 'session.private.json', fixture['campaign']['session_sha256']))
    source = private(folder / save['name'], save['sha256'])
    if (source.stat().st_size != save['byte_count'] or
            tuple(receipt[key] for key in ('native_turn', 'sha256', 'byte_count')) !=
            tuple(save[key] for key in ('native_turn', 'sha256', 'byte_count')) or
            receipt['year'] != 2451 or Path(receipt['path']).name != source.name or
            session['source_sha256'] != campaign.digest(Path(campaign.__file__)) or
            session['source_sha256'] != fixture['campaign']['source_sha256'] or
            session['map_sha256'] != fixture['campaign']['map_sha256']):
        raise ProtocolError('Original late replay could not verify its source history')
    worlds = {year: read_json(private(folder / f'my{year}.private.json', fixture['primary_receipt_sha256'][str(year)]))['state']
              for year in fixture['years']}
    events = {key: contract.watched(shared.comparable_world(read_json(private(folder / row['receipt'], row['sha256']))))
              for key, row in fixture['primary_events'].items()}
    return source, receipt, session, worlds, events


def load(driver, vision, artifacts, source, fixture):
    backdrop = artifacts / 'fresh-original-map.png'
    fresh = original.stable(driver, vision, backdrop, 45, 1)
    fresh_image = prior.screenshot(backdrop, vision)
    original.base.raw_key(driver, 'ctrl+l')
    selector = artifacts / 'load-selector.png'
    prior.persistence.wait_text(driver, vision, selector, prior.persistence.TITLE_BOX, 'LOAD')
    driver.click(425, 240)
    driver.snapshot(selector)
    image = prior.screenshot(selector, vision)
    filename = source.name
    if (image.getpixel((650, 236)) not in paint.SELECTED_FILL or
            paint.text(image, (383, 232, 444, 245), paint.NAVY, vision.vision, compact=True) != source.stem):
        raise VisionError('Original selector does not visibly select TRACE350.SAV')
    shell = paint.shell(image, fresh_image, (327, 131, 703, 565))
    options = [paint.element('selector', 'dialog', 'Load', shell, 'painted-composite-difference'),
               prior.glyph(image, vision, 'selector-title', (478, 162, 545, 178), paint.TEAL, 'LOAD'),
               paint.element('file-row', 'option', filename, paint.bounds(image, (357, 228, 666, 248), paint.SELECTED_FILL),
                             'painted-highlight', 'selector', selected=True),
               paint.element('filename', 'text', filename, paint.bounds(image, (382, 231, 485, 245), {paint.NAVY}),
                             'glyph-pixels', 'file-row')]
    options.extend(paint.buttons(image, vision.vision, False))
    prior.click(driver, options, 'ok')
    frame = artifacts / 'load-summary.png'
    prior.persistence.wait_text(driver, vision, frame, (375, 260, 655, 282), 'DIFFICULTY LEVEL: CITIZEN')
    summary = paint.locate(prior.screenshot(frame, vision), fresh_image, 'load-summary', vision.vision)['elements']
    if next(row['label'] for row in summary if row['id'] == 'mission-year') != 'MISSION YEAR 2451':
        raise ProtocolError('Original summary does not match the late save date')
    prior.click(driver, summary, 'ok')
    live = original.stable(driver, vision, artifacts / 'reloaded-map.png', 45, fixture['save']['native_turn'])
    return live, {'fresh_native_turn': fresh['turn'], 'requested_year': 2451,
                  'selector': {'id': 'load-selected', 'locations': {'elements': options}},
                  'summary': {'id': 'load-summary', 'locations': {'elements': summary}}}


class LateVision(campaign.CampaignVision):
    def __init__(self, path, goal):
        super().__init__()
        self.path, self.goal = path, goal
        self.events = []
        self.pending_toward = None

    def record(self, driver, image, identity, elements, selected):
        raw = original.native(driver)
        world = campaign.Campaign(driver, self, self.path, self.path).world(raw)
        if original.native(driver) != raw:
            raise ProtocolError('Original modal changed while the paused world was observed')
        stem = f'modal-{raw["turn"] + 2100}-{len(self.events)}-{identity}'
        image.save(self.path / f'{stem}.png')
        campaign.write_json(self.path / f'{stem}.private.json', world)
        native = shared.comparable_world(world)
        self.events.append({'id': identity, 'pending_toward': self.pending_toward,
                            'replay': native, 'replay_focus': contract.watched(native),
                            'locations': {'elements': elements}, 'input': selected})

    def notice(self, driver, image):
        for identity, heading, body, line in (
                ('weather-paradigm', 'NETFLASH!', 'THE WEATHER PARADIGM', (384, 311, 843, 331)),
                ('university-elimination', 'SECURITY CHIEF', 'THE SPARTANS HAVE ERADICATED THE UNIVERSITY', (384, 291, 843, 311))):
            try:
                self.require_text(image, (420, 259, 610, 282), heading)
                if body not in paint.text(image, line, paint.BLUE, self.vision):
                    continue
            except VisionError:
                continue
            parts = [prior.glyph(image, self, 'caption', (420, 259, 610, 282), paint.BLUE, heading)]
            for i, area in enumerate(((384, 291, 843, 311), (384, 311, 843, 331)), 1):
                parts.append(prior.glyph(image, self, f'message-{i}', area, paint.BLUE, paint.text(image, area, paint.BLUE, self.vision)))
            ok = paint.bounds(image, (181, 419, 841, 446), paint.spatial.CONTROL_FILL)
            parts.extend((paint.element('ok', 'button', 'OK', ok, 'painted-control'),
                          prior.glyph(image, self, 'ok-label', (493, 423, 530, 440), paint.BLACK, 'OK')))
            self.record(driver, image, identity, parts, 'OK')
            prior.click(driver, parts, 'ok')
            return True
        return False

    def close_known_prompt(self, driver, image):
        rgb = image.convert('RGB')
        if self.notice(driver, rgb):
            return True
        try:
            self.require_text(rgb, (375, 124, 650, 157), 'SELECT RESEARCH GOAL')
        except VisionError:
            pass
        else:
            elements = []
            for i, left in enumerate((30, 352, 674)):
                area = (left + 36, 166, left + 282, 190)
                label = paint.text(rgb, area, (60, 148, 124), self.vision)
                elements.append(prior.glyph(rgb, self, f'research-option-{i}', area, (60, 148, 124), label))
            choices = [i for i, item in enumerate(elements) if item['label'] == self.goal]
            if len(choices) != 1:
                raise campaign.DecisionRequired('original replay requires an unavailable matching research choice')
            self.record(driver, rgb, 'research-goal', elements, self.goal)
            driver.click(188 + 320 * choices[0], 350)
            return True
        try:
            return super().close_known_prompt(driver, rgb)
        except campaign.DecisionRequired as status:
            if str(status) != 'original human research breakthrough':
                raise
            screen = research.breakthrough(rgb, self.vision)
            elements = [paint.element(key, 'text', screen[key]['painted_label'], screen[key]['bounds'], 'glyph-pixels')
                        for key in ('headline', 'title')]
            elements.append(paint.element('ok', 'button', 'OK', screen['ok']['control_bounds'], 'painted-control'))
            self.record(driver, rgb, 'research-breakthrough', elements, 'OK')
            prior.click(driver, elements, 'ok')
            return True


def capture(args, fixture, artifacts):
    save, receipt, session, references, events = inputs(args.inputs, fixture)
    with ExitStack() as cleanup:
        observer, vision = original.base.FactionVision(), LateVision(artifacts, fixture['research_goal'])
        cleanup.callback(observer.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, artifacts)
        cleanup.callback(driver.close)
        if any(driver.metadata[key] != session[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original late replay runtime differs from its source')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Unexpected original save already exists in the fresh copy')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != fixture['campaign']['map_sha256']:
            raise ProtocolError('Original replay map differs from its source campaign')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, observer, vision, artifacts, fixture['campaign']['seed'])
        raw, loaded = load(driver, vision, artifacts, save, fixture)
        controller, points = campaign.Campaign(driver, vision, artifacts, saves), []
        for index, year in enumerate(fixture['years']):
            if index:
                vision.pending_toward = year
                raw, _ = prior.advance(driver, vision, artifacts, controller, year)
            replay = controller.world(raw)
            if controller.raw() != raw:
                raise ProtocolError('Original world changed before the late campaign checkpoint settled')
            painted = prior.map_hud(controller.screen(f'my{year}-map'), vision, year)
            campaign.write_json(artifacts / f'my{year}.private.json', {'state': replay, 'hud': painted})
            native = shared.comparable_world(replay)
            source = shared.comparable_world(references[year])
            points.append({'id': f'MY{year}', 'year': year, 'replay': native, 'replay_focus': contract.watched(native),
                           'uninterrupted_sha256': fingerprint(references[year]), 'uninterrupted_focus': contract.watched(source),
                           'comparison': shared.comparison(source, native),
                           'changed_tiles': shared.changed_tiles(references[year]['world_tiles'], replay['world_tiles']), 'hud': painted})
            campaign.write_json(artifacts / 'progress.private.json', {'trace': points, 'events': vision.events})
        for path in (copied, save):
            prior.private_source(path, fixture['save']['sha256'])
        output = {'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'], 'load': loaded,
                  'original_save': {'filename': save.name, 'controls': receipt['viewport_controls'],
                                    'filename_field_bounds': receipt['filename_field_bounds']},
                  'primary_event_context': events, 'trace': points, 'events': vision.events}
        return dict(driver.metadata, ocr_version=vision.vision.version, ocr_model_sha256=vision.vision.model_sha256), contract.validate_full(output, fixture)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(contract.CASES)) or args.inputs.stat().st_mode & 0o077:
        raise ProtocolError('Expected declared original late campaign replay and owner-only inputs')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original late campaign replay')
    case, = request['cases']
    digest = source_hash()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    fixture = case['input']
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original late campaign replay: {folder}', file=sys.stderr, flush=True)
    metadata, full = capture(args, fixture, folder)
    if source_hash() != digest:
        raise ProtocolError('Original late campaign replay source changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=fixture['save'],
                    uninterrupted_source=fixture['campaign'])
    campaign.write_json(folder / 'full-replay.private.json', {'reference': metadata, 'output': full})
    output = contract.validate(contract.repeat_projection(full), fixture)
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    write_response(metadata, [{'id': case['id'], 'output': output, 'status': 'ok'}])


if __name__ == '__main__':
    main()
