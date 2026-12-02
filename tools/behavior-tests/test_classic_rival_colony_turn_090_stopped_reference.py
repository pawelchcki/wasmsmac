"""Verify distinct original Classic protected-load contact and combat stops."""

from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json
from original_locations import VIEWPORT_SPACE, campaign_locations
from state_trace.oak_production_milestones_contract import contains

ROOT = Path(__file__).parent
RECORDS = ROOT / 'state_trace' / 'original-campaign-observations'
PARENT = 'classic-rival-colony-cadence-reload-turn-070'
CONTACT = 'classic-rival-colony-cadence-reload-stopped-santiago-turn-076'
COMBAT = 'classic-rival-colony-cadence-reload-stopped-psi-turn-077'


def cities(world):
    return [city for faction in world['all_factions'] for city in faction['cities']]


def units(world, slot):
    return ([row for faction in world['all_factions'] if faction['slot'] == slot for row in faction['units']]
            if slot else world['neutral_units'])


def by_actor_fields(world, slot):
    return sorted(tuple(value for key, value in row.items() if key != 'runtime_id') for row in units(world, slot))


class ClassicRivalColonyStopsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent, cls.contact, cls.combat = (read_json(RECORDS / f'{case}.json') for case in (PARENT, CONTACT, COMBAT))

    def test_both_originals_begin_with_exact_protected_turn_70_state(self):
        source = self.parent['original_save_receipts'][-1]
        for original in (self.contact, self.combat):
            overlap = original['source_native_overlap'] if 'source_native_overlap' in original else original['native_source_overlap']
            self.assertTrue(overlap['parent_source_preserved'] and overlap['equal_all_native_fields'])
            self.assertEqual(overlap['native_changed_groups'], [])
            self.assertEqual(overlap['loaded_sha256'], source['before_native_sha256'])
            self.assertEqual(original['provenance']['restart_source']['source_save_sha256'], source['sha256'])

    def test_actual_spartan_surface_stops_at_yes_focus(self):
        point = self.contact['human_measured_geometry'][-1]
        self.assertEqual(point['checkpoint'], 'my2178-advance')
        view = point['observed_elements']
        self.assertIn('COLONEL SANTIAGO OF THE SPARTANS ON CHANNEL 5', view['prompt']['label'])
        self.assertEqual(view['prompt_continuation']['label'], 'THROUGH?')
        self.assertEqual(view['painted_mission_year']['label'], 'MISSION YEAR 2177')
        self.assertEqual(view['portrait_paint'], [179, 245, 308, 400])
        self.assertEqual([(row['selected'], row['bounds']) for row in view['choices']], [
            (True, [183, 414, 838, 434]), (False, [183, 436, 838, 456]), (False, [183, 458, 838, 478]),
        ])
        self.assertEqual(view['ok']['bounds'], [183, 488, 838, 508])
        self.assertFalse(any(row['from'] == point['checkpoint'] for row in self.contact['actual_inputs']))
        native = self.contact['unchanged_pending_channel']
        self.assertFalse(native['contact_input_sent'])
        self.assertEqual(native['pending_native_sha256'], point['native_world_sha256'])
        self.assertEqual([row['slot'] for row in native['all_factions']], list(range(1, 8)))

    def test_genuine_combat_and_book_controls_and_no_final_turn_approval(self):
        trace = {row['checkpoint']: row['observed_elements'] for row in self.combat['human_measured_geometry']}
        self.assertEqual([row['label'] for row in trace['original-psi-combat-hud']['actor_glyphs']],
                         ['MIND WORMS', 'FORMERS', 'ALIENS'])
        self.assertEqual(trace['original-psi-guide']['continue']['bounds'], [24, 725, 684, 745])
        self.assertEqual(trace['original-book-of-planet-cover']['ok']['bounds'], [211, 482, 811, 502])
        self.assertEqual(trace['original-book-of-planet-story']['story_text_paint'], [25, 254, 640, 506])
        self.assertEqual(trace['my2178-turn-complete']['view'], 'turn-warning')
        inputs = self.combat['actual_inputs']
        for row in inputs:
            self.assertTrue(contains(row['bounds'], row['input_viewport_point']))
        self.assertEqual([row['label'] for row in inputs], [
            'TURN COMPLETE', 'CONTINUE', 'OK', 'DISMISS ORIGINAL INTERLUDE', 'TURN COMPLETE',
        ])
        self.assertEqual(inputs[-1]['to'], 'my2178-turn-complete')
        self.assertFalse(self.combat['turn_approval_sent_after_combat'])
        indexed = [row for row in campaign_locations(ROOT, ('rectangle',)) if row['case'] == COMBAT]
        self.assertTrue(any(row['space'] == VIEWPORT_SPACE and row['checkpoint'] == 'original-psi-guide'
                            and row['bounds'] == [24, 725, 684, 745] for row in indexed))

    def test_native_mind_worms_removal_and_formers_retention(self):
        before, after = self.combat['same_year_native_boundaries']
        self.assertEqual([len(cities(world)) for world in (before, after)], [15, 15])
        self.assertEqual([len(units(world, 0)) for world in (before, after)], [3, 2])
        for owner in range(1, 8):
            self.assertEqual(by_actor_fields(before, owner), by_actor_fields(after, owner))
        for world, has_worm in ((before, True), (after, False)):
            self.assertEqual(any(row['tile'] == [66, 58] and row['prototype_name'] == 'Mind Worms'
                                 for row in units(world, 0)), has_worm)
            former, = (row for row in units(world, 1) if row['tile'] == [67, 57] and row['prototype_name'] == 'Formers')
            self.assertEqual((former['home'], former['damage']), (0, 0))
        self.assertEqual([cities(world)[0]['minerals'] for world in (before, after)], [6, 10])

    def test_scoped_campaign_index_keeps_each_original_point_and_region(self):
        completed = 'classic-rival-colony-cadence-reload-turn-090'
        relative = RECORDS.relative_to(ROOT)
        with TemporaryDirectory() as scratch:
            root = Path(scratch)
            (root / relative).mkdir(parents=True)
            for case in (CONTACT, COMBAT, completed):
                file = f'{case}.json'
                copyfile(RECORDS / file, root / relative / file)
            indexed = list(campaign_locations(root, ('point', 'rectangle')))
        for case, native, rectangles, physical in ((CONTACT, 455, 283, 26), (COMBAT, 200, 40, 5), (completed, 1429, 853, 71)):
            rows = [row for row in indexed if row['case'] == case]
            regions = {row['pointer']: row for row in rows if row['kind'] == 'rectangle'}
            clicks = [row for row in rows if row['pointer'].startswith(('/actual_inputs/', '/load_inputs/'))]
            self.assertEqual((sum('actor' in r for r in rows), len(regions), len(clicks)), (native, rectangles, physical))
            for click in clicks:
                rectangle = regions[click['control_pointer']]
                self.assertEqual(rectangle['viewport_sha256'], click['viewport_sha256'])
                self.assertTrue(contains(rectangle['bounds'], click['point']))
        combat = [row for row in indexed if row['case'] == COMBAT and row['pointer'].startswith('/same_year_native_boundaries/')]
        expected = self.combat['same_year_native_boundaries']
        for index, world in enumerate(expected):
            shots = [row for row in combat if row['pointer'].startswith(f'/same_year_native_boundaries/{index}/')]
            self.assertEqual({row['source_receipt_sha256'] for row in shots}, {world['native_world_sha256']})
            self.assertEqual(len(shots), 67 - index)
