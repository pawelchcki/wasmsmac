"""Asset-free checks for the original MY3171–3181 campaign record."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import habitation_dome_availability as dome
from state_trace import post_retirement_t1080_extract as trace
from state_trace.original_route_locations import FOLLOW_ON_DIRECTORY, post_retirement_campaign_locations


ROOT = Path(__file__).parent
RELATIVE = FOLLOW_ON_DIRECTORY / 'citizen-gaian-my3181.json'
ARCHIVE_SHA256 = '8388316d7e76a6e186a0cf86807db3cabf11b1537a2cc8183b49dcb281579aab'


class OriginalT1080Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.encoded = (ROOT / RELATIVE).read_bytes()
        cls.document = json.loads(cls.encoded)
        cls.stages = {stage['id']: stage for stage in cls.document['route']}
        cls.worlds = cls.document['worlds']
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            for relative in (RELATIVE, dome.ARCHIVE):
                path = directory / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.symlink_to((ROOT / relative).resolve())
            cls.locations = list(post_retirement_campaign_locations(directory, ('rectangle', 'point')))
            cls.sidecar = {r['pointer']: r for r in dome.original_locations(directory, ('rectangle', 'point'))}
        cls.points = [r for r in cls.locations if r['pointer'].startswith('/original_inputs/')]
        cls.by_pointer = {r['pointer']: r for r in cls.locations}

    def test_exact_owner_archive_and_original_worlds(self):
        self.assertEqual(sha256(self.encoded).hexdigest(), ARCHIVE_SHA256)
        self.assertEqual(self.encoded, (json.dumps(self.document, indent=2) + '\n').encode())
        trace.validate(self.document)
        self.assertEqual((len(self.stages), len(self.worlds)), (47, 32))
        self.assertEqual(sum(len(s['paint']) for s in self.stages.values()), 70)
        final = self.worlds[self.stages[trace.FINAL]['world']]['native']
        self.assertEqual((len(final['players']), len(final['bases']), len(final['units'])), (7, 40, 1838))
        for year in range(3171, 3182):
            self.assertEqual(len(self.stages[f'MY{year}']['research_changes']), 7)

    def test_original_save_and_same_year_input_provenance(self):
        original = self.document['original_inputs']
        self.assertEqual((len(original), sum(a['action'] == 'click' for a in original)), (47, 37))
        self.assertEqual([a['native_year'] for a in original if a['action'] == 'turn-complete'], list(range(3171, 3181)))
        self.assertEqual([r['point'] for r in self.points], [a['point'] for a in original])
        linked = [r for r in self.points if 'control_pointer' in r]
        self.assertEqual(len(linked), 12)
        for entry in linked:
            control = self.by_pointer[entry['control_pointer']]
            self.assertEqual(control['checkpoint'], entry['checkpoint'])
            x, y = entry['point']
            left, top, right, bottom = control['bounds']
            self.assertTrue(left <= x < right and top <= y < bottom)
        seam = self.points[0]
        self.assertEqual((seam['point'], seam['witness_checkpoint']), ([437, 512], 'save-1070-named'))
        extension = self.document['audit']['same_year_extension']
        self.assertEqual(extension['normalized_sidecar_sha256'], dome.ARCHIVE_SHA256)
        for action, entry in zip(original[1:6], self.points[1:6], strict=True):
            related = entry['related_input']
            sidecar = self.sidecar[related['pointer']]
            self.assertEqual((related['source'], related['case']), (dome.ARCHIVE.as_posix(), dome.CASE))
            self.assertEqual((sidecar['original_action_index'], sidecar['point']), (action['index'], action['point']))
            self.assertEqual(sidecar['viewport_sha256'], entry['viewport_sha256'])
        save = self.document['audit']['save_game']
        self.assertEqual((save['original_confirm_action_index'], save['preexisting_save_count']), (4213, 112))
        cadence = self.document['audit']['save_cadence']
        trace.validate_cadence(cadence)
        self.assertEqual(cadence['scheduled_primary_entries_through_confirmation'], 109)
        self.assertFalse(cadence['foreign_member_in_seal'])

    def test_actual_elevator_installation_and_hive_market_stake(self):
        events = self.document['audit']['events']
        trace.validate_events(events, self.stages, self.worlds)
        readings = events['elevator_readings']
        self.assertEqual([p['status']['project_location_slot'] for p in readings], [-1, -1, 3, 3, 3])
        project = [r for r in self.locations if '/named_project_readback/' in r['pointer']]
        self.assertEqual({(tuple(r['point']), r['actor']['native_slot']) for r in project}, {((14, 60), 3)})
        installed = [r for r in project if r['installed']]
        self.assertEqual([r['production_project'] for r in installed], [-97, 131, 131])
        queues = [r for r in self.locations if r['pointer'].startswith('/audit/events/elevator_readings/')]
        self.assertEqual([r['checkpoint'] for r in queues], [p['stage'] for p in readings[1:]])
        self.assertEqual([(r['point'], r['production_project']) for r in queues],
                         [([14, 60], -97), ([14, 60], -97), ([14, 60], 131), ([14, 60], 131)])
        self.assertEqual([r['source_receipt_sha256'] for r in queues],
                         [p['receipt']['sha256'] for p in readings[1:]])
        self.assertEqual([r['source_receipt_sha256'] for r in installed],
                         [p['receipt']['sha256'] for p in readings[2:]])
        completion = events['elevator_notice']
        click, = [r for r in self.points if r['checkpoint'] == completion['stage']]
        self.assertEqual((click['point'], click['viewport_sha256']), ([511, 472], completion['before_frame']['sha256']))
        self.assertEqual(self.by_pointer[click['control_pointer']]['bounds'], [182, 462, 840, 482])
        self.assertNotEqual(click['viewport_sha256'], completion['frame']['sha256'])
        stake = [r['all_faction_market']['player:2']['stake'] for r in events['stake_phases']]
        self.assertEqual(stake, [1033, 1072, 1072, 1072])
        changed = deepcopy(events)
        changed['elevator_readings'][2]['status']['project_location_slot'] = -1
        with self.assertRaises(ValueError):
            trace.validate_events(changed, self.stages, self.worlds)


if __name__ == '__main__':
    unittest.main()
