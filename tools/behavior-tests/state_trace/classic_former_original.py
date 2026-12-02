"""Private original Classic Former fixtures and read-only native checkpoints."""

from contextlib import closing
from hashlib import sha256
import os
from pathlib import Path
import struct
import subprocess
import time

from compare import read_json
from protocol import ProtocolError
from ui import classic_faction_identity_locations_original as faction
from ui import classic_hotseat_dogpile_world_original as memory
from ui import classic_landing_locations_original as landing
from ui import classic_map_camera_original as camera
from ui import classic_menu_locations_original as classic
from ui import former_work_original as work
from ui import map_hud_locations_original as hud
from ui import save_load_locations_original as paint
from ui.classic_hotseat_dogpile_seeded_original import HELPER as SEED_HELPER, win_path
from ui.former_work_sources import arid_map, block_rows
from ui.unit_orders_original import raw_key
from ui.vision import VisionError

VIEWPORT = (1024, 768)
SEED = 1
CURRENT_TURN, HUMAN_MASK = 0x00959FDC, 0x00959FF0
MAP_MODE, MAP_SELECTION = 0x009430D8, 0x009430DC
MODAL_STATE = 0x009BFFCC
ENERGY_BASE, FACTION_STRIDE = 0x0095D3C8, 0x20BC
TILE_COLUMNS = ('x', 'y', 'contour', 'climate', 'region', 'rockiness', 'visibility_mask',
                'territory_owner_slot', 'occupant_slot', 'items', 'landmarks')
ALLOWED_TECHNOLOGIES = {'DocFlex', 'EcoEng', 'EcoEng2', 'EnvEcon', 'Magnets', 'DocAir', 'MilAlg', 'Indust'}


def fingerprint():
    modules = (classic, memory, faction, landing, camera, work, hud, paint)
    files = (Path(__file__), SEED_HELPER, *(Path(module.__file__) for module in modules))
    digest = sha256(work.fingerprint().encode('ascii'))
    for path in files:
        digest.update(path.read_bytes())
    return digest.hexdigest()


def prepare(driver, technologies=(), energy=None, terrain=None, stock_former=True):
    if len(set(technologies)) != len(technologies) or not set(technologies) <= ALLOWED_TECHNOLOGIES:
        raise ProtocolError('Classic Former fixture technologies differ from the declared allowed setup')
    if energy not in (None, 250, 350):
        raise ProtocolError('Classic Former fixture energy differs from the declared setup')
    game = driver.executable.parent
    maps = game / 'maps'
    for path in maps.iterdir():
        if path.is_file() and path.suffix.casefold() == '.mp':
            path.unlink()
    if terrain is None:
        terrain = arid_map()
    (maps / 'PLANET.MP').write_bytes(terrain)
    gaia, = (path for path in game.iterdir() if path.name.casefold() == 'gaians.txt')
    initial = gaia.read_bytes()
    lines, rows = block_rows(initial, 'GAIANS')
    index = rows[1]
    body, separator, comment = lines[index].partition(';')
    fields = [field.strip() for field in body.strip().strip(',').split(',')]
    if fields[:2] != ['TECH', 'Ecology'] or 'ENERGY' in fields[::2] or 'UNIT' in fields[::2]:
        raise ProtocolError('Classic Former fixture starts from the stock Gaian source bonuses')
    extras = ['UNIT, 1'] if stock_former else []
    extras.extend(f'TECH, {tech}' for tech in technologies)
    if energy is not None:
        extras.append(f'ENERGY, {energy}')
    if extras:
        ending = '\r\n' if lines[index].endswith('\r\n') else '\n'
        marker = 'TECH, Ecology, '
        if body.count(marker) != 1:
            raise ProtocolError('Classic starting chassis insertion marker differs')
        lines[index] = body.replace(marker, marker + ', '.join(extras) + ', ', 1) + (separator + comment if separator else '')
        if not lines[index].endswith(ending):
            lines[index] += ending
    updated = ''.join(lines).encode('latin1')
    if updated != initial:
        gaia.write_bytes(updated)
    return {'map_sha256': sha256(terrain).hexdigest(),
            'gaian_source': {'stock_sha256': sha256(initial).hexdigest(), 'fixture_sha256': sha256(updated).hexdigest()},
            'terrain_rule_sha256': sha256((game / 'alpha.txt').read_bytes()).hexdigest()}


def seed(driver, folder):
    windows_python = Path(os.environ['SMAC_UI_WINDOWS_PYTHON_ROOT']).resolve() / 'pythonw.exe'
    receipt = folder / 'classic-rng-input.private.json'
    subprocess.run([str(driver.wine), str(windows_python), win_path(SEED_HELPER), win_path(receipt), str(SEED)],
                   env=driver.env, stdout=driver.log, stderr=driver.log, check=True, timeout=25)
    record = read_json(receipt)
    if record.get('seed') != SEED or record.get('readback') != {'crt': SEED, 'game': SEED}:
        raise ProtocolError('Original Classic launch RNG seed readback differs')
    return record['readback']


def setup(driver, ocr, vision, folder):
    driver.start()
    classic.settled(driver, ocr.vision, folder / 'wizard-title.png', classic.MAIN_CENTERS, 'START GAME', 0)
    driver.key('Enter')
    chooser = classic.settled(driver, ocr.vision, folder / 'wizard-map-type.png',
                              classic.MAIN_CENTERS[2:], 'MAKE RANDOM MAP', 0)
    load, = [row['plate_bounds'] for row in chooser['buttons'] if row['label'] == 'LOAD MAP FILE']
    driver.click((load[0] + load[2]) // 2, (load[1] + load[3]) // 2)

    def loaded_name(frame):
        image = frame.convert('RGB')
        vision.require_text(image, (365, 160, 676, 192), 'LOAD')
        return landing.caption(image, vision.vision, paint, (382, 215, 487, 235),
                               'PLANET.MP', (13, 23, 36), compact=True)

    vision.wait(driver, loaded_name, folder / 'wizard-map-focus.png', 45)
    driver.click(430, 225)
    driver.click(445, 521)
    classic.settled(driver, ocr.vision, folder / 'wizard-citizen.png', classic.MAIN_CENTERS[1:], 'CITIZEN', 0)
    driver.key('Enter')
    landing.rules.settled(driver, ocr.vision, folder / 'wizard-standard.png', 'menu', 0)
    driver.key('Enter')
    faction.settled(driver, ocr.vision, folder / 'wizard-gaians.png', 0)
    driver.key('Enter')
    faction.settled(driver, ocr.vision, folder / 'wizard-name.png', None)
    rng = seed(driver, folder)
    driver.key('Enter')
    landing.settled(driver, ocr.vision, folder / 'opening.png',
                    lambda image: landing.read_planetfall(image, ocr.vision, paint))
    driver.key('Enter')
    landing.settled(driver, ocr.vision, folder / 'base-name.png',
                    lambda image: landing.read_base_name(image, ocr.vision, paint))
    driver.key('Enter')
    landing.settled(driver, ocr.vision, folder / 'tour.png',
                    lambda image: landing.read_tour(image, ocr.vision, paint))
    driver.click(*landing.CLOSE_TOUR)
    return rng


def native(driver):
    with closing(memory.ClassicMemory(driver)) as read:
        width, height, pointer, base_count, unit_count = (read.word(field) for field in (
            memory.MAP_WIDTH, memory.MAP_HEIGHT, memory.MAP_POINTER, memory.BASE_COUNT, memory.UNIT_COUNT))
        if (width, height) != (40, 80) or not pointer or not (1 <= base_count <= 512 and 1 <= unit_count <= 2048):
            raise ProtocolError('Original Classic 40×80 world or actor counts have not settled')
        tiles = []
        columns = width // 2
        for start in range(0, columns * height, 11):
            count = min(11, columns * height - start)
            block = read.read(pointer + start * memory.TILE_BYTES, count * memory.TILE_BYTES)
            for i in range(count):
                y, column = divmod(start + i, columns)
                at = i * memory.TILE_BYTES
                items, landmarks = struct.unpack_from('<II', block, at + 8)
                tiles.append([2 * column + y % 2, y, block[at + 1], block[at], block[at + 3],
                              block[at + 5] >> 6, block[at + 4], struct.unpack_from('<b', block, at + 7)[0],
                              block[at + 2] & 15, items, landmarks])
        units, names = [], {}
        for slot in range(unit_count):
            raw = read.image(memory.UNIT_TABLE + memory.UNIT_STRIDE * slot, memory.UNIT_STRIDE)
            x, y = struct.unpack_from('<hh', raw)
            prototype, = struct.unpack_from('<h', raw, 10)
            home, = struct.unpack_from('<h', raw, 46)
            owner = raw[14]
            memory.tile_offset(x, y, width, height)
            if not (0 <= owner <= 7 and 0 <= prototype < 512 and -1 <= home < base_count):
                raise ProtocolError('Original Classic unit aliases are outside the verified roster')
            if prototype not in names:
                names[prototype] = memory.name(read.image(memory.PROTOTYPE_TABLE + memory.PROTOTYPE_STRIDE * prototype, 32))
            units.append({'slot': slot, 'x': x, 'y': y, 'owner': owner, 'prototype_id': prototype,
                          'prototype_name': names[prototype], 'home_slot': home, 'damage': raw[16],
                          'order': raw[17], 'work': raw[37], 'spent': raw[40],
                          'state_word': struct.unpack_from('<I', raw, 4)[0],
                          'waypoint': [struct.unpack_from('<h', raw, at)[0] for at in (20, 28)]})
        bases = []
        for slot in range(base_count):
            raw = read.image(memory.BASE_TABLE + memory.BASE_STRIDE * slot, memory.BASE_STRIDE)
            x, y = struct.unpack_from('<hh', raw)
            owner, population = raw[4], raw[6]
            memory.tile_offset(x, y, width, height)
            if not (1 <= owner <= 7 and 1 <= population <= 127):
                raise ProtocolError('Original Classic base owner or population is invalid')
            bases.append({'slot': slot, 'x': x, 'y': y, 'owner': owner, 'population': population,
                          'name': memory.name(raw[19:43]), 'minerals': struct.unpack_from('<i', raw, 64)[0],
                          'project': struct.unpack_from('<i', raw, 80)[0]})
        turn = read.word(CURRENT_TURN)
        human, alive = read.image(HUMAN_MASK, 2)
        mode, selected = struct.unpack('<ii', read.image(MAP_MODE, 8))
        modal = read.word(MODAL_STATE)
        energy = {str(owner): struct.unpack('<i', read.image(ENERGY_BASE + owner * FACTION_STRIDE, 4))[0]
                  for owner in range(1, 8)}
        if not 1 <= turn <= 1000 or human != 2 or not alive & 2 or not -1 <= selected < 2048:
            raise ProtocolError('Original Classic Gaian native year, human mask, or selection differs')
        view = camera.read_camera(read)
        if (pointer, base_count, unit_count) != tuple(read.word(field) for field in (
                memory.MAP_POINTER, memory.BASE_COUNT, memory.UNIT_COUNT)):
            raise ProtocolError('Original Classic world moved during native readback')
    players = [{'slot': owner, 'base_slots': [base['slot'] for base in bases if base['owner'] == owner],
                'unit_slots': [unit['slot'] for unit in units if unit['owner'] == owner]} for owner in range(1, 8)]
    return {'world': {'map': {'width': width, 'height': height}, 'turn': turn, 'bases': bases, 'units': units,
                      'players': players}, 'selection': [mode, selected], 'modal': modal, 'energy': energy,
            'alive_mask': alive, 'camera': view, 'tiles': {'tile_columns': list(TILE_COLUMNS), 'tiles': tiles}}


def preferences(driver, vision, folder):
    raw_key(driver, 'ctrl+p')
    read_preferences = lambda image: vision.require_text(image, (439, 281, 715, 303), 'PAUSE AT END')
    path = folder / 'preferences.png'
    vision.wait(driver, read_preferences, path, 35)
    with vision.Image.open(path) as frame:
        image = frame.convert('RGB')
        if not vision.preference(image, 292):
            driver.click(428, 292)
        if vision.preference(image, 172):
            driver.click(428, 172)

    def configured(image):
        read_preferences(image)
        if not vision.preference(image, 292) or vision.preference(image, 172):
            raise VisionError('Classic Pause at End or tutorial setting has not settled')
        return True

    vision.wait(driver, configured, folder / 'preferences-set.png', 35)
    driver.click(300, 496)


def stock_worker(point):
    workers = [unit for unit in point['world']['units'] if unit['owner'] == 1 and unit['prototype_id'] == 1]
    if len(workers) != 1:
        raise ProtocolError('Expected exactly one original Gaian stock Former in the opening')
    return workers[0]


def at_tile(point, xy):
    tiles = point['tiles']
    x, y = xy
    if not (0 <= x < point['world']['map']['width'] and 0 <= y < point['world']['map']['height'] and x % 2 == y % 2):
        raise ProtocolError('Requested Classic tile is outside the staggered grid')
    at = y * (point['world']['map']['width'] // 2) + x // 2
    return dict(zip(tiles['tile_columns'], tiles['tiles'][at], strict=True))


def ready(driver, vision, folder, movement='KP_Right'):
    preferences(driver, vision, folder)
    opening = native(driver)
    worker = stock_worker(opening)
    scouts = [unit for unit in opening['world']['units'] if unit['owner'] == 1 and unit['prototype_id'] == 2]
    if len(scouts) != 1:
        raise ProtocolError('Expected precisely one original Scout in the controlled starting world')
    raw_key(driver, 'h')
    vision.wait(driver, vision.selected_former, folder / 'selected-former.png', 35)
    held = native(driver)
    scout = held['world']['units'][scouts[0]['slot']]
    selected = stock_worker(held)
    if (scout['order'], held['selection']) != (2, [1, worker['slot']]) or any(
            selected[field] != worker[field] for field in worker if field != 'state_word'):
        raise ProtocolError('Original Hold altered the expected starting Scout or Former state')
    raw_key(driver, movement)
    vision.wait(driver, lambda frame: turn_button(frame.convert('RGB'), vision.vision), folder / 'moved.png', 35)
    moved = native(driver)
    former = stock_worker(moved)
    sites = {
        'KP_Right': [(worker['x'] + 2) % 40, worker['y']],
        'KP_Next': [(worker['x'] + 1) % 40, worker['y'] + 1],
    }
    if [former['x'], former['y']] != sites[movement] or former['order'] != 0 or not former['spent']:
        raise ProtocolError('Original stock Former did not complete the declared ordinary move')
    return {'opening': opening, 'scout_held': held, 'moved': moved, 'former_slot': former['slot']}


def turn_button(image, ocr):
    label = landing.caption(image, ocr, paint, (833, 574, 977, 591), 'TURN COMPLETE', hud.ORANGE_TEXT)
    box = paint.bounds(image, (780, 569, 1019, 598), {hud.ORANGE_TEXT})
    return paint.element('turn-complete', 'button', label['label'], box, 'painted-outline')
