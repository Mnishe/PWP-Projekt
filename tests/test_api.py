import os
import unittest
from unittest.mock import patch
from uuid import uuid4

import psycopg
from fastapi.testclient import TestClient
from psycopg import sql
from psycopg.conninfo import make_conninfo

from app.database import connect, initialize_database
from app.main import app


class WeatherHistoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        test_database = os.getenv("TEST_DATABASE_URL")
        if not test_database:
            raise unittest.SkipTest("Ustaw TEST_DATABASE_URL, aby wykonać testy PostgreSQL.")

        schema = sql.Identifier("weatherwise_test_" + uuid4().hex)
        admin = psycopg.connect(test_database, autocommit=True)
        cls.addClassCleanup(admin.close)
        admin.execute(sql.SQL("CREATE SCHEMA {}").format(schema))
        cls.addClassCleanup(admin.execute, sql.SQL("DROP SCHEMA {} CASCADE").format(schema))

        conninfo = make_conninfo(test_database, options=f"-c search_path={schema.as_string()}")
        cls.enterClassContext(patch.dict(os.environ, {"DATABASE_URL": conninfo}))
        initialize_database()
        initialize_database()
        cls.api = cls.enterClassContext(TestClient(app))

    def verify_json(self, response, status):
        self.assertEqual(response.status_code, status, response.text)
        self.assertEqual(response.headers["content-type"], "application/json")
        return response.json()

    def location_id(self, name="Lublin"):
        matches = self.verify_json(
            self.api.get("/api/v1/locations/search", params={"q": name}), 200
        )
        self.assertEqual(len(matches), 1)
        return matches[0]["id"]

    def test_postgres_health_and_swagger(self):
        health = self.verify_json(self.api.get("/health"), 200)
        self.assertEqual(health["database"], "ok")
        swagger = self.api.get("/docs")
        self.assertEqual(swagger.status_code, 200)
        self.assertIn("Swagger UI", swagger.text)
        spec = self.verify_json(self.api.get("/openapi.json"), 200)
        self.assertIn("/api/v1/weather/history", spec["paths"])

    def test_search_reads_catalog_and_preserves_ids_on_reinitialization(self):
        first_id = self.location_id("lublin")
        initialize_database()
        self.assertEqual(self.location_id(), first_id)
        with connect() as db:
            db.execute(
                "INSERT INTO locations (name, country_code, latitude, longitude) VALUES (%s, %s, %s, %s)",
                ("Testowa Miejscowość", "PL", 49.12345, 20.56789),
            )
        self.assertGreater(self.location_id("Testowa"), 0)

    def test_current_sample_is_saved_and_read_through_history(self):
        location_id = self.location_id()
        params = {"location_id": location_id}
        current = self.verify_json(self.api.get("/api/v1/weather/current", params=params), 200)
        self.assertEqual(current["source"], "sample")
        current_date = current["recorded_at"][:10]
        interval = {"date_from": current_date, "date_to": current_date}
        history = self.verify_json(
            self.api.get("/api/v1/weather/history", params={**params, **interval}), 200
        )
        recorded = next(item for item in history["records"] if item["recorded_at"] == current["recorded_at"])
        self.assertEqual(recorded["source"], "sample")
        self.assertEqual(recorded["temperature_c"], current["temperature_c"])

    def test_history_includes_entire_day_but_excludes_forecasts(self):
        location_id = self.location_id("Krakow")
        with connect() as db:
            with db.cursor() as cursor:
                cursor.executemany(
                    """
                    INSERT INTO weather_records (
                        location_id, recorded_at, is_forecast, temperature_c,
                        precipitation_mm, wind_speed_kmh, cloud_cover_pct
                    ) VALUES (%s, %s, %s, 8, 0, 5, 20)
                    """,
                    [
                        (location_id, "2026-06-15T00:00:00", False),
                        (location_id, "2026-06-15T23:59:59", False),
                        (location_id, "2026-06-15T12:00:00", True),
                        (location_id, "2026-06-16T00:00:00", False),
                    ],
                )
        params = {"location_id": location_id, "date_from": "2026-06-15", "date_to": "2026-06-15"}
        result = self.verify_json(self.api.get("/api/v1/weather/history", params=params), 200)
        self.assertEqual(
            [record["recorded_at"] for record in result["records"]],
            ["2026-06-15T00:00:00+00:00", "2026-06-15T23:59:59+00:00"],
        )
        self.assertTrue(all(record["source"] is None for record in result["records"]))

    def test_history_validation(self):
        url = "/api/v1/weather/history"
        self.verify_json(self.api.get(url, params={"location_id": 0}), 422)
        self.verify_json(self.api.get(url, params={"location_id": 2_147_483_647}), 404)
        self.verify_json(self.api.get(url, params={
            "location_id": self.location_id(), "date_from": "2026-06-16", "date_to": "2026-06-15",
        }), 422)

    def test_example_forecasts_and_comparisons_use_catalog_ids(self):
        first_id = self.location_id("Lublin")
        second_id = self.location_id("Krakow")
        forecast = self.verify_json(
            self.api.get("/api/v1/weather/forecast", params={"location_id": first_id, "days": 2}), 200
        )
        self.assertEqual(len(forecast["forecast"]), 2)
        comparison = self.verify_json(
            self.api.get("/api/v1/weather/compare", params={"location_ids": f"{second_id},{first_id}"}), 200
        )
        self.assertEqual([item["location_id"] for item in comparison["items"]], [second_id, first_id])


if __name__ == "__main__":
    unittest.main()
