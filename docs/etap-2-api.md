# WeatherWise — PostgreSQL, historia pogody i testy API

Testy integracyjne uruchamiają FastAPI z prawdziwym PostgreSQL. Inicjalizacja dodaje trzy przykładowe lokalizacje. Dane pogodowe z demonstracyjnego API mają pole `source` z wartością `sample`. Starsze zapisy bez informacji o źródle mają w tym polu wartość `null`.

## Sprawdzone operacje

| Metoda | Adres | Przeznaczenie | Wynik testu |
|---|---|---|---|
| GET | `/health` | Sprawdzenie połączenia z bazą. | 200 |
| GET | `/api/v1/locations/search?q=Lublin` | Odczyt identyfikatora lokalizacji z katalogu PostgreSQL. | 200 |
| GET | `/api/v1/weather/current?location_id=1` | Zwrócenie i zapis przykładowego odczytu. | 200 |
| GET | `/api/v1/weather/history?location_id=1` | Odczyt zapisanych odczytów, z opcjonalnym filtrem dat UTC. | 200, 404, 422 |
| GET | `/api/v1/weather/forecast?location_id=1&days=2` | Sprawdzenie zgodności przykładowej prognozy z identyfikatorami bazy. | 200 |
| GET | `/api/v1/weather/compare?location_ids=1,2` | Sprawdzenie zgodności porównania z identyfikatorami bazy. | 200 |

Zweryfikowano również dostępność Swagger UI pod `/docs` i obecność historii w `/openapi.json`.

## Przykład zapisu i odczytu

W Swagger UI otwórz `GET /api/v1/locations/search`, wpisz `Lublin` i odczytaj `id`. Użyj tego identyfikatora w `GET /api/v1/weather/current`, a potem w `GET /api/v1/weather/history`. Te żądania GET przekazują dane w adresie.

Przykładowa odpowiedź `GET /api/v1/weather/history?location_id=1&date_from=2026-12-24&date_to=2026-12-24` (HTTP 200)

```json
{
  "location_id": 1,
  "date_from": "2026-12-24",
  "date_to": "2026-12-24",
  "records": [
    {
      "recorded_at": "2026-12-24T11:15:00+00:00",
      "temperature_c": -1.5,
      "precipitation_mm": 0.0,
      "wind_speed_kmh": 14.0,
      "cloud_cover_pct": 70,
      "source": "sample"
    }
  ]
}
```

Obie daty filtra są włączne. Zapisane prognozy są pomijane w historii odczytów. Nieistniejąca lokalizacja zwraca HTTP 404. Odwrócony zakres dat zwraca HTTP 422.

## Uruchomienie testów

Skonfiguruj PostgreSQL zgodnie z [README](../README.md) i wskaż bazę deweloperską w `TEST_DATABASE_URL`. Testy tworzą i usuwają własny schemat.

```powershell
$env:TEST_DATABASE_URL = $env:DATABASE_URL
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```
