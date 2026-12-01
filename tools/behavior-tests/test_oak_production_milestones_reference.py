"""Offline checks for the observed original Oak production milestones."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json
from original import EXECUTABLE_SHA256
from original_locations import campaign_locations
from protocol import ProtocolError
from state_trace.oak_production_milestones_contract import validate


FILE = (Path(__file__).with_name('state_trace') / 'original-campaign-observations' /
        'gaian-oak-original-production-turn-020.json')


class OriginalOakMilestonesTests(unittest.TestCase):
    def setUp(self):
        self.package = read_json(FILE)

    def test_exact_source_and_compact_native_projection(self):
        self.assertEqual(sha256(FILE.read_bytes()).hexdigest(),
                         '02192f6529443ee46598479ee9cfee83ba072bb2718acd912671d6ec6f38d530')
        self.assertEqual(self.package['provenance']['executable_sha256'], EXECUTABLE_SHA256)
        validate(self.package)

    def test_original_spatial_index_finds_oak_and_two_real_choices(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory/'state_trace/original-campaign-observations'/FILE.name
            path.parent.mkdir(parents=True)
            copyfile(FILE,path)
            records = list(campaign_locations(directory,('rectangle','point')))
        self.assertTrue(any(row['checkpoint']=='MY3151' and row.get('point')==[4,38] and
                            row.get('actor', {}).get('native_slot')==39 and row.get('actor', {}).get('kind')=='base' for row in records))
        self.assertTrue(any(row['checkpoint']=='pending-1046-4' and row.get('bounds')==[275,206,508,587] and
                            row.get('viewport_size')==[1024,768] for row in records))
        self.assertTrue(any(row['checkpoint']=='save-1051-named' and row.get('bounds')==[364,502,510,522]
                            for row in records))
        by_pointer = {r['pointer']: r for r in records}
        clicks = [r for r in records if r['kind'] == 'point' and 'control_pointer' in r]
        self.assertEqual(len(clicks), 27)
        self.assertEqual([r['point'] for r in clicks if r['pointer'].startswith('/original_turn_inputs/')],
                         [[890, 584]] * 20)
        for row in clicks:
            control = by_pointer[row['control_pointer']]
            self.assertEqual((row['checkpoint'], row['viewport_sha256']),
                             (control['checkpoint'], control['viewport_sha256']))
            x, y = row['point']
            left, top, right, bottom = control['bounds']
            self.assertTrue(left <= x < right and top <= y < bottom)

    def test_rejects_false_completion_or_primary_destination(self):
        for edit in ('birth','same inode'):
            changed=deepcopy(self.package)
            if edit=='birth':
                changed['settled_turns'][-1]['oak']['new_design_actors']=[1333]
            else:
                changed['isolation']['private_shadow_inode']=changed['isolation']['primary_save_directory_inode']
            self.assertRaises(ProtocolError,validate,changed)


if __name__=='__main__':
    unittest.main()
