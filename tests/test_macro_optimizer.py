"""[HIGH] Tests for constrained macro optimizer, meal specs, locks, and yield_factor."""

from __future__ import annotations

import unittest

from backend.repositories import nutrition_repo
from backend.schemas.nutrition import LockedIngredientSpec, OptimizeRequest
from backend.services import nutrition_service
from tests.helpers import cleanup_temp_db, make_temp_db


class TestMacroOptimizer(unittest.TestCase):
    def setUp(self):
        self.tmp_dir, self.conn = make_temp_db()

    def tearDown(self):
        cleanup_temp_db(self.tmp_dir, self.conn)

    def test_optimizer_converges_and_produces_full_specs(self):
        res = nutrition_service.run_optimizer(
            self.conn,
            OptimizeRequest(tier="medium", optimize_for="macro_precision", target_kcal=2200, target_protein_g=165),
        )
        plan = res["plan"]
        self.assertEqual(len(plan["meals"]), 4)
        self.assertGreaterEqual(plan["daily_summary"]["macro_score"], 75)
        self.assertTrue(all("delta" in m and "share_of_daily_pct" in m and "protein_feeding_check" in m for m in plan["meals"]))
        self.assertTrue(all("purchase_equiv_g" in it for m in plan["meals"] for it in m["items"]))

    def test_tier_cost_ordering(self):
        cheap = nutrition_service.run_optimizer(self.conn, OptimizeRequest(tier="cheap"))["plan"]["daily_totals"]["cost_mxn"]
        medium = nutrition_service.run_optimizer(self.conn, OptimizeRequest(tier="medium"))["plan"]["daily_totals"]["cost_mxn"]
        expensive = nutrition_service.run_optimizer(self.conn, OptimizeRequest(tier="expensive"))["plan"]["daily_totals"]["cost_mxn"]
        self.assertLess(cheap, medium)
        self.assertLess(medium, expensive)

    def test_locked_ingredient_and_fixed_grams(self):
        ings = nutrition_repo.list_ingredients(self.conn)
        chicken = next(i for i in ings if i["slug"] == "chicken-breast")
        res = nutrition_service.run_optimizer(
            self.conn,
            OptimizeRequest(
                tier="cheap",
                locked_ingredients=[LockedIngredientSpec(slot="lunch", ingredient_id=chicken["id"], fixed_grams=175)],
            ),
        )
        lunch = next(m for m in res["plan"]["meals"] if m["slot"] == "lunch")
        match = next(it for it in lunch["items"] if it["ingredient_id"] == chicken["id"])
        self.assertTrue(match["locked"])
        self.assertEqual(match["grams"], 175.0)

    def test_yield_factor_converts_grocery_purchase_kg(self):
        res = nutrition_service.run_optimizer(self.conn, OptimizeRequest(tier="cheap"))
        rice = next((g for g in res["plan"]["weekly_groceries"] if "white rice" in g["name"].lower()), None)
        if rice:
            # 1 kg dry yields 2.8 kg cooked -> purchase kg must be < served kg
            self.assertLess(rice["weekly_purchase_kg"], rice["weekly_kg"])

    def test_save_snapshot_and_meal_log_summary(self):
        saved = nutrition_service.save_plan_snapshot(self.conn, OptimizeRequest(tier="cheap"), plan_date="2027-01-01")
        self.assertGreater(saved["snapshot_id"], 0)
        latest = nutrition_repo.get_latest_meal_plan_snapshot(self.conn)
        self.assertEqual(latest["plan_date"], "2027-01-01")

        meal = saved["plan"]["meals"][0]
        from backend.schemas.nutrition import MealLogCreate, MealLogItem

        logged = nutrition_service.log_meal(
            self.conn,
            MealLogCreate(
                log_date="2027-01-01",
                slot=meal["slot"],
                meal_name=meal["name"],
                items=[
                    MealLogItem(
                        ingredient_id=it["ingredient_id"],
                        name=it["name"],
                        grams=it["grams"],
                        kcal=it["kcal"],
                        protein_g=it["protein_g"],
                        carbs_g=it["carbs_g"],
                        fat_g=it["fat_g"],
                        fiber_g=it["fiber_g"],
                        cost_mxn=it["cost_mxn"],
                    )
                    for it in meal["items"]
                ],
            ),
        )
        self.assertEqual(logged["daily"]["meals_logged"], 1)
        self.assertEqual(logged["daily"]["eaten"]["kcal"], meal["totals"]["kcal"])


if __name__ == "__main__":
    unittest.main()
