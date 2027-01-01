"""[MEDIUM] Tests for market-price bulk dedupe, CSV import, and anomaly detection."""

from __future__ import annotations

import unittest
from datetime import date

from backend.repositories import nutrition_repo
from backend.services import market_ingest_service
from backend.services.market_ingest_service import PriceQuote
from tests.helpers import cleanup_temp_db, make_temp_db


class TestMarketIngest(unittest.TestCase):
    def setUp(self):
        self.tmp_dir, self.conn = make_temp_db()

    def tearDown(self):
        cleanup_temp_db(self.tmp_dir, self.conn)

    def test_bulk_dedupe_and_anomaly_swing(self):
        eggs = next(i for i in nutrition_repo.list_ingredients(self.conn) if i["slug"] == "eggs-white")
        today = date.today().isoformat()
        res1 = market_ingest_service.ingest_bulk_quotes(
            self.conn,
            provider="test_feed",
            quotes=[PriceQuote(ingredient_id=eggs["id"], price_mxn=65.0, source_name="tianguis_live", observed_date=today)],
            deduplicate=True,
        )
        self.assertEqual(res1["inserted"], 1)
        self.assertEqual(res1["anomalies_detected"], 1)  # 44 -> 65 is +47.7%

        res2 = market_ingest_service.ingest_bulk_quotes(
            self.conn,
            provider="test_feed",
            quotes=[PriceQuote(ingredient_id=eggs["id"], price_mxn=65.0, source_name="tianguis_live", observed_date=today)],
            deduplicate=True,
        )
        self.assertEqual(res2["inserted"], 0)
        self.assertEqual(res2["skipped"], 1)

        anomalies = market_ingest_service.list_anomalies(self.conn)
        self.assertGreaterEqual(anomalies["swing_count"], 1)

    def test_csv_import_and_stub_provider(self):
        csv_text = "slug,price_mxn,source_name\neggs-white,48,mercado\nwhite-rice-bulk,21,tianguis\n"
        res = market_ingest_service.import_prices_csv(self.conn, csv_text)
        self.assertEqual(res["inserted"], 2)

        prov = market_ingest_service.run_provider_adapter(self.conn, "sniim", dry_run=True)
        self.assertEqual(prov["status"], "dry_run")


if __name__ == "__main__":
    unittest.main()
