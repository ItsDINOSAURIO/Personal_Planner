"""[HIGH PRIORITY] Constrained macro-tuning optimizer with per-meal specifications & yield conversion."""

from __future__ import annotations

import sqlite3
from typing import Any

import numpy as np

from backend.repositories import nutrition_repo
from backend.schemas.nutrition import OptimizeRequest
from backend.services.market_ingest_service import get_ingredients_with_latest_prices

DEFAULT_SLOT_DIST: dict[str, float] = {
    "breakfast": 0.25,
    "lunch": 0.30,
    "dinner": 0.28,
    "snack": 0.17,
}

OBJECTIVE_WEIGHTS: dict[str, dict[str, float]] = {
    "min_cost": {"cost": 1.35, "kcal": 18.0, "protein": 26.0, "carbs": 4.0, "fat": 4.0, "fiber": 8.0, "even": 3.0},
    "balanced": {"cost": 0.45, "kcal": 30.0, "protein": 42.0, "carbs": 10.0, "fat": 10.0, "fiber": 14.0, "even": 6.0},
    "macro_precision": {"cost": 0.08, "kcal": 55.0, "protein": 70.0, "carbs": 24.0, "fat": 24.0, "fiber": 22.0, "even": 10.0},
}


def _snap(val: float, step: float, lo: float, hi: float) -> float:
    snapped = round(val / step) * step
    return round(max(lo, min(hi, snapped)), 1)


def _select_candidate_for_component(
    pool: list[dict[str, Any]],
    *,
    category: str,
    slot: str,
    tier: str,
    slot_idx: int,
    comp_idx: int,
    locked_map: dict[tuple[str, str], dict[str, Any]],
    excluded_ids: set[int],
    used_in_slot: set[int],
) -> tuple[dict[str, Any] | None, float | None, bool]:
    """Select an ingredient respecting locks, exclusions, allowed_slots, and tier."""
    # Check if a locked ingredient belongs to this (slot, category)
    if (slot, category) in locked_map:
        spec = locked_map[(slot, category)]
        return spec["ingredient"], spec.get("fixed_grams"), True

    cat_pool = [
        i for i in pool
        if i["category"] == category
        and i["id"] not in excluded_ids
        and slot in i.get("allowed_slots", ["breakfast", "lunch", "dinner", "snack"])
    ]
    if not cat_pool:
        # Relax allowed_slots if strictly empty
        cat_pool = [i for i in pool if i["category"] == category and i["id"] not in excluded_ids]
    if not cat_pool:
        return None, None, False

    if tier != "mixed":
        tiered = [i for i in cat_pool if i["price_tier"] == tier]
        if tiered:
            cat_pool = tiered

    # Prefer not duplicating exact same ingredient within one meal slot
    fresh = [i for i in cat_pool if i["id"] not in used_in_slot]
    chosen_pool = fresh or cat_pool
    chosen = chosen_pool[(slot_idx + comp_idx) % len(chosen_pool)]
    return chosen, None, False


def _evaluate_objective(
    grams: np.ndarray,
    kcal_p1: np.ndarray,
    prot_p1: np.ndarray,
    carb_p1: np.ndarray,
    fat_p1: np.ndarray,
    fib_p1: np.ndarray,
    cost_p1: np.ndarray,
    slot_indices: np.ndarray,
    slot_protein_targets: np.ndarray,
    targets: dict[str, float],
    weights: dict[str, float],
    cost_ref: float,
) -> float:
    tk = float(np.dot(grams, kcal_p1))
    tp = float(np.dot(grams, prot_p1))
    tc = float(np.dot(grams, carb_p1))
    tf = float(np.dot(grams, fat_p1))
    tfib = float(np.dot(grams, fib_p1))
    tcost = float(np.dot(grams, cost_p1))

    loss = (
        weights["kcal"] * ((tk - targets["kcal"]) / max(targets["kcal"], 1.0)) ** 2
        + weights["protein"] * ((tp - targets["protein_g"]) / max(targets["protein_g"], 1.0)) ** 2
        + weights["carbs"] * ((tc - targets["carbs_g"]) / max(targets["carbs_g"], 1.0)) ** 2
        + weights["fat"] * ((tf - targets["fat_g"]) / max(targets["fat_g"], 1.0)) ** 2
        + weights["cost"] * (tcost / max(cost_ref, 1.0))
    )

    fib_min = targets["fiber_min_g"]
    fib_max = targets["fiber_max_g"]
    if tfib < fib_min:
        loss += weights["fiber"] * ((fib_min - tfib) / max(fib_min, 1.0)) ** 2
    elif tfib > fib_max:
        loss += weights["fiber"] * 0.25 * ((tfib - fib_max) / max(fib_max, 1.0)) ** 2

    # Even protein distribution across meals (4 feedings)
    slot_prot = np.bincount(slot_indices, weights=grams * prot_p1, minlength=len(slot_protein_targets))
    spread_err = np.mean(((slot_prot - slot_protein_targets) / np.maximum(slot_protein_targets, 1.0)) ** 2)
    loss += weights["even"] * float(spread_err)
    return loss


def _macro_match_score(actual: dict[str, float], target: dict[str, float]) -> int:
    k_err = abs(actual["kcal"] - target["kcal"]) / max(target["kcal"], 1.0)
    p_err = abs(actual["protein_g"] - target["protein_g"]) / max(target["protein_g"], 1.0)
    c_err = abs(actual["carbs_g"] - target["carbs_g"]) / max(target["carbs_g"], 1.0)
    f_err = abs(actual["fat_g"] - target["fat_g"]) / max(target["fat_g"], 1.0)
    weighted_err = 0.35 * k_err + 0.35 * p_err + 0.15 * c_err + 0.15 * f_err
    return int(round(max(0.0, min(100.0, (1.0 - weighted_err) * 100.0))))


def optimize_daily_plan(
    conn: sqlite3.Connection,
    request: OptimizeRequest,
    default_targets: dict[str, Any],
) -> dict[str, Any]:
    """Solve minimum-cost / macro-tuned 4-meal plan with full ingredient & meal specs."""
    tier = request.tier
    opt_mode = request.optimize_for
    weights = OBJECTIVE_WEIGHTS[opt_mode]

    # Resolve target macros from request overrides or adaptive baseline
    t_kcal = float(request.target_kcal or default_targets["suggested_kcal"])
    t_prot = float(request.target_protein_g or default_targets["protein_target_g"])
    t_fat = float(request.target_fat_g or default_targets["fat_target_g"])
    t_carbs = float(
        request.target_carbs_g
        if request.target_carbs_g is not None
        else max(60.0, round((t_kcal - t_prot * 4.0 - t_fat * 9.0) / 4.0))
    )
    t_fib_min = float(request.target_fiber_min_g or default_targets["fiber_range_g"][0])
    t_fib_max = float(request.target_fiber_max_g or default_targets["fiber_range_g"][1])

    targets = {
        "kcal": round(t_kcal),
        "protein_g": round(t_prot, 1),
        "carbs_g": round(t_carbs, 1),
        "fat_g": round(t_fat, 1),
        "fiber_min_g": round(t_fib_min, 1),
        "fiber_max_g": round(t_fib_max, 1),
    }

    raw_dist = request.meal_distribution or DEFAULT_SLOT_DIST
    active_dist = {k: v for k, v in raw_dist.items() if v > 0}
    dist_sum = sum(active_dist.values()) or 1.0
    slot_dist = {k: v / dist_sum for k, v in active_dist.items()}

    all_ings = get_ingredients_with_latest_prices(conn)
    ing_by_id = {i["id"]: i for i in all_ings}
    excluded_ids = set(request.excluded_ingredient_ids)

    locked_map: dict[tuple[str, str], dict[str, Any]] = {}
    warnings: list[str] = []
    for lk in request.locked_ingredients:
        ing = ing_by_id.get(lk.ingredient_id)
        if not ing:
            warnings.append(f"Locked ingredient ID {lk.ingredient_id} not found and was ignored.")
            continue
        locked_map[(lk.slot, ing["category"])] = {"ingredient": ing, "fixed_grams": lk.fixed_grams}

    meal_templates = [m for m in nutrition_repo.list_meal_templates(conn) if m["slot"] in slot_dist]
    slot_names = [m["slot"] for m in meal_templates]

    # Build flat decision variable list
    variables: list[dict[str, Any]] = []
    for s_idx, mt in enumerate(meal_templates):
        used_in_slot: set[int] = set()
        for c_idx, comp in enumerate(mt["components"]):
            ing, fixed_g, is_locked = _select_candidate_for_component(
                all_ings,
                category=comp["category"],
                slot=mt["slot"],
                tier=tier,
                slot_idx=s_idx,
                comp_idx=c_idx,
                locked_map=locked_map,
                excluded_ids=excluded_ids,
                used_in_slot=used_in_slot,
            )
            if not ing:
                warnings.append(f"No available ingredient for {mt['slot']}/{comp['category']}.")
                continue
            used_in_slot.add(ing["id"])
            lo = float(ing.get("min_serving_g") or 20.0)
            hi = float(ing.get("max_serving_g") or 300.0)
            step = float(ing.get("step_g") or 5.0)
            init_g = float(fixed_g if fixed_g is not None else ing.get("typical_serving_g") or comp["grams"])
            if fixed_g is None:
                init_g = _snap(init_g, step, lo, hi)
            variables.append({
                "slot_idx": s_idx,
                "slot": mt["slot"],
                "category": comp["category"],
                "ing": ing,
                "grams": init_g,
                "min_g": init_g if fixed_g is not None else lo,
                "max_g": init_g if fixed_g is not None else hi,
                "step_g": step,
                "locked": is_locked,
                "fixed_grams": fixed_g is not None,
            })

    if not variables:
        return {
            "tier": tier,
            "optimize_for": opt_mode,
            "targets": targets,
            "meals": [],
            "daily_totals": {"kcal": 0, "protein_g": 0, "carbs_g": 0, "fat_g": 0, "fiber_g": 0, "cost_mxn": 0},
            "daily_summary": {"variance_pct": {}, "macro_score": 0, "weekly_cost_mxn": 0, "cost_per_100g_protein_mxn": 0},
            "weekly_groceries": [],
            "solver_meta": {"iterations": 0, "objective_score": 0.0, "converged": False, "warnings": warnings},
        }

    # Vectorize per-gram coefficients
    n = len(variables)
    grams = np.array([v["grams"] for v in variables], dtype=float)
    kcal_p1 = np.array([v["ing"]["kcal_per_100g"] / 100.0 for v in variables], dtype=float)
    prot_p1 = np.array([v["ing"]["protein_per_100g"] / 100.0 for v in variables], dtype=float)
    carb_p1 = np.array([v["ing"]["carbs_per_100g"] / 100.0 for v in variables], dtype=float)
    fat_p1 = np.array([v["ing"]["fat_per_100g"] / 100.0 for v in variables], dtype=float)
    fib_p1 = np.array([v["ing"]["fiber_per_100g"] / 100.0 for v in variables], dtype=float)
    cost_p1 = np.array([(v["ing"]["cost_per_100g_mxn"] or 0.0) / 100.0 for v in variables], dtype=float)
    slot_indices = np.array([v["slot_idx"] for v in variables], dtype=int)
    slot_prot_targets = np.array(
        [t_prot * slot_dist.get(s, 0.25) for s in slot_names], dtype=float
    )
    cost_ref = max(float(np.dot(grams, cost_p1)), 40.0)

    current_loss = _evaluate_objective(
        grams, kcal_p1, prot_p1, carb_p1, fat_p1, fib_p1, cost_p1,
        slot_indices, slot_prot_targets, targets, weights, cost_ref,
    )

    # Coordinate descent with step-size schedule snapped to ingredient step_g
    iterations = 0
    converged = False
    for it in range(request.max_iterations):
        iterations = it + 1
        improved = False
        mult = 4 if it < 10 else (2 if it < 22 else 1)

        for i in range(n):
            v = variables[i]
            if v["fixed_grams"]:
                continue
            step = v["step_g"] * mult
            orig = grams[i]
            best_g = orig
            best_loss = current_loss
            for direction in (-1.0, 1.0):
                cand = _snap(orig + direction * step, v["step_g"], v["min_g"], v["max_g"])
                if cand == orig:
                    continue
                grams[i] = cand
                loss = _evaluate_objective(
                    grams, kcal_p1, prot_p1, carb_p1, fat_p1, fib_p1, cost_p1,
                    slot_indices, slot_prot_targets, targets, weights, cost_ref,
                )
                if loss + 1e-7 < best_loss:
                    best_loss = loss
                    best_g = cand
            grams[i] = best_g
            if best_g != orig:
                current_loss = best_loss
                improved = True

        if not improved and mult == 1:
            converged = True
            break

    # Assemble rich per-meal & daily specifications
    meals_out: list[dict[str, Any]] = []
    grocery_map: dict[int, dict[str, Any]] = {}
    stale_slots = 0
    daily = {"kcal": 0.0, "protein_g": 0.0, "carbs_g": 0.0, "fat_g": 0.0, "fiber_g": 0.0, "cost_mxn": 0.0}
    p_low, p_high = default_targets["protein_per_meal_range_g"]

    for s_idx, mt in enumerate(meal_templates):
        slot_share = slot_dist.get(mt["slot"], 0.25)
        slot_target = {
            "share_pct": round(slot_share * 100, 1),
            "kcal": round(t_kcal * slot_share),
            "protein_g": round(t_prot * slot_share, 1),
            "carbs_g": round(t_carbs * slot_share, 1),
            "fat_g": round(t_fat * slot_share, 1),
            "fiber_g": round(((t_fib_min + t_fib_max) / 2.0) * slot_share, 1),
        }
        items_out: list[dict[str, Any]] = []
        m_tot = {"kcal": 0.0, "protein_g": 0.0, "carbs_g": 0.0, "fat_g": 0.0, "fiber_g": 0.0, "cost_mxn": 0.0}

        for i, v in enumerate(variables):
            if v["slot_idx"] != s_idx:
                continue
            ing = v["ing"]
            g = round(float(grams[i]), 1)
            yf = max(float(ing.get("yield_factor") or 1.0), 0.1)
            purchase_equiv_g = round(g / yf, 1)
            factor = g / 100.0

            i_kcal = round(ing["kcal_per_100g"] * factor)
            i_prot = round(ing["protein_per_100g"] * factor, 1)
            i_carb = round(ing["carbs_per_100g"] * factor, 1)
            i_fat = round(ing["fat_per_100g"] * factor, 1)
            i_fib = round(ing["fiber_per_100g"] * factor, 1)
            i_cost = round((ing["cost_per_100g_mxn"] or 0.0) * factor, 2)
            if ing["price_is_stale"]:
                stale_slots += 1

            m_tot["kcal"] += i_kcal
            m_tot["protein_g"] += i_prot
            m_tot["carbs_g"] += i_carb
            m_tot["fat_g"] += i_fat
            m_tot["fiber_g"] += i_fib
            m_tot["cost_mxn"] += i_cost

            items_out.append({
                "ingredient_id": ing["id"],
                "slug": ing["slug"],
                "name": ing["name"],
                "name_es": ing["name_es"],
                "category": v["category"],
                "price_tier": ing["price_tier"],
                "grams": g,
                "min_serving_g": v["min_g"],
                "max_serving_g": v["max_g"],
                "step_g": v["step_g"],
                "measurement_basis": ing.get("measurement_basis", "ready"),
                "yield_factor": yf,
                "purchase_equiv_g": purchase_equiv_g,
                "kcal": i_kcal,
                "protein_g": i_prot,
                "carbs_g": i_carb,
                "fat_g": i_fat,
                "fiber_g": i_fib,
                "cost_mxn": i_cost,
                "cost_per_30g_protein_mxn": ing["cost_per_30g_protein_mxn"],
                "cost_per_100_kcal_mxn": ing["cost_per_100_kcal_mxn"],
                "source_name": (ing["latest_price"] or {}).get("source_name", "unpriced"),
                "observed_date": (ing["latest_price"] or {}).get("observed_date"),
                "price_is_stale": ing["price_is_stale"],
                "locked": v["locked"],
            })

            ge = grocery_map.setdefault(ing["id"], {
                "ingredient_id": ing["id"],
                "name": ing["name"],
                "name_es": ing["name_es"],
                "price_tier": ing["price_tier"],
                "category": v["category"],
                "unit": ing["unit"],
                "measurement_basis": ing.get("measurement_basis", "ready"),
                "yield_factor": yf,
                "weekly_served_grams": 0.0,
                "weekly_purchase_grams": 0.0,
                "unit_price_mxn": ing["price_per_unit_mxn"],
                "weekly_cost_mxn": 0.0,
            })
            ge["weekly_served_grams"] += g * 7.0
            ge["weekly_purchase_grams"] += purchase_equiv_g * 7.0
            ge["weekly_cost_mxn"] += i_cost * 7.0

        m_tot_r = {k: round(v, 2 if k == "cost_mxn" else 1) for k, v in m_tot.items()}
        m_tot_r["kcal"] = round(m_tot["kcal"])

        for k in daily:
            daily[k] += m_tot[k]

        feeding_status = (
            "optimal" if p_low <= m_tot_r["protein_g"] <= p_high + 10
            else ("low" if m_tot_r["protein_g"] < p_low else "high")
        )
        meals_out.append({
            "id": mt["id"],
            "slot": mt["slot"],
            "name": mt["name"],
            "prep_note": mt["prep_note"],
            "items": items_out,
            "totals": m_tot_r,
            "slot_target": slot_target,
            "delta": {
                "kcal": m_tot_r["kcal"] - slot_target["kcal"],
                "protein_g": round(m_tot_r["protein_g"] - slot_target["protein_g"], 1),
                "carbs_g": round(m_tot_r["carbs_g"] - slot_target["carbs_g"], 1),
                "fat_g": round(m_tot_r["fat_g"] - slot_target["fat_g"], 1),
                "fiber_g": round(m_tot_r["fiber_g"] - slot_target["fiber_g"], 1),
            },
            "share_of_daily_pct": {
                "kcal": round((m_tot_r["kcal"] / max(t_kcal, 1)) * 100, 1),
                "protein_g": round((m_tot_r["protein_g"] / max(t_prot, 1)) * 100, 1),
                "carbs_g": round((m_tot_r["carbs_g"] / max(t_carbs, 1)) * 100, 1),
                "fat_g": round((m_tot_r["fat_g"] / max(t_fat, 1)) * 100, 1),
                "fiber_g": round((m_tot_r["fiber_g"] / max(t_fib_min, 1)) * 100, 1),
            },
            "protein_feeding_check": {
                "status": feeding_status,
                "target_range_g": [p_low, p_high],
            },
            "macro_score": _macro_match_score(m_tot_r, slot_target),
        })

    daily_r = {k: round(v, 2 if k == "cost_mxn" else 1) for k, v in daily.items()}
    daily_r["kcal"] = round(daily["kcal"])

    if abs(daily_r["protein_g"] - targets["protein_g"]) > 20:
        warnings.append(
            f"Protein landed at {daily_r['protein_g']} g vs {targets['protein_g']} g target inside '{tier}' tier. "
            "Try 'mixed' tier or add a lean protein lock."
        )
    if daily_r["fiber_g"] < targets["fiber_min_g"]:
        warnings.append(
            f"Fiber is {daily_r['fiber_g']} g (below {targets['fiber_min_g']} g goal). Consider oats, beans, or seasonal veggies."
        )

    groceries = sorted(
        [
            {
                **g,
                "weekly_kg": round(g["weekly_served_grams"] / 1000.0, 2),
                "weekly_purchase_kg": round(g["weekly_purchase_grams"] / 1000.0, 2),
                "weekly_cost_mxn": round(g["weekly_cost_mxn"], 2),
            }
            for g in grocery_map.values()
        ],
        key=lambda x: (-x["weekly_cost_mxn"], x["name"]),
    )

    daily_summary = {
        "variance": {
            "kcal": daily_r["kcal"] - targets["kcal"],
            "protein_g": round(daily_r["protein_g"] - targets["protein_g"], 1),
            "carbs_g": round(daily_r["carbs_g"] - targets["carbs_g"], 1),
            "fat_g": round(daily_r["fat_g"] - targets["fat_g"], 1),
            "fiber_g": round(daily_r["fiber_g"] - targets["fiber_min_g"], 1),
        },
        "variance_pct": {
            "kcal": round(((daily_r["kcal"] - targets["kcal"]) / max(targets["kcal"], 1)) * 100, 1),
            "protein_g": round(((daily_r["protein_g"] - targets["protein_g"]) / max(targets["protein_g"], 1)) * 100, 1),
            "carbs_g": round(((daily_r["carbs_g"] - targets["carbs_g"]) / max(targets["carbs_g"], 1)) * 100, 1),
            "fat_g": round(((daily_r["fat_g"] - targets["fat_g"]) / max(targets["fat_g"], 1)) * 100, 1),
        },
        "macro_score": _macro_match_score(daily_r, targets),
        "weekly_cost_mxn": round(daily_r["cost_mxn"] * 7, 2),
        "cost_per_100g_protein_mxn": round((daily_r["cost_mxn"] / max(daily_r["protein_g"], 1.0)) * 100.0, 2),
    }

    return {
        "tier": tier,
        "optimize_for": opt_mode,
        "targets": targets,
        "daily_totals": daily_r,
        "weekly_cost_mxn": daily_summary["weekly_cost_mxn"],
        "daily_summary": daily_summary,
        "stale_ingredient_slots": stale_slots,
        "meals": meals_out,
        "weekly_groceries": groceries,
        "solver_meta": {
            "engine": "numpy-coordinate-descent",
            "iterations": iterations,
            "objective_score": round(current_loss, 4),
            "converged": converged,
            "warnings": warnings,
        },
    }
