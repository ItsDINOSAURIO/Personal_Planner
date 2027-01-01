"""[LOW] Tests for rolling feedback evaluation and accept/dismiss workflow."""

from __future__ import annotations

import unittest
from datetime import date, timedelta

from backend.repositories import tracking_repo
from backend.services import feedback_service
from tests.helpers import cleanup_temp_db, make_temp_db


class TestFeedbackLoop(unittest.TestCase):
    def setUp(self):
        self.tmp_dir, self.conn = make_temp_db()

    def tearDown(self):
        cleanup_temp_db(self.tmp_dir, self.conn)

    def test_sleep_and_symptom_suggestions(self):
        today = date.today()
        tracking_repo.upsert_checkin(
            self.conn, log_date=today.isoformat(), sleep_hours=5.5, sleep_quality=2,
            fatigue=4, stress=3, symptoms_chest=True, symptoms_neck=False, notes="",
        )
        tracking_repo.upsert_checkin(
            self.conn, log_date=(today - timedelta(days=1)).isoformat(), sleep_hours=5.75, sleep_quality=2,
            fatigue=4, stress=3, symptoms_chest=False, symptoms_neck=False, notes="",
        )
        res = feedback_service.evaluate_weekly_feedback(self.conn)
        self.assertEqual(res["new_suggestions_created"], 2)

        first_id = res["created"][0]["id"]
        resolved = feedback_service.resolve_suggestion(self.conn, first_id, "accepted")
        self.assertEqual(resolved["status"], "accepted")


if __name__ == "__main__":
    unittest.main()
