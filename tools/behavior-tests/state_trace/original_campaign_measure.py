#!/usr/bin/env python3
"""Measure live original Workshop controls within an owner-only campaign."""

import argparse
import json
from pathlib import Path
import struct
import sys
from types import SimpleNamespace

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from protocol import ProtocolError
from state_trace import original
from state_trace.original_campaign_longitudinal import digest, write_json
from state_trace import rendered_world_original as rendered
from ui import lower_hud_widget_tree_original as hud_tree
from ui import map_widget_tree_original as map_tree
from ui import workshop_component_locations_original as component
from ui import workshop_geometry_original as geometry
from ui import workshop_research_auto_design_original as work
from ui import workshop_trace_original as stock
from ui import spatial
from ui.vision import VisionError


def component_layout(picture, ocr, kind):
    pixels = picture.load()
    frame = component.painted_frame(pixels)
    cells = []
    for row, column, bounds in component.cell_frames(pixels, frame):
        left, top, right, _ = bounds
        lines = work.audio.bands(range(top + 2, top + 23), lambda y: any(
            pixels[x, y] == stock.PICKER_LABEL for x in range(left + 4, right - 4)))
        glyphs = []
        for y1, y2 in lines:
            region = (left + 4, y1, right - 4, y2)
            ink = component.spatial.measure_bounds(picture, region, lambda pixel: pixel == stock.PICKER_LABEL)
            try:
                label, _ = component.read_ink(picture, region, stock.PICKER_LABEL, ocr)
            except VisionError:
                label = None
            glyphs.append(dict(label=label, bounds=ink))
        label = ' '.join(glyph['label'] for glyph in glyphs) if glyphs and all(glyph['label'] for glyph in glyphs) else None
        cells.append(dict(row=row, column=column, bounds=bounds, label=label, glyphs=glyphs,
                          highlighted=pixels[left + 1, top] == component.spatial.FRAME_GREEN))
    return dict(picker=kind, frame=frame, cells=cells)


def workshop_render(image, ocr):
    read = lambda region: stock.read_label(stock.label_mask(image, region, stock.WORKSHOP_TEXT, ocr), ocr)
    if read((380, 580, 651, 616)) != 'DESIGN WORKSHOP':
        raise ProtocolError('Original Workshop title not visible')
    status = read((286, 643, 744, 676))
    name = read((380, 197, 645, 226))
    try:
        cost = stock.read_quote(image, ocr)
    except (VisionError, ValueError):
        cost = None
    return dict(status=status, preview_name=name, cost_minerals=cost)


def campaign_production(driver, picture, ocr):
    world = original.native(driver)
    city, = [base for base in world['bases'] if base['owner'] == 1]
    picker = work.obsolete.PICKER
    memory = original.NativeMemory(driver)
    try:
        root = memory.address(picker.PICKER_WINDOW)
        widgets = work.obsolete.naval.widgets
        address = memory.address(picker.anchors.BASES_ADDRESS + city['runtime_id'] * picker.anchors.BASE_RECORD_BYTES)
        registration = (memory.word(root), memory.word(root + widgets.WIN_PARENT),
                        bool(memory.word(root + widgets.WIN_VISIBLE) & 1),
                        memory.image_word(stock.MODAL_STATE, signed=True))
        if registration != (memory.address(picker.PICKER_CLASS), memory.address(picker.BASE_WINDOW), True, 1):
            raise ProtocolError('Original city production picker registration or visibility changed')
        owner, active, selected, _, first = struct.unpack('<iIiii', memory.read(root + picker.PICKER_OWNER, 20))
        cols, rows, count, width, height, _, _, capacity = struct.unpack('<8i', memory.read(root + picker.PICKER_GRID, 32))
        if (owner, active, cols, rows, width, height, first, capacity) != (1, address, 5, 4, 135, 108, 0, 20):
            raise ProtocolError('Unsupported original campaign production picker page')
        if not -1 <= selected < count <= capacity:
            raise ProtocolError('Original campaign production picker native count or focus differs')
        native = picker.native_option_list(memory, root + picker.PICKER_FIRST_LIST, count)
        size, *fields = struct.unpack('<11i', memory.read(address + picker.QUEUE_SIZE_OFFSET, 44))
        if not 0 <= size < len(fields) or fields[0] != city['project_id']:
            raise ProtocolError('Original campaign production queue no longer agrees with direct city readback')
    finally:
        memory.close()
    cards = []
    for index, (identity, label) in enumerate(native):
        region = work.obsolete.naval.native_cell_region(index)
        x, y, right, _ = region
        caption = (x + 3, y + 5, right - 2, y + 23)
        inks = (picker.TITLE_COLORS | {(218, 134, 119)}).intersection(color for _, color in picture.crop(caption).getcolors())
        if len(inks) != 1:
            raise ProtocolError('Original campaign production card has no distinct caption palette')
        color, = inks
        measured = work.glyph(picture, ocr, f'option-{index}-label', caption, color)
        cards.append(dict(native_id=identity, native_label=label, painted_label=measured['label'],
                          label_bounds=measured['bounds'], bounds=work.bounds(picture, region, picker.CARD_EDGE),
                          selected=index == selected))
    footer = {}
    for name, region in picker.FOOTER:
        rect = work.bounds(picture, region, spatial.CONTROL_FILL)
        left, top, right, bottom = rect
        label = work.glyph(picture, ocr, name + '-label', (left + 4, top + 2, right - 4, bottom - 2), (0, 0, 0))
        footer[name] = dict(bounds=rect, painted_label=label['label'], label_bounds=label['bounds'])
    return dict(view='production', cards=cards, footer=footer, selected_index=selected,
                queue=dict(current=fields[0], waiting=fields[1:1 + size]))


def campaign_map(driver, frame, vision, expected_world):
    raw = original.native(driver)
    if raw != expected_world:
        raise ProtocolError('Original campaign map frame and live native state differ')
    modal, upper = map_tree.read_tree(driver, None, {})
    lower = hud_tree.read_tree(driver, {})
    surface, = [node['id'] for node in lower
                if node['id'] in ('detail-map', 'world-map') and node['subtree_visible']]
    try:
        paint = hud_tree.paint(frame, vision, surface)
    except VisionError:
        paint = None
    native_bounds = {node['id']: node['viewport_bounds'] for node in lower if node['subtree_visible']}
    agreement = {} if paint is None else {name: bounds == native_bounds.get(name)
                                         for name, bounds in paint['painted_controls'].items()}
    memory = original.NativeMemory(driver)
    try:
        address = memory.address(rendered.MAP_CONSOLE + rendered.CAMERA_FIELDS)
        fields = struct.unpack('<11i', memory.read(address, 44))
    finally:
        memory.close()
    camera = dict(zoom_factor=fields[0], target_tile=list(fields[1:3]), top_left_tile=list(fields[3:5]),
                  pixel_origin=list(fields[5:7]), pixels_per_tile=[fields[7], fields[9]],
                  pixels_per_half_tile=[fields[8], fields[10]])
    if camera['pixels_per_tile'] != [2 * value for value in camera['pixels_per_half_tile']]:
        raise ProtocolError('Original campaign camera violated the known tile scale relation')
    if original.native(driver) != raw:
        raise ProtocolError('Original campaign map world changed during native geometry readback')
    return dict(view='map', native_turn=raw['turn'], modal=modal, camera=camera,
                map_gui_tree=upper, hud_gui_tree=lower, painted_hud=paint, painted_native_agreement=agreement)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--campaign', type=Path, required=True)
    parser.add_argument('--checkpoint', required=True)
    parser.add_argument('--view', required=True, choices=('map', 'workshop', 'weapon', 'chassis', 'armor', 'production'))
    args = parser.parse_args()
    root = args.campaign.resolve()
    if root.stat().st_mode & 0o077 or not args.checkpoint.replace('-', '').isalnum():
        raise ProtocolError('Original campaign measurement requires an owner-only artifact scope')
    session = json.loads((root / 'session.private.json').read_bytes())
    runtime = Path(session['runtime'])
    if digest(runtime / 'game/terranx.exe') != session['executable_sha256']:
        raise ProtocolError('Live original campaign executable does not match the initial capture')
    frame = root / (args.checkpoint + '.png')
    driver = SimpleNamespace(work=runtime, env={'WINEPREFIX': str(runtime / 'prefix')})
    if args.view not in ('map', 'production'):
        memory = original.NativeMemory(driver)
        try:
            if not memory.image_word(stock.DESIGN_WINDOW + stock.WINDOW_STATE) & 1:
                raise ProtocolError('Live original Workshop registered root is closed')
            modal = memory.image_word(stock.MODAL_STATE, signed=True)
            if modal != (1 if args.view == 'workshop' else 2):
                raise ProtocolError('Live original Workshop has a different modal picker')
            draft = stock.read_draft(memory, 1)
        finally:
            memory.close()
    vision = original.transport.base.ContextVision()
    try:
        with vision.Image.open(frame) as shot:
            picture = shot.convert('RGB')
        if args.view == 'map':
            state = json.loads((root / (args.checkpoint + '.private.json')).read_bytes())
            result = campaign_map(driver, frame, vision, state['native'])
        elif args.view == 'workshop':
            window, native = geometry.native_bounds(driver)
            x, y = window['client_bounds'][:2]
            cards = geometry.painted_cards(picture.load())
            buttons = geometry.painted_buttons(picture, picture.load(), vision.vision)
            controls = {}
            for name, local in native.items():
                client = geometry.geometry.translate_rect(local, x, y)
                if name in geometry.geometry.CARDS:
                    candidate = tuple(geometry.geometry.card_frame(client))
                    rendered = list(candidate) if candidate in cards else None
                else:
                    rendered = buttons.get(name)
                    if rendered is not None and rendered != client:
                        raise ProtocolError(f'Original Workshop painted {name} differs from its native rectangle')
                controls[name] = dict(local_bounds=local, client_bounds=client, painted_bounds=rendered)
            render = workshop_render(picture, vision.vision)
            result = dict(view=args.view, window=window, controls=controls, render=render, draft=draft)
        elif args.view == 'production':
            result = campaign_production(driver, picture, vision.vision)
        elif args.view == 'weapon':
            elements = work.weapon_layout(picture, vision.vision, draft)
            render = stock.read_render(picture, modal, vision.vision)
            result = dict(view=args.view, elements=elements, render=render, draft=draft)
        else:
            locations = component_layout(picture, vision.vision, args.view)
            render = stock.read_render(picture, modal, vision.vision)
            result = dict(view=args.view, locations=locations, render=render, draft=draft)
        result.update(size=list(picture.size), space='viewport-pixels-top-left', frame_sha256=digest(frame))
        write_json(root / (args.checkpoint + '.elements.private.json'), result)
        print(json.dumps(result), flush=True)
    finally:
        vision.vision.close()


if __name__ == '__main__':
    main()
