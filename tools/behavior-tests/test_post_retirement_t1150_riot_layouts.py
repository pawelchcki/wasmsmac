"""Check the original Civil Disorder focus and control locations from T1150."""

from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace.original_route_locations import FOLLOW_ON_DIRECTORY, post_retirement_campaign_locations
from state_trace.post_retirement_t1150_riot_layouts import (
    ARCHIVE_SHA256, CASE, PRIOR_SHA256, RECORD, activated_control, validate,
)


ROOT = Path(__file__).resolve().parent
ARCHIVE = FOLLOW_ON_DIRECTORY / f'{CASE}.json'
PRIOR = FOLLOW_ON_DIRECTORY / 'citizen-gaian-my3241.json'


class T1150RiotLayoutsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = (ROOT / RECORD).read_bytes()
        cls.record_sha = sha256(raw).hexdigest()
        cls.record = json.loads(raw)
        cls.archive = json.loads((ROOT / ARCHIVE).read_bytes())

    def test_exact_published_original_regions_and_previous_measurements(self):
        self.assertEqual(self.record_sha, 'd16185d69f73eacef506d86914b07173cd27a1460eda2110d4764942701b24ef')
        self.assertEqual(sha256((ROOT / ARCHIVE).read_bytes()).hexdigest(), ARCHIVE_SHA256)
        prior = (ROOT / PRIOR).read_bytes()
        self.assertEqual(sha256(prior).hexdigest(), PRIOR_SHA256)
        previous = {row['id']: row for row in json.loads(prior)['route']}
        validate(self.record, self.archive)
        for layout in self.record['layouts']:
            source = previous[layout['matched_prior_checkpoint']]
            self.assertEqual(layout['matched_prior_frame_sha256'], source['source']['frame_sha256'])
            self.assertEqual([{key: value for key, value in element.items() if key != 'region_rgb_sha256'}
                              for element in layout['paint']], source['paint'])

    def test_every_original_proceed_and_ok_link_uses_its_preaction_frame(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            for path in (RECORD, ARCHIVE):
                target = directory / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.symlink_to(ROOT / path)
            output = list(post_retirement_campaign_locations(directory, ('rectangle', 'point')))
        measured = {row['pointer']: row for row in output if row['source'] == RECORD.as_posix()}
        self.assertEqual(len(measured), 260)
        self.assertEqual(Counter(Counter(row['checkpoint'] for row in measured.values()).values()), {13: 20})
        links = [row for row in output if row.get('related_control', {}).get('source') == RECORD.as_posix()]
        self.assertEqual(len(links), 20)
        self.assertEqual(len({row['viewport_sha256'] for row in links}), 20)
        for row in links:
            source = measured[row['related_control']['pointer']]
            self.assertEqual(row['viewport_sha256'], source['viewport_sha256'])
            self.assertTrue(source['originally_activated'])
            control = activated_control(source['checkpoint'])
            expected = ('PROCEED', [511, 452]) if control == 'proceed' else ('OK', [675, 482])
            self.assertEqual((row['label'], row['point']), expected)

    def test_rejects_mismatched_original_frame(self):
        record = deepcopy(self.record)
        record['layouts'][0]['before_frame'] = record['layouts'][1]['before_frame']
        with self.assertRaises(ValueError):
            validate(record, self.archive)
