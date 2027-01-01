"""[MEDIUM] Ingredients & daily market-price ingestion router."""

from __future__ import annotations

import sqlite3
from typing import Any

from fastapi import APIRouter, Body, Depends, Query

from backend.db.connection import get_db
from backend.repositories import market_repo, nutrition_repo
from backend.schemas.market import (
    IngredientCreate,
    MarketPriceBulk,
    MarketPriceCreate,
    ProviderRunRequest,
)
from backend.services import market_ingest_service
from backend.services.market_ingest_service import PriceQuote

router = APIRouter(tags=["Market Prices & Ingredients"])


@router.get("/ingredients")
def list_ingredients(
    tier: str | None = Query(default=None, pattern="^(cheap|medium|expensive)$"),
    category: str | None = None,
    conn: sqlite3.Connection = Depends(get_db),
) -> list[dict[str, Any]]:
    return market_ingest_service.get_ingredients_with_latest_prices(conn, tier=tier, category=category)


@router.post("/ingredients")
def create_ingredient(payload: IngredientCreate, conn: sqlite3.Connection = Depends(get_db)) -> dict[str, Any]:
    data = payload.model_dump()
    price_mxn = data.pop("price_mxn", None)
    source_name = data.pop("source_name", "user_entry")
    ing_id, slug = nutrition_repo.create_ingredient(conn, data)
    if price_mxn is not None:
        market_ingest_service.record_single_price(
            conn, ingredient_id=ing_id, price_mxn=price_mxn, source_name=source_name
        )
    return {"id": ing_id, "slug": slug, "saved": True}


@router.post("/market-prices")
def add_market_price(payload: MarketPriceCreate, conn: sqlite3.Connection = Depends(get_db)) -> dict[str, Any]:
    return market_ingest_service.record_single_price(
        conn,
        ingredient_id=payload.ingredient_id,
        price_mxn=payload.price_mxn,
        unit_qty=payload.unit_qty,
        source_name=payload.source_name,
        location=payload.location,
        observed_date=payload.observed_date,
        is_live_snapshot=payload.is_live_snapshot,
    )


@router.post("/market-prices/bulk")
def bulk_market_prices(payload: MarketPriceBulk, conn: sqlite3.Connection = Depends(get_db)) -> dict[str, Any]:
    quotes = [
        PriceQuote(
            ingredient_id=p.ingredient_id,
            price_mxn=p.price_mxn,
            unit_qty=p.unit_qty,
            source_name=p.source_name,
            location=p.location,
            observed_date=p.observed_date or "",
            is_live_snapshot=p.is_live_snapshot,
        )
        for p in payload.prices
    ]
    return market_ingest_service.ingest_bulk_quotes(
        conn, provider=payload.provider, quotes=quotes, deduplicate=payload.deduplicate
    )


@router.get("/market-prices/{ingredient_id}/history")
def price_history(
    ingredient_id: int,
    limit: int = Query(default=30, ge=1, le=365),
    conn: sqlite3.Connection = Depends(get_db),
) -> list[dict[str, Any]]:
    return market_repo.list_price_history(conn, ingredient_id, limit=limit)


@router.post("/market/import-csv")
def import_csv(
    csv_text: str = Body(..., media_type="text/plain"),
    conn: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    return market_ingest_service.import_prices_csv(conn, csv_text)


@router.post("/market/providers/run")
def run_provider(payload: ProviderRunRequest, conn: sqlite3.Connection = Depends(get_db)) -> dict[str, Any]:
    return market_ingest_service.run_provider_adapter(conn, payload.provider, dry_run=payload.dry_run)


@router.get("/market/ingestion-runs")
def list_runs(
    limit: int = Query(default=20, ge=1, le=100),
    conn: sqlite3.Connection = Depends(get_db),
) -> list[dict[str, Any]]:
    return market_repo.list_ingestion_runs(conn, limit=limit)


@router.get("/market/anomalies")
def get_anomalies(conn: sqlite3.Connection = Depends(get_db)) -> dict[str, Any]:
    return market_ingest_service.list_anomalies(conn)
