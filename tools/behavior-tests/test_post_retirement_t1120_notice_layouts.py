"""Asset-free checks for source-linked original notice layouts."""

from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1120_notice_layouts as trace
from state_trace.original_route_locations import FOLLOW_ON_DIRECTORY, post_retirement_campaign_locations


class T1120NoticeLayoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        archive = Path(__file__).parent / trace.RECORD
        cls.encoded = archive.read_bytes()
        cls.document = json.loads(cls.encoded)
        cls.campaign = json.loads(trace.CAMPAIGN.read_bytes())
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            for relative, original in ((trace.RECORD, archive), (FOLLOW_ON_DIRECTORY / trace.CAMPAIGN.name, trace.CAMPAIGN)):
                pointer = directory / relative
                pointer.parent.mkdir(parents=True, exist_ok=True)
                pointer.symlink_to(original.resolve())
            cls.locations = list(post_retirement_campaign_locations(directory, ('rectangle', 'point')))

    def test_exact_original_archives_and_distinct_pre_action_frames(self):
        self.assertEqual(sha256(self.encoded).hexdigest(),
                         '86351afe97f98c96cd894ca0d17e2adcaee6a365728162a7f865021f037ecb04')
        trace.validate(self.document, self.campaign)
        self.assertEqual([n['action_index'] for n in self.document['notices'] if len(n['frames']) == 2], [4442, 4478])
        self.assertEqual(sum(len(n['frames']) for n in self.document['notices']), 16)
        rectangles = [entry for entry in self.locations if entry['source'] == trace.RECORD.as_posix()]
        self.assertEqual(len(rectangles), 80)
        self.assertEqual(sum(entry['label'] == 'Notice image' for entry in rectangles), 16)

    def test_fourteen_original_action_locations_link_exactly_one_pre_action_face(self):
        by_source_pointer = {(entry['source'], entry['pointer']): entry for entry in self.locations}
        actions = [entry for entry in self.locations if 'related_control' in entry]
        self.assertEqual(len(actions), 14)
        self.assertEqual(len([entry for entry in self.locations if entry['pointer'].startswith('/original_inputs/')]), 45)
        for action in actions:
            link = action['related_control']
            button = by_source_pointer[link['source'], link['pointer']]
            self.assertEqual(button['viewport_sha256'], action['viewport_sha256'])
            self.assertEqual(link['viewport_sha256'], button['viewport_sha256'])
            self.assertEqual((button['bounds'], action['point']), ([182, 422, 840, 442], [511, 432]))
            self.assertIn('pre-action', button['frame_purposes'])


if __name__ == '__main__':
    unittest.main()
