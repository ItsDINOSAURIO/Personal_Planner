"""End-to-end HTTP smoke test booting uvicorn against a temp SQLite DB."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request
from pathlib import Path


class TestApiSmoke(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = Path(tempfile.mkdtemp(prefix="planner_api_"))
        self.env = os.environ.copy()
        self.env["PLANNER_DB_PATH"] = str(self.tmp_dir / "smoke.db")
        self.env["PLANNER_BACKUP_DIR"] = str(self.tmp_dir / "backups")
        self.port = 8019
        self.base = f"http://127.0.0.1:{self.port}"
        self.proc = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", str(self.port)],
            env=self.env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        for _ in range(30):
            try:
                with urllib.request.urlopen(f"{self.base}/api/v1/health", timeout=2) as r:
                    if r.status == 200:
                        return
            except Exception:
                time.sleep(0.2)
        self.fail("uvicorn failed to boot in time")

    def tearDown(self):
        self.proc.terminate()
        try:
            self.proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.proc.kill()
        if self.proc.stdout:
            self.proc.stdout.close()
        if self.proc.stderr:
            self.proc.stderr.close()
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_v1_endpoints_and_headers(self):
        for path in [
            "/",
            "/static/styles.css",
            "/static/app.js",
            "/static/sync.js",
            "/openapi.json",
            "/api/v1/health",
            "/api/v1/onboarding/status",
            "/api/health",
            "/api/v1/dashboard?tier=cheap",
            "/api/v1/profile",
            "/api/v1/schedules/templates",
            "/api/v1/schedules/export.ics?week_start=2027-01-04&days=Day1,Day2,Day1,Day2,Day1,Day3,Day3",
            "/api/v1/training",
            "/api/v1/nutrition/plan?tier=medium",
            "/api/v1/nutrition/meals/lunch/spec?tier=cheap",
            "/api/v1/ingredients",
            "/api/v1/market/anomalies",
            "/api/v1/governance/retention",
            "/api/v1/feedback/suggestions",
            "/api/v1/research",
        ]:
            with urllib.request.urlopen(f"{self.base}{path}", timeout=5) as r:
                body = r.read().decode("utf-8", errors="replace")
                self.assertEqual(r.status, 200, path)
                self.assertIn("X-Request-ID", r.headers)
                if path == "/api/v1/research":
                    self.assertEqual(json.loads(body)["total"], 40)
                if path.startswith("/api/v1/schedules/export.ics"):
                    self.assertIn("TZID=America/Mexico_City", body)
                    self.assertIn("pending clinical clearance", body)

        req = urllib.request.Request(
            f"{self.base}/api/v1/nutrition/optimize",
            data=json.dumps({"tier": "cheap", "optimize_for": "balanced"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=5) as r:
            self.assertEqual(r.status, 200)
            data = json.loads(r.read().decode("utf-8"))
            self.assertEqual(len(data["plan"]["meals"]), 4)
            self.assertIn("macro_score", data["plan"]["daily_summary"])

        draft_req = urllib.request.Request(
            f"{self.base}/api/v1/onboarding/draft",
            data=json.dumps({"current_step": 2, "answers": {"name": "SmokeUser", "age": 24}}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="PUT",
        )
        with urllib.request.urlopen(draft_req, timeout=5) as r:
            self.assertEqual(r.status, 200)
            draft_data = json.loads(r.read().decode("utf-8"))
            self.assertEqual(draft_data["onboarding"]["status"], "in_progress")
            self.assertEqual(draft_data["onboarding"]["current_step"], 2)

        preview_req = urllib.request.Request(
            f"{self.base}/api/v1/onboarding/preview",
            data=json.dumps({"answers": {"age": 23, "height_cm": 178, "weight_kg": 89, "goal": "recomposition"}}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(preview_req, timeout=5) as r:
            self.assertEqual(r.status, 200)
            prev_data = json.loads(r.read().decode("utf-8"))
            self.assertIn("target_kcal", prev_data["macros"])
            self.assertIn("sleep_hours", prev_data["routine"])


if __name__ == "__main__":
    unittest.main()
