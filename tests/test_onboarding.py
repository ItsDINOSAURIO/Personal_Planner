"""Tests for persistent onboarding, disconnect/reconnect sync, macro & routine derivation."""

from __future__ import annotations

import unittest
from datetime import datetime, timedelta, timezone

from backend.repositories import onboarding_repo, profile_repo, schedule_repo, tracking_repo
from backend.schemas.nutrition import OptimizeRequest
from backend.schemas.onboarding import (
    OnboardingCompleteAnswers,
    OnboardingDraftUpdate,
    OnboardingSyncRequest,
)
from backend.services import nutrition_service, onboarding_service
from tests.helpers import cleanup_temp_db, make_temp_db


class TestOnboarding(unittest.TestCase):
    def setUp(self):
        self.tmp_dir, self.conn = make_temp_db()

    def tearDown(self):
        cleanup_temp_db(self.tmp_dir, self.conn)

    def test_starts_not_started_and_saves_draft_across_steps(self):
        status = onboarding_service.get_status(self.conn)
        self.assertEqual(status["onboarding"]["status"], "not_started")
        self.assertEqual(status["onboarding"]["current_step"], 1)

        onboarding_service.save_draft(
            self.conn,
            OnboardingDraftUpdate(current_step=2, answers={"name": "Emilio", "age": 23}),
        )
        res = onboarding_service.save_draft(
            self.conn,
            OnboardingDraftUpdate(current_step=3, answers={"weight_kg": 88.5}),
        )
        self.assertEqual(res["onboarding"]["status"], "in_progress")
        self.assertEqual(res["onboarding"]["current_step"], 3)
        self.assertEqual(res["onboarding"]["answers"]["name"], "Emilio")
        self.assertEqual(res["onboarding"]["answers"]["weight_kg"], 88.5)

    def test_sync_conflict_resolution_newer_wins(self):
        t_server = (datetime.now(timezone.utc) - timedelta(minutes=10)).isoformat(timespec="seconds")
        t_newer = (datetime.now(timezone.utc) - timedelta(minutes=2)).isoformat(timespec="seconds")
        t_older = (datetime.now(timezone.utc) - timedelta(minutes=20)).isoformat(timespec="seconds")

        onboarding_service.save_draft(
            self.conn,
            OnboardingDraftUpdate(current_step=2, answers={"name": "ServerV1"}, client_updated_at=t_server),
        )
        # Older offline draft should NOT overwrite newer server draft
        res_stale = onboarding_service.sync_draft(
            self.conn,
            OnboardingSyncRequest(current_step=1, answers={"name": "StaleClient"}, client_updated_at=t_older),
        )
        self.assertEqual(res_stale["resolution"], "server_newer")
        self.assertEqual(res_stale["onboarding"]["answers"]["name"], "ServerV1")

        # Newer offline draft SHOULD win
        res_fresh = onboarding_service.sync_draft(
            self.conn,
            OnboardingSyncRequest(current_step=3, answers={"name": "FreshOffline"}, client_updated_at=t_newer),
        )
        self.assertEqual(res_fresh["resolution"], "client_applied")
        self.assertEqual(res_fresh["onboarding"]["answers"]["name"], "FreshOffline")
        self.assertEqual(res_fresh["onboarding"]["current_step"], 3)

    def test_complete_onboarding_derives_macros_routine_and_optimizer_defaults(self):
        payload = OnboardingCompleteAnswers(
            name="Emilio",
            age=23,
            sex="male",
            height_cm=178,
            weight_kg=89,
            goal="fat_loss",
            activity_level="moderate",
            protein_g_per_kg=1.8,
            meals_per_day=3,
            default_tier="medium",
            default_optimize_for="macro_precision",
            dietary_exclusions=["no_fish"],
            wake_time="05:30",
            bedtime="21:30",
            office_weekdays=[1, 3],
            commute_one_way_min=100,
            training_days_per_week=4,
            preferred_training_window="morning",
            equipment_access="full_gym",
            has_chest_symptoms=True,
            has_neck_pain=True,
            cardio_cleared=True,  # must stay gated while has_chest_symptoms=True!
            cervical_cleared=True,
        )
        res = onboarding_service.complete_onboarding(self.conn, payload)
        self.assertEqual(res["onboarding"]["status"], "completed")
        self.assertEqual(res["derived"]["macros"]["goal_delta_kcal"], -500)
        self.assertEqual(res["derived"]["routine"]["sleep_hours"], 8.0)
        self.assertEqual(res["derived"]["routine"]["weekly_days"], ["Day1", "Day2", "Day1", "Day2", "Day1", "Day3", "Day3"])

        # Safety gate overrides optimistic clearance checkbox when symptoms reported
        clr = profile_repo.get_clearance(self.conn)
        self.assertEqual(clr["cardio_cleared"], 0)
        self.assertEqual(clr["cervical_cleared"], 0)

        # Optimizer inherits 3 meals/day & excludes fish automatically
        opt = nutrition_service.run_optimizer(self.conn, OptimizeRequest(tier="medium"))
        self.assertEqual(len(opt["plan"]["meals"]), 3)
        used_slugs = {it["slug"] for m in opt["plan"]["meals"] for it in m["items"]}
        self.assertNotIn("canned-tuna-water", used_slugs)
        self.assertNotIn("salmon-fillet", used_slugs)

        # Week plan saved
        week_rows = schedule_repo.get_week_plan_rows(self.conn, onboarding_service.current_monday().isoformat())
        self.assertEqual([r["day_type"] for r in week_rows], ["Day1", "Day2", "Day1", "Day2", "Day1", "Day3", "Day3"])

    def test_reset_onboarding_preserves_tracking_logs(self):
        tracking_repo.upsert_weight(self.conn, log_date="2027-01-01", weight_kg=88.2, waist_cm=None, notes="morning")
        onboarding_service.reset_onboarding(self.conn)
        self.assertEqual(onboarding_repo.get_onboarding_state(self.conn)["status"], "in_progress")
        self.assertEqual(len(tracking_repo.list_weights(self.conn)), 1)


if __name__ == "__main__":
    unittest.main()
