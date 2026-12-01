"""Asset-free checks of the T280 anchor and append-only archive contract."""

from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from protocol import canonical
from state_trace import original_campaign_tail as tail
from state_trace.original_campaign_extract import faction_activity, world_hash
from state_trace.original_campaign_verify import read


def synthetic_extension(base):
    """Build unit-test input only. These turns are not original evidence."""
    records = list(base["settled_turns"])
    # Keep all observed prototype references from the previous turn valid.
    prior_hash = records[-1]["prototype_registry_sha256"]
    registry = deepcopy(base[tail.REGISTRIES][prior_hash])
    registry.append(dict(slot=max(row["slot"] for row in registry) + 1))
    digest = world_hash(registry)
    for completed in range(281, 291):
        prior = records[-1]
        turn = deepcopy(prior)
        year = 2101 + completed
        turn.update(year=year, native_turn=completed + 1, completed_turns=completed,
                    prototype_registry_sha256=digest)
        for current, previous in zip(turn["all_factions"], prior["all_factions"], strict=True):
            current["settled_activity"] = faction_activity(current, previous)
        turn["settled_hud"][0]["painted_label"] = f"MISSION YEAR {year}"
        index = prior["provenance"]["journal_settled_index"]
        turn["provenance"] = dict(checkpoint_sha256="b" * 64, viewport_frame_sha256="c" * 64,
                                  journal_settled_index=index + 2,
                                  turn_complete_action=dict(journal_index=index + 1, viewport_point=[890, 584]))
        records.append(turn)
    saves = [*base["save_receipts"], dict(filename="TRACE290.SAV", native_turn=291, year=2391,
                                        completed_turns=290, byte_count=123, sha256="d" * 64)]
    return dict(base, completed_turns=290, settled_turns=records, save_receipts=saves,
                provenance=dict(base["provenance"], hud_receipt_sha256="a" * 64),
                prototype_registries_by_sha256=base[tail.REGISTRIES] | {digest: registry})


class OriginalCampaignTailTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = read(tail.BASE)
        cls.expanded = synthetic_extension(cls.base)
        cls.archive = tail.build_tail(cls.base, cls.expanded)

    def test_round_trip_has_no_earlier_bodies_receipts_or_registries(self):
        archive = self.archive
        self.assertEqual(archive["base"], {"completed_turns": 280, "canonical_sha256": tail.BASE_SHA256})
        self.assertEqual([turn["completed_turns"] for turn in archive["settled_turns"]], list(range(281, 291)))
        self.assertEqual([save["completed_turns"] for save in archive["save_receipts"]], [290])
        self.assertEqual(len(archive[tail.REGISTRIES]), 1)
        self.assertFalse(archive[tail.REGISTRIES].keys() & self.base[tail.REGISTRIES].keys())
        self.assertEqual(archive["human_measured_geometry"], [])
        self.assertEqual(archive["human_native_checkpoints"], [])
        joined = tail.materialize(self.base, archive)
        self.assertEqual(canonical(joined["settled_turns"][:281]), canonical(self.base["settled_turns"]))
        self.assertEqual(canonical(joined["save_receipts"][:29]), canonical(self.base["save_receipts"]))
        self.assertEqual(canonical(joined), canonical(self.expanded))

    def test_producer_rejects_changed_earlier_turn_save_and_session(self):
        expanded = self.expanded
        earlier = expanded["settled_turns"]
        saves = expanded["save_receipts"]
        for field, altered in (
            ("settled_turns", [dict(earlier[0], world_tile_grid_sha256="b" * 64), *earlier[1:]]),
            ("save_receipts", [dict(saves[0], sha256="a" * 64), *saves[1:]]),
            ("provenance", dict(expanded["provenance"], session_receipt_sha256="b" * 64)),
        ):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "prefix changed|session, source or map"):
                tail.build_tail(self.base, dict(expanded, **{field: altered}))

    def test_validator_rejects_gaps_receipts_wrong_anchor_and_unmeasured_hud(self):
        for defect, message in (
            ("gap", "contiguous"), ("save", "milestone"), ("anchor", "T280 anchor"),
            ("hud", "Missing measured HUD glyph or bounds"), ("registry", "registries"),
        ):
            bad = deepcopy(self.archive)
            if defect == "gap":
                bad["settled_turns"].pop(0)
            elif defect == "save":
                bad["save_receipts"].clear()
            elif defect == "anchor":
                bad["base"]["canonical_sha256"] = "0" * 64
            elif defect == "hud":
                bad["settled_turns"][0]["settled_hud"][0].update(bounds=None, painted_label=None,
                                                               agrees_with_expected=None)
            else:
                bad[tail.REGISTRIES].clear()
            with self.subTest(defect=defect), self.assertRaisesRegex(ValueError, message):
                tail.materialize(self.base, bad)

    def test_source_preflight_exposes_missing_receipt_and_hud_year(self):
        with tempfile.TemporaryDirectory() as scratch:
            campaign, saves = Path(scratch) / "campaign", Path(scratch) / "saves"
            campaign.mkdir(mode=0o700)
            saves.mkdir(mode=0o700)
            for name in ("session.private.json", "actions.private.jsonl"):
                (campaign / name).touch()
            with self.assertRaisesRegex(ValueError, "Missing original source receipt: hud-through-2382"):
                tail.require_sources(campaign, saves, 2382, [1024, 768])
            hud = dict(through=2382, size=[1024, 768], space="viewport-pixels-top-left", frames=[])
            (campaign / "hud-through-2382.private.json").write_text(json.dumps(hud))
            with self.assertRaisesRegex(ValueError, "Missing original source: my2101.private.json"):
                tail.require_sources(campaign, saves, 2382, [1024, 768])
            for name in ("my2101.private.json", "my2101-map.png"):
                (campaign / name).touch()
            with self.assertRaisesRegex(ValueError, "Missing original measured HUD frame receipt at MY2101"):
                tail.require_sources(campaign, saves, 2382, [1024, 768])
