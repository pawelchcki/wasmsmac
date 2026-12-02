#!/usr/bin/env python3
"""List recorded element locations from the pinned original-game probes."""

import argparse
from collections import Counter
from itertools import chain
import json
from pathlib import Path
import re
import sys

from compare import read_json
from state_trace.garden_riot_locations import garden_riot_locations
from state_trace.original_clean_reactor_locations import clean_reactor_workshop_locations
from state_trace.habitation_dome_availability import original_locations as habitation_dome_locations
from state_trace.lal_organic_council_locations import lal_organic_council_locations
from state_trace.new_jerusalem_campaign_locations import new_jerusalem_campaign_locations
from state_trace.original_resonance_locations import resonance_workshop_locations
from state_trace.original_route_locations import (
    RECOVERED_APPLIED_GRAVITONICS_SOURCE, RECOVERED_ARMOR_CANCEL_SOURCE, RECOVERED_BIO_ENGINEERING_SOURCE,
    RECOVERED_CAPITAL_HAZE_SOURCE, RECOVERED_CENTAURI_EMPATHY_SOURCE, RECOVERED_CROPS_SOURCE,
    RECOVERED_EPIDEMIC_SOURCE, RECOVERED_GAIAN_GROWTH_SOURCES, RECOVERED_LATE_MARKET_SOURCE,
    RECOVERED_STASIS_GARRISON_SOURCE,
    RECOVERED_XENOEMPATHY_SOURCE,
    RECOVERED_BOOM_EXPIRY_SOURCE, RECOVERED_CYBERNETIC_SOURCE, RECOVERED_DIGITAL_SENTIENCE_SOURCE,
    RECOVERED_FIELD_MODULATION_SOURCE, RECOVERED_GRAVSHIP_SOURCE, RECOVERED_HAIL_SOURCE,
    RECOVERED_HERCULES_MARKET_SOURCE, RECOVERED_HERCULES_RECESSION_SOURCE, RECOVERED_MARKET_DEADLINES_SOURCE,
    RECOVERED_MMI_SOURCE, RECOVERED_NESSUS_ASTEROID_SOURCE, RECOVERED_NETWORK_NODE_SOURCE, RECOVERED_OAK_STOCK_SOURCE,
    RECOVERED_NETWORK_OVERLOAD_SOURCE,
    RECOVERED_OAK_GRAVSHIP_SOURCE, RECOVERED_OAK_ROLLOVER_SOURCE, RECOVERED_OAK_THRESHOLD_SOURCE,
    RECOVERED_REPEAT_SUNSPOT_SOURCE, RECOVERED_RESEARCH_SOURCE, RECOVERED_RESERVE_SOURCE,
    RECOVERED_SENTIENT_ECONOMETRICS_SOURCE, RECOVERED_SUNSPOT_SOURCE,
    RECOVERED_VACCINE_SOURCE,
    acknowledged_campaign_locations, asteroid_campaign_locations, dual_workshop_campaign_locations,
    gaian_relocation_campaign_locations,
    lal_barter_campaign_locations, pact_break_campaign_locations, post_retirement_campaign_locations,
    prometheus_campaign_locations, recovered_campaign_locations, recovered_save_campaign_locations,
    retirement_campaign_locations,
    rival_expansion_campaign_locations, solar_flare_campaign_locations, sunspot_campaign_locations,
    university_elimination_campaign_locations, weather_paradigm_campaign_locations,
    workshop_air_campaign_locations, workshop_probe_campaign_locations, workshop_role_progress_locations,
)
from ui.spatial import VIEWPORT_SPACE


ROOT = Path(__file__).resolve().parent
ORIGINALS = {
    '0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01': 'classic',
    '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf': 'alien-crossfire',
}
UNSPECIFIED = 'unspecified-recorded-space'
LOCAL = 'original-element-local'
NATIVE = 'original-native-unqualified'
HUD_LOCAL = 'original-hud-local'
MAP_TILE = 'original-map-tile'
CAMERA_PIXEL = 'original-map-camera-pixel-origin'
GEOMETRY_FIELDS = {
    'frame', 'paint', 'plate', 'icon', 'glyph_span', 'bar_track', 'bar_fill',
    'chart_area', 'graph_area',
    'field_outline', 'focus_outline', 'track', 'thumb', 'selection',
    'card', 'checkbox', 'decrease', 'down', 'faction_emblem', 'field', 'fill',
    'flag', 'glyph', 'highlight', 'left_connector', 'local_surface', 'lock',
    'increase', 'pane', 'panel', 'portrait', 'right_connector', 'sprite', 'up',
    'scroll_up', 'scroll_down', 'scroll_thumb', 'left_controls', 'right_controls',
    'unselected_glyph_lines', 'selected_rows', 'card_paint_lines', 'text_lines', 'quote_lines', 'glyph_lines',
    'effect_lines', 'detail_lines', 'message_lines', 'reason_lines', 'content_bands', 'covered_regions',
    'supported_icons', 'thumbnail', 'minus_glyph',
}
GEOMETRY_GROUPS = {
    'panes', 'pane_bounds', 'controls', 'side_buttons', 'buttons', 'rectangles',
    'battle_rectangles', 'queue_rows', 'painted_button_bounds', 'painted_controls',
    'hud_controls', 'render_checks', 'local_bounds', 'button_local_bounds', 'icons',
    'arrows', 'campaign_footer', 'city_arrows', 'frames', 'quote_controls',
}
MEASURED_FIELDS = {
    'art': {'book', 'divider'},
    'breakthrough': {'illustration'},
    'commlink': {'council'},
    'commlink_paint': {'council'},
    'contact_ui': {'council'},
    'content': {'green_marker'},
    'defense_pods': {'lines'},
    'description': {'lines'},
    'dialog': {'filename_field', 'filename_selection', 'illustration'},
    'introduction': {'pointer'},
    'locations': {'description', 'illustration', 'pointer', 'turn_complete'},
    'main_paint': {'vote'},
    'orbital_view': {'globe'},
    'paint': {
        'base_flag', 'cancel', 'category_separator', 'change-production', 'city-name', 'council',
        'edit_base', 'emblem', 'forecast_track', 'governor', 'governor-build', 'governor-conquer',
        'governor-discover', 'governor-explore', 'governor-next', 'governor-previous', 'icon_delta',
        'menu_control', 'ok', 'picker/cancel', 'picker/help', 'picker/ok', 'picker/workshop',
        'production-pane', 'production_grid', 'psych-tab', 'rename', 'resource-tab', 'support-tab',
        'second_row', 'title_bar', 'vote',
    },
    'presentation': {'edit_base', 'ok'},
    'production': {'grid', 'illustration'},
    'rover': {'turn_complete'},
    'row': {'citizen_portrait'},
    'rows': {'selection_edge', 'separator'},
    'satellite_summary': {'lines'},
    'scout': {'faction_flag'},
    'seats': {'emblem'},
    'stock_grid': {'cells'},
    'world_map': {'green_marker'},
}
SPACE_FIELDS = ('coordinate_space', 'bounds_space', 'pixel_space', 'space')
TILE_FIELDS = {
    'base_tile', 'bloom_tile', 'facility_location', 'hive_scout_tile', 'native_encounter_xy', 'native_tile',
    'painted_tile', 'scout_tile', 'shore_tile', 'source_tile_xy', 'target_tile', 'target_tile_xy', 'tile', 'tile_xy',
    'top_left_tile_xy', 'xy',
}
ACTOR_GROUPS = {'bases': 'base', 'units': 'unit'}
NAMED_CITY_TILE_GROUPS = {
    'city', 'capital', 'city_facilities', 'gaian_cities', 'headquarters', 'epidemic_city',
    'notice_city', 'riot_city', 'specialist_anomalies',
}
TILE_TABLES = {'tiles', 'changed_tiles_before', 'changed_tiles_after'}
# These state-trace recorders retain rows from world_locations_original without
# its tile_columns header. Other route and tile fields use different layouts.
PACKED_ROUTE_PROFILES = {
    'ai-supply-crawler-home-nutrients-v1', 'ai-crawler-minerals-v1',
    'ai-crawler-energy-v1', 'ai-crawler-resource-loss-v1',
}
PACKED_UNIVERSITY_PROFILES = {
    'ai-hive-reinforcement-v1', 'ai-original-unit-design-v1', 'ai-spartan-recon-use-v1',
    'ai-spartan-rover-v1', 'ai-unit-design-unlock-v1', 'ai-university-physics-completion-v1',
    'ai-university-research-variant-v1', 'ai-university-social-completion-v1',
}
NATIVE_TILE_GROUPS = {'tiles', 'local_tiles'}
TILE_POINT_LISTS = {
    ('events', 'tiles'), ('initial_tile_census', 'mineral_sites_xy'),
    ('maps_shared', 'gaia'), ('maps_shared', 'hive'), ('shared_tiles', 'gaia'), ('shared_tiles', 'hive'),
    ('terrain', 'fungus_tiles'), ('terrain', 'land_to_water'), ('terrain', 'water_to_land'),
}
ELEMENT_FLAGS = (
    'local_visible', 'subtree_visible', 'visible', 'selected', 'highlighted', 'checked',
    'focused', 'locked', 'enabled', 'disabled', 'clipped',
)
# The record adapters establish these spaces outside the geometry node.
RECTANGLE_SOURCE_SPACES = {
    ('map_reserves_before', 'bounds'): VIEWPORT_SPACE,
    ('obsolete_banner', 'visible_bounds'): VIEWPORT_SPACE,
    ('initial_mineral_income', 'bounds'): VIEWPORT_SPACE,
    ('remove_fungus', 'bounds'): VIEWPORT_SPACE,
    ('remove_fungus', 'glyph_bounds'): VIEWPORT_SPACE,
    ('remove_fungus', 'right_glyph_bounds'): VIEWPORT_SPACE,
    ('commlink_window', 'bounds'): NATIVE,
    ('painted_home', 'bounds'): VIEWPORT_SPACE,
}


# These original capture adapters use a fixed 1024×768 display.
TRANCE_ALLOCATION_CONTRACT = 'reference.workshop_t1160_trance_allocation.v1'
CLASSIC_PAIRED_UI_CONTRACTS = {'ui.classic_music_toggle.v1', 'ui.classic_queue_replace.v1',
                               'ui.classic_laboratory_datalinks.v1', 'ui.classic_research_priorities.v1'}
CLASSIC_OPPONENT_OPENING_CONTRACT = 'ui.classic_opponent_opening.v1'
CLASSIC_RIVAL_FOUNDING_CONTRACTS = {'ui.classic_rival_founding.v1', 'ui.classic_rival_founding_cadence.v1'}
QUANTUM_DRAFT_CANCEL_CONTRACT = 'reference.workshop_t1180_quantum_draft_cancel.v1'
QUANTUM_TWO_PROJECTS_CONTRACT = 'reference.workshop_t1180_quantum_two_projects.v1'
QUANTUM_WAITING_PROJECT_CONTRACT = 'reference.workshop_t1180_quantum_waiting_project.v1'
QUANTUM_WAITING_NO_CONTRACT = 'reference.workshop_t1180_quantum_waiting_no.v1'
CAPITAL_QUEUE_EDIT_CONTRACT = 'reference.workshop_t1180_capital_queue_edit.v1'
CAPITAL_QUEUE_CANCEL_CONTRACT = 'reference.workshop_t1180_capital_queue_cancel.v1'
CAPITAL_QUEUE_CAPACITY_CONTRACT = 'reference.workshop_t1180_capital_queue_capacity.v1'
CAPITAL_QUEUE_MIDDLE_CONTRACT = 'reference.workshop_t1180_capital_queue_middle.v1'
CAPITAL_QUEUE_SAVE_CONTRACT = 'reference.workshop_t1180_capital_queue_save.v1'
NAMED_REACTOR_CONTRACT = 'reference.workshop_t1180_named_reactor.v1'
WORKSHOP_ROLE_ABILITY_CONTRACT = 'reference.workshop_t1180_role_ability.v1'
WORKSHOP_ROLE_APPLY_CONTRACT = 'reference.workshop_t1180_role_apply.v1'
WORKSHOP_ROLE_PROGRESS_CONTRACT = 'reference.workshop_t1180_role_progress.v1'
MILITARY_TERRAFORMING_CONTRACT = 'reference.workshop_t950_military_terraforming.v1'
ECHELON_MIRROR_CONTRACT = 'reference.workshop_t950_echelon_mirror.v1'
QUANTUM_DRAFT_TITLE_GEOMETRY = Path('state_trace/workshop-t1180-quantum-draft-title-geometry.json')
WORKSHOP_SAVE_LOAD_CONTRACTS = {
    TRANCE_ALLOCATION_CONTRACT,
    'reference.workshop_quantum_reactor.v1',
    QUANTUM_DRAFT_CANCEL_CONTRACT,
    'reference.workshop_t1180_quantum_apply_no.v1',
    'reference.workshop_t1180_quantum_apply_yes.v1',
    'reference.workshop_t1180_quantum_apply_all.v1',
    QUANTUM_TWO_PROJECTS_CONTRACT,
    QUANTUM_WAITING_PROJECT_CONTRACT,
    QUANTUM_WAITING_NO_CONTRACT,
    CAPITAL_QUEUE_EDIT_CONTRACT,
    CAPITAL_QUEUE_CANCEL_CONTRACT,
    CAPITAL_QUEUE_CAPACITY_CONTRACT,
    CAPITAL_QUEUE_MIDDLE_CONTRACT,
    NAMED_REACTOR_CONTRACT,
    WORKSHOP_ROLE_ABILITY_CONTRACT,
    WORKSHOP_ROLE_APPLY_CONTRACT,
    WORKSHOP_ROLE_PROGRESS_CONTRACT,
    'reference.workshop_t1070_dome_queue.v1',
    'reference.workshop_t1070_dome_workforce.v1',
    'reference.workshop_t1070_dome_overlap.v1',
    'reference.workshop_t1070_dome_transfer.v1',
    'reference.workshop_t1070_dome_hurry_shortfall.v1',
    'reference.workshop_t1070_dome_hurry_partial_cancel.v1',
    'reference.workshop_t1070_dome_governor_production.v1',
    'reference.workshop_t1070_dome_governor_enable.v1',
    'reference.workshop_t1070_dome_governor_off.v1',
}

DOME_RADIUS_CONTRACTS = {
    'reference.workshop_t1070_dome_workforce.v1',
    'reference.workshop_t1070_dome_overlap.v1',
}
DOME_TRANSFER_CONTRACT = 'reference.workshop_t1070_dome_transfer.v1'
DOME_HURRY_CONTRACTS = {
    'reference.workshop_t1070_dome_hurry_shortfall.v1',
    'reference.workshop_t1070_dome_hurry_partial_cancel.v1',
}

FIXED_VIEWPORT_CONTRACTS = {
    'reference.workshop_deep_radar.v1',
    'reference.workshop_fungicide_tanks.v1',
    'reference.workshop_super_former.v1',
    'ui.classic_dogpile_home_slots.v1',
    'ui.classic_hq_reports.v1',
    'ui.classic_workshop_laser_obsolete.v1',
    'ui.classic_workshop_laser_production.v1',
    'ui.colony_founding_audio.v1',
    'game.original_sunspot_reload.v1',
}


FORMER_CONTROL_TRACE_CONTRACTS = {
    'state_trace.gaian_compound_former.v1',
    'state_trace.gaian_former_aquifer_and_mine.v1',
    'state_trace.gaian_former_construction_to.v1',
    'state_trace.gaian_former_automation.v1',
    'state_trace.classic_former_work.v1',
    'state_trace.classic_former_automation.v1',
    'state_trace.classic_former_tube_completion.v1',
    'state_trace.classic_former_activation.v1',
}
LAND_FORMER_HEIGHT_CONTRACTS = {
    'state_trace.land_former_height_raise.v1',
    'state_trace.land_former_height_lower.v1',
    'state_trace.land_former_height_level.v1',
}


TRACE_CLICK_CONTRACTS = {
    'ui.workshop_sea_fungus.v1',
    'ui.workshop_sea_floor_raise.v1',
    'ui.classic_sea_former_fungus.v1',
    MILITARY_TERRAFORMING_CONTRACT,
    ECHELON_MIRROR_CONTRACT,
    TRANCE_ALLOCATION_CONTRACT,
    'reference.workshop_quantum_reactor.v1',
    QUANTUM_DRAFT_CANCEL_CONTRACT,
    'reference.workshop_t1180_quantum_apply_no.v1',
    'reference.workshop_t1180_quantum_apply_yes.v1',
    'reference.workshop_t1180_quantum_apply_all.v1',
    QUANTUM_TWO_PROJECTS_CONTRACT,
    QUANTUM_WAITING_PROJECT_CONTRACT,
    QUANTUM_WAITING_NO_CONTRACT,
    CAPITAL_QUEUE_EDIT_CONTRACT,
    CAPITAL_QUEUE_CANCEL_CONTRACT,
    CAPITAL_QUEUE_CAPACITY_CONTRACT,
    CAPITAL_QUEUE_MIDDLE_CONTRACT,
    NAMED_REACTOR_CONTRACT,
    WORKSHOP_ROLE_ABILITY_CONTRACT,
    WORKSHOP_ROLE_APPLY_CONTRACT,
    WORKSHOP_ROLE_PROGRESS_CONTRACT,
    CAPITAL_QUEUE_SAVE_CONTRACT,
    'reference.workshop_cityless.v1',
    'reference.workshop_plasma_probe.v1',
    'reference.workshop_t700_free_upgrade.v1',
    'reference.workshop_t700_paid_upgrade.v1',
    'reference.workshop_t700_needlejet_production.v1',
    'reference.workshop_t700_needlejet_sortie.v1',
    'reference.workshop_t770_fungicidal_formers.v1',
    'reference.workshop_t810_aerospace_production.v1',
    'reference.workshop_t820_spaceflight_catalogues.v1',
    'reference.workshop_t850_silksteel_armor.v1',
    'reference.workshop_t850_silksteel_production.v1',
    'reference.workshop_t880_photon_wall.v1',
    'reference.workshop_t880_photon_funded_production.v1',
    'reference.workshop_t910_algorithmic_probe.v1',
    'reference.workshop_t910_algorithmic_funded_production.v1',
    'reference.workshop_t920_photon_hovertank.v1',
    'reference.workshop_t920_photon_hovertank_production.v1',
    'reference.workshop_t930_paradrop_artillery_presets.v1',
    'reference.workshop_t930_shard_battery_targeting.v1',
    'reference.workshop_t930_shard_battery_recovery.v1',
    'reference.workshop_t950_super_former_stock.v1',
    'reference.workshop_t950_soil_enricher.v1',
    'reference.workshop_t950_condenser.v1',
    'reference.workshop_t950_terraform_cancel.v1',
    'reference.workshop_t950_terraform_restart.v1',
    'reference.workshop_t950_land_raise_shortfall.v1',
    'reference.workshop_t950_thermal_borehole.v1',
    'reference.workshop_t1070_dome_queue.v1',
    'reference.workshop_t1070_dome_workforce.v1',
    'reference.workshop_t1070_dome_overlap.v1',
    'reference.workshop_t1070_dome_transfer.v1',
    'reference.workshop_t1070_dome_hurry_shortfall.v1',
    'reference.workshop_t1070_dome_hurry_partial_cancel.v1',
    'reference.workshop_t1070_dome_governor_production.v1',
    'reference.workshop_t1070_dome_governor_enable.v1',
    'reference.workshop_t1070_dome_governor_off.v1',
    'game.children_of_earth_aerospace_replay.v1',
    'game.ai_late_recycling_tanks.v1',
    'game.ai_late_hab_complex.v1',
    'game.ai_late_rover_formers.v1',
    'game.ai_late_rover_solar.v1',
    'game.children_of_earth_perimeter_defense.v1',
    'game.children_of_earth_second_city.v1',
    'reference.thorny_vineyard_production.v1',
    'reference.thorny_vineyard_funded_production.v1',
    'game.ai_late_asteroid.v1',
    'game.ai_late_dust_expiry.v1',
    'game.ai_late_solar_flares.v1',
    'game.ai_late_nexus_race.v1',
    'game.ai_late_riot_remedy.v1',
    'game.chiron_preserve_found.v1',
    'game.chiron_preserve_turn_replay.v1',
    'reference.thorny_vineyard_sensor.v1',
    'game.recon_speeder_deployment.v1',
    'game.hive_datalinks_morgan_replay.v1',
}

# These clicks have receipt coordinates and no recorded control ID.
UNNAMED_TRACE_CLICK_LABELS = {
    'game.children_of_earth_aerospace_replay.v1': {
        'before-capital-located': 'Open Children of Earth',
        'postinstall-capital-located': 'Open Children of Earth',
    },
    'game.ai_late_riot_remedy.v1': {'before-worker': 'Open worker jobs'},
    'game.ai_late_rover_solar.v1': {'loaded': 'Select Rover Formers'},
    'game.children_of_earth_perimeter_defense.v1': {'activate': 'Select stack on map'},
}


# This adapter checks every captured presentation frame before measuring it.
RECORDED_PRESENTATION_VIEWPORTS = {
    ('ai-hive-probe-hunter-seeker-v1', 'original-hunter-seeker-capital-rival-probe-route'): (1024, 768),
}


def is_rectangle(value):
    return (isinstance(value, list) and len(value) == 4 and all(type(n) is int for n in value)
            and value[0] < value[2] and value[1] < value[3])


def json_pointer(parts):
    return '/' + '/'.join(str(part).replace('~', '~0').replace('/', '~1') for part in parts)


def rectangle_field(key):
    return (isinstance(key, str) and
            (key in GEOMETRY_FIELDS or key == 'bounds' or key.endswith((
                '_bounds', '_frame', '-frame', '_rect', '_rectangle', '_outline',
                '_paint', '_arrow', '-arrow', '_glyphs', '-glyphs', '_button', '-control', '_pane',
                '_panel', '_sprite', '_icon', '_plate',
            ))))


def known_space(key, parent_key, inherited):
    if key in ('viewport_bounds', 'native_commlink_button'):
        return VIEWPORT_SPACE
    if key in ('local_bounds', 'button_local_bounds', 'local_surface'):
        return LOCAL
    if key == 'native_bounds' or key.startswith('native_'):
        return NATIVE
    if parent_key == 'battle_rectangles':
        return HUD_LOCAL
    if inherited == UNSPECIFIED:
        return RECTANGLE_SOURCE_SPACES.get((parent_key, key), inherited)
    return inherited


def point_space(key, parent_key, node, value):
    if not isinstance(value, list) or len(value) != 2 or any(type(n) is not int for n in value):
        return None
    if (key in ('asset_origin', 'forecast_marker_start', 'oak_center_xy', 'capital_center_xy')
            or key.endswith('_viewport_point')
            or (key == 'xy' and 'gray' in node)):
        return VIEWPORT_SPACE
    if key == 'viewport_point' and all(field in node for field in ('after', 'control', 'control_bounds')):
        return VIEWPORT_SPACE
    if (parent_key, key) == ('capital_hit', 'point') and is_rectangle(node.get('camera_linked_bounds')):
        return VIEWPORT_SPACE
    if key.endswith('_local_point') and node.get('space') == LOCAL:
        return LOCAL
    if (key == 'projected_center' and 'tile_xy' in node
            and ('after_terrain_pixels' in node or (node.get('sampled') is True and is_rectangle(node.get('sample_bounds'))))):
        return VIEWPORT_SPACE
    if key == 'selection_origin' and parent_key == 'initial_name':
        return VIEWPORT_SPACE
    if key in TILE_FIELDS or (key == 'cursor' and parent_key == 'native'):
        return None if key == 'native_encounter_xy' and value == [-1, -1] else MAP_TILE
    if ((parent_key, key) in (('tile', 'coordinates'), ('painted_home_match', 'world_tile'))
            or (parent_key == 'battle_plans' and key in ('hive_scout_position', 'university_scout_position'))
            or (parent_key == 'pact_withdrawal' and key in ('position_before', 'position_after'))
            or (parent_key == 'cargo_post_sea_fall_trace' and key in ('scout_start', 'scout_end'))):
        return MAP_TILE
    if key == 'position' and type(node.get('owner_slot')) is int and type(node.get('slot')) is int:
        return MAP_TILE
    if key == 'pixel_origin_xy' or (key == 'pixel_origin' and parent_key == 'camera' and 'target_tile' in node):
        return CAMERA_PIXEL
    return None


def tile_coordinate_columns(table):
    columns = table.get('tile_columns')
    if isinstance(columns, list) and columns.count('x') == columns.count('y') == 1:
        return [columns.index('x'), columns.index('y')]
    return None


def packed_tile_field(profile, path):
    if not profile or len(path) != 5 or path[0] != 'checkpoints' or type(path[1]) is not int or path[2] != 'state':
        return False
    group, key = path[3:]
    return (
        (profile in PACKED_ROUTE_PROFILES and (group, key) == ('terrain', 'route_tiles'))
        or (profile in PACKED_UNIVERSITY_PROFILES and group == 'university_locations'
            and key in ('city_tile', 'scout_tile'))
        or (profile == 'ai-peacekeeper-sensor-v1' and (group, key) == ('sensor_native', 'target_tile_record'))
    )


def packed_tile_point(row):
    if not isinstance(row, list) or len(row) != 11 or any(type(n) is not int for n in row):
        return None
    offset, x, y = row[:3]
    # Native 40x80 staggered grid with 20 records per row and a 44-byte stride.
    if 0 <= x < 40 and 0 <= y < 80 and x % 2 == y % 2 and offset == 44 * (20 * y + x // 2):
        return [x, y]
    return None


def direct_worker_path(path):
    return len(path) >= 3 and path[-3] == 'trace' and path[-1] == 'worker'


def walk_geometry(node, kinds, path=(), space=UNSPECIFIED, label=None, checkpoint=None, *, packed_profile=None):
    parent_key = path[-1] if path else ''
    if isinstance(node, dict):
        space = next((node[key] for key in SPACE_FIELDS if isinstance(node.get(key), str)), space)
        # The shared in-game menu reader measures these directly in the screenshot.
        if (space == UNSPECIFIED and parent_key == 'menu' and isinstance(node.get('headers'), list)
                and is_rectangle(node.get('menu_bounds')) and 'child' in node):
            space = VIEWPORT_SPACE
        painted_label = node.get('label')
        if isinstance(painted_label, dict):
            painted_label = painted_label.get('label')
        if isinstance(painted_label, str):
            label = painted_label
        else:
            label = next((node[key] for key in ('element', 'name', 'text', 'entity_id', 'id', 'prototype_name')
                          if isinstance(node.get(key), str)), label)
        action = node.get('action')
        phase = action.get('id', node.get('id')) if isinstance(action, dict) else node.get('id')
        series = path[-2] if len(path) >= 2 and type(parent_key) is int else None
        is_checkpoint = series in ('trace', 'checkpoints', 'setup', 'boundary', 'calendar')
        if is_checkpoint and phase is None:
            phase = node.get('phase', node.get('after_action'))
            if series == 'calendar' and type(node.get('year')) is int:
                phase = f"MY{node['year']}"
        if isinstance(phase, str) and (is_checkpoint or 'locations' in node or 'state' in node):
            checkpoint = phase
        if parent_key == 'painted_home_match' and isinstance(node.get('checkpoint'), str):
            checkpoint = node['checkpoint']
        recorded_points = 'point' in kinds and not any(part in ('action', 'input', 'fixture') for part in path)
        slotted_actor = len(path) >= 2 and path[-2] in ACTOR_GROUPS and 'owner' in node
        native_tile = (len(path) >= 2 and path[-2] in NATIVE_TILE_GROUPS
                       and type(node.get('address_offset_bytes')) is int)
        worked_tile = len(path) >= 2 and path[-2] == 'worked_tiles' and type(node.get('bit')) is int
        direct_worker = (direct_worker_path(path) and type(node.get('runtime_id')) is int
                         and type(node.get('prototype_id')) is int and type(node.get('owner')) is int)
        if recorded_points and (slotted_actor or direct_worker or native_tile or worked_tile):
            point = [node.get('x'), node.get('y')]
            if all(type(coordinate) is int and coordinate >= 0 for coordinate in point):
                point_label = label
                if native_tile or worked_tile:
                    tile_name = 'Worked tile' if worked_tile else 'Tile'
                    point_label = f'{tile_name} ({point[0]},{point[1]})'
                yield 'point', path, point_label, checkpoint, MAP_TILE, point
        section = path[-2] if len(path) >= 2 and type(parent_key) is int else parent_key
        measured = MEASURED_FIELDS.get(section, ())
        for key, value in node.items():
            child_path = (*path, key)
            entry_space = known_space(key, parent_key, space)
            if ('rectangle' in kinds and (rectangle_field(key) or parent_key in GEOMETRY_GROUPS or key in measured)
                    and is_rectangle(value)):
                yield 'rectangle', child_path, label, checkpoint, entry_space, value
            elif recorded_points and (position := point_space(key, parent_key, node, value)):
                yield 'point', child_path, label, checkpoint, position, value
            elif (recorded_points and 'tile_columns' not in node and packed_tile_field(packed_profile, child_path)
                  and (point := packed_tile_point(value)) and key != 'route_tiles'):
                yield 'point', child_path, label, checkpoint, MAP_TILE, point
            elif (recorded_points and key == 'route_tiles' and 'tile_columns' not in node
                  and packed_tile_field(packed_profile, child_path) and isinstance(value, list)):
                for index, row in enumerate(value):
                    row_path = (*child_path, index)
                    if point := packed_tile_point(row):
                        yield 'point', row_path, f'Tile ({point[0]},{point[1]})', checkpoint, MAP_TILE, point
                    else:
                        yield from walk_geometry(row, kinds, row_path, entry_space, label, checkpoint,
                                                 packed_profile=packed_profile)
            elif (recorded_points and key in TILE_TABLES and isinstance(value, list)
                  and (columns := tile_coordinate_columns(node))):
                for index, row in enumerate(value):
                    if not isinstance(row, list) or len(row) <= max(columns):
                        continue
                    coordinates = [row[column] for column in columns]
                    if all(type(n) is int and n >= 0 for n in coordinates):
                        x, y = coordinates
                        yield 'point', (*child_path, index), f'Tile ({x},{y})', checkpoint, MAP_TILE, coordinates
            else:
                yield from walk_geometry(value, kinds, child_path, entry_space, label, checkpoint,
                                         packed_profile=packed_profile)
    elif isinstance(node, list):
        names = (part for part in reversed(path) if isinstance(part, str))
        container_key, parent_key = next(names, ''), next(names, '')
        measured = MEASURED_FIELDS.get(parent_key, ())
        tile_points = ('point' in kinds and (parent_key, container_key) in TILE_POINT_LISTS
                       and not any(part in ('action', 'input', 'fixture') for part in path))
        for index, item in enumerate(node):
            child_path = (*path, index)
            if ('rectangle' in kinds and (container_key in GEOMETRY_GROUPS or rectangle_field(container_key)
                                          or container_key in measured)
                    and is_rectangle(item)):
                yield 'rectangle', child_path, label, checkpoint, space, item
            elif (tile_points and isinstance(item, list) and len(item) == 2
                  and all(type(n) is int and n >= 0 for n in item)):
                yield 'point', child_path, f'Tile ({item[0]},{item[1]})', checkpoint, MAP_TILE, item
            else:
                yield from walk_geometry(item, kinds, child_path, space, label, checkpoint,
                                         packed_profile=packed_profile)


def walk_rectangles(node):
    for _, *rectangle in walk_geometry(node, ('rectangle',)):
        yield tuple(rectangle)


def recorded_viewport_size(node):
    keys = ('viewport_size', 'viewport')
    if 'size' in node and any(node.get(field) == VIEWPORT_SPACE for field in SPACE_FIELDS):
        keys = (*keys, 'size')
    for key in keys:
        size = node.get(key)
        if isinstance(size, list) and len(size) == 2 and all(type(value) is int and value > 0 for value in size):
            return size
    return None


def element_metadata(output, path, space):
    owner = output
    node = output
    viewport_size = None
    for part in path:
        if isinstance(node, dict):
            owner = node
            if space == VIEWPORT_SPACE:
                viewport_size = recorded_viewport_size(node) or viewport_size
                if part == 'native_geometry' and isinstance(node.get('paint'), dict):
                    # The paired screenshot and native widget tree share one viewport.
                    viewport_size = recorded_viewport_size(node['paint']) or viewport_size
        node = node[part]
    if isinstance(node, dict):
        owner = node
        if space == VIEWPORT_SPACE:
            viewport_size = recorded_viewport_size(node) or viewport_size
    metadata = {}
    if flags := {key: owner[key] for key in ELEMENT_FLAGS if type(owner.get(key)) is bool}:
        metadata['element_state'] = flags
    if type(owner.get('native_id')) is int:
        metadata['native_id'] = owner['native_id']
    if viewport_size:
        metadata['viewport_size'] = viewport_size
    return metadata


def at_path(output, path):
    for part in path:
        output = output[part]
    return output


def actor_details(output, path):
    projected_tile = len(path) >= 4 and path[-4] == 'entity_locations' and path[-1] == 'tile'
    parent = path[-2] if len(path) >= 2 else None
    container = path[-3] if len(path) >= 3 and type(parent) is int else parent
    named_city = path[-1:] == ('tile_xy',) and container in NAMED_CITY_TILE_GROUPS
    city_tile = named_city or path[-2:] == ('oak', 'tile')
    nearby_unit = path[-1:] == ('tile_xy',) and container == 'nearby_actors'
    coordinate_field = path and path[-1] in ('position', 'xy')
    actor_path = path[:-1] if projected_tile or city_tile or nearby_unit or coordinate_field else path
    actor_group = actor_path[-2] if len(actor_path) >= 2 else None
    if city_tile:
        actor_kind = 'base'
    elif nearby_unit or direct_worker_path(path):
        actor_kind = 'unit'
    else:
        actor_kind = ACTOR_GROUPS.get(actor_group)
    if not actor_kind:
        return None
    row = at_path(output, actor_path)
    if not isinstance(row, dict):
        return None
    owner = row.get('owner_slot', row.get('owner'))
    if isinstance(owner, str) and owner.startswith('player:') and owner[7:].isdigit():
        owner = int(owner[7:])
    if type(owner) is not int:
        return None
    actor = {'kind': actor_kind, 'owner_slot': owner}
    slot = row.get('runtime_id', row.get('native_slot', row.get('slot', row.get('base_slot'))))
    if type(slot) is int:
        actor['native_slot'] = slot
    if isinstance(row.get('id'), str):
        actor['id'] = row['id']
    if isinstance(row.get('prototype_name'), str):
        actor['prototype_name'] = row['prototype_name']
    return actor


def measured_control_path(stage, control, point):
    matches = []
    x, y = point
    for index, element in enumerate(stage.get('locations', {}).get('elements', ())):
        if element.get('id') == control and is_rectangle(element.get('bounds')):
            left, top, right, bottom = element['bounds']
            if left <= x < right and top <= y < bottom:
                matches.append(index)
    if len(matches) == 1:
        return 'locations', 'elements', matches[0], 'bounds'
    return None


def sunspot_contact_checkpoint(output, path):
    if path[0] == 'after':
        return f"after-lal-{output['after'][path[1]]['index']}"
    if path[0] == 'first_dialog_paint':
        return f"after-lal-{output['first_visible_dialog_sample']}"
    if path[0] == 'reload':
        return {'load_controls': 'fresh-load-selector', 'summary_controls': 'fresh-load-summary'}[path[1]]
    return {'before': 'reloaded-map', 'open': 'contact-list',
            'open_input': 'open-commlink', 'click': 'select-lal'}[path[0]]


def trace_input_clicks(output, *, unnamed_labels=None, prefix=(), receipt='input'):
    """Index explicit original click receipts attached to the measured source stage."""
    root_viewport = recorded_viewport_size(output) if output.get('space') == VIEWPORT_SPACE else None
    for index, stage in enumerate(output['trace']):
        action = stage.get(receipt)
        if not isinstance(action, dict) or 'key' in action or 'key' in stage:
            continue
        checkpoint = stage.get('id')
        label, point = action.get('control'), action.get('click_viewport_point')
        if (unnamed_labels and 'click_viewport_point' in action
                and action.keys() <= {'click_viewport_point', 'target_tile_xy'}):
            label = unnamed_labels.get(checkpoint)
        viewport = recorded_viewport_size(stage) or root_viewport
        if (isinstance(checkpoint, str) and isinstance(label, str) and label and viewport
                and point_space('click_viewport_point', receipt, action, point) == VIEWPORT_SPACE
                and all(0 <= pixel < extent for pixel, extent in zip(point, viewport, strict=True))):
            yield ('point', (*prefix, 'trace', index, receipt, 'click_viewport_point'), label,
                   checkpoint, VIEWPORT_SPACE, point)


def trace_input_pointer_moves(output):
    for index, stage in enumerate(output['trace']):
        action = stage.get('input', {})
        if action.get('control') != 'move-pointer':
            continue
        point = action.get('pointer_viewport_point')
        viewport = recorded_viewport_size(stage)
        if (viewport and point_space('pointer_viewport_point', 'input', action, point) == VIEWPORT_SPACE
                and all(0 <= pixel < extent for pixel, extent in zip(point, viewport, strict=True))):
            yield ('point', ('trace', index, 'input', 'pointer_viewport_point'), 'Pointer move',
                   stage['id'], VIEWPORT_SPACE, point)


def compact_minimap_geometry(output, kinds):
    for index, stage in enumerate(output['trace']):
        checkpoint = stage['id']
        path = ('trace', index)
        minimap = stage['minimap']
        if 'rectangle' in kinds:
            for name, bounds in stage['map_anchors'].items():
                yield 'rectangle', (*path, 'map_anchors', name), name, checkpoint, VIEWPORT_SPACE, bounds
            for axis, strokes in minimap['white_strokes'].items():
                for position, bounds in enumerate(strokes):
                    yield ('rectangle', (*path, 'minimap', 'white_strokes', axis, position),
                           f'{axis.capitalize()} minimap stroke', checkpoint, VIEWPORT_SPACE, bounds)
        if 'point' in kinds:
            if action := stage.get('input'):
                yield ('point', (*path, 'input', 'point'), f"{action['edge'].capitalize()} minimap click",
                       checkpoint, VIEWPORT_SPACE, action['point'])
            for direction, witness in (minimap['edge_witnesses'] or {}).items():
                stem = (*path, 'minimap', 'edge_witnesses', direction)
                yield ('point', (*stem, 'point'), f'{direction.capitalize()} minimap terrain',
                       checkpoint, VIEWPORT_SPACE, witness['point'])
                for field in ('inward_stroke_points', 'adjacent_stroke_points'):
                    for position, point in enumerate(witness[field]):
                        yield ('point', (*stem, field, position), f'{direction.capitalize()} minimap terrain stroke',
                               checkpoint, VIEWPORT_SPACE, point)


def compact_toolbar_geometry(output, kinds, geometry):
    for kind, path, label, checkpoint, space, bounds in geometry:
        if len(path) >= 3 and path[0] == 'branches':
            checkpoint = f"{path[1]}-{path[2].replace('_', '-')}"
        yield kind, path, label, checkpoint, space, bounds
    for control, branch in output['branches'].items():
        path = ('branches', control)
        if 'point' in kinds:
            for name in ('input', 'hover_input', 'departure_input'):
                if action := branch.get(name):
                    yield ('point', (*path, name, 'point'), control, f"{control}-{name.replace('_', '-')}",
                           VIEWPORT_SPACE, action['point'])
        if 'rectangle' in kinds:
            phases = [('opening', (*path, 'opening'), branch['opening'])]
            if after := branch.get('after_click'):
                phases.append(('after-click', (*path, 'after_click', 'paint'), after['paint']))
            for phase, paint_path, paint in phases:
                for icon, bounds in paint['toolbar_glyph_bounds'].items():
                    if bounds is not None:
                        yield ('rectangle', (*paint_path, 'toolbar_glyph_bounds', icon), icon,
                               f'{control}-{phase}', VIEWPORT_SPACE, bounds)
                for area, bounds in paint.get('changed_pixel_bounds', {}).items():
                    if bounds is not None:
                        yield ('rectangle', (*paint_path, 'changed_pixel_bounds', area), f'{area} paint changed',
                               f'{control}-{phase}', VIEWPORT_SPACE, bounds)


def compact_detail_map_geometry(output, kinds, geometry):
    stages = output['stages']
    for kind, path, label, checkpoint, space, bounds in geometry:
        if path[0] == 'stages':
            checkpoint = stages[path[1]]['stage']
            if path[2:4] == ('content', 'crops'):
                label = f"{path[4].capitalize()} paint sample"
            elif path[2] == 'inputs':
                label = 'Detail Map control'
        yield kind, path, label, checkpoint, space, bounds
    for index, stage in enumerate(stages):
        checkpoint = stage['stage']
        path = ('stages', index)
        if 'point' in kinds:
            inputs = ([(('input',), stage['input'])] if 'input' in stage else
                      [(('inputs', i), item) for i, item in enumerate(stage.get('inputs', ()))])
            for action_path, action in inputs:
                label = 'Detail Map click' if action['kind'] == 'left-click' else 'Pointer move'
                yield 'point', (*path, *action_path, 'point'), label, checkpoint, VIEWPORT_SPACE, action['point']
        if 'rectangle' in kinds:
            for icon, bounds in stage.get('toolbar_glyph_bounds', {}).items():
                if bounds is not None:
                    yield ('rectangle', (*path, 'toolbar_glyph_bounds', icon), icon, checkpoint, VIEWPORT_SPACE, bounds)


def economic_deadline_geometry(output, kinds, geometry):
    trace = output['trace']
    research = output['research_events']
    for kind, path, label, checkpoint, space, bounds in geometry:
        if path[0] == 'load':
            checkpoint = 'load-summary' if path[1] == 'summary' else 'load-selector'
            if path[1] == 'filename_bounds':
                label = output['load']['selected_save']
            elif path[1] == 'selector_input' or path[2:3] == ('input',):
                label = 'OK'
        elif path[0] == 'trace':
            checkpoint = f"MY{2100 + trace[path[1]]['native_turn']}"
            if path[2] == 'input':
                label = 'Turn Complete'
        elif path[0] == 'research_events':
            event = research[path[1]]
            checkpoint = event['stage']
            if path[2] == 'input':
                label = 'OK' if event['input']['control'] == 'award-ok' else 'Advanced Ecological Engineering'
            elif path[2] == 'paint':
                parent = at_path(output, path[:-1])
                label = parent.get('painted_label', label)
                if path[-1] == 'card_bounds':
                    title = parent['title']
                    label = title.get('painted_label') or ' '.join(
                        line['painted_label'] for line in title.get('lines', ()) if line['painted_label']
                    ) or label
        yield kind, path, label, checkpoint, space, bounds
    if 'point' not in kinds:
        return
    summary = output['load']['summary']['input']
    yield ('point', ('load', 'summary', 'input', 'click_viewport_point'), 'OK', 'load-summary',
           VIEWPORT_SPACE, summary['click_viewport_point'])
    for index, stage in enumerate(trace):
        if action := stage.get('input'):
            yield ('point', ('trace', index, 'input', 'click_viewport_point'), 'Turn Complete',
                   f"MY{2100 + stage['native_turn']}", VIEWPORT_SPACE, action['click_viewport_point'])
    for index, event in enumerate(research):
        action = event['input']
        label = 'OK' if action['control'] == 'award-ok' else 'Advanced Ecological Engineering'
        yield ('point', ('research_events', index, 'input', 'click_viewport_point'), label,
               event['stage'], VIEWPORT_SPACE, action['click_viewport_point'])


def classic_reference_sites(source, case, reference, repeat):
    for i, original in enumerate(reference['independent_capture_receipts']):
        entry = {'source': source, 'edition': ORIGINALS[reference['executable_sha256']],
                 'executable_sha256': reference['executable_sha256'], 'repeat': repeat, 'case': case,
                 'checkpoint': f'initial-map-run-{i + 1}', 'kind': 'point', 'space': MAP_TILE,
                 'source_receipt_sha256': original['initial_world_sha256'],
                 'viewport_sha256': original['frame_sha256_by_stage']['initial-map']}
        for j, site in enumerate(original['all_faction_native_sites']):
            owner = site['owner_slot']
            for kind in ('base', 'unit'):
                slot, field = site[f'{kind}_slot'], f'{kind}_tile_xy'
                yield dict(entry, pointer=json_pointer(('reference', 'independent_capture_receipts', i,
                                                        'all_faction_native_sites', j, field)),
                           label=f'Faction {owner} {kind} {slot}', point=site[field],
                           actor={'kind': kind, 'owner_slot': owner, 'native_slot': slot})


def classic_paired_ui_metadata(output, reference, path, index):
    binding = {}
    if path[0] == 'trace':
        checkpoint = output['trace'][path[1]]['id']
    elif path[0] == 'actual_inputs':
        action = output['actual_inputs'][path[1]]
        checkpoint = action['from']
        if path[-1] == 'input_viewport_point':
            stage, = [j for j, row in enumerate(output['trace']) if row['id'] == checkpoint]
            control, = [field for _, field, _, _, _, bounds in walk_geometry(output['trace'][stage], ('rectangle',))
                        if bounds == action['bounds']]
            binding['control_pointer'] = json_pointer(('observations', index, 'output', 'trace', stage, *control))
    else:
        return binding
    original, repeated = reference['independent_capture_receipts']
    return dict(binding, checkpoint=checkpoint, viewport_sha256=original['frame_sha256_by_stage'][checkpoint],
                repeat_viewport_sha256=repeated['frame_sha256_by_stage'][checkpoint])



def classic_rival_founding_metadata(output, reference, path, observation_index):
    _, run_index, category, stage_index, *_ = path
    original = output['original_runs'][run_index]
    receipt = reference['independent_capture_receipts'][run_index]
    row = original[category][stage_index]
    checkpoint = row['from'] if category == 'actual_inputs' else row['id']
    result = dict(checkpoint=checkpoint, original_run=run_index + 1,
                  viewport_sha256=receipt['frame_sha256_by_stage'][checkpoint])
    if category == 'checkpoints':
        result['source_receipt_sha256'] = receipt['native_world_sha256_by_stage'][checkpoint]
    if category == 'actual_inputs' and path[-1] == 'input_viewport_point':
        for save in original.get('original_save_receipts', ()):
            if save['save_input_from'] == checkpoint and row['label'] == 'OK':
                result.update(original_save_sha256=save['sha256'], original_save_completed_turns=save['turns'])
        stage_index, = [i for i, stage in enumerate(original['trace']) if stage['id'] == checkpoint]
        stage = original['trace'][stage_index]
        controls = [field for _, field, _, _, _, bounds in walk_geometry(stage, ('rectangle',))
                    if bounds == row['bounds']]
        # The research screens expose the same OK as a measured row and an alias.
        if len(controls) > 1:
            controls = [field for field in controls if field[:2] == ('geometry', 'controls')]
        control, = controls
        result['control_pointer'] = json_pointer(('observations', observation_index, 'output', 'original_runs',
                                                  run_index, 'trace', stage_index, *control))
    return result



def quantum_draft_title_locations(directory, case, reference):
    path = directory / QUANTUM_DRAFT_TITLE_GEOMETRY
    if not path.is_file():
        return
    recorded = read_json(path)
    if (recorded['version'], recorded['case'], recorded['source_save_sha256']) != (1, case, reference['source_save_sha256']):
        raise ValueError('Original Quantum draft title geometry belongs to a different source')
    executable = reference['executable_sha256']
    for i, original in enumerate(recorded['original_captures']):
        for j, title in enumerate(original['titles']):
            yield dict(source=QUANTUM_DRAFT_TITLE_GEOMETRY.as_posix(), edition=ORIGINALS[executable],
                       executable_sha256=executable, case=case, checkpoint=title['checkpoint'],
                       repeat=1, original_capture=original['capture'], label=title['title'], role='text',
                       measurement='glyph-pixels', kind='rectangle', space=VIEWPORT_SPACE,
                       bounds=title['bounds'], viewport_size=recorded['viewport_size'],
                       pointer=json_pointer(('original_captures', i, 'titles', j, 'bounds')),
                       viewport_sha256=title['frame_sha256'], source_receipt_sha256=title['source_receipt_sha256'])


def locations(directory, kinds=('rectangle',)):
    for domain in ('ui', 'state_trace'):
        for source in sorted((directory / domain / 'observations').glob('smac*.json')):
            data = read_json(source)
            reference = data.get('reference', {})
            executable = reference.get('executable_sha256')
            if (executable not in ORIGINALS or reference.get('kind') != 'original-executable'
                    or data.get('version') != 1 or not 2 <= data.get('repeat', 0) <= 10):
                continue
            source_name = source.relative_to(directory).as_posix()
            contract = reference.get('contract')
            fog_exploration = contract == 'ui.crossfire_fog_exploration.v1'
            former_control_trace = contract in FORMER_CONTROL_TRACE_CONTRACTS
            land_former_height = contract in LAND_FORMER_HEIGHT_CONTRACTS
            classic_extended_former = contract == 'state_trace.classic_extended_land_former.v1'
            preceding_control_actions = fog_exploration or former_control_trace
            fixed_viewport = contract in FIXED_VIEWPORT_CONTRACTS
            recovered_commlink = contract == 'game.original_sunspot_recovered_reload.v1'
            packed_profile = (reference.get('profile') if domain == 'state_trace'
                              and contract == 'game.state_trace.v1' else None)
            for index, observation in enumerate(data['observations']):
                output = observation.get('output')
                case_viewport = None
                if former_control_trace:
                    case_viewport = output['locations']['size']
                elif land_former_height or classic_extended_former:
                    case_viewport = output['viewport_size']
                elif contract in (MILITARY_TERRAFORMING_CONTRACT, ECHELON_MIRROR_CONTRACT):
                    case_viewport = output['trace'][-1]['viewport_size']
                if 'rectangle' in kinds and contract == QUANTUM_DRAFT_CANCEL_CONTRACT:
                    yield from quantum_draft_title_locations(directory, observation['id'], reference)
                if 'point' in kinds and contract in CLASSIC_PAIRED_UI_CONTRACTS:
                    yield from classic_reference_sites(source_name, observation['id'], reference, data['repeat'])
                presentation_viewport = RECORDED_PRESENTATION_VIEWPORTS.get((reference.get('profile'), observation['id']))
                geometry = walk_geometry(output, kinds, packed_profile=packed_profile)
                if recovered_commlink and 'point' in kinds:
                    hits = (('point', (field, 'point'), label, None, VIEWPORT_SPACE, output[field]['point'])
                            for field, label in (('open_input', 'COMMLINK'), ('click', 'Lal')))
                    geometry = chain(geometry, hits)
                if 'point' in kinds and contract in {'ui.crossfire_stock_faction_geometry.v1',
                                                     'ui.crossfire_stock_faction_geometry.v2'}:
                    geometry = chain(geometry, (
                        ('point', ('route', i, 'original_click', 'point'), stage['original_click']['control'],
                         stage['id'], VIEWPORT_SPACE, stage['original_click']['point'])
                        for i, stage in enumerate(output['route'])
                    ))
                if 'point' in kinds and preceding_control_actions:
                    trace = output['trace']
                    geometry = chain(geometry, (
                        ('point', ('trace', i, 'action', 'input_viewport_point'), action['control'],
                         trace[i - 1]['id' if fog_exploration else 'phase'], VIEWPORT_SPACE, action['input_viewport_point'])
                        for i, stage in enumerate(trace) if 'input_viewport_point' in (action := stage.get('action', {}))
                    ))
                if 'point' in kinds and land_former_height:
                    trace = output['trace']
                    geometry = chain(geometry, (
                        ('point', ('trace', i, 'input', 'click_viewport_point'),
                         action.get('source_element', 'Menu'), trace[i - 1]['id'] if i else stage['id'],
                         VIEWPORT_SPACE, action['click_viewport_point'])
                        for i, stage in enumerate(trace) if 'click_viewport_point' in (action := stage.get('input') or {})
                    ))
                if 'point' in kinds and classic_extended_former:
                    trace = output['trace']
                    geometry = chain(geometry, (
                        ('point', ('trace', i, 'input', 'click_viewport_point'), action['control'],
                         trace[i - 1]['id'], VIEWPORT_SPACE, action['click_viewport_point'])
                        for i, stage in enumerate(trace) if i and 'click_viewport_point' in (action := stage.get('input') or {})
                    ))
                if 'point' in kinds and contract in TRACE_CLICK_CONTRACTS:
                    geometry = chain(geometry, trace_input_clicks(
                        output, unnamed_labels=UNNAMED_TRACE_CLICK_LABELS.get(contract)))
                if 'point' in kinds and contract == CAPITAL_QUEUE_SAVE_CONTRACT:
                    geometry = chain(geometry, (
                        ('point', ('source_load', phase, receipt, 'click_viewport_point'),
                         output['source_load'][phase][receipt]['control'], f'source-load-{phase}', VIEWPORT_SPACE,
                         output['source_load'][phase][receipt]['click_viewport_point'])
                        for phase, receipt in (('selector', 'input'), ('summary', 'input'))
                    ))
                if 'point' in kinds and contract in WORKSHOP_SAVE_LOAD_CONTRACTS:
                    for phase, receipt in (('selector', 'input'), ('summary', 'input')):
                        stage = output['load'][phase]
                        action = stage[receipt]
                        record = ('point', ('load', phase, receipt, 'click_viewport_point'), action['control'],
                                  f'load-{phase}', VIEWPORT_SPACE, action['click_viewport_point'])
                        geometry = chain(geometry, (record,))
                if 'point' in kinds and contract in ('reference.workshop_t930_shard_battery_targeting.v1',
                                                    'reference.workshop_t930_shard_battery_recovery.v1'):
                    geometry = chain(geometry, trace_input_pointer_moves(output))
                if 'point' in kinds and contract == 'reference.ai_hive_tachyon_switch.v1':
                    geometry = chain(geometry, trace_input_clicks(output['capital_prefix'], prefix=('capital_prefix',)))
                if 'point' in kinds and contract == 'game.ai_retirement_continuation_replay.v1':
                    geometry = chain(geometry, trace_input_clicks(output, receipt='action'))
                if contract == 'ui.classic_compact_minimap_seam_pilot.v1':
                    geometry = chain(geometry, compact_minimap_geometry(output, kinds))
                if contract in ('ui.classic_compact_map_toolbar_pilot.v3',
                                'ui.classic_compact_map_toolbar_hover_pilot.v1'):
                    geometry = compact_toolbar_geometry(output, kinds, geometry)
                if 'point' in kinds and contract == TRANCE_ALLOCATION_CONTRACT:
                    geometry = chain(geometry, (
                        ('point', ('hardware_observations', i), event['kind'], f"{event['kind']}-{i}",
                         MAP_TILE, [event['x'], event['y']])
                        for i, event in enumerate(output['hardware_observations'])
                    ), (
                        ('point', ('trace', i, field), actor['prototype_name'], stage['id'], MAP_TILE,
                         [actor['x'], actor['y']])
                        for i, stage in enumerate(output['trace'])
                        for field in ('disband_actor', 'highest_slot_actor')
                        if (actor := stage.get(field))
                    ))
                if contract in ('ui.classic_compact_detail_map_round_trip_pilot.v1',
                                'ui.classic_compact_detail_map_second_click_pilot.v2'):
                    geometry = compact_detail_map_geometry(output, kinds, geometry)
                if contract == 'game.alien_crossfire_late_economic_terminal_pilot.v4':
                    geometry = economic_deadline_geometry(output, kinds, geometry)
                for kind, path, label, checkpoint, space, value in geometry:
                    if preceding_control_actions and path[-2:] == ('action', 'input_target_bounds'):
                        continue
                    if classic_extended_former and path[-2:] == ('input', 'target_bounds'):
                        continue
                    if contract in CLASSIC_RIVAL_FOUNDING_CONTRACTS and path[0] == 'matched_original_controls':
                        continue
                    presentation_frame = (presentation_viewport and len(path) >= 5 and path[0] == 'checkpoints'
                                          and type(path[1]) is int and path[2:4] == ('state', 'presentation'))
                    if presentation_frame and kind == 'rectangle' and space == UNSPECIFIED:
                        space = VIEWPORT_SPACE
                    if former_control_trace and kind == 'rectangle' and path[:1] == ('trace',):
                        if path[2:3] in (('compound_row',), ('order_row',), ('chosen_row',)):
                            space = VIEWPORT_SPACE
                        elif space == UNSPECIFIED and path[2:4] == ('locations', 'elements'):
                            space = VIEWPORT_SPACE
                    if contract == 'ui.colony_founding_audio.v1' and kind == 'rectangle':
                        if path[0] == 'settings':
                            space, checkpoint = VIEWPORT_SPACE, 'audio-visual-settings'
                        elif path[0] == 'windows' and path[2:3] == ('action',):
                            space, checkpoint = VIEWPORT_SPACE, output['windows'][path[1]]['id']
                    if ((recovered_commlink and path[0] in ('click', 'open_input'))
                            or (kind == 'rectangle' and
                                (recovered_commlink or contract == 'game.original_sunspot_reload.v1'))):
                        checkpoint = sunspot_contact_checkpoint(output, path)
                        if space != LOCAL:
                            space = VIEWPORT_SPACE
                    if contract in WORKSHOP_SAVE_LOAD_CONTRACTS and path[:1] == ('load',):
                        checkpoint = f'load-{path[1]}'
                    if contract == CAPITAL_QUEUE_SAVE_CONTRACT and path[:1] == ('source_load',):
                        checkpoint = f'source-load-{path[1]}'
                    entry = {'source': source_name, 'pointer': json_pointer(('observations', index, 'output', *path)),
                             'edition': ORIGINALS[executable], 'executable_sha256': executable,
                             'repeat': data['repeat'], 'case': observation['id'], 'checkpoint': checkpoint,
                             'label': label, 'space': space, 'kind': kind,
                             ('bounds' if kind == 'rectangle' else 'point'): value}
                    entry.update(element_metadata(output, path, space))
                    if preceding_control_actions and path[-2:] == ('action', 'input_viewport_point'):
                        action = output['trace'][path[1]]['action']
                        previous = path[1] - 1
                        before = output['trace'][previous]
                        bounds = action['input_target_bounds']
                        if former_control_trace:
                            row, = (i for i, item in enumerate(before['locations']['elements']) if item['bounds'] == bounds)
                            target = ('locations', 'elements', row, 'bounds')
                        elif action['control'] == 'ok':
                            target = ('panel', 'buttons', 'OK', 'painted_bounds')
                        else:
                            row, = (i for i, item in enumerate(before['panel']['rows']) if item['label'] == 'SHOW FOG OF WAR.')
                            target = ('panel', 'rows', row, 'checkbox_paint')
                        if at_path(before, target) != bounds:
                            raise ValueError('Original input differs from its measured preceding control')
                        source_path = ('observations', index, 'output', 'trace', previous, *target)
                        entry.update(control_id=action['control'], control_pointer=json_pointer(source_path))
                        if former_control_trace and 'tile_xy' in at_path(before, target[:-1]):
                            entry['target_tile_pointer'] = json_pointer((*source_path[:-1], 'tile_xy'))
                    if land_former_height and path[:1] == ('trace',) and path[2:] == ('input', 'click_viewport_point'):
                        trace = output['trace']
                        control = trace[path[1]]['input'].get('source_element')
                        if control:
                            entry['control_id'] = control
                            if path[1] and (target := measured_control_path(trace[path[1] - 1], control, value)):
                                entry['control_pointer'] = json_pointer(
                                    ('observations', index, 'output', 'trace', path[1] - 1, *target))
                    if classic_extended_former and path[:1] == ('trace',) and path[2:] == ('input', 'click_viewport_point'):
                        trace = output['trace']
                        before, action = trace[path[1] - 1], trace[path[1]]['input']
                        control = action['control']
                        target = measured_control_path(before, control, value)
                        if not target or at_path(before, target) != action['target_bounds']:
                            raise ValueError('Original Classic Former input differs from its measured preceding control')
                        entry.update(control_id=control, control_pointer=json_pointer(
                            ('observations', index, 'output', 'trace', path[1] - 1, *target)))
                    if contract in CLASSIC_PAIRED_UI_CONTRACTS or contract == CLASSIC_OPPONENT_OPENING_CONTRACT:
                        entry.update(classic_paired_ui_metadata(output, reference, path, index))
                    if contract == CLASSIC_OPPONENT_OPENING_CONTRACT and path[0] == 'original_world_runs':
                        run_index, checkpoint_index = path[1], path[3]
                        native_stage = output['original_world_runs'][run_index]['checkpoints'][checkpoint_index]
                        receipt = reference['independent_capture_receipts'][run_index]
                        original_checkpoint = native_stage['id']
                        entry.update(original_run=run_index + 1,
                                     source_receipt_sha256=receipt['native_world_sha256_by_stage'][original_checkpoint],
                                     viewport_sha256=receipt['frame_sha256_by_stage'][original_checkpoint])
                    if contract in CLASSIC_RIVAL_FOUNDING_CONTRACTS:
                        entry.update(classic_rival_founding_metadata(output, reference, path, index))
                    if contract == 'ui.classic_opening_presentation.v1' and 'actions' in output:
                        witness = reference['credits_timing_witnesses'][0]
                        if path[:2] in (('trace', 0), ('actions', 0)):
                            entry['viewport_sha256'] = witness['title_frame_sha256']
                        elif path[:2] == ('trace', 2):
                            entry['viewport_sha256'] = witness['returned_frame_sha256']
                        if path == ('actions', 0, 'input_viewport_point'):
                            click = output['actions'][0]
                            buttons = output['trace'][0]['locations']['buttons']
                            button, = [j for j, candidate in enumerate(buttons)
                                       if candidate['label'] == click['label'] and candidate['plate_bounds'] == click['control_bounds']]
                            entry.update(checkpoint='title', control_pointer=json_pointer(
                                ('observations', index, 'output', 'trace', 0, 'locations', 'buttons', button, 'plate_bounds')))
                    if space == VIEWPORT_SPACE:
                        if presentation_frame:
                            entry.setdefault('viewport_size', list(presentation_viewport))
                        elif case_viewport:
                            entry.setdefault('viewport_size', case_viewport)
                        elif fixed_viewport:
                            entry.setdefault('viewport_size', [1024, 768])
                    if (kind == 'point' and space == VIEWPORT_SPACE and len(path) >= 2
                            and path[-1] == 'click_viewport_point' and path[-2] in ('input', 'pointer_input', 'focus_input')):
                        stage_path = path[:-2]
                        stage = at_path(output, stage_path)
                        control = stage[path[-2]].get('control')
                        if isinstance(control, str):
                            entry['control_id'] = control
                            if control_path := measured_control_path(stage, control, value):
                                entry['control_pointer'] = json_pointer(('observations', index, 'output',
                                                                        *stage_path, *control_path))
                            if contract == 'reference.workshop_t1070_dome_queue.v1' and control == 'capital-map-tile':
                                entry['target_tile_pointer'] = json_pointer(('observations', index, 'output', *stage_path,
                                                                             'queue', 'tile'))
                            if (contract in (QUANTUM_TWO_PROJECTS_CONTRACT, QUANTUM_WAITING_PROJECT_CONTRACT,
                                             CAPITAL_QUEUE_EDIT_CONTRACT, CAPITAL_QUEUE_CAPACITY_CONTRACT,
                                             CAPITAL_QUEUE_SAVE_CONTRACT)
                                    and control == 'capital-map-tile'):
                                capital = (*stage_path, 'city_projection', 'capital')
                                entry['target_tile_pointer'] = json_pointer(('observations', index, 'output', *capital, 'tile_xy'))
                                entry['target_canvas_pointer'] = json_pointer(('observations', index, 'output', *capital, 'tile_viewport_point'))
                            if contract == WORKSHOP_ROLE_APPLY_CONTRACT and control == 'oak-map-tile':
                                oak = (*stage_path, 'city_projection', 'oak')
                                entry['target_tile_pointer'] = json_pointer(('observations', index, 'output', *oak, 'tile_xy'))
                                entry['target_canvas_pointer'] = json_pointer(('observations', index, 'output', *oak, 'tile_viewport_point'))
                            if contract in DOME_RADIUS_CONTRACTS and control == 'resource-map':
                                mask_bit = stage[path[-2]]['mask_bit']
                                entry['target_tile_pointer'] = json_pointer(('observations', index, 'output', *stage_path,
                                                                             'radius', mask_bit, 'tile_xy'))
                            if contract in DOME_HURRY_CONTRACTS and path[0] == 'trace':
                                entry['target_tile_pointer'] = json_pointer(('observations', index, 'output',
                                                                             *stage_path, 'queue', 'tile'))
                            if (contract == 'reference.workshop_t1070_dome_governor_production.v1'
                                    and path[0] == 'trace'
                                    and control in ('capital', 'advanced-settings', 'manage-production', 'ok', 'cancel')):
                                entry['target_tile_pointer'] = json_pointer(('observations', index, 'output',
                                                                             *stage_path, 'queue', 'tile'))
                            if (contract in ('reference.workshop_t1070_dome_governor_enable.v1',
                                             'reference.workshop_t1070_dome_governor_off.v1')
                                    and path[0] == 'trace' and control in ('capital-map-tile', 'governor', 'close-city')):
                                entry['target_tile_pointer'] = json_pointer(('observations', index, 'output',
                                                                             *stage_path, 'queue', 'tile'))
                            if contract == DOME_TRANSFER_CONTRACT:
                                if control == 'resource-map':
                                    city, = [name for name, row in stage['workforce'].items()
                                             if row['base']['runtime_id'] == stage['visible_city']]
                                    target = ('workforce', city, 'tile_xy')
                                else:
                                    city = {'next-city': 'oak', 'previous-city': 'capital'}.get(control)
                                    target = ('workforce', city, 'queue', 'tile') if city else None
                                if target:
                                    entry['target_tile_pointer'] = json_pointer(('observations', index, 'output',
                                                                                 *stage_path, *target))
                    if contract == TRANCE_ALLOCATION_CONTRACT and path[0] == 'hardware_observations':
                        event = output['hardware_observations'][path[1]]
                        entry.update(checkpoint=f"{event['kind']}-{path[1]}", native_turn=event['turn'],
                                     native_unit_count=event['unit_count'])
                        if path[-2:] == ('actor', 'tile'):
                            actor = event['actor']
                            entry.update(home_base_id=actor['home'], native_design_id=actor['design'],
                                         actor={'kind': 'unit', 'owner_slot': actor['owner'], 'native_slot': actor['slot']})
                        else:
                            entry.update(fields=['x', 'y'], production_project=event['project_id'],
                                         production_minerals=event['minerals'],
                                         actor={'kind': 'base', 'owner_slot': event['owner'], 'native_slot': event['city_slot']})
                            if 'result' in event:
                                entry['native_result'] = event['result']
                    if (contract == TRANCE_ALLOCATION_CONTRACT and path[0] == 'trace' and len(path) == 3
                            and path[-1] in ('disband_actor', 'highest_slot_actor')):
                        stage = output['trace'][path[1]]
                        actor = stage[path[2]]
                        entry.update(fields=['x', 'y'], source_receipt_sha256=stage['native_world_sha256'],
                                     native_turn=stage['native_turn'], native_design_id=actor['prototype_id'],
                                     home_base_id=actor['home_base_id'], identity_scope='sampled-native-slot',
                                     actor={'kind': 'unit', 'owner_slot': actor['owner'], 'native_slot': actor['runtime_id']})
                    if kind == 'point' and space == MAP_TILE and len(path) >= 2:
                        if actor := actor_details(output, path):
                            entry['actor'] = actor
                        if (type(path[-1]) is int and path[-2] in TILE_TABLES
                                and (columns := tile_coordinate_columns(at_path(output, path[:-2]))) is not None):
                            entry['fields'] = columns
                        elif (path[-2] in ACTOR_GROUPS or path[-2] in NATIVE_TILE_GROUPS
                              or path[-2] == 'worked_tiles' or direct_worker_path(path)):
                            entry['fields'] = ['x', 'y']
                        else:
                            field_path = path[:-1] if type(path[-1]) is int else path
                            if (packed_tile_field(packed_profile, field_path)
                                    and 'tile_columns' not in at_path(output, field_path[:-1])
                                    and packed_tile_point(at_path(output, path))):
                                entry['fields'] = [1, 2]
                    yield entry


def campaign_geometry(elements, path, checkpoint, viewport, metadata, kinds):
    pick = elements.get('map_pick', {}) if isinstance(elements, dict) else {}
    if ('rectangle' in kinds and pick.get('role') in ('map-activation', 'map-context')
            and is_rectangle(pick.get('guard_crop'))):
        yield dict(metadata, checkpoint=checkpoint, label=pick['label'], kind='rectangle', space=VIEWPORT_SPACE,
                   viewport_size=viewport, pointer=json_pointer((*path, 'map_pick', 'guard_crop')),
                   bounds=pick['guard_crop'], role=pick['role'], measurement='guarded-original-map-region')
    options = {row['id']: (i, row['native_id']) for i, row in enumerate(elements)
               if isinstance(row, dict) and row.get('role') == 'option' and type(row.get('native_id')) is int
               and isinstance(row.get('id'), str) and is_rectangle(row.get('bounds'))}
    for kind, field, label, _, space, value in walk_geometry(elements, kinds, space=VIEWPORT_SPACE):
        entry = dict(metadata, pointer=json_pointer((*path, *field)), checkpoint=checkpoint,
                     label=label, space=space, kind=kind)
        entry['bounds' if kind == 'rectangle' else 'point'] = value
        entry.update(element_metadata(elements, field, space))
        if (kind == 'rectangle' and isinstance(elements, dict) and elements.get('view') == 'laboratory-summary'
                and field[0] in ('counters', 'forecast', 'tech_progress')):
            reading = at_path(elements, field[:2])
            entry.update({key: reading[key] for key in ('painted_value', 'painted_years', 'painted_year',
                                                       'painted_percent', 'discipline') if key in reading})
        panel_path = ('concurrent_right_pane',) if field[:1] == ('concurrent_right_pane',) else ()
        panel_field = field[len(panel_path):]
        if kind == 'rectangle' and len(panel_field) >= 3 and panel_field[0] in ('slots', 'measured_series', 'rows'):
            panel = at_path(elements, panel_path) if panel_path else elements
            if panel.get('view') in ('faction-dominance-chart', 'faction-dominance-graph', 'faction-who-is-who'):
                if 'native_faction_slot' in (reported := at_path(panel, panel_field[:2])):
                    entry['observed_faction_slot'] = reported['native_faction_slot']
        if isinstance(elements, dict) and elements.get('view') == 'classic-diplomatic-scan-gaian-detail':
            city = elements['native_faction_and_city']
            if kind == 'point' and field == ('native_faction_and_city', 'tile_xy'):
                entry['actor'] = {'kind': 'base', 'owner_slot': city['native_owner_slot'], 'native_slot': city['native_base_slot']}
                entry['label'] = city['city_name']
            elif kind == 'rectangle' and field in (('rows', 0, 'bounds'), ('rows', 1, 'bounds')):
                entry['observed_faction_slot'] = city['native_owner_slot']
        if kind == 'point' and isinstance(elements, dict):
            if field == ('native_capital_at_this_checkpoint', 'tile_xy'):
                city = elements['native_capital_at_this_checkpoint']
                entry['actor'] = {'kind': 'base', 'owner_slot': city['native_owner_slot'], 'native_slot': city['native_base_slot']}
                entry['label'] = city['name']
            elif len(field) == 5 and field[::2] == ('observed_rival_rosters', 'native_city_sites', 'tile_xy'):
                roster = elements['observed_rival_rosters'][field[1]]
                city = roster['native_city_sites'][field[3]]
                entry['actor'] = {'kind': 'base', 'owner_slot': roster['native_owner_slot'], 'native_slot': city['slot']}
                entry['label'] = city['name']
        if isinstance(elements, dict) and elements.get('view') in ('classic-gaian-base-operations', 'base-operations-city-control'):
            if kind == 'point' and field[-2:] in (('native_city', 'tile_xy'), ('focused_native_city', 'tile_xy')):
                city = at_path(elements, field[:-1])
                entry['actor'] = {'kind': 'base', 'owner_slot': city['native_owner_slot'], 'native_slot': city['native_base_slot']}
                entry['label'] = city['name']
            elif kind == 'rectangle':
                if field[0] == 'row':
                    city_path = ('row', 'native_city')
                elif field[:2] == ('lower_panel', 'best_bases'):
                    city_path = (*field[:3], 'native_city')
                elif field == ('base_locator', 'selection_outline'):
                    city_path = ('base_locator', 'focused_native_city')
                elif field[0] in ('capital', 'project') and 'native_city' in elements:
                    city_path = ('native_city',)
                else:
                    city_path = None
                if city_path:
                    city = at_path(elements, city_path)
                    entry['related_native_city'] = {
                        'source': entry['source'], 'pointer': json_pointer((*path, *city_path, 'tile_xy')),
                        'owner_slot': city['native_owner_slot'], 'native_slot': city['native_base_slot'],
                    }
        if kind == 'rectangle' and field[:1] == ('visible_contacts',):
            contact = at_path(elements, field[:2])
            if 'native_faction_slot' in contact:
                entry['observed_contact_faction_slot'] = contact['native_faction_slot']
        if kind == 'rectangle' and field[-1] == 'bounds' and 'native_id' not in entry:
            element = at_path(elements, field[:-1])
            parent = element.get('parent') if isinstance(element, dict) else None
            if isinstance(parent, str) and parent in options:
                index, entry['native_id'] = options[parent]
                entry['option_pointer'] = json_pointer((*path, index, 'bounds'))
        if space == VIEWPORT_SPACE:
            entry.setdefault('viewport_size', viewport)
        yield entry


def oak_campaign_event_locations(document, metadata):
    impact = document.get('asteroid')
    if impact and 'source_receipts' in impact:
        _, prior, pending, _ = impact['source_receipts']
        for i, site in enumerate(impact['removed_city_records']):
            yield dict(metadata, checkpoint=prior['stage'], viewport_sha256=prior['frame_sha256'],
                       source_receipt_sha256=prior['native_receipt_sha256'],
                       pointer=json_pointer(('asteroid', 'removed_city_records', i, 'tile_xy')),
                       kind='point', space=MAP_TILE, label=site['name'], point=site['tile_xy'],
                       absent_at_checkpoint=pending['stage'],
                       actor={'kind': 'base', 'owner_slot': site['owner_slot'], 'native_slot': site['native_slot']})
        for i, contour in enumerate(impact['contour_changes']):
            yield dict(metadata, checkpoint=pending['stage'], viewport_sha256=pending['frame_sha256'],
                       source_receipt_sha256=document['provenance']['actual_asteroid_receipt_sha256'],
                       pointer=json_pointer(('asteroid', 'contour_changes', i, 'tile')),
                       kind='point', space=MAP_TILE, label='Changed native contour', point=contour['tile'],
                       previous_checkpoint=prior['stage'], contour_word_before=contour['before'],
                       contour_word_after=contour['after'])
    if 'first_birth' not in document:
        return
    for i, phase in enumerate(document['first_birth']['original_frames']):
        for j, unit in enumerate(phase['new_design_actors']):
            yield dict(metadata, checkpoint=phase['stage'], viewport_sha256=phase['frame_sha256'],
                       source_receipt_sha256=phase['native_receipt_sha256'],
                       pointer=json_pointer(('first_birth', 'original_frames', i, 'new_design_actors', j)),
                       kind='point', space=MAP_TILE, label=unit['prototype_name'], point=[unit['x'], unit['y']],
                       fields=['x', 'y'], home_base_id=unit['home_base_id'], order_code=unit['order_code'],
                       actor={'kind': 'unit', 'owner_slot': unit['owner'], 'native_slot': unit['runtime_id'],
                              'prototype_name': unit['prototype_name']})
    reload = document['verified_read_only_reload']
    city = reload['measured_city']
    owner = document['settled_turns'][-1]['oak']['owner_slot']
    yield dict(metadata, checkpoint='read-only-reload', source_receipt_sha256=reload['reload_world_receipt_sha256'],
               pointer=json_pointer(('verified_read_only_reload', 'measured_city', 'tile_xy')),
               kind='point', space=MAP_TILE, label=city['name'], point=city['tile_xy'],
               production_project=city['project'], production_minerals=city['minerals'],
               actor={'kind': 'base', 'owner_slot': owner, 'native_slot': city['native_slot']})
    for i, unit in enumerate(reload['reloaded_actor_details']):
        yield dict(metadata, checkpoint='read-only-reload', source_receipt_sha256=reload['reload_world_receipt_sha256'],
                   pointer=json_pointer(('verified_read_only_reload', 'reloaded_actor_details', i)),
                   kind='point', space=MAP_TILE, label=unit['prototype_name'], point=[unit['x'], unit['y']],
                   fields=['x', 'y'], home_base_id=unit['home_base_id'], order_code=unit['order_code'],
                   actor={'kind': 'unit', 'owner_slot': unit['owner'], 'native_slot': unit['runtime_id'],
                          'prototype_name': unit['prototype_name']})


def rover_campaign_locations(document, metadata, viewport, kinds):
    rehome = 'support_paint' in document
    go_home = document.get('command_result', {}).get('native_transition_common_samples')
    provenance = document.get('provenance', {})
    retirement = (document['retirement'] if 'retirement_cancellation_observation_sha256' in provenance else None)
    upgrade = ('original_save_observation_sha256' in provenance and 'activation' in document and 'upgrade' in document)
    bulk = document.get('bulk_upgrade') if 'individual_upgrade_observation_sha256' in provenance else None
    rename = document.get('rename') if 'completed_design_observation_sha256' in provenance else None
    oak_route = 'completed_prototype_observation_sha256' in provenance or retirement is not None or upgrade or bulk or rename
    if not oak_route and not rehome and not go_home and 'route_tile_occupants' not in document:
        return
    if rehome and 'rectangle' in kinds:
        menu_index, menu = next((i, action) for i, action in enumerate(document['actual_inputs'])
                                if action['stage'] == 'live-06')
        yield dict(metadata, checkpoint=menu['stage'], viewport_size=viewport, viewport_sha256=menu['frame_sha256'],
                   pointer=json_pointer(('actual_inputs', menu_index, 'bounds')), kind='rectangle',
                   space=VIEWPORT_SPACE, label='MENU', role='text', measurement='glyph-pixels', bounds=menu['bounds'])
    if 'point' not in kinds:
        return
    city_pick_stages = {'live-00', 'live-08', 'live-10', 'live-17'} if rehome else {'live-00' if go_home else 'live-02'}
    geometry = {row['checkpoint']: (i, row) for i, row in enumerate(document['human_measured_geometry'])}
    stage_inputs = {row['stage']: row for row in document['actual_inputs']}
    if oak_route:
        for i, turn in enumerate(document['settled_turns']):
            oak = turn['oak']
            original = turn['provenance']
            yield dict(metadata, checkpoint=f"MY{turn['year']}", viewport_sha256=original['frame_sha256'],
                       source_receipt_sha256=original['native_receipt_sha256'],
                       pointer=json_pointer(('settled_turns', i, 'oak', 'tile_xy')),
                       kind='point', space=MAP_TILE, label=oak['name'], point=oak['tile_xy'],
                       production_project=oak['project'], production_minerals=oak['minerals'],
                       actor={'kind': 'base', 'owner_slot': oak['owner_slot'], 'native_slot': oak['native_slot']})
    actor_paths = {}
    bulk_subjects = {}
    rename_subjects = {}
    stage_indices = {stage['stage']: i for i, stage in enumerate(document['stages'])}
    for i, stage in enumerate(document['stages']):
        checkpoint = stage['stage']
        entry = dict(metadata, checkpoint=checkpoint, viewport_sha256=stage['first']['frame_sha256'],
                     source_receipt_sha256=stage['first']['native_receipt_sha256'])
        actor_field = 'unit_scope' if bulk or rename else 'actor'
        actor = stage[actor_field]
        single = isinstance(actor, dict)
        for j, unit in enumerate((actor,) if single else actor):
            path = ('stages', i, actor_field)
            target = json_pointer(path if single else (*path, j))
            actor_paths[checkpoint] = target
            if bulk and unit in bulk['active_source_units']:
                bulk_subjects.setdefault(checkpoint, []).append(target)
            if rename and unit['runtime_id'] == rename['operating_actor_before']['runtime_id']:
                rename_subjects[checkpoint] = target
            yield dict(entry, pointer=target, kind='point', space=MAP_TILE,
                       label=unit['prototype_name'], point=[unit['x'], unit['y']], fields=['x', 'y'],
                       home_base_id=unit['home_base_id'], order_code=unit['order_code'],
                       movement_spent=unit['movement_spent'],
                       actor={'kind': 'unit', 'owner_slot': unit['owner'], 'native_slot': unit['runtime_id'],
                              'prototype_name': unit['prototype_name']})
        if oak_route:
            oak = stage['oak_project']
            support = stage.get('oak_support')
            details = {}
            if support:
                details = {'original_mineral_fields': support['mineral_fields'],
                           'supported_native_slots': [unit['runtime_id'] for unit in support['home_actors']]}
            yield dict(entry, pointer=json_pointer(('stages', i, 'oak_project', 'tile')),
                       kind='point', space=MAP_TILE, label='Resplendent Oak', point=oak['tile'],
                       production_project=oak['project'], production_minerals=oak['minerals'],
                       actor={'kind': 'base', 'owner_slot': oak['owner'], 'native_slot': oak['base_slot']}, **details)
            if support:
                for j, unit in enumerate(support['home_actors']):
                    yield dict(entry, pointer=json_pointer(('stages', i, 'oak_support', 'home_actors', j)),
                               kind='point', space=MAP_TILE, label=unit['prototype_name'], point=[unit['x'], unit['y']],
                               fields=['x', 'y'], home_base_id=unit['home_base_id'],
                               actor={'kind': 'unit', 'owner_slot': unit['owner'], 'native_slot': unit['runtime_id'],
                                      'prototype_name': unit['prototype_name']})
        for j, city in enumerate(stage.get('support', ())):
            yield dict(entry, pointer=json_pointer(('stages', i, 'support', j, 'tile')),
                       kind='point', space=MAP_TILE, label=city['name'], point=city['tile'],
                       production_project=city['project'], original_mineral_fields=city['mineral_fields'],
                       supported_native_slots=city['supported'],
                       actor={'kind': 'base', 'owner_slot': 1, 'native_slot': city['native_slot']})
    for i, action in enumerate(document['actual_inputs']):
        if 'point' not in action:
            continue
        checkpoint = action['stage']
        entry = dict(metadata, checkpoint=checkpoint, label=action['label'], viewport_sha256=action['frame_sha256'],
                     viewport_size=viewport, action=action['action'])
        if oak_route and action['element'] == 'oak-map-anchor':
            entry['target_tile_pointer'] = json_pointer(('stages', stage_indices[checkpoint], 'oak_project', 'tile'))
        elif not oak_route and checkpoint in city_pick_stages:
            entry['target_tile_pointer'] = actor_paths[checkpoint]
        elif rehome and checkpoint == 'live-06':
            entry['control_pointer'] = json_pointer(('actual_inputs', i, 'bounds'))
        elif not (rehome and checkpoint == 'live-12'):
            j, stage = geometry[checkpoint]
            target_id = action['element'] if oak_route else None
            if rehome and checkpoint == 'live-18':
                target_id = 'next-city'
            controls = [k for k, element in enumerate(stage['observed_elements'])
                        if (element['id'] == target_id if target_id else element['bounds'] == action['bounds'])]
            if stage['viewport_frame_sha256'] != action['frame_sha256'] or len(controls) != 1:
                raise ValueError('Original Rover action has no unique same-frame control')
            entry['control_pointer'] = json_pointer(('human_measured_geometry', j, 'observed_elements', controls[0], 'bounds'))
        if upgrade and action['element'] in ('recon-icon-pixels', 'activate-ok', 'upgrade-command'):
            entry['subject_actor_pointer'] = actor_paths[checkpoint]
        if bulk and action['element'] == 'upgrade':
            entry['subject_actor_pointers'] = bulk_subjects[checkpoint]
        if rename and action['element'] in ('name-cancel', 'name-ok', 'apply'):
            entry['subject_actor_pointer'] = rename_subjects[checkpoint]
        yield dict(entry, pointer=json_pointer(('actual_inputs', i, 'point')), kind='point',
                   space=VIEWPORT_SPACE, point=action['point'])
    if go_home:
        result = document['command_result']
        command = document['actual_inputs'][-1]
        for i, sample in enumerate(go_home):
            yield dict(metadata, checkpoint=command['stage'], native_turn=result['native_turn'],
                       source_receipt_sha256=result['original_telemetry_receipts'][0],
                       pointer=json_pointer(('command_result', 'native_transition_common_samples', i, 'tile_xy')),
                       kind='point', label='Shard Rover', point=sample['tile_xy'],
                       space=MAP_TILE if min(sample['tile_xy']) >= 0 else NATIVE,
                       order_code=sample['order'], movement_spent=sample['movement_spent'],
                       home_base_id=sample['home_base_id'])
        for i, sample in enumerate(result['screen_samples']):
            path = ('command_result', 'screen_samples', i)
            frame_index, frame = next((j, frame) for j, frame in enumerate(sample['screen_frames'])
                                      if frame['checkpoint'] == command['stage'])
            anchors = [(('viewport_field',), 'Shard Rover departure', sample['viewport_field'])]
            if 'viewport_city_centers' in sample:
                for j, name in enumerate(('actual_arrival_city', 'assigned_home_city')):
                    anchors.append((('viewport_city_centers', j), result[name]['name'],
                                    sample['viewport_city_centers'][j]))
            else:
                anchors.append((('viewport_assigned_home',), result['assigned_home_city']['name'],
                                sample['viewport_assigned_home']))
            for suffix, label, point in anchors:
                yield dict(metadata, checkpoint=command['stage'], viewport_size=viewport,
                           viewport_sha256=frame['frame_sha256'], pointer=json_pointer((*path, *suffix)),
                           frame_pointer=json_pointer((*path, 'screen_frames', frame_index, 'frame_sha256')),
                           kind='point', space=VIEWPORT_SPACE, label=label, point=point,
                           role='screen-sample-anchor')
        for name in ('actual_arrival_city', 'assigned_home_city'):
            site = result[name]
            yield dict(metadata, checkpoint=document['stages'][-1]['stage'],
                       source_receipt_sha256=document['stages'][-1]['first']['native_receipt_sha256'],
                       pointer=json_pointer(('command_result', name, 'tile')), kind='point', space=MAP_TILE,
                       label=site['name'], point=site['tile'],
                       actor={'kind': 'base', 'owner_slot': 1, 'native_slot': site['slot']})
    if retirement:
        phases = {stage['phase']: stage for stage in document['stages']}
        before = phases['retire-focused']
        removed = retirement['removed_actor']
        yield dict(metadata, checkpoint=before['stage'], viewport_sha256=before['first']['frame_sha256'],
                   source_receipt_sha256=before['first']['native_receipt_sha256'],
                   pointer='/retirement/removed_actor', kind='point', space=MAP_TILE,
                   label=removed['prototype_name'], point=[removed['x'], removed['y']], fields=['x', 'y'],
                   absent_at_checkpoint=phases['confirmed']['stage'], home_base_id=removed['home_base_id'],
                   actor={'kind': 'unit', 'owner_slot': removed['owner'], 'native_slot': removed['runtime_id'],
                          'prototype_name': removed['prototype_name']})
    if rehome or go_home or oak_route:
        return
    for phase, stage in zip(('before', 'after'), document['stages'][-2:], strict=True):
        checkpoint = stage['stage']
        entry = dict(metadata, checkpoint=checkpoint, viewport_sha256=stage['first']['frame_sha256'],
                     source_receipt_sha256=stage['first']['native_receipt_sha256'])
        if phase == 'after':
            entry['original_key'] = stage_inputs[document['stages'][-2]['stage']]['key']
        for i, unit in enumerate(document['route_tile_occupants'][phase]):
            yield dict(entry, pointer=json_pointer(('route_tile_occupants', phase, i, 'tile')),
                       kind='point', space=MAP_TILE, label=unit['prototype_name'], point=unit['tile'],
                       actor={'kind': 'unit', 'owner_slot': unit['owner'], 'native_slot': unit['runtime_id'],
                              'prototype_name': unit['prototype_name']})


def rover_cold_load_locations(document, metadata, viewport):
    geometry = {row['checkpoint']: (i, row) for i, row in enumerate(document['human_measured_geometry'])}
    oak_name = document['settled_turns'][0]['oak']['name']
    oak_tiles = {}
    for i, sample in enumerate(document['cold_samples']):
        checkpoint = sample['stage']
        _, frame = geometry[checkpoint]
        entry = dict(metadata, checkpoint=checkpoint, viewport_sha256=frame['viewport_frame_sha256'],
                     source_receipt_sha256=sample['original_receipt_sha256'], kind='point', space=MAP_TILE)
        oak = sample['oak']
        oak_tiles[checkpoint] = json_pointer(('cold_samples', i, 'oak', 'tile_xy'))
        yield dict(entry, pointer=oak_tiles[checkpoint], label=oak_name, point=oak['tile_xy'],
                   production_project=oak['project'], production_minerals=oak['minerals'],
                   actor={'kind': 'base', 'owner_slot': oak['owner_slot'], 'native_slot': oak['native_slot']})
        for j, unit in enumerate(sample['actor']):
            yield dict(entry, pointer=json_pointer(('cold_samples', i, 'actor', j)),
                       label=unit['prototype_name'], point=[unit['x'], unit['y']], fields=['x', 'y'],
                       home_base_id=unit['home_base_id'],
                       actor={'kind': 'unit', 'owner_slot': unit['owner'], 'native_slot': unit['runtime_id'],
                              'prototype_name': unit['prototype_name']})

    actions = document['actual_inputs']
    confirmations = (('save_confirmation', 'save-typed'), ('load_confirmation', 'cold-load-selected'),
                     ('summary_confirmation', 'cold-load-summary'))
    clicks = [((key,), checkpoint, 'ok', actions[key]) for key, checkpoint in confirmations]
    clicks.extend((('readback', i), row['stage'], row['element'], row)
                  for i, row in enumerate(actions['readback']) if 'point' in row)
    for path, checkpoint, element_id, action in clicks:
        i, frame = geometry[checkpoint]
        entry = dict(metadata, checkpoint=checkpoint, viewport_sha256=frame['viewport_frame_sha256'],
                     viewport_size=viewport, kind='point', space=VIEWPORT_SPACE,
                     pointer=json_pointer(('actual_inputs', *path, 'point')), point=action['point'])
        if element_id == 'oak-map-anchor':
            entry.update(label=oak_name, target_tile_pointer=oak_tiles[checkpoint])
        else:
            j, element = next((j, element) for j, element in enumerate(frame['observed_elements'])
                              if element['id'] == element_id)
            entry.update(label=element['label'],
                         control_pointer=json_pointer(('human_measured_geometry', i, 'observed_elements', j, 'bounds')))
        yield entry


def rover_field_order_locations(document, metadata, viewport):
    geometry = {row['checkpoint']: (i, row) for i, row in enumerate(document['human_measured_geometry'])}
    phase_points = {}
    owner = document['settled_turns'][0]['oak']['owner_slot']
    for i, sample in enumerate(document['samples']):
        checkpoint = sample['phase']
        entry = dict(metadata, checkpoint=checkpoint, viewport_sha256=sample['frame_sha256'],
                     source_receipt_sha256=sample['original_ground_sha256'], kind='point', space=MAP_TILE)
        actor = sample['actor']
        phase_points[checkpoint] = json_pointer(('samples', i, 'tile'))
        yield dict(entry, pointer=phase_points[checkpoint], label=actor['prototype_name'], point=sample['tile'],
                   home_base_id=actor['home_base_id'], native_order_code=actor['order_code'],
                   actor={'kind': 'unit', 'owner_slot': actor['owner'], 'native_slot': actor['runtime_id'],
                          'prototype_name': actor['prototype_name']})
        oak = sample['oak']
        yield dict(entry, pointer=json_pointer(('samples', i, 'oak', 'tile_xy')), label=oak['name'], point=oak['tile_xy'],
                   production_project=oak['project'], production_minerals=oak['minerals'],
                   actor={'kind': 'base', 'owner_slot': owner, 'native_slot': oak['native_slot']})

    for i, action in enumerate(document['actual_inputs']):
        if 'point' not in action:
            continue
        checkpoint = action['stage']
        j, frame = geometry[checkpoint]
        entry = dict(metadata, checkpoint=checkpoint, viewport_size=viewport, viewport_sha256=action['frame_sha256'],
                     kind='point', space=VIEWPORT_SPACE, label=action['label'], action=action['kind'],
                     pointer=json_pointer(('actual_inputs', i, 'point')), point=action['point'])
        if 'map_tile_xy' in action:
            entry['target_tile_pointer'] = phase_points[checkpoint]
        else:
            k = next(k for k, element in enumerate(frame['observed_elements']) if element['id'] == action['element'])
            entry['control_pointer'] = json_pointer(('human_measured_geometry', j, 'observed_elements', k, 'bounds'))
        yield entry


def garrison_campaign_locations(document, metadata, viewport):
    geometry = {row['checkpoint']: (i, row) for i, row in enumerate(document['human_measured_geometry'])}
    for i, world in enumerate(document['native_location_worlds']):
        checkpoint = world['stage']
        _, frame = geometry[checkpoint]
        observed = dict(metadata, checkpoint=checkpoint, kind='point', space=MAP_TILE,
                        viewport_sha256=frame['viewport_frame_sha256'], source_receipt_sha256=world['native_receipts'][0])
        for group, kind in (('units', 'unit'), ('bases', 'base')):
            for j, row in enumerate(world[group]):
                slot, owner = row['native_slot'], row['owner']
                yield dict(observed, pointer=json_pointer(('native_location_worlds', i, group, j, 'tile')),
                           point=row['tile'], label=row.get('prototype_name', f'Faction {owner} {kind} {slot}'),
                           tile_visibility_mask=row['tile_visibility_mask'],
                           actor={'kind': kind, 'owner_slot': owner, 'native_slot': slot})

    receipt = document['private_receipts'][0]['turn-hardware.private.jsonl']
    for i, event in enumerate(document['original_hardware_events']):
        if event['kind'] not in ('allocator-return', 'production-return') or 'actor' not in event:
            continue
        actor = event['actor']
        yield dict(metadata, checkpoint=f"{event['kind']}-{i}", kind='point', space=MAP_TILE,
                   source_receipt_sha256=receipt, pointer=json_pointer(('original_hardware_events', i, 'actor', 'tile')),
                   point=actor['tile'], label=document['target']['completed_recipe']['name'], home_base_id=actor['home'],
                   native_design_id=actor['design'], native_turn=event['turn'],
                   actor={'kind': 'unit', 'owner_slot': actor['owner'], 'native_slot': actor['slot']})

    for i, action in enumerate(document['actual_inputs']):
        checkpoint = action['stage']
        j, frame = geometry[checkpoint]
        k = next(k for k, element in enumerate(frame['observed_elements']) if element['id'] == action['element'])
        yield dict(metadata, checkpoint=checkpoint, viewport_size=viewport, viewport_sha256=action['frame_sha256'],
                   kind='point', space=VIEWPORT_SPACE, label=action['label'], point=action['point'],
                   pointer=json_pointer(('actual_inputs', i, 'point')),
                   control_pointer=json_pointer(('human_measured_geometry', j, 'observed_elements', k, 'bounds')))



def classic_colony_campaign_pointers(document, metadata, viewport, kinds=('point',)):
    measured = {row['checkpoint']: (('human_measured_geometry', i, 'observed_elements'), row['observed_elements'],
                                    row['frame_sha256'])
                for i, row in enumerate(document['human_measured_geometry'])}
    measured.update({row['id']: (('load_checkpoints', i, 'geometry'), row['geometry'], row['frame_sha256'])
                     for i, row in enumerate(document.get('load_checkpoints', ()))})
    saves = {row['save_input_from']: row for row in document.get('original_save_receipts', ())}
    for key in ('load_inputs', 'actual_inputs'):
        for i, action in enumerate(document.get(key, ())):
            checkpoint = action['from']
            if 'input_viewport_point' not in action:
                if 'point' in kinds and 'native_destination' in action:
                    yield dict(metadata, checkpoint=checkpoint, kind='point', space=MAP_TILE,
                               label=action['label'], point=action['native_destination'],
                               viewport_sha256=measured[checkpoint][2],
                               pointer=json_pointer((key, i, 'native_destination')), original_key=action['key'])
                continue
            path, elements, viewport_sha = measured[checkpoint]
            if 'point' not in kinds and action.get('input_kind') not in ('double_click', 'right_click'):
                continue
            boxes = list(campaign_geometry(elements, path, checkpoint, viewport, metadata, ('rectangle',)))
            candidates = [row['pointer'] for row in boxes if row['bounds'] == action['bounds']]
            if not candidates and action['label'] == 'ROVER FORMERS OCCUPANT':
                x, y = action['input_viewport_point']
                x0, y0, x1, y1 = action['bounds']
                for j, icon in enumerate(elements.get('elements', ())):
                    if icon.get('id') != 'rover-occupant' or icon.get('role') != 'image':
                        continue
                    left, top, right, bottom = icon['bounds']
                    if x0 <= left <= x < right <= x1 and y0 <= top <= y < bottom <= y1:
                        candidates.append(json_pointer((*path, 'elements', j, 'bounds')))
            if len(candidates) > 1:
                controls = json_pointer((*path, 'controls')) + '/'
                candidates = [ptr for ptr in candidates if ptr.startswith(controls)]
            point = action['input_viewport_point']
            pick = elements.get('map_pick', {}) if isinstance(elements, dict) else {}
            pick_control = None
            if pick.get('point') == point:
                pick_control = json_pointer((*path, 'map_pick', 'guard_crop'))
                if not candidates and action.get('input_kind') in ('double_click', 'right_click'):
                    pick_control = json_pointer((key, i, 'bounds'))
                    candidates.append(pick_control)
                    if 'rectangle' in kinds:
                        yield dict(metadata, checkpoint=checkpoint, viewport_sha256=viewport_sha,
                                   label=action['label'], viewport_size=viewport, pointer=pick_control,
                                   kind='rectangle', space=VIEWPORT_SPACE, bounds=action['bounds'],
                                   role='map-activation' if action['input_kind'] == 'double_click' else 'map-context',
                                   measurement='guarded-original-map-region')
            if not candidates and action.get('input_kind') == 'click':
                control_id = action['label'].lower() + '-tab'
                for box in boxes:
                    if box['pointer'] == json_pointer((*path, 'controls', control_id, 'bounds')):
                        left, top, right, bottom = box['bounds']
                        if left <= point[0] < right and top <= point[1] < bottom:
                            candidates.append(box['pointer'])
            if not candidates and action['label'] in ('MENU', 'CLOSE MENU') and (toggle := elements.get('menu_toggle')):
                left, top, right, bottom = toggle['bounds']
                if toggle['label'] == 'MENU' and left <= point[0] < right and top <= point[1] < bottom:
                    candidates.append(json_pointer((*path, 'menu_toggle', 'bounds')))
            if not candidates and action['label'].startswith(('WAITING SLOT ', 'OPEN WAITING SLOT ')) and (
                    waiting := elements.get('waiting_queue')):
                for j, slot in enumerate(waiting['rows']):
                    labels = (f"WAITING SLOT {slot['slot']}", f"OPEN WAITING SLOT {slot['slot']} CONTEXT")
                    if action['label'] not in labels:
                        continue
                    left, top, right, bottom = slot['caption']['bounds']
                    x0, y0, x1, y1 = action['bounds']
                    if x0 <= left <= point[0] < right <= x1 and y0 <= top <= point[1] < bottom <= y1:
                        candidates.append(json_pointer((*path, 'waiting_queue', 'rows', j, 'caption', 'bounds')))
            if not candidates and action['label'].endswith(' CITIZEN JOB'):
                for j, portrait in enumerate(elements['citizen_portraits']):
                    left, top, right, bottom = portrait['bounds']
                    if left <= point[0] < right and top <= point[1] < bottom:
                        candidates.append(json_pointer((*path, 'citizen_portraits', j, 'bounds')))
            control, = candidates
            if 'point' not in kinds:
                continue
            entry = dict(metadata, checkpoint=checkpoint, viewport_sha256=viewport_sha,
                         point=action['input_viewport_point'], control_pointer=control, kind='point',
                         space=VIEWPORT_SPACE, label=action['label'], viewport_size=viewport,
                         pointer=json_pointer((key, i, 'input_viewport_point')))
            if control == pick_control:
                entry['target_tile_pointer'] = json_pointer((*path, 'map_pick', 'tile_xy'))
                entry['target_canvas_pointer'] = json_pointer((*path, 'map_pick', 'point'))
            elif (hit := elements.get('capital_hit')) and (hit['point'], hit['camera_linked_bounds']) == (point, action['bounds']):
                entry['target_tile_pointer'] = json_pointer((*path, 'capital_hit', 'native_tile'))
                entry['target_canvas_pointer'] = json_pointer((*path, 'capital_hit', 'point'))
            elif (isinstance(elements, dict) and elements.get('view') == 'classic-gaian-base-operations'
                  and control == json_pointer((*path, 'row', 'bounds'))):
                entry['target_tile_pointer'] = json_pointer((*path, 'row', 'native_city', 'tile_xy'))
            if 'input_kind' in action:
                entry['input_kind'] = action['input_kind']
            if 'mouse_button' in action:
                entry['mouse_button'] = action['mouse_button']
            if 'pointer_button' in action:
                entry['mouse_button'] = action['pointer_button']
            if stored := saves.get(checkpoint):
                entry.update(original_save_sha256=stored['sha256'], original_save_completed_turns=stored['turns'])
            if checkpoint in ('reload-title', 'reload-selector', 'reload-confirm-year') and (
                    handoff := document.get('source_load_handoff')):
                entry.update(original_source_save_sha256=handoff['source_save_sha256'],
                             original_load_preamble_sha256=(handoff.get('load_preamble_sha256')
                                                           or handoff['original_load_preamble_sha256']))
            yield entry


def classic_city_readback_native_locations(document, frames, metadata):
    def city_location(path, checkpoint, city, receipt):
        return dict(metadata, checkpoint=checkpoint, pointer=json_pointer((*path, 'tile')),
                    kind='point', space=MAP_TILE, label=city['name'], point=city['tile'],
                    viewport_sha256=frames[checkpoint]['frame_sha256'], source_receipt_sha256=receipt,
                    production_project=city['project'], production_minerals=city['minerals'],
                    actor={'kind': 'base', 'owner_slot': city['owner'], 'native_slot': city['runtime_id']})

    def unit_location(path, checkpoint, unit, receipt):
        return dict(metadata, checkpoint=checkpoint, pointer=json_pointer((*path, 'tile')),
                    kind='point', space=MAP_TILE, label=unit['prototype_name'], point=unit['tile'],
                    viewport_sha256=frames[checkpoint]['frame_sha256'], source_receipt_sha256=receipt,
                    native_design_id=unit['prototype'], home_base_id=unit['home'], order_code=unit['order'],
                    actor={'kind': 'unit', 'owner_slot': unit['owner'], 'native_slot': unit['runtime_id']})

    if report := document.get('base_operations_report_scope'):
        checkpoint = 'baseops-garrison'
        frame = frames[checkpoint]
        if report['native_world_sha256'] != frame['native_world_sha256']:
            raise ValueError('Original Base Operations census differs from the report frame')
        for field, role in (('native_same_owner_actors_stationed_on_reported_city_tile', 'stationed'),
                            ('native_home_slot_units_outside_city_tile', 'home-away')):
            for i, unit in enumerate(report[field]):
                yield dict(metadata, checkpoint=checkpoint, kind='point', space=MAP_TILE,
                           pointer=json_pointer(('base_operations_report_scope', field, i, 'tile_xy')),
                           label=unit['name'], point=unit['tile_xy'], viewport_sha256=frame['frame_sha256'],
                           source_receipt_sha256=report['native_world_sha256'], role=role,
                           native_design_id=unit['design'], native_order=unit['native_order'], home_base_id=unit['home_slot'],
                           actor={'kind': 'unit', 'owner_slot': unit['native_owner_slot'], 'native_slot': unit['slot']})

    if survey := document.get('pre_advance_city_readback'):
        checkpoint = survey['observer_handoff']['to']
        receipt = survey['native_world_sha256']
        path = ('pre_advance_city_readback',)
        yield city_location((*path, 'native_city'), checkpoint, survey['native_city'], receipt)
        for i, unit in enumerate(survey['native_homed_units']):
            yield unit_location((*path, 'native_homed_units', i), checkpoint, unit, receipt)
    for i, starve in enumerate(document.get('gaia_starvation_phases', ())):
        for phase in ('pending', 'settled'):
            checkpoint = starve[f'{phase}_checkpoint']
            receipt = frames[checkpoint]['native_world_sha256']
            path = ('gaia_starvation_phases', i, phase)
            row = starve[phase]
            yield city_location((*path, 'city'), checkpoint, row['city'], receipt)
            for j, unit in enumerate(row['gaian_rover_formers']):
                yield unit_location((*path, 'gaian_rover_formers', j), checkpoint, unit, receipt)
    if build := document.get('observed_command_nexus_build'):
        for i, event in enumerate(build['measured_city_phases']):
            yield city_location(('observed_command_nexus_build', 'measured_city_phases', i, 'city'),
                                event['checkpoint'], event['city'], event['native_world_sha256'])
    assignment = document.get('pre_advance_citizen_assignment', {})
    allocation_groups = ((('pre_advance_citizen_assignment', 'capital_allocation_phases'), 'city',
                          assignment.get('capital_allocation_phases', ())),
                         (('ordinary_capital_allocation_samples',), 'capital',
                          document.get('ordinary_capital_allocation_samples', ())))
    for path, key, samples in allocation_groups:
        for i, sample in enumerate(samples):
            checkpoint = sample['checkpoint']
            city = sample[key]
            frame = frames[checkpoint]
            yield dict(metadata, checkpoint=checkpoint, pointer=json_pointer((*path, i, key)),
                       kind='point', space=MAP_TILE, label=city['name'], point=[city['x'], city['y']], fields=['x', 'y'],
                       viewport_sha256=frame['frame_sha256'], source_receipt_sha256=frame['native_world_sha256'],
                       native_allocation_sha256=sample['all_city_allocation_sha256'],
                       worked_tile_mask=city['worked_tile_mask'], specialist_count=city['specialist_count'],
                       nutrients_intake=city['nutrients_intake'], minerals_intake=city['minerals_intake'],
                       actor={'kind': 'base', 'owner_slot': city['owner'], 'native_slot': city['slot']})
    for i, phase in enumerate(document.get('rover_birth_pending_and_strict', ())):
        path = ('rover_birth_pending_and_strict', i)
        checkpoint, receipt = phase['checkpoint'], phase['native_world_sha256']
        yield city_location((*path, 'city'), checkpoint, phase['city'], receipt)
        for j, unit in enumerate(phase['gaian_rover_formers']):
            yield unit_location((*path, 'gaian_rover_formers', j), checkpoint, unit, receipt)
    for site, phases in document.get('measured_rival_city_phases', {}).items():
        for i, phase in enumerate(phases):
            path = ('measured_rival_city_phases', site, i)
            checkpoint, receipt = phase['checkpoint'], phase['native_world_sha256']
            if city := phase['city']:
                yield city_location((*path, 'city'), checkpoint, city, receipt)
            for field in ('measured_home_actors', 'site_actors', 'home_actors'):
                for j, unit in enumerate(phase.get(field, ())):
                    yield unit_location((*path, field, j), checkpoint, unit, receipt)
    for i, change in enumerate(document.get('observed_city_ownership_changes', ())):
        path = ('observed_city_ownership_changes', i)
        for phase in ('from', 'to'):
            checkpoint = change[f'{phase}_checkpoint']
            receipt = frames[checkpoint]['native_world_sha256']
            city_field, actor_field = f'{phase}_city', f'{phase}_site_actors'
            yield city_location((*path, city_field), checkpoint, change[city_field], receipt)
            for j, unit in enumerate(change[actor_field]):
                yield unit_location((*path, actor_field, j), checkpoint, unit, receipt)
    for i, site in enumerate(document.get('morgan_site_phases', ())):
        path = ('morgan_site_phases', i)
        checkpoint, receipt = site['checkpoint'], site['native_world_sha256']
        for j, city in enumerate(site['cities_here']):
            yield city_location((*path, 'cities_here', j), checkpoint, city, receipt)
        for j, unit in enumerate(site['local_city_home_actors']):
            yield unit_location((*path, 'local_city_home_actors', j), checkpoint, unit, receipt)


def classic_sensor_order_locations(document, geometry, metadata):
    series = ((('field_sensor_order', 'native_samples'), document['field_sensor_order']['native_samples']),
              (('sensor_native_follow_through',), document['sensor_native_follow_through']))
    for path, samples in series:
        for i, sample in enumerate(samples):
            checkpoint = sample['checkpoint']
            frame = geometry[checkpoint]
            receipt = sample.get('native_world_sha256', sample.get('world_sha256'))
            if receipt != frame['native_world_sha256']:
                raise ValueError(f'Original Sensor sample and checkpoint world differ at {checkpoint}')
            native = dict(metadata, checkpoint=checkpoint, kind='point', space=MAP_TILE,
                          viewport_sha256=frame['frame_sha256'], native_world_sha256=receipt)
            target = sample['target_tile']
            yield dict(native, label='Original Sensor Array target', point=target['tile'],
                       source_receipt_sha256=sample.get('tile_sample_sha256') or frame['tile_observation_receipt_sha256'],
                       native_tile_sha256=target['raw_tile_sha256'],
                       pointer=json_pointer((*path, i, 'target_tile', 'tile')),
                       terrain_state={k: target[k] for k in ('items', 'sensor')})
            if 'third_rover' in sample:
                unit, unit_path = sample['third_rover'], (*path, i, 'third_rover', 'tile')
            else:
                unit, = sample['actor_at_site']
                unit_path = (*path, i, 'actor_at_site', 0, 'tile')
            yield dict(native, label=unit['prototype_name'], point=unit['tile'],
                       source_receipt_sha256=receipt, pointer=json_pointer(unit_path),
                       native_design_id=unit['prototype'], home_base_id=unit['home'], order_code=unit['order'],
                       movement_spent=unit['spent'],
                       actor={'kind': 'unit', 'owner_slot': unit['owner'], 'native_slot': unit['runtime_id']})


def classic_rover_support_locations(samples, geometry, metadata):
    for i, sample in enumerate(samples):
        checkpoint = sample['checkpoint']
        frame = geometry[checkpoint]
        if sample['native_world_sha256'] != frame['native_world_sha256']:
            raise ValueError(f'Original Rover support sample and measured world differ at {checkpoint}')
        path = ('rover_formers_support_notice_native_samples', i)
        city = sample['capital']
        native = dict(metadata, checkpoint=checkpoint, kind='point', space=MAP_TILE,
                      viewport_sha256=frame['frame_sha256'], native_world_sha256=sample['native_world_sha256'])
        yield dict(native, label=city['name'], point=city['native_tile'],
                   pointer=json_pointer((*path, 'capital', 'native_tile')),
                   source_receipt_sha256=sample['native_allocations_sha256'],
                   raw_minerals_surplus=city['minerals_surplus'],
                   actor={'kind': 'base', 'owner_slot': city['owner'], 'native_slot': city['slot']})
        for j, unit in enumerate(sample['home_rover_formers']):
            yield dict(native, label=unit['name'], point=[unit['x'], unit['y']], fields=['x', 'y'],
                       pointer=json_pointer((*path, 'home_rover_formers', j)),
                       source_receipt_sha256=sample['native_world_sha256'], native_design_id=unit['prototype'],
                       home_base_id=unit['home'], order_code=unit['order'], damage=unit['damage'],
                       actor={'kind': 'unit', 'owner_slot': unit['owner'], 'native_slot': unit['slot']})


def classic_capital_project_locations(document, metadata, sample_key):
    geometry = {row['checkpoint']: row for row in document['human_measured_geometry']}
    for i, stage in enumerate(document['human_measured_geometry']):
        if 'full_base_record_receipt_sha256' not in stage or 'native_capital' not in stage:
            continue
        city = stage['native_capital']
        governor = {'native_governor_word': city['governor_word']} if 'governor_word' in city else {}
        yield dict(metadata, checkpoint=stage['checkpoint'], kind='point', space=MAP_TILE,
                   label=city['name'], point=city['native_tile'],
                   viewport_sha256=stage['frame_sha256'], source_receipt_sha256=stage['full_base_record_receipt_sha256'],
                   native_world_sha256=stage['native_world_sha256'],
                   pointer=json_pointer(('human_measured_geometry', i, 'native_capital', 'native_tile')),
                   production_project=city['project'], **governor,
                   production_minerals=city['minerals'], waiting_production_projects=city['waiting'],
                   actor={'kind': 'base', 'owner_slot': city['owner'], 'native_slot': city['slot']})
    for i, sample in enumerate(document[sample_key]):
        checkpoint = sample['checkpoint']
        frame = geometry[checkpoint]
        if sample['native_world_sha256'] != frame['native_world_sha256']:
            raise ValueError(f'Original capital production differs from the measured world at {checkpoint}')
        city = sample['capital']
        surplus = {'raw_minerals_surplus': sample['observed_mineral_surplus_word']} if 'observed_mineral_surplus_word' in sample else {}
        yield dict(metadata, checkpoint=checkpoint, kind='point', space=MAP_TILE,
                   label=city['name'], point=city['native_tile'],
                   viewport_sha256=frame['frame_sha256'], source_receipt_sha256=sample['native_world_sha256'],
                   pointer=json_pointer((sample_key, i, 'capital', 'native_tile')),
                   production_project=city['project'], production_minerals=city['minerals'],
                   waiting_production_projects=city['waiting'], **surplus,
                   actor={'kind': 'base', 'owner_slot': city['owner'], 'native_slot': city['slot']})


def campaign_native_locations(turn, path, checkpoint, metadata):
    groups = [(('all_factions', faction_index, series), kind, player[series])
              for faction_index, player in enumerate(turn['all_factions'])
              for series, kind in (('units', 'unit'), ('cities', 'base'))]
    groups.append((('neutral_units',), 'unit', turn['neutral_units']))
    for group, kind, actors in groups:
        for actor_index, row in enumerate(actors):
            slot = row['runtime_id']
            actor = {'kind': kind, 'owner_slot': row['owner'], 'native_slot': slot}
            if kind == 'unit':
                actor['prototype_name'] = row['prototype_name']
            label = row.get('prototype_name', f"Faction {row['owner']} {kind} {slot}")
            pointer = json_pointer((*path, *group, actor_index, 'tile'))
            yield dict(metadata, checkpoint=checkpoint, pointer=pointer, label=label, kind='point',
                       space=MAP_TILE, point=row['tile'], actor=actor)


def campaign_locations(directory, kinds=('rectangle',)):
    """List locations from recorded single campaigns with their own provenance."""
    state_trace = directory / 'state_trace'
    originals = state_trace / 'original-campaign-observations'
    tails = sorted((state_trace / 'original-campaign-tail-observations').glob('*.json'))
    if tails:
        # The campaign validator uses this module's rectangle checks.
        from state_trace.original_campaign_tail import BASE, MODE, checked_base

        base = read_json(originals / BASE.name)
        tail_anchor = checked_base(base)
    for source in chain(sorted(originals.glob('*.json')), tails):
        data = read_json(source)
        mode = data.get('observation_mode')
        if data.get('schema_version') != 1:
            continue
        if source in tails and mode == MODE and data.get('base') == tail_anchor:
            manifest = base['provenance']
        elif mode == 'one-consecutive-original-campaign':
            manifest = data.get('provenance', {})
        else:
            continue
        executable = manifest.get('executable_sha256')
        if executable not in ORIGINALS:
            continue
        viewport = manifest['viewport']
        metadata = {'source': source.relative_to(directory).as_posix(), 'edition': ORIGINALS[executable],
                    'executable_sha256': executable, 'case': source.stem, 'observation_mode': mode}
        if epoch := data.get('epoch'):
            metadata['original_epoch'] = epoch
        classic_colony = metadata['edition'] == 'classic' and source.stem.startswith(
            'classic-rival-colony-')
        for index, turn in enumerate(data['settled_turns']):
            checkpoint = f"MY{turn['year']}"
            path = ('settled_turns', index)
            if 'rectangle' in kinds:
                yield from campaign_geometry(turn['settled_hud'], (*path, 'settled_hud'), checkpoint,
                                             viewport, metadata, ('rectangle',))
            if 'point' in kinds:
                native = dict(metadata)
                if classic_colony:
                    native['source_receipt_sha256'] = turn.get('provenance', turn)['native_world_sha256']
                yield from campaign_native_locations(turn, path, checkpoint, native)
        if 'point' in kinds and classic_colony:
            frames = {row['checkpoint']: row['frame_sha256'] for row in data['human_measured_geometry']}
            targets = (('road_target_native_samples', 'Original road target'),
                       ('cultivation_target_native_samples', 'Original farm target'),
                       ('farm_target_native_samples', 'Original farm target'),
                       ('new_improvement_native_samples', 'Original Solar Collector target'))
            for field, label in targets:
                for j, sample in enumerate(data.get(field, ())):
                    checkpoint, tile = sample['checkpoint'], sample['target']
                    yield dict(metadata, checkpoint=checkpoint, kind='point', space=MAP_TILE,
                               label=label, point=tile['tile'], viewport_sha256=frames[checkpoint],
                               source_receipt_sha256=sample['target_tile_receipt_sha256'],
                               native_world_sha256=sample['native_world_sha256'],
                               pointer=json_pointer((field, j, 'target', 'tile')),
                               terrain_state={k: tile[k] for k in ('items', 'road', 'farm', 'solar') if k in tile})
            field_samples = data.get('post_save_field', {}).get('native_samples', ())
            for j, sample in enumerate(field_samples):
                for field, label in (('older_tile', 'Original farm target'), ('new_tile', 'Original Solar Collector target')):
                    if field not in sample:
                        continue
                    checkpoint, tile = sample['checkpoint'], sample[field]
                    yield dict(metadata, checkpoint=checkpoint, kind='point', space=MAP_TILE,
                               label=label, point=tile['tile'], viewport_sha256=frames[checkpoint],
                               source_receipt_sha256=sample['native_world_sha256'], native_tile_sha256=tile['raw_tile_sha256'],
                               pointer=json_pointer(('post_save_field', 'native_samples', j, field, 'tile')),
                               terrain_state={k: tile[k] for k in ('items', 'road', 'farm', 'solar')})
            if project := data.get('observed_virtual_world_build'):
                for j, phase in enumerate(project['measured_city_phases']):
                    checkpoint, city = phase['checkpoint'], phase['town']
                    yield dict(metadata, checkpoint=checkpoint, kind='point', space=MAP_TILE,
                               label=city['name'], point=city['tile'], viewport_sha256=frames[checkpoint],
                               source_receipt_sha256=phase['native_world_sha256'],
                               pointer=json_pointer(('observed_virtual_world_build', 'measured_city_phases', j, 'town', 'tile')),
                               production_project=city['project'], production_minerals=city['minerals'],
                               actor={'kind': 'base', 'owner_slot': city['owner'], 'native_slot': city['runtime_id']})
            if birth := data.get('second_rover_birth'):
                for j, sample in enumerate(birth['native_samples']):
                    checkpoint, city = sample['checkpoint'], sample['city']
                    path = ('second_rover_birth', 'native_samples', j)
                    native = dict(metadata, checkpoint=checkpoint, kind='point', space=MAP_TILE,
                                  viewport_sha256=frames[checkpoint], source_receipt_sha256=sample['native_world_sha256'])
                    yield dict(native, pointer=json_pointer((*path, 'city', 'tile')), label=city['name'], point=city['tile'],
                               production_project=city['project'], production_minerals=city['minerals'],
                               actor={'kind': 'base', 'owner_slot': city['owner'], 'native_slot': city['runtime_id']})
                    for k, unit in enumerate(sample['gaian_rover_formers']):
                        born_here = (checkpoint == birth['receipt_at_settlement']
                                     and unit['runtime_id'] == birth['new_runtime_slot'])
                        yield dict(native, pointer=json_pointer((*path, 'gaian_rover_formers', k, 'tile')),
                                   label=unit['prototype_name'], point=unit['tile'], native_design_id=unit['prototype'],
                                   home_base_id=unit['home'], order_code=unit['order'], first_observed_at_birth=born_here,
                                   actor={'kind': 'unit', 'owner_slot': unit['owner'], 'native_slot': unit['runtime_id']})
        if 'point' in kinds and classic_colony and (support := data.get('rover_formers_support_notice_native_samples')):
            geometry = {row['checkpoint']: row for row in data['human_measured_geometry']}
            yield from classic_rover_support_locations(support, geometry, metadata)
        if 'point' in kinds and classic_colony:
            for sample_key in ('post_toggle_capital_samples', 'queue_through_turn_samples', 'hurry_through_turn_samples'):
                if sample_key in data:
                    yield from classic_capital_project_locations(data, metadata, sample_key)
        if 'point' in kinds and classic_colony and 'field_sensor_order' in data:
            geometry = {row['checkpoint']: row for row in data['human_measured_geometry']}
            yield from classic_sensor_order_locations(data, geometry, metadata)
        if 'point' in kinds and classic_colony and (boundaries := data.get('same_year_native_boundaries')):
            frames = {row['checkpoint']: row['frame_sha256'] for row in data['human_measured_geometry']}
            for i, world in enumerate(boundaries):
                checkpoint = world['checkpoint']
                native = dict(metadata, source_receipt_sha256=world['native_world_sha256'],
                              viewport_sha256=frames[checkpoint])
                yield from campaign_native_locations(world, ('same_year_native_boundaries', i), checkpoint, native)
        if 'point' in kinds and classic_colony and (interlude := data.get('same_year_interlude_native')):
            frames = {row['checkpoint']: row['frame_sha256'] for row in data['human_measured_geometry']}
            for checkpoint, receipt in interlude['native_sha256_by_checkpoint'].items():
                world = interlude['observed_worlds'][receipt]
                native = dict(metadata, source_receipt_sha256=receipt, viewport_sha256=frames[checkpoint])
                path = ('same_year_interlude_native', 'observed_worlds', receipt)
                yield from campaign_native_locations(world, path, checkpoint, native)
        if 'point' in kinds and classic_colony and (workshop := data.get('milestone_workshop')):
            frames = {row['checkpoint']: row for row in data['human_measured_geometry']}
            project_sites = [(checkpoint, ('pending_site_samples', checkpoint, i), city)
                             for checkpoint, cities in data['pending_site_samples'].items() for i, city in enumerate(cities)]
            project_sites.extend((checkpoint, ('milestone_workshop', field), workshop[field])
                                 for field, checkpoint in (('gaia_before', 'my2261-workshop-map'),
                                                           ('gaia_after', 'my2261-workshop-map-queued')))
            for checkpoint, path, city in project_sites:
                observed = frames[checkpoint]
                yield dict(metadata, checkpoint=checkpoint, pointer=json_pointer((*path, 'tile')),
                           kind='point', space=MAP_TILE, label=city['name'], point=city['tile'],
                           viewport_sha256=observed['frame_sha256'], source_receipt_sha256=observed['native_world_sha256'],
                           production_project=city['project'], production_minerals=city['minerals'],
                           actor={'kind': 'base', 'owner_slot': city['owner'], 'native_slot': city['runtime_id']})
        if classic_colony and (worlds := data.get('workshop_world_states')):
            if 'rectangle' in kinds:
                for i, load in enumerate(data['load_checkpoints']):
                    frame = dict(metadata, viewport_sha256=load['frame_sha256'])
                    yield from campaign_geometry(load['geometry'], ('load_checkpoints', i, 'geometry'),
                                                 load['id'], viewport, frame, kinds)
                for i, receipt in enumerate(data['fresh_original_receipts']):
                    yield dict(metadata, checkpoint='reload-selector', original_run=i + 1, kind='rectangle',
                               space=VIEWPORT_SPACE, viewport_size=viewport, viewport_sha256=receipt['load_frame_sha256s'][1],
                               pointer=json_pointer(('fresh_original_receipts', i, 'load_selected_filename_bounds')),
                               label='Selected original filename glyphs', bounds=receipt['load_selected_filename_bounds'])
            if 'point' in kinds:
                measured = {row['checkpoint']: row for row in data['human_measured_geometry']}
                for phase, checkpoint in (('loaded', 'map'), ('queued', 'map-queued')):
                    witness = measured[checkpoint]
                    native = dict(metadata, source_receipt_sha256=witness['native_world_sha256'],
                                  viewport_sha256=witness['frame_sha256'])
                    yield from campaign_native_locations(worlds[phase], ('workshop_world_states', phase), checkpoint, native)
        for index, measured in enumerate(data['human_measured_geometry']):
            path = ('human_measured_geometry', index, 'observed_elements')
            elements = measured['observed_elements']
            checkpoint = measured['checkpoint']
            frame = dict(metadata, checkpoint=checkpoint)
            if 'viewport_frame_sha256' in measured:
                frame['viewport_sha256'] = measured['viewport_frame_sha256']
            elif classic_colony:
                frame['viewport_sha256'] = measured['frame_sha256']
            measured_receipt = (measured.get('native_world_sha256')
                                or measured.get('native_world_sha256_before_and_after_sample_window'))
            for entry in campaign_geometry(elements, path, checkpoint, viewport, frame, kinds):
                if link := entry.get('related_native_city'):
                    link['source_receipt_sha256'] = measured['native_world_sha256']
                elif (entry.get('actor', {}).get('kind') == 'base'
                      and data.get('base_operations_report_scope')):
                    entry.setdefault('source_receipt_sha256', measured['native_world_sha256'])
                if (entry.get('actor', {}).get('kind') == 'base'
                        and ('diplomatic_scan_scope' in data or 'economy_scan_scope' in data)):
                    entry.setdefault('source_receipt_sha256', measured_receipt)
                if (faction := entry.get('observed_faction_slot')) is not None:
                    settled, = data['settled_turns']
                    receipt = settled['provenance']['native_world_sha256']
                    if receipt != measured_receipt:
                        raise ValueError('Original faction report differs from its settled roster')
                    position, = (i for i, owner in enumerate(settled['all_factions']) if owner['slot'] == faction)
                    entry['related_native_faction'] = {
                        'source': frame['source'], 'source_receipt_sha256': receipt,
                        'pointer': json_pointer(('settled_turns', 0, 'all_factions', position)),
                    }
                if (slot := entry.get('observed_contact_faction_slot')) is not None and (
                        readback := data.get('pre_advance_commlink')):
                    if any(check['frame_sha256'] == frame.get('viewport_sha256')
                           and check['native_world_sha256'] == measured.get('native_world_sha256')
                           for check in readback['source_checks']):
                        faction_index, = (i for i, faction in enumerate(readback['native_faction_counts'])
                                          if faction['slot'] == slot)
                        entry['related_native_faction'] = {
                            'source': frame['source'],
                            'pointer': json_pointer(('pre_advance_commlink', 'native_faction_counts', faction_index)),
                            'source_receipt_sha256': measured['native_world_sha256'],
                        }
                yield entry
            if 'point' in kinds and 'native_capital_energy_words' in measured:
                city = measured['native_capital']
                receipt = (measured.get('full_base_record_receipt_sha256')
                           or measured['native_capital_energy_words_receipt_sha256'])
                yield dict(frame, kind='point', space=MAP_TILE, label=city['name'], point=city['native_tile'],
                           pointer=json_pointer(('human_measured_geometry', index, 'native_capital', 'native_tile')),
                           source_receipt_sha256=receipt, native_energy_words=measured['native_capital_energy_words'],
                           actor={'kind': 'base', 'owner_slot': city['owner'], 'native_slot': city['slot']})
            if ('point' in kinds and classic_colony and isinstance(elements, dict)
                    and elements.get('view') == 'laboratory-summary' and elements['selected_tab'] == 'bases'):
                for j, row in enumerate(elements['rows']):
                    if 'native_city_tile' not in row:
                        continue
                    yield dict(frame, kind='point', space=MAP_TILE, label=row['name']['label'],
                               point=row['native_city_tile'], pointer=json_pointer((*path, 'rows', j, 'native_city_tile')),
                               source_receipt_sha256=measured['native_world_sha256'],
                               related_paint_pointer=json_pointer((*path, 'rows', j, 'name', 'bounds')),
                               painted_labs_per_year=row['per_year']['painted_value'],
                               actor={'kind': 'base', 'owner_slot': 1, 'native_slot': row['native_city_slot']})
            if 'point' in kinds:
                for element_index, element in enumerate(elements):
                    if 'input_xy' in element:
                        control = (*path, element_index)
                        yield dict(frame, pointer=json_pointer((*control, 'input_xy')), label=element['label'],
                                   kind='point', point=element['input_xy'], space=VIEWPORT_SPACE,
                                   viewport_size=viewport, control_pointer=json_pointer((*control, 'bounds')))
        if 'rectangle' in kinds and classic_colony and (selector := data.get('unconfirmed_t60_selector')):
            evidence = dict(metadata, checkpoint='my2161-save-selector', kind='rectangle', space=VIEWPORT_SPACE,
                            viewport_size=viewport, viewport_sha256=selector['original_frame_sha256'],
                            comparison_viewport_sha256=selector['pretyping_frame_sha256'],
                            source_receipt_sha256=selector['native_pending_receipt_sha256'])
            for field, label in (('caret_difference_bounds', 'Painted filename caret difference'),
                                 ('unchanged_original_selection_excluding_caret_bounds', 'Painted selection excluding caret')):
                yield dict(evidence, pointer=json_pointer(('unconfirmed_t60_selector', field)),
                           label=label, bounds=selector[field])
        if classic_colony:
            yield from classic_colony_campaign_pointers(data, metadata, viewport, kinds)
            if 'point' in kinds:
                frames = {row['checkpoint']: row for row in data['human_measured_geometry']}
                yield from classic_city_readback_native_locations(data, frames, metadata)
        for index, turn in enumerate(data.get('original_turn_inputs', ())):
            path = ('original_turn_inputs', index)
            frame = dict(metadata, checkpoint=f"MY{2100 + turn['from_native']}", label='TURN COMPLETE',
                         space=VIEWPORT_SPACE, viewport_size=viewport, viewport_sha256=turn['frame_sha256'])
            control = json_pointer((*path, 'painted_bounds'))
            if 'rectangle' in kinds:
                yield dict(frame, pointer=control, kind='rectangle', bounds=turn['painted_bounds'])
            if 'point' in kinds:
                yield dict(frame, pointer=json_pointer((*path, 'viewport_point')), kind='point',
                           point=turn['viewport_point'], control_pointer=control)
        if 'point' in kinds:
            yield from oak_campaign_event_locations(data, metadata)
        yield from rover_campaign_locations(data, metadata, viewport, kinds)
        if 'point' in kinds and 'previous_late_rename_observation_sha256' in manifest:
            yield from rover_cold_load_locations(data, metadata, viewport)
        if 'point' in kinds and 'previous_cold_rename_observation_sha256' in manifest:
            yield from rover_field_order_locations(data, metadata, viewport)
        if 'point' in kinds and 'original_hardware_observer_sha256' in manifest and 'native_location_worlds' in data:
            yield from garrison_campaign_locations(data, metadata, viewport)
    if 'rectangle' in kinds:
        reload_directory = directory / 'state_trace' / 'original-campaign-reload-observations'
        for source in sorted(reload_directory.glob('*.json')):
            data = read_json(source)
            executable, mode = data['executable_sha256'], data['observation_mode']
            if executable not in ORIGINALS or data['schema_version'] != 1 or mode != 'fresh-save-replay':
                continue
            metadata = {'source': source.relative_to(directory).as_posix(), 'edition': ORIGINALS[executable],
                        'executable_sha256': executable, 'case': source.stem, 'observation_mode': mode}
            for index, stage in enumerate(data['stages']):
                yield from campaign_geometry(stage['controls'], ('stages', index, 'controls'), stage['id'],
                                             data['viewport_size'], dict(metadata, viewport_sha256=stage['viewport_frame_sha256']),
                                             ('rectangle',))
    yield from garden_riot_locations(directory, kinds)
    yield from lal_organic_council_locations(directory, kinds)
    yield from lal_barter_campaign_locations(directory, kinds)
    yield from workshop_probe_campaign_locations(directory, kinds)
    yield from new_jerusalem_campaign_locations(directory, kinds)
    yield from rival_expansion_campaign_locations(directory, kinds)
    yield from university_elimination_campaign_locations(directory, kinds)
    yield from weather_paradigm_campaign_locations(directory, kinds)
    yield from sunspot_campaign_locations(directory, kinds)
    yield from workshop_air_campaign_locations(directory, kinds)
    yield from prometheus_campaign_locations(directory, kinds)
    yield from retirement_campaign_locations(directory, kinds)
    yield from post_retirement_campaign_locations(directory, kinds)
    yield from workshop_role_progress_locations(directory, kinds)
    yield from recovered_campaign_locations(directory, kinds)
    yield from recovered_save_campaign_locations(directory, kinds)
    yield from recovered_save_campaign_locations(directory, kinds, source=RECOVERED_RESERVE_SOURCE)
    yield from recovered_save_campaign_locations(directory, kinds, source=RECOVERED_RESEARCH_SOURCE)
    yield from dual_workshop_campaign_locations(directory, kinds)
    yield from resonance_workshop_locations(directory, kinds)
    yield from clean_reactor_workshop_locations(directory, kinds)
    yield from recovered_save_campaign_locations(directory, kinds, source=RECOVERED_OAK_ROLLOVER_SOURCE)
    yield from recovered_save_campaign_locations(directory, kinds, source=RECOVERED_FIELD_MODULATION_SOURCE)
    yield from recovered_save_campaign_locations(directory, kinds, source=RECOVERED_ARMOR_CANCEL_SOURCE)
    yield from recovered_save_campaign_locations(directory, kinds, source=RECOVERED_SUNSPOT_SOURCE)
    yield from recovered_save_campaign_locations(directory, kinds, source=RECOVERED_BIO_ENGINEERING_SOURCE)
    yield from recovered_save_campaign_locations(directory, kinds, source=RECOVERED_VACCINE_SOURCE)
    yield from recovered_save_campaign_locations(directory, kinds, source=RECOVERED_NETWORK_OVERLOAD_SOURCE)
    yield from recovered_save_campaign_locations(directory, kinds, source=RECOVERED_NETWORK_NODE_SOURCE)
    yield from recovered_save_campaign_locations(directory, kinds, source=RECOVERED_HAIL_SOURCE)
    yield from recovered_save_campaign_locations(directory, kinds, source=RECOVERED_MMI_SOURCE)
    yield from recovered_save_campaign_locations(directory, kinds, source=RECOVERED_BOOM_EXPIRY_SOURCE)
    yield from recovered_save_campaign_locations(directory, kinds, source=RECOVERED_OAK_STOCK_SOURCE)
    yield from recovered_save_campaign_locations(directory, kinds, source=RECOVERED_DIGITAL_SENTIENCE_SOURCE)
    yield from recovered_save_campaign_locations(directory, kinds, source=RECOVERED_CYBERNETIC_SOURCE)
    yield from recovered_save_campaign_locations(directory, kinds, source=RECOVERED_HERCULES_RECESSION_SOURCE)
    yield from recovered_save_campaign_locations(directory, kinds, source=RECOVERED_NESSUS_ASTEROID_SOURCE)
    yield from recovered_save_campaign_locations(directory, kinds, source=RECOVERED_GRAVSHIP_SOURCE)
    yield from recovered_save_campaign_locations(directory, kinds, source=RECOVERED_OAK_GRAVSHIP_SOURCE)
    yield from recovered_save_campaign_locations(directory, kinds, source=RECOVERED_APPLIED_GRAVITONICS_SOURCE)
    yield from recovered_save_campaign_locations(directory, kinds, source=RECOVERED_REPEAT_SUNSPOT_SOURCE)
    yield from recovered_save_campaign_locations(directory, kinds, source=RECOVERED_OAK_THRESHOLD_SOURCE)
    yield from recovered_save_campaign_locations(directory, kinds, source=RECOVERED_SENTIENT_ECONOMETRICS_SOURCE)
    yield from recovered_save_campaign_locations(directory, kinds, source=RECOVERED_HERCULES_MARKET_SOURCE)
    yield from recovered_save_campaign_locations(directory, kinds, source=RECOVERED_MARKET_DEADLINES_SOURCE)
    yield from recovered_save_campaign_locations(directory, kinds, source=RECOVERED_CENTAURI_EMPATHY_SOURCE)
    yield from recovered_save_campaign_locations(directory, kinds, source=RECOVERED_CAPITAL_HAZE_SOURCE)
    yield from recovered_save_campaign_locations(directory, kinds, source=RECOVERED_CROPS_SOURCE)
    yield from recovered_save_campaign_locations(directory, kinds, source=RECOVERED_XENOEMPATHY_SOURCE)
    yield from recovered_save_campaign_locations(directory, kinds, source=RECOVERED_STASIS_GARRISON_SOURCE)
    yield from recovered_save_campaign_locations(directory, kinds, source=RECOVERED_LATE_MARKET_SOURCE)
    yield from recovered_save_campaign_locations(directory, kinds, source=RECOVERED_EPIDEMIC_SOURCE)
    for source in RECOVERED_GAIAN_GROWTH_SOURCES:
        yield from recovered_save_campaign_locations(directory, kinds, source=source)
    yield from solar_flare_campaign_locations(directory, kinds)
    yield from asteroid_campaign_locations(directory, kinds)
    yield from acknowledged_campaign_locations(directory, kinds)
    yield from gaian_relocation_campaign_locations(directory, kinds)
    yield from pact_break_campaign_locations(directory, kinds)
    yield from habitation_dome_locations(directory, kinds)


def parse_viewport_size(value):
    match = re.fullmatch(r'([1-9][0-9]*)[x×]([1-9][0-9]*)', value)
    if not match:
        raise argparse.ArgumentTypeError('expected WIDTHxHEIGHT in pixels')
    return [int(dimension) for dimension in match.groups()]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--edition', choices=tuple(ORIGINALS.values()))
    parser.add_argument('--case', help='exact recorded case ID')
    parser.add_argument('--checkpoint', help='exact checkpoint ID or calendar year such as MY2120')
    parser.add_argument('--space', help='exact recorded coordinate-space name')
    parser.add_argument('--viewport', type=parse_viewport_size, metavar='WIDTHxHEIGHT',
                        help='filter viewport pixels by recorded frame dimensions')
    parser.add_argument('--match', help='case-insensitive search across labels and source paths')
    parser.add_argument('--actor-kind', choices=tuple(ACTOR_GROUPS.values()), help='filter recorded base or unit points')
    parser.add_argument('--owner-slot', type=int, choices=range(8), help='filter original actor points by owner')
    parser.add_argument('--kind', choices=('rectangle', 'point', 'all'))
    parser.add_argument('--campaigns', action='store_true', help='search single original campaigns')
    parser.add_argument('--summary', action='store_true', help='count records by coordinate space')
    args = parser.parse_args(argv)
    search = args.match.casefold() if args.match else None
    counts = Counter()
    totals = Counter()
    kind = args.kind or ('point' if args.actor_kind or args.owner_slot is not None else 'rectangle')
    kinds = ('rectangle', 'point') if kind == 'all' else (kind,)
    catalogue = campaign_locations if args.campaigns else locations
    for entry in catalogue(ROOT, kinds):
        actor = entry.get('actor', {})
        if ((args.actor_kind and actor.get('kind') != args.actor_kind)
                or (args.owner_slot is not None and actor.get('owner_slot') != args.owner_slot)):
            continue
        if ((args.edition and entry['edition'] != args.edition) or (args.case and entry['case'] != args.case)
                or (args.checkpoint and entry['checkpoint'] != args.checkpoint)
                or (args.space and entry['space'] != args.space)
                or (args.viewport and entry.get('viewport_size') != args.viewport)):
            continue
        if search and search not in ' '.join(entry.get(key) or '' for key in (
                'label', 'case', 'checkpoint', 'pointer', 'source', 'branch')).casefold():
            continue
        if args.summary:
            counts[entry['space']] += 1
            totals[entry['kind']] += 1
        else:
            print(json.dumps(entry, sort_keys=True))
    if args.summary:
        summary = {f'{kind}s': totals[kind] for kind in kinds}
        summary['spaces'] = dict(sorted(counts.items()))
        print(json.dumps(summary, sort_keys=True))
    return 0


if __name__ == '__main__':
    sys.exit(main())
