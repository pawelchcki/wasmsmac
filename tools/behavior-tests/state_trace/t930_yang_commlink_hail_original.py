#!/usr/bin/env python3
"""Measure the genuine TRACE930 Yang Commlink hover and click response."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import tempfile
import time

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, load_request, probe_request, write_response
from state_trace import sunspot_commlink_quit_replay_original as route
from state_trace import t930_yang_commlink_hail_contract as contract
from ui import workshop_tooltips_original as pointer
from ui.vision import VisionError

CASES = contract.CASES
PREFIX = SOURCE.with_name('observations') / 'smacx-gog-2.0-sunspot-commlink-quit-replay.json'
orbital = route.orbital
original, prior, campaign = route.original, route.prior, route.campaign
paint, rover = route.paint, route.rover
HOVER_FACE = {(39, 31, 12), (42, 49, 48)}


def fingerprint():
    result = sha256(route.fingerprint().encode())
    for path in (SOURCE, CASES, Path(contract.__file__), PREFIX, Path(pointer.__file__)):
        result.update(path.read_bytes())
    return result.hexdigest()


def source_inputs(folder, fixture):
    pins = fixture['commlink_prefix']
    if campaign.digest(route.CASES) != pins['case_sha256'] or campaign.digest(PREFIX) != pins['observation_sha256']:
        raise ProtocolError('Original TRACE930 Commlink precursor changed')
    suite, observation = read_json(route.CASES), read_json(PREFIX)
    predecessor, = suite['cases']
    source_fixture = predecessor['input']
    if any(fixture[key] != source_fixture[key] for key in ('save', 'campaign', 'years', 'source_seal', 'uninterrupted_audit')):
        raise ProtocolError('Original TRACE930 hailing fixture differs from its verified prefix')
    baseline = validate_observations(observation, suite)[predecessor['id']]
    save, session, source, _ = route.source_inputs(folder, source_fixture)
    return save, session, source, baseline


def sampled_state(driver):
    native = prior.diplomacy.native_diplomacy(driver)
    visible = route.commlink_registry(driver)[0]['visible']
    return {key: native[key] for key in contract.IDLE} | {'contacts_visible': visible}


class Trace(route.Trace):
    def valid_view(self, driver, key, required=None):
        def measure(image):
            nodes = route.commlink_registry(driver)
            showing = nodes[0]['visible']
            if required != showing:
                raise VisionError('Original Commlink visibility has not settled')
            landmarks, _ = orbital.aero.earth.map_view(image, self, 3031)
            items = [*route.hud_view(image, self), *landmarks]
            details = {'contacts_visible': showing, 'contact_widgets': nodes}
            if showing:
                controls, data = route.contacts_view(image, self, nodes)
                hovered = key in ('yang-hovered', 'hail-result')
                changed = image.getpixel((950, 373)) in HOVER_FACE
                if changed != hovered:
                    raise VisionError('Original Yang contact hover paint has not settled')
                next(item for item in controls if item['id'] == 'yang')['highlighted'] = changed
                if changed:
                    rect = paint.bounds(image, (886, 361, 1024, 383), HOVER_FACE)
                    controls.append(paint.element('yang-row-highlight', 'selection-highlight', 'Yang contact row hover',
                                                  rect, 'painted-highlight', 'contacts', highlighted=True))
                    details['pointer_screen_xy'] = pointer.input_position(driver)
                items.extend(controls)
                details.update(data)
            return items, details
        return self.measured(driver, key, measure)

    def wait_for_response(self, driver):
        target = self.fixture['post_click_minimum_ms']
        start = time.monotonic()
        samples = []
        stable = contract.IDLE | {'contacts_visible': True}
        while True:
            phase = f'hail-poll-{len(samples):02d}'
            driver.snapshot(self.path / f'{phase}.png')
            state = sampled_state(driver)
            elapsed = int((time.monotonic() - start) * 1000)
            samples.append({'elapsed_ms': elapsed, 'controls': state, 'frame': phase + '.png'})
            if state != stable or elapsed >= target:
                break
            time.sleep(.20)
        campaign.write_json(self.path / 'hail-poll.private.json', samples)
        if state != stable:
            controller = campaign.Campaign(driver, self, self.path, self.path)
            campaign.write_json(self.path / 'unexpected-hail.private.json', controller.world(controller.raw()))
            raise ProtocolError('Original Yang click opened a different modal or call; no response was submitted')
        return {'minimum_elapsed_ms': target, 'sampled_diplomacy_controls': [state]}

    def run(self, driver):
        loaded = self.valid_view(driver, 'loaded-map', False)
        xy = self.fixture['contacts_button_xy']
        orbital.pointer(driver, loaded, 'commlink', xy)
        opened = self.valid_view(driver, 'commlink-open', True)
        hail = self.fixture['contact_xy']
        left, top, right, bottom = contract.elements(opened)['yang']['bounds']
        if not (left <= hail[0] < right and top <= hail[1] < bottom):
            raise ProtocolError('Original aim is outside the verified Yang caption')
        pointer.move(driver, hail)
        opened['pointer_motion'] = {'control': 'yang', 'hover_viewport_point': hail}
        focused = self.valid_view(driver, 'yang-hovered', True)
        orbital.pointer(driver, focused, 'yang', hail)
        proof = self.wait_for_response(driver)
        result = self.valid_view(driver, 'hail-result', True)
        orbital.pointer(driver, result, 'commlink', xy)
        self.valid_view(driver, 'returned-map', False)
        return proof


def capture(args, fixture, folder):
    save, session, source, baseline = source_inputs(args.inputs, fixture)
    with ExitStack() as cleanup:
        setup, reader = original.base.FactionVision(), rover.menus.glyphs.IngameMenuVision()
        trace = Trace(folder, fixture, reader)
        for observer in (setup, reader, trace):
            cleanup.callback(observer.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, folder)
        cleanup.callback(driver.close)
        if any(driver.metadata[key] != session[key] for key in ('executable_sha256', 'assets_sha256', 'engine_version')):
            raise ProtocolError('Original TRACE930 runtime differs from its source')
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original TRACE930 private directory already contains a save')
        copied = saves / save.name
        shutil.copyfile(save, copied)
        prior.private_source(copied, fixture['save']['sha256'])
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        terrain = prior.pods.farm_resource_map(campaign.SITES)
        if sha256(terrain).hexdigest() != fixture['campaign']['map_sha256']:
            raise ProtocolError('Original TRACE930 startup map differs from its source')
        (maps / 'PLANET.MP').write_bytes(terrain)
        prior.workshop.setup(driver, setup, trace, folder, fixture['campaign']['seed'])
        raw, loaded = orbital.load(driver, trace, folder, save, fixture)
        if raw != source['native']:
            raise ProtocolError('Original TRACE930 restored a different native world')
        proof = trace.run(driver)
        prior.private_source(copied, fixture['save']['sha256'])
        prefix_open = next(point for point in baseline['trace'] if point['id'] == 'commlink-open')
        observed_open = next(point for point in trace.trace if point['id'] == 'commlink-open')
        same_contacts = all(observed_open[key] == prefix_open[key]
                            for key in ('contact_widgets', 'contact', 'relationship_label', 'council_votes'))
        return dict(driver.metadata, ocr_version=trace.vision.version, ocr_model_sha256=trace.vision.model_sha256), {
            'space': 'viewport-pixels-top-left', 'size': fixture['campaign']['viewport'], 'load': loaded,
            'trace': trace.trace, 'ground': trace.summary, 'hail_readback': proof,
            'baseline_comparison': {'same_reloaded_ground_as_quit_case': trace.summary == baseline['ground'],
                                    'same_reloaded_open_contacts_as_quit_case': same_contacts}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', type=Path, required=True)
    args = parser.parse_args()
    request = load_request()
    if request != probe_request(read_json(CASES)) or args.inputs.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE930 hail requires the owner-only recorded input fixture')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original TRACE930 replay')
    case, = request['cases']
    digest = fingerprint()
    args.artifacts.mkdir(mode=0o700, parents=True, exist_ok=True)
    if args.artifacts.stat().st_mode & 0o077:
        raise ProtocolError('Original TRACE930 captures must remain owner-only')
    folder = Path(tempfile.mkdtemp(prefix='capture-', dir=args.artifacts))
    print(f'Private original Yang hail replay: {folder}', file=sys.stderr, flush=True)
    metadata, output = capture(args, case['input'], folder)
    if fingerprint() != digest:
        raise ProtocolError('Original TRACE930 hailing observer changed during capture')
    metadata.update(contract=case['algorithm'], adapter_sha256=digest, replay_source=case['input']['save'],
                    commlink_prefix=case['input']['commlink_prefix'])
    campaign.write_json(folder / 'probe-output.private.json', {'reference': metadata, 'output': output})
    contract.validate(output, case['input'])
    write_response(metadata, [{'id': case['id'], 'output': output, 'status': 'ok'}])


if __name__ == '__main__':
    main()
