#!/usr/bin/env python3
"""Verify a private campaign milestone with a fresh original Load Game process."""

import argparse
from contextlib import ExitStack
import json
from pathlib import Path
import shutil
import sys
import tempfile

SOURCE = Path(__file__).resolve()
sys.path.insert(0, str(SOURCE.parents[1]))

from protocol import ProtocolError
from state_trace import ai_rival_pods_original as pods, original, save_load_original as persistence
from state_trace.original_campaign_longitudinal import Campaign, CampaignVision, SITES, digest, write_json
from ui import save_load_locations_original as paint, workshop_research_auto_design_original as workshop


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--wine', required=True)
    parser.add_argument('--save-receipt', type=Path, required=True)
    parser.add_argument('--world-receipt', type=Path, required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    receipt, session = (json.loads(path.read_bytes()) for path in (args.save_receipt, args.world_receipt))
    checkpoint = session['state']['native']
    saved = Path(receipt['path'])
    if (args.artifacts.stat().st_mode & 0o077 or saved.stat().st_mode & 0o077 or saved.stat().st_size != receipt['byte_count']
            or digest(saved) != receipt['sha256'] or checkpoint['turn'] != receipt['native_turn']):
        raise ProtocolError('Original campaign fresh-load receipt premises differ')
    if shutil.disk_usage(tempfile.gettempdir()).free < 4 * (2**30):
        raise ProtocolError('Insufficient private space for a fresh original load')
    with ExitStack() as cleanup:
        menu, vision = original.base.FactionVision(), CampaignVision()
        cleanup.callback(menu.vision.close)
        cleanup.callback(vision.vision.close)
        driver = original.transport.base.ContextDriver(args.assets, args.wine, args.artifacts)
        cleanup.callback(driver.close)
        saves = driver.work / 'game/saves'
        saves.mkdir(mode=0o700, exist_ok=True)
        if any(path.is_file() and path.suffix.casefold() == '.sav' for path in saves.iterdir()):
            raise ProtocolError('Original fresh-load save directory already has an unrelated save')
        copied = saves / saved.name
        shutil.copyfile(saved, copied)
        if digest(copied) != receipt['sha256']:
            raise ProtocolError('Original fresh-load save copy changed bytes')
        maps = driver.work / 'game/maps'
        for path in maps.iterdir():
            if path.is_file() and path.suffix.casefold() == '.mp':
                path.unlink()
        (maps / 'PLANET.MP').write_bytes(pods.farm_resource_map(SITES))
        workshop.setup(driver, menu, vision, args.artifacts, 1)
        fresh_world = original.stable(driver, vision, args.artifacts / 'fresh-original-map.png', 45, 1)
        if fresh_world['turn'] == receipt['native_turn']:
            raise ProtocolError('Original fresh Load requires an independently initialized different native year')
        original.base.raw_key(driver, 'ctrl+l')
        load = args.artifacts / 'load-selector.png'
        persistence.wait_text(driver, vision, load, persistence.TITLE_BOX, 'LOAD')
        with vision.Image.open(load) as frame:
            controls = paint.buttons(frame.convert('RGB'), vision.vision, False)
        driver.click(425, 240)
        driver.snapshot(args.artifacts / 'load-selected.png')
        ok, = [row['bounds'] for row in controls if row['id'] == 'ok']
        driver.click((ok[0] + ok[2]) // 2, (ok[1] + ok[3]) // 2)
        summary = args.artifacts / 'load-summary.png'
        persistence.wait_text(driver, vision, summary, (375, 260, 655, 282), 'DIFFICULTY LEVEL: CITIZEN')
        with vision.Image.open(summary) as frame:
            rgb = frame.convert('RGB')
            summary_controls = paint.buttons(rgb, vision.vision, True)
            title = paint.text(rgb, (492, 308, 666, 329), paint.BLUE, vision.vision)
        if title != f"MISSION YEAR {receipt['year']}":
            raise ProtocolError('Original Load confirmation changed the saved year')
        ok, = [row['bounds'] for row in summary_controls if row['id'] == 'ok']
        driver.click((ok[0] + ok[2]) // 2, (ok[1] + ok[3]) // 2)
        loaded = original.stable(driver, vision, args.artifacts / 'reloaded-map.png', 45, receipt['native_turn'])
        write_json(args.artifacts / 'reloaded-world.private.json', loaded)
        equality = {name: loaded[name] == checkpoint[name] for name in checkpoint}
        scoped_state = Campaign(driver, vision, args.artifacts, saves).world(loaded)
        write_json(args.artifacts / 'reloaded-extended-world.private.json', scoped_state)
        additional = {name: scoped_state[name] == session['state'][name] for name in
                      ('queues', 'prototype_registry', 'world_tiles', 'entity_locations', 'all_faction_diplomacy')}
        prior_diplomacy = session['state']['all_faction_diplomacy']
        current_diplomacy = scoped_state['all_faction_diplomacy']
        diplomacy_fields = {key: current_diplomacy[key] == prior_diplomacy[key] for key in prior_diplomacy}
        report = dict(native_turn=loaded['turn'], year=receipt['year'], save_path=str(saved), save_sha256=receipt['sha256'],
                      executable_sha256=driver.metadata['executable_sha256'], fresh_process=True, exact_native_fields=equality,
                      exact_extended_fields=additional, exact_diplomacy_fields=diplomacy_fields,
                      dialog_peer_slot_before_after=[prior_diplomacy['peer_slot'], current_diplomacy['peer_slot']],
                      load_controls=controls, summary_controls=summary_controls, original_summary_year=title,
                      fresh_native_turn=fresh_world['turn'])
        write_json(args.artifacts / 'reload-receipt.private.json', report)
        if digest(saved) != receipt['sha256'] or digest(copied) != receipt['sha256'] or not all(equality.values()):
            raise ProtocolError(f'Original fresh reload differed in measured fields {equality}')
        print(json.dumps(report), flush=True)


if __name__ == '__main__':
    main()
