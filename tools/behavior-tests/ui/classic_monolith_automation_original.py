#!/usr/bin/env python3
"""Compare the original Always Investigate choice with one Monolith investigation."""

import argparse
from contextlib import ExitStack, closing
from hashlib import sha256
from pathlib import Path
import shutil
import tempfile

from compare import read_json, validate_observations
from protocol import ProtocolError, canonical, load_request, probe_request, write_response
from ui import classic_monolith_decisions_original as decisions
from ui import classic_preferences_compact_gamma_original as prefs


UI = Path(__file__).resolve().parent
CASES = UI / 'cases/classic-monolith-automation.json'
DECISIONS = UI / 'observations/smac-gog-classic-monolith-decisions.json'
DECISION_CASE = 'classic-damaged-rover-monolith-investigate-800'
OPTION = 'ALWAYS INVESTIGATE MONOLITH.'
TAB = 'AUTOMATION PREFERENCES'
rover, edit, startup = decisions.rover, decisions.edit, decisions.startup
CLASSIC = decisions.CLASSIC


def fingerprint():
    digest = sha256((decisions.fingerprint() + prefs.fingerprint()).encode())
    for path in (Path(__file__), CASES, DECISIONS):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def frozen_fixture(driver, memory, ocr, folder, archive):
    menu_labels = edit.reference_menu()
    stages = (
        ('main-menu', lambda image, _ocr: edit.root_menu(image), ()),
        ('scenario-disabled', edit.scenario_menu, (menu_labels, False)),
        ('editor-warning', edit.warning, (False,)),
        ('editor-warning-focused', edit.warning, (True,)),
        ('editor-activated', decisions.play_mode, (True,)),
        ('scenario-enabled', edit.scenario_menu, (menu_labels, True)),
        ('edit-unit-panel', decisions.edit_unit, ()),
        ('vehicle-data-before', edit.data_panel, ('0', False)),
        ('draft-damage', edit.data_panel, ('05', True)),
        ('draft-moves', decisions.moves_draft, ()),
        ('damage-fixture-applied', decisions.editor_tools, ()),
        ('restored-play-mode', decisions.play_mode, (False,)),
        ('damage-guide', decisions.damage_guide, ()),
        ('damaged-rover-ready', decisions.damaged_ready, ()),
    )
    prior = {point['id']: point for point in archive['trace']}
    controls = {'5': ('5',), 'BackSpace, 0': ('BackSpace', '0'), 'Ctrl+K': ('ctrl+k',)}
    for identity, reader, arguments in stages:
        expected = prior[identity]
        point = expected.get('input_viewport_point')
        control = expected.get('control')
        if point is not None:
            driver.click(*point)
        if control is not None:
            edit.key(driver, *controls[control])
        observed = rover.checkpoint(driver, memory, ocr, folder, identity, reader, *arguments,
                                    point=point, control=control)
        if canonical(observed) != canonical(expected):
            raise ProtocolError(f'Original Monolith automation fixture differs at {identity}')
    return len(stages), prior[stages[-1][0]]['world']


def observe(driver, memory, ocr, folder, spec, opening):
    trace = []

    def record(phase, reader, *arguments, point=None, control=None):
        row = rover.checkpoint(driver, memory, ocr, folder, phase, reader, *arguments, point=point, control=control)
        trace.append(row)
        return row['locations']

    def select(data, identity):
        button = data['controls'][identity]
        point = list(rover.explore.vehicle.stock.center(button['painted_bounds']))
        driver.click(*point)
        return point

    def preferences(phase, checked, expected_world):
        edit.key(driver, 'ctrl+p')
        basic = record(phase + '-basic', prefs.preferences, 'basic', control='Ctrl+P')
        automatic = record(phase + '-automation', prefs.preferences, 'automation', point=select(basic, TAB))
        row, = (row for row in automatic['rows'] if row['label'] == OPTION)
        if row['checked'] != checked:
            raise ProtocolError(f'Original automation preference differs at {phase}')
        record(phase + '-map', decisions.returned_map, point=select(automatic, 'CANCEL'))
        if any(row['world'] != expected_world for row in trace[-3:]):
            raise ProtocolError(f'Original preference readback changed one of the recorded native fields at {phase}')

    preferences('before-choice', False, opening)
    edit.key(driver, 'KP_Up')
    default = record('monolith-choice-default', decisions.choices, 'leave', control='KP_Up')
    prior = trace[-1]
    choice = spec['choice']
    focused = record('monolith-choice-focused', decisions.choices, choice, point=rover.click(driver, default, choice))
    if trace[-1]['world'] != prior['world']:
        raise ProtocolError('Original Monolith choice focus changed native state')
    pending = prior['world']['units'][rover.ROVER_SLOT]
    if (pending['x'], pending['y'], pending['damage'], pending['moves_spent']) != (28, 18, 5, 3):
        raise ProtocolError('Original pending Monolith Rover is at a different native boundary')

    seed = folder / 'investigation-seed'
    seed.mkdir()
    receipt = rover.explore.travel.seed_before_turn(driver, seed, spec['rng_seed_before_choice'])
    point = rover.click(driver, focused, 'ok')
    always = choice == 'always'
    if not always:
        result = record('single-investigation-result', decisions.investigation_result, point=point)
        point = rover.click(driver, result, 'ok')
    record('monolith-result-map', decisions.returned_map, point=point)
    final = trace[-1]['world']
    repaired = final['units'][rover.ROVER_SLOT]
    if (repaired['x'], repaired['y'], repaired['damage'], repaired['moves_spent']) != (28, 18, 0, 6):
        raise ProtocolError('Original investigation did not repair the same Rover in either branch')
    preferences('after-choice', always, final)
    preferences('reopened', always, final)
    return trace, receipt


def capture(args, folder, spec, decision, movement):
    if spec['viewport'] != list(startup.SIZE):
        raise ProtocolError('Expected the original physical 800×600 viewport')
    source, compact = folder / 'source', folder / 'compact'
    source.mkdir()
    compact.mkdir()
    setup, = read_json(rover.explore.CASES)['cases']
    with ExitStack() as cleanup:
        ocr = cleanup.enter_context(closing(CLASSIC.controls.vision.MenuVision()))
        save, stages, _, _ = CLASSIC.source_save.source_capture(args, ocr, source, setup['input'])
        driver = cleanup.enter_context(closing(CLASSIC.viewport.classic_800(args.assets, args.wine, compact)))
        target = driver.executable.parent / 'saves' / CLASSIC.original_map.FILE
        if target.exists():
            raise ProtocolError('Original Monolith automation save already exists')
        target.parent.mkdir(exist_ok=True)
        shutil.copyfile(save, target)
        startup.load_conquer(driver, ocr, compact)
        rover.opening(driver, ocr, compact, stages[-1]['world'], True)
        memory = cleanup.enter_context(closing(decisions.native.ClassicMemory(driver)))
        decisions.match_opening(driver, memory, ocr, compact, movement)
        count, initial = frozen_fixture(driver, memory, ocr, compact, decision)
        trace, receipt = observe(driver, memory, ocr, compact, spec, initial)
        if target.read_bytes() != save.read_bytes():
            raise ProtocolError('Original Monolith automation changed the private source save')
        metadata = dict(driver.metadata, ocr_version=ocr.version, ocr_model_sha256=ocr.model_sha256)
    return metadata, {
        'space': rover.explore.vehicle.stock.spatial.VIEWPORT_SPACE, 'size': spec['viewport'],
        'source': {'decision_case': DECISION_CASE, 'matched_editor_checkpoints': count,
                   'movement_case': decisions.ROUTE_ID, 'matched_movement_checkpoints': 12},
        'choice': spec['choice'], 'rng_fixture': {'seed': spec['rng_seed_before_choice'], 'readback': receipt},
        'trace': trace,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('assets', 'wine', 'artifacts'):
        parser.add_argument(f'--{name}', required=True, type=Path)
    args = parser.parse_args()
    suite = read_json(CASES)
    if load_request() != probe_request(suite):
        raise ProtocolError('Expected the declared original Monolith automation cases')
    decisions_archive = validate_observations(read_json(DECISIONS), read_json(decisions.CASES))
    movement_archive = validate_observations(read_json(decisions.ROUTE), read_json(rover.CASES))
    args.artifacts.mkdir(parents=True, exist_ok=True)
    records = []
    before = fingerprint()
    for case in suite['cases']:
        folder = Path(tempfile.mkdtemp(prefix='classic-monolith-automation-800-', dir=args.artifacts))
        metadata, result = capture(args, folder, case['input'], decisions_archive[DECISION_CASE],
                                   movement_archive[decisions.ROUTE_ID])
        (folder / 'normalized-observations.json').write_text(canonical(result) + '\n')
        records.append({'id': case['id'], 'status': 'ok', 'output': result})
    if fingerprint() != before:
        raise ProtocolError('Original Monolith automation recorder changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before), records)


if __name__ == '__main__':
    main()
