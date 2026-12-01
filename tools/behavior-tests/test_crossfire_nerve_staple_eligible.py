"""Asset-free checks of eligible Staple provenance and phase guards."""

from copy import deepcopy
from pathlib import Path
from unittest import TestCase

from compare import read_json, validate_observations
from original_locations import VIEWPORT_SPACE, walk_geometry
from protocol import ProtocolError, probe_request
from ui import crossfire_nerve_staple_eligible_contract as contract


def phase(name):
    """Minimal synthetic state for testing guards, never reference output."""
    return {
        "id": name, "viewport_size": [1024, 768], "locations": [],
        "native": {"world": {
            "turn": 3, "players": [{"id": 1, "owned_tech_ids": [43]}, *({"id": i} for i in range(2, 8))],
            "bases": [{"owner": 1, "runtime_id": 0, "x": 19, "y": 67, "population": 8}],
        }, "social": {"1": {"ratings": [0, 0, 2, 0, -1, 1, 0, 1, 0, 0, 0], "models": [1, 0, 0, 0]}},
            "workshop_open": False, "modal_state": 1, "editor": {"active": False, "used": True},
            "garrison": [], "cities": []},
        "terrain": {"tiles": []}, "paint": {"psych": ["drone"], "icon_sha256": "synthetic"},
    }


class CrossfireNerveStapleEligibleTests(TestCase):
    def test_exact_original_decline_and_confirmation(self):
        suite = read_json(contract.CASES)
        archive = Path(__file__).with_name('ui') / 'observations/smacx-gog-2.0-crossfire-nerve-staple-eligible.json'
        record = read_json(archive)
        self.assertEqual(record['repeat'], 2)
        self.assertEqual(record['reference']['denial_archive_sha256'], suite['cases'][0]['input']['denial_archive_sha256'])
        output, = validate_observations(record, suite).values()
        contract.validate_output(output)
        self.assertEqual((output['space'], output['size']), (VIEWPORT_SPACE, [1024, 768]))
        stages = {row['id']: row for row in output['trace']}
        self.assertEqual(len(stages), 19)
        self.assertEqual(stages['police-draft']['paint']['active_police'], -1)
        self.assertEqual(stages['second-riot']['native']['social']['1']['ratings'][5], 1)
        contract.validate_cancel(stages['eligible-psych'], stages['staple-cancelled'])
        self.assertEqual(stages['staple-confirmed']['paint']['result'], 'original-confirmation-alert')
        self.assertEqual(stages['staple-confirmed']['native']['world']['bases'][0]['population'], 8)
        accepted = next(row for row in output['inputs'] if row['after'] == 'staple-yes')
        self.assertEqual((accepted['viewport_point'], accepted['control_bounds']), ([510, 489], [183, 479, 838, 499]))
        point_path = ('inputs', output['inputs'].index(accepted), 'viewport_point')
        points = {path: (space, point) for _, path, _, _, space, point in walk_geometry(output, ('point',))}
        self.assertEqual(points[point_path], (VIEWPORT_SPACE, [510, 489]))

    def test_exact_case_request(self):
        request = probe_request(read_json(contract.CASES))
        contract.validate_request(request)
        request["cases"][0]["input"]["through"] = "staple-denied"
        with self.assertRaises(ProtocolError):
            contract.validate_request(request)

    def test_requires_mission_year_active_police_and_real_modal_phase(self):
        row = phase("staple-confirmed")
        contract.validate_phase(row)
        for field in ("turn", "police", "modal", "tech", "bounds"):
            with self.subTest(field=field), self.assertRaises(ProtocolError):
                bad = deepcopy(row)
                if field == "turn":
                    bad["native"]["world"]["turn"] = 2
                elif field == "police":
                    bad["native"]["social"]["1"]["ratings"][5] = -1
                elif field == "modal":
                    bad["native"]["modal_state"] = 0
                elif field == "tech":
                    bad["native"]["world"]["players"][0]["owned_tech_ids"] = []
                else:
                    bad["locations"] = [{"bounds": [180, 427, 1025, 447]}]
                contract.validate_phase(bad)

    def test_cancel_requires_same_roles_icon_and_native_census(self):
        before = phase("eligible-psych")
        cancelled = phase("staple-cancelled")
        contract.validate_cancel(before, cancelled)
        for field in ("psych", "icon_sha256"):
            with self.subTest(field=field), self.assertRaises(ProtocolError):
                changed = deepcopy(cancelled)
                changed["paint"][field] = "changed"
                contract.validate_cancel(before, changed)
        cancelled["native"]["world"]["bases"][0]["population"] = 7
        with self.assertRaises(ProtocolError):
            contract.validate_cancel(before, cancelled)
