"""Asset-free checks for private original campaign native tile export."""

from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest

from state_trace import original_campaign_grid as grid


class OriginalCampaignGridTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.campaign = self.root / "campaign"
        self.saves = self.root / "saves"
        self.campaign.mkdir(mode=0o700)
        self.saves.mkdir(mode=0o700)
        self.write("session.private.json", dict(grid.CAMPAIGN_PROVENANCE, kind="original-executable",
                                               runtime="/private/synthetic-runtime"))
        self.saved = self.saves / "TRACE.SAV"
        self.saved.write_bytes(b"synthetic Save Game receipt fixture")
        self.saved.chmod(0o600)
        self.save_receipt = {"native_turn": 1, "year": 2101, "completed_turns": 0, "path": str(self.saved),
                             "byte_count": self.saved.stat().st_size,
                             "sha256": sha256(self.saved.read_bytes()).hexdigest()}
        self.write("save-000.private.json", self.save_receipt)
        self.write("my2101.private.json", self.turn(1))
        self.write("my2102.private.json", self.turn(2))

    def write(self, name, value):
        (self.campaign / name).write_text(json.dumps(value))

    def turn(self, turn):
        players = [{"id": owner, "is_human": owner == 1, "owned_tech_ids": [], "research_target": 0}
                   for owner in range(1, 8)]
        tiles = [[44 * (20 * y + col), col * 2 + y % 2, y, 0, 0, 0, turn, -1, 0, 0, 0]
                 for y in range(80) for col in range(20)]
        research = {str(owner): {"acquired": [], "target_before": 0, "target_after": 0} for owner in range(1, 8)}
        return {"year": 2100 + turn, "native_turn": turn, "completed_turns": turn - 1,
                "research_changes": research if turn > 1 else {}, "state": {
                    "native": {"turn": turn, "map": {"width": 40, "height": 80}, "players": players,
                               "units": [], "bases": []},
                    "world_tiles": {"tile_columns": grid.TILE_COLUMNS.copy(), "tiles": tiles,
                                    "tile_record_bytes": 44, "native_half_width": 20, "native_tile_count": 1600},
                    "queues": [], "prototype_registry": [], "entity_locations": {"units": [], "bases": []},
                }}

    def test_exact_year_native_filter_and_pointer(self):
        _, selected = grid.scoped_tiles(self.root, checkpoint=2102, xy=(19, 67))
        row, = grid.location_rows(selected)
        self.assertEqual((row["source"], row["pointer"]),
                         ("campaign/my2102.private.json", "/state/world_tiles/tiles/1349"))
        self.assertEqual((row["year"], row["native_turn"], row["space"], row["point"]),
                         (2102, 2, "original-map-tile", [19, 67]))
        self.assertEqual((row["visibility_mask"], row["territory_owner_slot"]), (2, -1))
        self.assertEqual(row["fields"], [1, 2])
        self.assertNotIn("viewport_size", row)
        self.assertNotIn("runtime", row)
        self.assertNotIn("repeat", row)

    def test_full_scope_summary_and_staggered_filter(self):
        captured = StringIO()
        with redirect_stdout(captured):
            self.assertEqual(grid.main(["--root", str(self.root), "--through", "MY2102", "--summary"]), 0)
        self.assertEqual(json.loads(captured.getvalue()), {
            "space": "original-map-tile", "verified_first_year": 2101, "verified_last_year": 2102,
            "emitted_year_count": 2, "tile_rows": 3200,
        })
        with self.assertRaisesRegex(ValueError, "staggered"):
            grid.scoped_tiles(self.root, xy=(18, 67))

    def test_rejects_fingerprint_gaps_and_save_mutations(self):
        self.write("session.private.json", dict(grid.CAMPAIGN_PROVENANCE, kind="wrong"))
        with self.assertRaisesRegex(ValueError, "fingerprint"):
            grid.scoped_tiles(self.root)
        self.write("session.private.json", dict(grid.CAMPAIGN_PROVENANCE, kind="original-executable"))
        self.saved.write_bytes(b"fake")
        with self.assertRaisesRegex(ValueError, "Save Game bytes"):
            grid.scoped_tiles(self.root)
        self.saved.write_bytes(b"synthetic Save Game receipt fixture")
        self.write("my2104.private.json", self.turn(4))
        with self.assertRaisesRegex(ValueError, "missed a native year"):
            grid.scoped_tiles(self.root, checkpoint=2104)

    def test_rejects_wrong_packed_schema_in_verified_prefix(self):
        row = self.turn(1)
        row["state"]["world_tiles"]["tiles"][1][0] = 45
        self.write("my2101.private.json", row)
        with self.assertRaisesRegex(ValueError, "tiles/1"):
            grid.scoped_tiles(self.root, checkpoint=2102)
        row = self.turn(1)
        row["state"]["world_tiles"]["tile_columns"][7] = "guessed_owner"
        self.write("my2101.private.json", row)
        with self.assertRaisesRegex(ValueError, "tile columns"):
            grid.scoped_tiles(self.root)

    def test_private_paths_and_non_save_receipts_block_export(self):
        self.campaign.chmod(0o755)
        with self.assertRaisesRegex(ValueError, "owner-controlled directory"):
            grid.scoped_tiles(self.root)
        self.campaign.chmod(0o700)
        self.write("save-000.private.json", dict(self.save_receipt, path=str(self.saves / "synthetic.png")))
        with self.assertRaisesRegex(ValueError, "does not name a local Save Game"):
            grid.scoped_tiles(self.root)
        self.write("save-000.private.json", self.save_receipt)
        receipt = self.campaign / "my2102.private.json"
        receipt.unlink()
        receipt.symlink_to(self.campaign / "my2101.private.json")
        with self.assertRaisesRegex(ValueError, "owner-controlled file"):
            grid.scoped_tiles(self.root)
