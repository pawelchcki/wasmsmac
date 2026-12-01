#!/usr/bin/env python3
"""Measure original Classic Artifact award audio and locate its visible controls."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, closing
from hashlib import sha256
import json
from pathlib import Path
from shutil import copyfile
import sys
import tempfile
import time
from unittest.mock import patch

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_artifact_link_viewport_original as artifact
from ui import classic_preferences_compact_gamma_original as prefs
from ui import original_audio_monitor as monitor, spatial
from ui.vision import VisionError


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-artifact-voice.json'
REFERENCE = UI / 'observations/smac-gog-classic-artifact-link-viewport.json'
SIZE = (800, 600)
SWITCHES = {'MAIN', 'VOICE', 'SFX', 'MUSIC'}
CUE_INPUTS = {'link-focused': 'link-consumed-artifact', 'link-consumed-artifact': 'technology-awarded',
              'technology-awarded': 'new-unit-proposal'}
QUIET_POINTS = ('artifact-ready', 'map-restored')
CUE_POINTS = ('technology-awarded', 'new-unit-proposal')


def fingerprint():
    identity = sha256((artifact.fingerprint() + prefs.fingerprint()).encode())
    for path in (Path(__file__), CASES, REFERENCE, Path(monitor.__file__)):
        identity.update(path.read_bytes())
    return identity.hexdigest()


def painted_audio(image, ocr):
    if image.size != SIZE:
        raise ProtocolError('Original Artifact Voice must use a physical 800×600 viewport')
    buttons = prefs.controls(image, ocr, (73, 0, 303, 386), 89)
    if set(buttons) != set(prefs.wide.prefs.contract.TABS + prefs.wide.prefs.contract.ACTIONS):
        raise VisionError('Original compact audio Preferences buttons have not settled')
    if not buttons['AUDIO/VISUAL PREFERENCES']['highlighted']:
        raise VisionError('Original compact audio tab has not settled')
    volumes = {}
    paint, colors = prefs.wide.paint, prefs.wide.VOLUME_PALETTE
    for label, button in prefs.controls(image, ocr, (304, 235, 434, 331), 315).items():
        name, status = label.rsplit(' ', 1)
        if status not in ('ON', 'OFF'):
            raise VisionError('Original compact audio toggle has no readable state')
        _, start, _, stop = button['painted_bounds']
        volumes[name] = dict(button, selected=status == 'ON',
                             left_arrow=paint.bounds(image, (432, start, 457, stop), colors),
                             thumb=paint.bounds(image, (457, start, 741, stop), colors),
                             right_arrow=paint.bounds(image, (741, start, 762, stop), colors),
                             track=paint.bounds(image, (453, start, 741, stop), {prefs.wide.BLACK}))
    if volumes.keys() != SWITCHES:
        raise VisionError('Original compact audio toggle captions have not settled')
    return {'space': spatial.VIEWPORT_SPACE, 'size': list(image.size), 'buttons': buttons,
            'volume_buttons': volumes,
            'frame_bounds': prefs.wide.paint.bounds(image, (58, 0, 795, 391), {(73, 108, 61)})}


def point(bounds):
    left, top, right, bottom = bounds
    return [(left + right) // 2, (top + bottom) // 2]


def configure(driver, ocr, directory, voice_enabled, settle, click):
    trace = []

    def observe(identity, bounds):
        layout = settle(driver, ocr, directory, identity, painted_audio, ocr)
        world = artifact.CLASSIC.saved.scenario.state(driver)
        trace.append({'id': identity, 'locations': layout, 'world': world, 'input_viewport_point': point(bounds)})
        return layout

    def open_audio(identity):
        artifact.editor_view.key(driver, 'ctrl+p')
        basic = settle(driver, ocr, directory, f'{identity}-basic', prefs.preferences, ocr, 'basic')
        tab = basic['controls']['AUDIO/VISUAL PREFERENCES']['painted_bounds']
        click(driver, tab)
        return observe(identity, tab)

    def enabled(layout):
        return {key for key, button in layout['volume_buttons'].items() if button['selected']}

    layout = open_audio('preferences-stock')
    if enabled(layout) != SWITCHES:
        raise ProtocolError('Expected every audio switch on at original fixture start')
    turn_off = ('MUSIC', 'SFX') if voice_enabled else ('MUSIC', 'SFX', 'VOICE')
    for name in turn_off:
        bounds = layout['volume_buttons'][name]['painted_bounds']
        click(driver, bounds)
        layout = observe(f'preferences-{name.lower()}-off', bounds)
        if name in enabled(layout):
            raise ProtocolError(f'Original {name} has not switched off')
    click(driver, layout['buttons']['OK']['painted_bounds'])
    layout = open_audio('preferences-reopened')
    committed = {'MAIN', 'VOICE'} if voice_enabled else set()
    if enabled(layout) != committed:
        raise ProtocolError('Original committed audio switches did not persist on reopening')
    click(driver, layout['buttons']['OK']['painted_bounds'])
    return trace


def check_stream(driver, environment):
    streams = monitor.list_devices('sink-inputs', environment)
    fields = ('application.name', 'application.process.binary', 'node.name')
    executable = driver.executable.name.casefold()
    if len(streams) != 1 or not any(streams[0]['properties'].get(field, '').casefold() == executable
                                   for field in fields):
        raise ProtocolError('The private audio sink must have one original Classic playback stream')
    return streams


def sample(driver, environment, directory, phase, seconds, action=None):
    streams = check_stream(driver, environment)
    with ThreadPoolExecutor(max_workers=1) as work:
        pcm = work.submit(monitor.record, directory / f'{phase}.pcm', environment, seconds)
        if action:
            time.sleep(.45)
            action()
        stats = pcm.result()
    check_stream(driver, environment)
    (directory / f'{phase}-private-audio.json').write_text(json.dumps({'metrics': stats, 'streams': streams}) + '\n')
    if stats['peak'] == 0:
        category = 'silence'
    elif stats['peak'] >= 128 and stats['signal_samples'] >= 1024:
        category = 'signal'
    else:
        raise ProtocolError(f'Original {phase} sample did not meet either audio class')
    return {'pcm': category, 'seconds_requested': seconds, 'original_streams': len(streams)}


def observe_route(driver, ocr, directory, environment, initial, spec, frozen, previous, voice_enabled):
    setup, audio, inputs = [], {}, {}
    active = None
    settle, click = artifact.startup.settled, artifact.startup.click

    def observe(game, vision, path, phase, reader, *parameters):
        nonlocal active
        location = settle(game, vision, path, phase, reader, *parameters)
        if phase == 'artifact-ready':
            setup.extend(configure(game, vision, path, voice_enabled, settle, click))
            location = settle(game, vision, path, phase, reader, *parameters)
        if phase in QUIET_POINTS:
            audio[phase] = sample(game, environment, path, phase, 2)
        active = phase
        return location

    def click_and_sample(game, bounds):
        if active in CUE_INPUTS:
            phase = CUE_INPUTS[active]
            inputs[phase] = point(bounds)
            audio[phase] = sample(game, environment, directory, phase, 5, lambda: click(game, bounds))
        else:
            click(game, bounds)

    with patch.object(artifact.startup, 'settled', observe), patch.object(artifact.startup, 'click', click_and_sample):
        trace, rng = artifact.route(driver, ocr, directory, initial, spec, previous)
    if (canonical(trace) != canonical(frozen['trace']) or rng != frozen['rng_fixture']):
        raise ProtocolError('Original audio fixture changed the frozen visual or native Artifact route')
    ready = next(checkpoint['world'] for checkpoint in trace if checkpoint['id'] == 'artifact-ready')
    if any(checkpoint['world'] != ready for checkpoint in setup):
        raise ProtocolError('Original Audio Preferences changed world state during the Artifact route')
    for checkpoint in trace:
        phase = checkpoint['id']
        if phase not in audio:
            continue
        expected = 'signal' if voice_enabled and phase in CUE_POINTS else 'silence'
        if audio[phase]['pcm'] != expected:
            raise ProtocolError(f'Expected {expected} in the original {phase} audio window')
        checkpoint['audio'] = audio[phase]
        if phase in inputs:
            checkpoint['input_viewport_point'] = inputs[phase]
        setup.append(checkpoint)
    if len(audio) != len(QUIET_POINTS) + len(CUE_INPUTS):
        raise ProtocolError('Original Artifact route did not observe every requested audio window')
    return setup


def capture(args, directory, case, source_case, frozen, previous):
    voice = case['input']['voice_enabled']
    if type(voice) is not bool or case['input']['viewport'] != list(SIZE):
        raise ProtocolError('Expected the declared compact original Artifact Voice inputs')
    source, compact = directory / 'source', directory / 'compact'
    source.mkdir()
    compact.mkdir()
    classic = artifact.CLASSIC
    spec = source_case['input']
    with ExitStack() as context:
        ocr = context.enter_context(closing(classic.controls.vision.MenuVision()))
        save, stages, _, _ = classic.source_save.source_capture(args, ocr, source, spec)
        env = context.enter_context(monitor.private_sink(directory))
        driver = context.enter_context(closing(classic.viewport.classic_800(args.assets, args.wine, compact)))
        driver.env.update({key: env[key] for key in ('PULSE_SERVER', 'PIPEWIRE_RUNTIME_DIR')})
        driver.env['PULSE_SINK'] = monitor.SINK
        destination = driver.executable.parent / 'saves' / classic.original_map.FILE
        destination.parent.mkdir(exist_ok=True)
        copyfile(save, destination)
        artifact.startup.load_conquer(driver, ocr, compact)
        trace = observe_route(driver, ocr, compact, env, stages[-1]['world'], spec, frozen, previous, voice)
        if destination.read_bytes() != save.read_bytes():
            raise ProtocolError('Original Artifact Voice route modified the source save')
        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    return metadata, {'space': spatial.VIEWPORT_SPACE, 'size': list(SIZE), 'voice_enabled': voice,
                      'source_case': source_case['id'], 'source_sha256': sha256(REFERENCE.read_bytes()).hexdigest(),
                      'audio_source': {'source': 'isolated-virtual-sink-monitor', 'sample_rate': monitor.RATE,
                                       'channels': monitor.CHANNELS, 'format': monitor.FORMAT}, 'trace': trace}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'artifacts'):
        parser.add_argument(f'--{key}', required=True, type=Path)
    args = parser.parse_args()
    suite = read_json(CASES)
    if load_request() != probe_request(suite):
        raise ProtocolError('Expected the declared original Classic Artifact Voice cases')
    source_cases = read_json(artifact.CASES)
    source_case, = source_cases['cases']
    frozen, = validate_observations(read_json(REFERENCE), source_cases).values()
    previous, = validate_observations(read_json(artifact.PREFIX), read_json(artifact.explore.CASES)).values()
    before = fingerprint()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix='classic-artifact-voice-', dir=args.artifacts))
    print(f'Private original Classic Artifact Voice capture {root}', flush=True, file=sys.stderr)
    observations, references = [], []
    for case in suite['cases']:
        folder = root / case['id']
        folder.mkdir()
        metadata, output = capture(args, folder, case, source_case, frozen, previous['trace'][0])
        references.append(metadata)
        observations.append({'id': case['id'], 'status': 'ok', 'output': output})
    if fingerprint() != before or references[0] != references[1]:
        raise ProtocolError('Original Artifact Voice recorder or runtime changed during capture')
    write_response(dict(references[0], contract=suite['cases'][0]['algorithm'], adapter_sha256=before), observations)


if __name__ == '__main__':
    main()
