import os
import unittest
from datetime import datetime, timedelta
from unittest.mock import patch
from uuid import uuid4

import httpx
import psycopg
from fastapi.testclient import TestClient
from psycopg import sql
from psycopg.conninfo import make_conninfo

from app.database import connect, initialize_database
from app.main import app
from app.services.open_meteo import OpenMeteo, get_open_meteo


LUBLIN = {"name": "Lublin", "country_code": "PL", "latitude": 51.25,
          "longitude": 22.57, "timezone": "Europe/Warsaw"}
KRAKOW = {"name": "Kraków", "country_code": "PL", "latitude": 50.06,
          "longitude": 19.94, "timezone": "Europe/Warsaw"}
CURRENT = {"time": "2026-06-15T10:00", "temperature_2m": 14.5, "precipitation": 0.1,
           "wind_speed_10m": 9.0, "cloud_cover": 60}


def open_meteo_fixture(request: httpx.Request) -> httpx.Response:
    params = request.url.params
    if request.url.path == "/v1/search":
        if params["name"] == "awaria":
            return httpx.Response(503)
        results = [city for city in (LUBLIN, KRAKOW) if params["name"].lower() in city["name"].lower()]
        return httpx.Response(200, json={"results": results})

    if "current" in params:
        points = params["latitude"].split(",")
        result = [{"current": {**CURRENT, "temperature_2m": 14.5 + index}}
                  for index in range(len(points))]
        return httpx.Response(200, json=result[0] if len(points) == 1 else result)

    hours = int(params["forecast_days"]) * 24
    return httpx.Response(200, json={"hourly": {
        "time": [(datetime(2026, 6, 15) + timedelta(hours=index)).isoformat() for index in range(hours)],
        **{key: [value] * hours for key, value in CURRENT.items() if key != "time"},
    }})


class WeatherWiseApiTests(unittest.TestCase):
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

        client = cls.enterClassContext(httpx.Client(transport=httpx.MockTransport(open_meteo_fixture)))
        cls.enterClassContext(patch.dict(app.dependency_overrides, {get_open_meteo: lambda: OpenMeteo(client)}))
        cls.api = cls.enterClassContext(TestClient(app))

    def verify_json(self, response, status):
        self.assertEqual(response.status_code, status, response.text)
        self.assertEqual(response.headers["content-type"], "application/json")
        return response.json()

    def register_and_login(self):
        credentials = {"email": f"{uuid4().hex}@example.com", "password": "Testowe-haslo_2026"}
        root = "/api/v1/auth"
        user = self.verify_json(self.api.post(f"{root}/register", json=credentials), 201)
        token = self.verify_json(self.api.post(f"{root}/login", json=credentials), 200)
        self.assertEqual(token["user_id"], user["id"])
        headers = {"Authorization": f"Bearer {token['access_token']}"}
        return user, headers, credentials

    def search(self, name):
        results = self.verify_json(self.api.get("/api/v1/locations/search", params={"q": name}), 200)
        return results[0]

    def test_health_and_swagger(self):
        self.assertEqual(self.verify_json(self.api.get("/health"), 200)["database"], "ok")
        self.assertEqual(self.api.get("/docs").status_code, 200)
        spec = self.verify_json(self.api.get("/openapi.json"), 200)
        self.assertEqual(sum(map(len, spec["paths"].values())), 14)

    def test_auth_validation_and_storage(self):
        root = "/api/v1/auth"
        user, headers, credentials = self.register_and_login()
        self.assertEqual(set(user), {"id", "email"})
        self.verify_json(self.api.post(f"{root}/register", json=credentials), 409)
        self.verify_json(self.api.post(f"{root}/login", json={**credentials, "password": "bledne-haslo"}), 401)
        bad = self.api.post(f"{root}/register", json={"email": "błędny", "password": "tajne"})
        self.verify_json(bad, 422)
        self.assertNotIn("tajne", bad.text)
        with connect() as db:
            registered = db.execute("SELECT password_hash FROM users WHERE id = %s", (user["id"],)).fetchone()
            session = db.execute(
                "UPDATE auth_sessions SET expires_at = NOW() WHERE user_id = %s RETURNING token_hash",
                (user["id"],),
            ).fetchone()
        self.assertTrue(registered["password_hash"].startswith("$argon2"))
        self.assertNotIn(session["token_hash"], headers["Authorization"])
        self.verify_json(self.api.get(
            "/api/v1/locations/favorites", params={"user_id": user["id"]}, headers=headers
        ), 401)

    def test_favorites_require_ownership_and_persist(self):
        user, headers, _ = self.register_and_login()
        other, other_headers, _ = self.register_and_login()
        location = self.search("Lublin")
        root = "/api/v1/locations/favorites"
        params = {"user_id": user["id"]}
        body = {**params, "location_id": location["id"], "custom_label": "Dom"}
        self.verify_json(self.api.get(root, params=params), 401)
        self.verify_json(self.api.get(root, params=params, headers=other_headers), 403)
        self.verify_json(self.api.post(root, json=body, headers=other_headers), 403)
        self.verify_json(self.api.post(root, json={**body, "location_id": 2147483647}, headers=headers), 404)
        item = self.verify_json(self.api.post(root, json=body, headers=headers), 201)
        self.verify_json(self.api.post(root, json=body, headers=headers), 409)
        self.assertEqual(self.verify_json(self.api.get(root, params=params, headers=headers), 200)["favorites"], [item])
        self.assertEqual(self.verify_json(self.api.get(
            root, params={"user_id": other["id"]}, headers=other_headers
        ), 200)["favorites"], [])
        item_url = f"{root}/{location['id']}"
        self.verify_json(self.api.delete(item_url, params=params, headers=other_headers), 403)
        self.verify_json(self.api.delete(item_url, params=params, headers=headers), 200)
        self.verify_json(self.api.delete(item_url, params=params, headers=headers), 404)
        self.assertEqual(self.verify_json(self.api.get(root, params=params, headers=headers), 200)["favorites"], [])

    def test_activity_validation_and_delete(self):
        user, headers, _ = self.register_and_login()
        _, other_headers, _ = self.register_and_login()
        root = "/api/v1/activities"
        data = {"user_id": user["id"], "name": "Bieganie", "min_temp_c": 4,
                "max_temp_c": 22, "max_wind_speed_kmh": 20}
        for invalid in ({"min_temp_c": 25}, {"name": "  "}, {"max_cloud_cover_pct": 101}):
            self.verify_json(self.api.post(root, json={**data, **invalid}, headers=headers), 422)
        item = self.verify_json(self.api.post(root, json=data, headers=headers), 201)
        params = {"user_id": user["id"]}
        profiles = self.verify_json(self.api.get(root, params=params, headers=headers), 200)
        self.assertEqual(profiles["activities"], [item])
        item_url = f"{root}/{item['id']}"
        self.verify_json(self.api.delete(item_url, headers=other_headers), 404)
        self.verify_json(self.api.delete(item_url, headers=headers), 200)
        self.assertEqual(self.verify_json(self.api.get(root, params=params, headers=headers), 200)["activities"], [])

    def test_weather_read_write_and_compare(self):
        lublin = self.search("Lublin")
        self.assertEqual(lublin, self.search("Lublin"))
        krakow = self.search("Kraków")
        root = "/api/v1/weather"
        params = {"location_id": lublin["id"]}
        for _ in range(2):
            current = self.verify_json(self.api.get(f"{root}/current", params=params), 200)

        forecast = self.verify_json(self.api.get(f"{root}/forecast", params={**params, "days": 2}), 200)
        self.assertEqual(len(forecast["forecast"]), 2)
        self.assertEqual(forecast["forecast"][0]["precipitation_mm"], 2.4)
        same_day = {"date_from": "2026-06-15", "date_to": "2026-06-15"}
        history = self.verify_json(self.api.get(f"{root}/history", params={**params, **same_day}), 200)
        self.assertEqual(len(history["records"]), 1)
        self.assertEqual(history["records"][0]["recorded_at"], current["recorded_at"])
        outside_range = self.verify_json(self.api.get(
            f"{root}/history", params={**params, "date_from": "2026-06-16"}
        ), 200)
        self.assertEqual(outside_range["records"], [])
        with connect() as db:
            stored = db.execute(
                "SELECT COUNT(*) AS count FROM weather_records WHERE location_id = %s AND is_forecast",
                (lublin["id"],),
            ).fetchone()
        self.assertEqual(stored["count"], 2)
        ids = f"{krakow['id']},{lublin['id']}"
        comparison = self.verify_json(self.api.get(f"{root}/compare", params={"location_ids": ids}), 200)
        self.assertEqual([item["location_id"] for item in comparison["items"]], [krakow["id"], lublin["id"]])

    def test_weather_rejects_bad_requests_and_handles_provider_failure(self):
        url = "/api/v1/locations/search"
        self.assertEqual(self.verify_json(self.api.get(url, params={"q": "zzzz"}), 200), [])
        self.verify_json(self.api.get(url, params={"q": "  "}), 422)
        self.verify_json(self.api.get(url, params={"q": "awaria"}), 502)
        root = "/api/v1/weather"
        missing = {"location_id": 2147483647}
        self.verify_json(self.api.get(f"{root}/current", params=missing), 404)
        self.verify_json(self.api.get(f"{root}/forecast", params={**missing, "days": 15}), 422)
        self.verify_json(self.api.get(f"{root}/history", params={
            **missing, "date_from": "2026-06-16", "date_to": "2026-06-15",
        }), 422)
        self.verify_json(self.api.get(f"{root}/compare", params={"location_ids": "1,"}), 422)
        self.verify_json(self.api.get(f"{root}/compare", params={"location_ids": "1,1"}), 422)


if __name__ == "__main__":
    unittest.main()
