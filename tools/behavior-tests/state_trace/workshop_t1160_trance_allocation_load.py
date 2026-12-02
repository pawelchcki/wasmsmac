"""Verify the protected original TRACE1160 mapping and actual Load controls."""
import os
from pathlib import Path
import subprocess
from state_trace import workshop_t1070_dome_queue_original as dome
TURN=1161
replay, original, prior, paint, glyph, require, click_object, SIZE, GUEST = dome.replay, dome.original, dome.prior, dome.paint, dome.glyph, dome.require, dome.click_object, dome.SIZE, dome.GUEST


def verify_wine_mapping(driver, source, spec):
    hidden = (
        '/tmp/wasmsmac-longitudinal-original-ai-dec01-private',
        '/dev/shm/f/smac-ui-0vl8h8vt',
        '/tmp/wasmsmac-workshop-original-dec02-t1070-dome-governor-off-next',
    )
    exposed = GUEST / source.name
    require(all(not Path(path).exists() for path in hidden) and not (GUEST.parent / 'terranx.exe').exists(), 'An older original tree is visible')
    require(exposed.samefile(source) and not os.access(source, os.W_OK) and not os.access(GUEST, os.W_OK) and
            source.stat().st_mode & 0o777 == 0o400, 'Original embedded guest must resolve to a protected input')
    drive = driver.work / 'prefix/dosdevices/z:'
    require((drive / GUEST.relative_to('/')).samefile(GUEST), 'Wine Z resolves outside the isolated guest')
    path = 'Z:' + str(exposed).replace('/', '\\')
    foreign = 'Z:' + str(GUEST.parent / 'terranx.exe').replace('/', '\\')
    code = (f"from pathlib import Path; import hashlib; p=Path({path!r}); print(hashlib.sha256(p.read_bytes()).hexdigest()); "
            f"print(Path({foreign!r}).exists()); print([f.name for f in p.parent.iterdir()])")
    python = Path(os.environ['SMAC_UI_WINDOWS_PYTHON_ROOT']) / 'python.exe'
    output = subprocess.check_output([str(driver.wine), str(python), '-c', code], env=driver.env, stderr=driver.log,
                                     text=True, timeout=30).splitlines()
    require(output == [spec['save']['sha256'], 'False', "['TRACE1160.SAV']"], 'Actual Wine guest is not the protected input-only directory')
    return {'native_wine_source_sha256': output[0], 'source_read_only': True, 'older_original_trees_hidden': True}


def load_read_only(driver, vision, path, source):
    fresh = path / 'fresh-original-map.png'
    original.stable(driver, vision, fresh, 45, 1)
    before = replay.screenshot(fresh, vision)
    original.base.raw_key(driver, 'ctrl+l')
    frame = path / 'load-open.png'
    persistence = prior.persistence
    persistence.wait_text(driver, vision, frame, persistence.TITLE_BOX, 'LOAD')
    driver.snapshot(frame)
    image = replay.screenshot(frame, vision)
    file_area = (382, 211, 479, 222)
    row = paint.bounds(image, (355, 205, 665, 227), paint.SELECTED_FILL)
    selected_input = click_object(driver, [{'id': 'file-row', 'bounds': row}], 'file-row', (425, 216))
    frame = path / 'load-selected.png'
    driver.snapshot(frame)
    image = replay.screenshot(frame, vision)
    ink = paint.NAVY
    filename = paint.bounds(image, file_area, {ink})
    entry = paint.bounds(image, (366, 481, 462, 492), {ink})
    left, right = (image.crop(tuple(area)) for area in (filename, entry))
    require(image.getpixel((650, 215)) in paint.SELECTED_FILL and left.size == right.size and
            all((a == ink) == (b == ink) for a, b in zip(left.getdata(), right.getdata(), strict=True)),
            'Original read-only selector did not focus the exact visible sole filename')
    controls = [
        paint.element('selector', 'dialog', 'Load', paint.shell(image, before, (327, 131, 703, 565)), 'painted-composite-difference'),
        glyph(image, vision, 'selector-title', (478, 162, 545, 178), paint.TEAL, 'LOAD', 'selector'),
        paint.element('file-row', 'option', source.name, row, 'painted-highlight', 'selector', selected=True),
        paint.element('filename', 'text', source.name, filename, 'glyph-pixels', 'file-row'),
        paint.element('input-field-text', 'text', source.name, entry, 'glyph-pixels', 'selector'),
        *paint.buttons(image, vision.vision, False),
    ]
    click = click_object(driver, controls, 'ok', (438, 512))
    summary = path / 'load-summary.png'
    persistence.wait_text(driver, vision, summary, (375, 260, 655, 282), 'DIFFICULTY LEVEL: CITIZEN')
    elements = paint.locate(replay.screenshot(summary, vision), before, 'load-summary', vision.vision)['elements']
    require(next(row['label'] for row in elements if row['id'] == 'mission-year') == 'MISSION YEAR 3261'
            and original.native(driver)['turn'] == TURN, 'Original read-only Load summary date differs')
    element, = (row for row in elements if row['id'] == 'ok')
    l, t, r, b = element['bounds']
    confirmed = click_object(driver, elements, 'ok', ((l + r) // 2, (t + b) // 2))
    original.stable(driver, vision, path / 'reloaded-map.png', 45, TURN)
    return {'selector': {'viewport_size': SIZE, 'locations': prior.location_set(controls),
                         'focus_input': selected_input, 'input': click},
            'summary': {'viewport_size': SIZE, 'locations': prior.location_set(elements), 'input': confirmed},
            'filename': source.name}
