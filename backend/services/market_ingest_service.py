"""[MEDIUM] Pluggable daily market-price ingestion service with dedupe & anomaly detection."""

from __future__ import annotations

import csv
import io
import sqlite3
from dataclasses import dataclass
from datetime import date, datetime, timezone
from typing import Any, Protocol

from backend.core.config import get_settings
from backend.core.exceptions import NotFoundError, ValidationRuleError
from backend.repositories import market_repo, nutrition_repo


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass
class PriceQuote:
    ingredient_id: int
    price_mxn: float
    unit_qty: float = 1.0
    source_name: str = "manual"
    location: str = "CDMX / Estado de México"
    observed_date: str = ""
    is_live_snapshot: bool = True


class BasePriceProvider(Protocol):
    name: str

    def fetch_quotes(self, conn: sqlite3.Connection) -> list[PriceQuote]: ...


class StubExternalProvider:
    """Adapter contract ready for SNIIM, Central de Abasto (FICEDA), or PROFECO QQP feeds."""

    def __init__(self, name: str, endpoint_hint: str):
        self.name = name
        self.endpoint_hint = endpoint_hint

    def fetch_quotes(self, _conn: sqlite3.Connection) -> list[PriceQuote]:
        # Intentionally returns empty while offline/unconfigured so planner stays resilient.
        return []


PROVIDERS: dict[str, StubExternalProvider] = {
    "sniim": StubExternalProvider("sniim", "https://www.economia-sniim.gob.mx/"),
    "ceda_ficeda": StubExternalProvider("ceda_ficeda", "https://www.ficeda.com.mx/"),
    "profeco_qqp": StubExternalProvider("profeco_qqp", "https://qqp.profeco.gob.mx/"),
}


def get_ingredients_with_latest_prices(
    conn: sqlite3.Connection,
    tier: str | None = None,
    category: str | None = None,
) -> list[dict[str, Any]]:
    settings = get_settings()
    today = date.today()
    items: list[dict[str, Any]] = []

    for ing in nutrition_repo.list_ingredients(conn, tier=tier, category=category):
        prices = market_repo.get_latest_two_prices(conn, ing["id"])
        latest = prices[0] if prices else None
        prev = prices[1] if len(prices) > 1 else None

        price_per_unit = round(latest["price_mxn"] / max(latest["unit_qty"], 0.001), 2) if latest else None
        prev_unit = round(prev["price_mxn"] / max(prev["unit_qty"], 0.001), 2) if prev else None
        delta_pct = (
            round(((price_per_unit - prev_unit) / prev_unit) * 100, 1)
            if (price_per_unit is not None and prev_unit)
            else None
        )

        # Cost per 100g edible/measured basis, adjusting for yield_factor on cooked/dry conversion.
        cost_per_100g_purchase = None
        cost_per_100g_served = None
        cost_per_30g_protein = None
        cost_per_100_kcal = None

        if price_per_unit is not None:
            cost_per_100g_purchase = round(price_per_unit / 10.0, 2) if ing["unit"] in ("kg", "L") else round(price_per_unit, 2)
            yf = max(float(ing.get("yield_factor") or 1.0), 0.1)
            # If 1 kg purchased yields 2.8 kg cooked rice -> served cost per 100g is purchase/2.8.
            cost_per_100g_served = round(cost_per_100g_purchase / yf, 3)

            if ing["protein_per_100g"] >= 5:
                cost_per_30g_protein = round((30.0 / ing["protein_per_100g"]) * cost_per_100g_served, 2)
            if ing["kcal_per_100g"] >= 10:
                cost_per_100_kcal = round((100.0 / ing["kcal_per_100g"]) * cost_per_100g_served, 2)

        age_days = None
        is_stale = True
        if latest:
            try:
                age_days = (today - date.fromisoformat(latest["observed_date"])).days
                is_stale = age_days > settings.stale_price_days
            except ValueError:
                pass

        is_anomaly = delta_pct is not None and abs(delta_pct) >= settings.price_anomaly_pct

        ing["latest_price"] = latest
        ing["price_per_unit_mxn"] = price_per_unit
        ing["price_delta_pct"] = delta_pct
        ing["cost_per_100g_mxn"] = round(cost_per_100g_served, 2) if cost_per_100g_served is not None else None
        ing["cost_per_100g_purchase_mxn"] = cost_per_100g_purchase
        ing["cost_per_30g_protein_mxn"] = cost_per_30g_protein
        ing["cost_per_100_kcal_mxn"] = cost_per_100_kcal
        ing["price_age_days"] = age_days
        ing["price_is_stale"] = is_stale
        ing["price_is_anomaly"] = is_anomaly
        items.append(ing)

    return items


def record_single_price(
    conn: sqlite3.Connection,
    *,
    ingredient_id: int,
    price_mxn: float,
    unit_qty: float = 1.0,
    source_name: str = "user_entry",
    location: str = "CDMX / Estado de México",
    observed_date: str | None = None,
    is_live_snapshot: bool = True,
) -> dict[str, Any]:
    if not nutrition_repo.get_ingredient(conn, ingredient_id):
        raise NotFoundError(f"Ingredient {ingredient_id} not found")
    obs = observed_date or date.today().isoformat()
    price_id = market_repo.insert_market_price(
        conn,
        ingredient_id=ingredient_id,
        price_mxn=price_mxn,
        unit_qty=unit_qty,
        source_name=source_name,
        location=location,
        observed_date=obs,
        is_live_snapshot=is_live_snapshot,
    )
    return {"id": price_id, "saved": True, "ingredient_id": ingredient_id, "observed_date": obs}


def ingest_bulk_quotes(
    conn: sqlite3.Connection,
    *,
    provider: str,
    quotes: list[PriceQuote],
    deduplicate: bool = True,
) -> dict[str, Any]:
    started_at = _now_iso()
    inserted = 0
    skipped = 0
    anomalies = 0
    settings = get_settings()
    today_iso = date.today().isoformat()

    for q in quotes:
        if not nutrition_repo.get_ingredient(conn, q.ingredient_id):
            skipped += 1
            continue
        obs = q.observed_date or today_iso
        if deduplicate and market_repo.price_exists_for_day_source(conn, q.ingredient_id, q.source_name, obs):
            skipped += 1
            continue

        prev_rows = market_repo.get_latest_two_prices(conn, q.ingredient_id)
        if prev_rows:
            prev_unit = prev_rows[0]["price_mxn"] / max(prev_rows[0]["unit_qty"], 0.001)
            new_unit = q.price_mxn / max(q.unit_qty, 0.001)
            if prev_unit > 0 and abs((new_unit - prev_unit) / prev_unit) * 100 >= settings.price_anomaly_pct:
                anomalies += 1

        market_repo.insert_market_price(
            conn,
            ingredient_id=q.ingredient_id,
            price_mxn=q.price_mxn,
            unit_qty=q.unit_qty,
            source_name=q.source_name,
            location=q.location,
            observed_date=obs,
            is_live_snapshot=q.is_live_snapshot,
            commit=False,
        )
        inserted += 1

    conn.commit()
    finished_at = _now_iso()
    run_id = market_repo.log_ingestion_run(
        conn,
        provider=provider,
        status="ok",
        records_received=len(quotes),
        records_inserted=inserted,
        records_skipped=skipped,
        anomalies_count=anomalies,
        error_message="",
        started_at=started_at,
        finished_at=finished_at,
    )
    return {
        "run_id": run_id,
        "provider": provider,
        "records_received": len(quotes),
        "inserted": inserted,
        "skipped": skipped,
        "anomalies_detected": anomalies,
    }


def import_prices_csv(conn: sqlite3.Connection, csv_text: str) -> dict[str, Any]:
    """Expected columns: slug (or ingredient_id), price_mxn, [unit_qty], [source_name], [observed_date]."""
    reader = csv.DictReader(io.StringIO(csv_text.strip()))
    required = {"price_mxn"}
    if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
        raise ValidationRuleError("CSV must contain header 'price_mxn' and either 'slug' or 'ingredient_id'.")

    slug_map = {i["slug"]: i["id"] for i in nutrition_repo.list_ingredients(conn)}
    quotes: list[PriceQuote] = []
    for row in reader:
        ing_id = None
        if row.get("ingredient_id"):
            ing_id = int(row["ingredient_id"])
        elif row.get("slug") and row["slug"].strip() in slug_map:
            ing_id = slug_map[row["slug"].strip()]
        if ing_id is None:
            continue
        quotes.append(
            PriceQuote(
                ingredient_id=ing_id,
                price_mxn=float(row["price_mxn"]),
                unit_qty=float(row.get("unit_qty") or 1.0),
                source_name=(row.get("source_name") or "csv_import").strip(),
                location=(row.get("location") or "CDMX / Estado de México").strip(),
                observed_date=(row.get("observed_date") or date.today().isoformat()).strip(),
                is_live_snapshot=True,
            )
        )
    return ingest_bulk_quotes(conn, provider="csv_import", quotes=quotes, deduplicate=True)


def run_provider_adapter(conn: sqlite3.Connection, provider_name: str, dry_run: bool = True) -> dict[str, Any]:
    adapter = PROVIDERS.get(provider_name)
    if not adapter:
        raise NotFoundError(f"Unknown provider '{provider_name}'")
    started_at = _now_iso()
    quotes = adapter.fetch_quotes(conn)
    if dry_run or not quotes:
        finished_at = _now_iso()
        run_id = market_repo.log_ingestion_run(
            conn,
            provider=provider_name,
            status="dry_run" if dry_run else "no_live_adapter",
            records_received=len(quotes),
            records_inserted=0,
            records_skipped=0,
            anomalies_count=0,
            error_message=(
                f"Adapter registered for {adapter.endpoint_hint}; live HTML/API mapping not yet enabled. "
                "Use POST /api/v1/market/import-csv or /prices/bulk for automated feeds."
            ),
            started_at=started_at,
            finished_at=finished_at,
        )
        return {
            "run_id": run_id,
            "provider": provider_name,
            "status": "dry_run" if dry_run else "no_live_adapter",
            "endpoint_hint": adapter.endpoint_hint,
            "quotes_found": len(quotes),
        }
    return ingest_bulk_quotes(conn, provider=provider_name, quotes=quotes, deduplicate=True)


def list_anomalies(conn: sqlite3.Connection) -> dict[str, Any]:
    settings = get_settings()
    ings = get_ingredients_with_latest_prices(conn)
    stale = [
        {
            "ingredient_id": i["id"],
            "name": i["name"],
            "price_tier": i["price_tier"],
            "observed_date": (i["latest_price"] or {}).get("observed_date"),
            "age_days": i["price_age_days"],
            "reason": "stale",
        }
        for i in ings
        if i["price_is_stale"]
    ]
    swings = [
        {
            "ingredient_id": i["id"],
            "name": i["name"],
            "price_tier": i["price_tier"],
            "price_delta_pct": i["price_delta_pct"],
            "price_per_unit_mxn": i["price_per_unit_mxn"],
            "reason": "anomaly_swing",
        }
        for i in ings
        if i["price_is_anomaly"]
    ]
    return {
        "stale_threshold_days": settings.stale_price_days,
        "anomaly_threshold_pct": settings.price_anomaly_pct,
        "stale_count": len(stale),
        "swing_count": len(swings),
        "stale_items": stale,
        "swing_items": swings,
    }
