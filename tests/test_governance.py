"""[MEDIUM] Tests for JSON/CSV export, SQLite backup/restore w/ SHA-256, and retention purge."""

from __future__ import annotations

import os
import unittest
from datetime import date, timedelta

from backend.core.config import get_settings
from backend.repositories import governance_repo, tracking_repo
from backend.services import governance_service
from tests.helpers import cleanup_temp_db, make_temp_db


class TestGovernance(unittest.TestCase):
    def setUp(self):
        self.tmp_dir, self.conn = make_temp_db()
        os.environ["PLANNER_BACKUP_DIR"] = str(self.tmp_dir / "backups")
        get_settings.cache_clear()

    def tearDown(self):
        os.environ.pop("PLANNER_BACKUP_DIR", None)
        cleanup_temp_db(self.tmp_dir, self.conn)

    def test_json_and_csv_export(self):
        bundle = governance_service.export_data_json(self.conn, scope="all")
        self.assertIn("ingredients", bundle["data"])
        self.assertEqual(bundle["row_counts"]["ingredients"], 28)

        zip_bytes, filename = governance_service.export_data_csv_zip(self.conn, scope="prices")
        self.assertTrue(filename.endswith(".zip"))
        self.assertGreater(len(zip_bytes), 100)

    def test_backup_checksum_and_restore(self):
        bkp = governance_service.create_backup(self.conn, notes="unit test")
        listed = governance_service.list_backups_verified(self.conn)
        self.assertEqual(len(listed), 1)
        self.assertTrue(listed[0]["checksum_valid"])

        res = governance_service.restore_backup(self.conn, bkp["id"])
        self.assertEqual(res["status"], "restored")
        self.assertGreaterEqual(len(governance_service.list_backups_verified(self.conn)), 2)

    def test_retention_dry_run_then_purge(self):
        old_date = (date.today() - timedelta(days=250)).isoformat()
        tracking_repo.upsert_checkin(
            self.conn, log_date=old_date, sleep_hours=6.5, sleep_quality=3,
            fatigue=3, stress=2, symptoms_chest=False, symptoms_neck=True, notes="old",
        )
        governance_repo.update_policy(
            self.conn, raw_checkin_retention_days=180, raw_price_retention_days=365, auto_backup_keep_count=5
        )
        preview = governance_service.run_retention_purge(self.conn, dry_run=True)
        self.assertEqual(preview["checkins_affected"], 1)
        self.assertEqual(len(tracking_repo.list_checkins(self.conn, limit=10)), 1)

        applied = governance_service.run_retention_purge(self.conn, dry_run=False)
        self.assertEqual(applied["checkins_affected"], 1)
        self.assertEqual(len(tracking_repo.list_checkins(self.conn, limit=10)), 0)
        aggs = tracking_repo.list_weekly_aggregates(self.conn)
        self.assertEqual(len(aggs), 1)
        self.assertEqual(aggs[0]["neck_events"], 1)


if __name__ == "__main__":
    unittest.main()
