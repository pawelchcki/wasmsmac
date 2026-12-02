#!/usr/bin/env python3
"""Measure original TRACE920 Workshop and linked Photon Evasive unit paint."""

import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import tempfile
import time
from contextlib import closing
from unittest.mock import patch

from PIL import ImageChops, ImageGrab

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from compare import read_json, validate_observations
from protocol import ProtocolError, fingerprint as typed_digest, load_request, probe_request, write_response
from state_trace import workshop_t920_photon_hovertank_production_original as production
from ui import classic_workshop_preview_locations_original as classic_motion
from ui import classic_workshop_locations_original as workshop_palette

HERE = Path(__file__).resolve().parent
STEM = 'workshop-t920-photon-art'
CASES = HERE / 'cases' / f'{STEM}.json'
DOCUMENT = HERE / f'{STEM}-contract.md'
PRODUCTION_ARCHIVE = HERE / 'observations' / 'smacx-gog-2.0-workshop-t920-photon-hovertank-production.json'
DESIGNS = ('recon-tank', 'photon-draft', 'photon-applied')
CATALOGUES = ('oak-photon-focused', 'build-photon-focused')
MAP_STAGES = ('birth-settled', 'first-east-move')
PHASES = (*DESIGNS, *CATALOGUES, *MAP_STAGES)
SIZE = [1024, 768]
PREVIEW = (420, 256, 607, 418)
ORBIT_SEARCH = (350, 174, 670, 488)
ORBIT = (356, 177, 667, 488)
STATIC_SEARCHES = {
    'recon-roster-icon': (318, 722, 382, 754),
    'photon-roster-icon': (390, 722, 454, 754),
    'armor-art': (250, 377, 342, 427),
    'recon-card-art': (181, 94, 303, 148),
    'photon-card-art': (585, 94, 709, 148),
    'unit-portrait': (40, 581, 120, 630),
}
paint, campaign = production.paint, production.campaign
hover, original, prior = production.hover, production.original, production.prior
palette = (classic_motion.BACKGROUND | workshop_palette.HIGHLIGHT |
           {workshop_palette.ROSTER_TEXT, workshop_palette.BLUE_ART})


def require(value, message):
    if not value:
        raise ProtocolError(message)


def fingerprint():
    digest = sha256(production.fingerprint().encode('ascii'))
    for path in (Path(__file__), CASES, DOCUMENT, PRODUCTION_ARCHIVE,
                 Path(classic_motion.__file__), Path(workshop_palette.__file__)):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def baseline(spec):
    suite, archive = read_json(production.CASES), read_json(PRODUCTION_ARCHIVE)
    case, = suite['cases']
    require((spec['production_case'], spec['production_archive_sha256'], spec['source_save_sha256'],
             spec['viewport_size'], spec['old_design_slot'], spec['new_design_slot'], spec['original_born_slot']) == (
                case['id'], campaign.digest(PRODUCTION_ARCHIVE), case['input']['save_sha256'], SIZE, 71, 72, 302) and archive['repeat'] == 2,
            'Original Photon art requires the exact accepted production archive')
    return case['input'], validate_observations(archive, suite)[case['id']]


def box_at(region, relative):
    return [value + region[index % 2] for index, value in enumerate(relative)]


def foreground(image, region, clear):
    pixels = list(image.getdata())
    mask = image.convert('L')
    mask.putdata([0 if pixel in clear else 255 for pixel in pixels])
    content = mask.getbbox()
    if content is None:
        return None, None
    if any(edge == limit for edge, limit in zip(content, (0, 0, *image.size), strict=True)):
        raise ProtocolError('Original art pixels reach the chosen measurement boundary')
    color = image.copy()
    color.putdata([pixel if present else (0, 0, 0) for pixel, present in zip(pixels, mask.getdata(), strict=True)])
    compact = color.crop(content)
    signature = sha256(compact.tobytes() + mask.crop(content).tobytes()).hexdigest()
    return box_at(region, content), signature


def measure_static(identity, region, frames, label, parent=None, selected=None):
    require(len(frames) == 1, f'Original {identity} changed during its no-input window')
    _, image = frames[0]
    content, signature = foreground(image, region, palette)
    entry = paint.element(identity, 'image', label, content or list(region),
                          'painted-foreground' if content else 'sampled-empty-region', parent, visible=content is not None)
    if selected is not None:
        entry['selected'] = selected
    return {**entry, 'art_sha256': signature, 'checked_stationary': True}


def measure_preview(frames, orbit, phase):
    center = [(orbit[0] + orbit[2]) // 2, (orbit[1] + orbit[3]) // 2]
    poses = []
    for timestamp, image in frames:
        content, signature = foreground(image, PREVIEW, classic_motion.BACKGROUND)
        require(content is not None and content[0] <= center[0] < content[2] and content[1] <= center[1] < content[3],
                f'Original {phase} preview pose is absent or leaves the measured orbit center')
        poses.append({'offset_ms': timestamp, 'silhouette_bounds': content, 'art_sha256': signature})
    return poses, {'preview_orbit_center_viewport_point': center, 'closed_foreground_in_all_samples': True}


def measure_blink(region, frames):
    sequence = [sha256(image.tobytes()).digest() for _, image in frames]
    counts = Counter(sequence)
    recurring = {key for key, count in counts.items() if count >= 2}
    require(len(recurring) == 2, 'Original selected actor patch lacks a pair of recurring paints')
    representative = {key: image for key, (_, image) in zip(sequence, frames, strict=True) if key in recurring}
    a, b = representative.values()
    extent = ImageChops.difference(a, b).getbbox()
    require(extent is not None and all(edge != limit for edge, limit in zip(extent, (0, 0, *a.size), strict=True)),
            'Original blink change region is absent or reaches its measurement boundary')
    expected = {sha256(frame.crop(extent).tobytes()).hexdigest() for frame in (a, b)}
    local = [sha256(frame.crop(extent).tobytes()).hexdigest() for _, frame in frames]
    updates = sum(before != after for before, after in zip(local, local[1:]))
    require(set(local) == expected and updates >= 4, 'Original measured blink region has additional or nonrecurring paint states')
    exact = box_at(region, extent)
    return {**paint.element('selected-actor-map-blink', 'animation', 'Selected unit map blink', exact,
                            'alternating-painted-difference', selected=True),
            'distinct_states': 2, 'recurrence_observed': True, 'state_sha256': sorted(expected)}


def samples(driver, boxes, anchors, spec):
    frames = {name: [] for name in boxes}
    pinned_anchors, previous = None, {}
    count = 0
    start = time.monotonic()
    duration = spec['quiet_sample_ms'] / 1000
    while time.monotonic() - start < duration:
        elapsed = round((time.monotonic() - start) * 1000)
        image = ImageGrab.grab(xdisplay=driver.env['DISPLAY']).convert('RGB')
        require(list(image.size) == SIZE, 'Original Photon paint sample has an unexpected viewport')
        signature = tuple(image.crop(box).tobytes() for box in anchors)
        if pinned_anchors is None:
            pinned_anchors = signature
        require(signature == pinned_anchors, 'Original caption or action paint changed during a quiet art window')
        for name, box in boxes.items():
            crop = image.crop(box)
            digest = sha256(crop.tobytes()).digest()
            if digest != previous.get(name):
                frames[name].append((elapsed, crop))
            previous[name] = digest
        count += 1
        time.sleep(spec['poll_pause_ms'] / 1000)
    require(count >= spec['minimum_polls_per_second'] * duration, 'Original Photon paint window is undersampled')
    return count, frames


def save_raw(vision, phase, boxes, frames, count):
    folder = vision.directory / ('art-' + phase)
    folder.mkdir(mode=0o700)
    witnesses = {}
    for name, captures in frames.items():
        entries = []
        for index, (elapsed, frame) in enumerate(captures):
            raw_file = folder / f'{name}-{index:03d}.png'
            frame.save(raw_file)
            entries.append({'elapsed_ms': elapsed, 'frame': raw_file.name, 'rgb_sha256': sha256(frame.tobytes()).hexdigest()})
        witnesses[name] = entries
    data = {'art_samples': witnesses, 'searches': {key: list(value) for key, value in boxes.items()}, 'polls': count}
    return folder, data


def stable_native(driver, vision, point):
    raw = original.native(driver)
    observed = hover.free.source.accepted.source.support.original_world(driver, vision.controller, raw)
    require(prior.traced_world(observed) == point['world'] and observed['prototype_registry'] == point['native_design_registry'] and
            production.city.energy.balances(driver) == point['all_faction_energy'],
            'Original native actor, world or design changes during a quiet paint window')
    if point.get('draft') is not None:
        with closing(original.NativeMemory(driver)) as memory:
            draft = hover.stock.read_draft(memory, 1)
        require(draft == point['draft'], 'Original Workshop draft changes during a quiet paint window')


class ArtRecorder:
    def __init__(self, spec):
        self.spec = spec
        self.trace = []

    def record(self, driver, vision, phase, point):
        if phase not in PHASES:
            return
        lookup = {item['id']: item for item in point['locations']['elements']}
        local = {}
        if phase in DESIGNS:
            regions = {name: STATIC_SEARCHES[name] for name in ('recon-roster-icon', 'photon-roster-icon', 'armor-art')}
            boxes = {'preview': PREVIEW, **regions}
            anchor_ids = ('preview-name', 'preview-cost', 'prototype-status', 'roster-4-label')
            anchors = [lookup[name]['bounds'] for name in anchor_ids]
            parent_tokens = ('roster-4', 'roster-5', 'armor')
            labels = ('Recon Tank roster icon', 'Photon Evasive roster icon', 'Photon Wall component art')
            selection = [lookup['roster-4']['selected'], lookup['roster-5']['selected'], None]
        elif phase in CATALOGUES:
            regions = {name: STATIC_SEARCHES[name] for name in ('recon-card-art', 'photon-card-art')}
            boxes = regions
            anchors = [lookup[name]['bounds'] for name in ('option-0-label', 'option-3-label')]
            parent_tokens = ('option-0', 'option-3')
            labels = ('Recon Tank production card art', 'Photon Evasive production card art')
            selection = [lookup['option-0']['selected'], lookup['option-3']['selected']]
        else:
            x, y = point['actor_viewport_point']
            regions = {'unit-portrait': STATIC_SEARCHES['unit-portrait']}
            boxes = {**regions, 'actor-blink': (x - 42, y - 69, x + 43, y + 13)}
            anchors = [lookup['unit-name']['bounds']]
            parent_tokens, labels, selection = (None,), ('Selected Photon Evasive portrait',), (True,)
            ids = point['world']['selection']
            require(ids == {'mode': 1, 'selected_native_slot': self.spec['original_born_slot']},
                    'Original living Photon actor is not selected at the paint capture')
            actor, = production.actors(point['world'], self.spec['new_design_slot'])
            local = {'selected_actor': actor, 'tile_xy': [actor['x'], actor['y']],
                     'actor_viewport_point': point['actor_viewport_point']}
        count, captured = samples(driver, boxes, anchors, self.spec)
        folder, private = save_raw(vision, phase, boxes, captured, count)
        campaign.write_json(folder / 'samples.private.json', private)
        elements = [measure_static(key, region, captured[key], label, parent, selected)
                    for (key, region), parent, label, selected in zip(regions.items(), parent_tokens, labels, selection, strict=True)]
        if phase in DESIGNS:
            base = production.replay.screenshot(vision.directory / f'{phase}.png', vision)
            actual_orbit = paint.bounds(base, ORBIT_SEARCH, workshop_palette.PREVIEW_ORBIT)
            require(actual_orbit == list(ORBIT), 'Original Photon Workshop orbit paint changed location')
            poses, motion = measure_preview(captured['preview'], actual_orbit, phase)
            private['preview_silhouettes'] = poses
            campaign.write_json(folder / 'samples.private.json', private)
            elements.extend((paint.element('preview-orbit', 'image', 'Workshop preview orbit', actual_orbit, 'painted-indicator'),
                             paint.element('preview-motion-search', 'region', 'Preview silhouette sampling region', list(PREVIEW),
                                           'framebuffer-sampling-region', 'preview-orbit')))
            local = {'draft': point['draft'], 'draft_preview': point['preview'], 'preview_motion': motion}
        elif phase in MAP_STAGES:
            elements.append(measure_blink(boxes['actor-blink'], captured['actor-blink']))
        else:
            local = {'offered_designs': [point['production_picker']['options'][index] for index in (0, 3)]}
        stable_native(driver, vision, point)
        row = {'id': phase, 'native_turn': point['native_turn'], 'viewport_size': SIZE,
               'locations': prior.location_set(elements), 'native_world_sha256': typed_digest(point['world']),
               'sample_duration_ms': self.spec['quiet_sample_ms'], **local}
        self.trace.append(row)
        print(f'Observed original paint {phase} in {count} polls', file=sys.stderr, flush=True)


def verify_lifecycle(rows):
    require(tuple(row['id'] for row in rows) == PHASES, 'Original Photon art phases differ')
    stages = [{element['id']: element for element in row['locations']['elements']} for row in rows]
    recon, draft, applied, offer, reoffer, birth, moved = stages
    require(not recon['armor-art']['visible'] and draft['armor-art'] == applied['armor-art'] and draft['armor-art']['visible'],
            'Original newly selected Photon Wall art does not persist through Apply')
    require(not recon['photon-roster-icon']['visible'] and not draft['photon-roster-icon']['visible'] and
            applied['photon-roster-icon']['visible'] and applied['photon-roster-icon']['selected'] and
            recon['recon-roster-icon'] == draft['recon-roster-icon'] and applied['recon-roster-icon']['visible'],
            'Original registered Photon roster icon or source icon timing differs')
    require(offer == reoffer and offer['recon-card-art']['art_sha256'] != offer['photon-card-art']['art_sha256'],
            'Original Photon production card art did not repeat or match its recorded design distinction')
    before, after = birth['selected-actor-map-blink']['bounds'], moved['selected-actor-map-blink']['bounds']
    require((before, after) == ([499, 268, 524, 294], [595, 268, 620, 294]) and
            birth['unit-portrait']['art_sha256'] != moved['unit-portrait']['art_sha256'],
            'Original selected Photon blink or different movement portrait lacks its measured placement')


def capture(args, spec, directory):
    setup, accepted = baseline(spec)
    art = ArtRecorder(spec)
    production_observe = production.observe

    class ObservedWorkshop(hover.PhotonTankVision):
        def observe(self, driver, phase, painter, modal=0, parts=None):
            point = super().observe(driver, phase, painter, modal, parts)
            art.record(driver, self, phase, point)
            return point

    def observed_production(driver, vision, phase, turn, modal, painter):
        point = production_observe(driver, vision, phase, turn, modal, painter)
        art.record(driver, vision, phase, point)
        return point

    # Keep the accepted game's route and observers intact and add measurements at their settled returns.
    with patch.object(hover, 'PhotonTankVision', ObservedWorkshop), patch.object(production, 'observe', observed_production):
        metadata, observed = production.capture(args, setup, directory)
    require(observed == accepted, 'Original no-input art samples change the accepted design-to-birth route')
    verify_lifecycle(art.trace)
    output = {'space': 'viewport-pixels-top-left', 'size': SIZE, 'source_production_case': spec['production_case'],
              'source_production_sha256': spec['production_archive_sha256'], 'source_production_outcome': observed['outcome'],
              'trace': art.trace}
    campaign.write_json(directory / 'completed-art-case.json', {'reference': metadata, 'output': output})
    return metadata, output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('assets', 'wine', 'inputs', 'artifacts'):
        parser.add_argument(f'--{key}', required=True, type=Path)
    args = parser.parse_args()
    request = load_request()
    require(request == probe_request(read_json(CASES)), 'Undeclared protected original Photon art case')
    case, = request['cases']
    require(shutil.disk_usage(tempfile.gettempdir()).free >= 4 * (2**30), 'Insufficient isolated original scratch')
    args.artifacts.mkdir(parents=True, mode=0o700, exist_ok=True)
    require(not args.artifacts.stat().st_mode & 0o077, 'Original Photon art requires owner-only artifacts')
    directory = Path(tempfile.mkdtemp(prefix=case['id'] + '-', dir=args.artifacts))
    before = fingerprint()
    metadata, output = capture(args, case['input'], directory)
    require(fingerprint() == before, 'Original Photon art source changed during capture')
    write_response(dict(metadata, contract=case['algorithm'], adapter_sha256=before),
                   [{'id': case['id'], 'status': 'ok', 'output': output}])


if __name__ == '__main__':
    main()
