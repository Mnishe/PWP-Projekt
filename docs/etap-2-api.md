# WeatherWise · Etap 2

## Działające endpointy API

Adres lokalny `http://127.0.0.1:8000` · [Swagger UI](http://127.0.0.1:8000/docs)

Wszystkie 14 operacji sprawdzono żądaniami HTTP do lokalnego Uvicorna z PostgreSQL 17.12 i działającym Open-Meteo. Potwierdzono poprawne kody odpowiedzi, odczyt danych po zapisie oraz usunięcie wpisów. Sprawdzono dostępność Swagger UI i schematu OpenAPI.

Sześć testów integracyjnych z rzeczywistym PostgreSQL i kontrolowanymi odpowiedziami Open-Meteo zakończyło się pomyślnie. Obejmowały m.in. konflikty 409, walidację 422, brak zasobu 404, token wygasły lub brak tokenu 401, dostęp do cudzego konta 403 i błąd dostawcy 502.

Ulubione i profile aktywności wymagają nagłówka `Authorization: Bearer <TOKEN>`. Pola user_id i location_id w przykładach odpowiadają identyfikatorom z rejestracji i wyszukiwania. W żądaniach z JSON ustaw `Content-Type: application/json`. GET i DELETE używają parametrów w adresie.

| Metoda | Endpoint | Przeznaczenie | Wynik testu HTTP |
|---|---|---|---|
| `GET` | `/health` | Sprawdza dostępność API i PostgreSQL. | OK · 200 |
| `POST` | `/api/v1/auth/register` | Tworzy konto użytkownika. | OK · 201 |
| `POST` | `/api/v1/auth/login` | Wydaje token Bearer ważny godzinę. | OK · 200 |
| `GET` | `/api/v1/locations/search` | Wyszukuje i zapisuje miejscowości z Open-Meteo. | OK · 200 |
| `POST` | `/api/v1/locations/favorites` | Dodaje miejscowość do ulubionych. | OK · 201 |
| `GET` | `/api/v1/locations/favorites` | Zwraca ulubione miejscowości użytkownika. | OK · 200 |
| `DELETE` | `/api/v1/locations/favorites/{location_id}` | Usuwa miejscowość z ulubionych. | OK · 200 |
| `GET` | `/api/v1/weather/current` | Pobiera i zapisuje aktualne dane pogodowe. | OK · 200 |
| `GET` | `/api/v1/weather/forecast` | Pobiera i zapisuje prognozę na 1–14 dni. | OK · 200 |
| `GET` | `/api/v1/weather/history` | Zwraca zapisane odczyty z wybranego okresu. | OK · 200 |
| `GET` | `/api/v1/weather/compare` | Porównuje pogodę dla maksymalnie 10 miejscowości. | OK · 200 |
| `POST` | `/api/v1/activities` | Zapisuje profil aktywności i jej progi pogodowe. | OK · 201 |
| `GET` | `/api/v1/activities` | Zwraca profile zalogowanego użytkownika. | OK · 200 |
| `DELETE` | `/api/v1/activities/{activity_id}` | Usuwa profil należący do użytkownika. | OK · 200 |

## System, konto i wyszukiwanie

W przykładzie wyszukiwania pokazano pierwszy element listy wyników.

### Status aplikacji

`GET /health`

Odpowiedź HTTP 200

```json
{"status": "ok", "service": "weatherwise-api", "database": "ok"}
```

### Rejestracja użytkownika

`POST /api/v1/auth/register`

Żądanie JSON

```json
{"email": "student-api-85d4e914@example.com", "password": "Przykladowe-haslo_2026"}
```

Odpowiedź HTTP 201

```json
{"id": 1, "email": "student-api-85d4e914@example.com"}
```

### Logowanie

`POST /api/v1/auth/login`

Żądanie JSON

```json
{"email": "student-api-85d4e914@example.com", "password": "Przykladowe-haslo_2026"}
```

Odpowiedź HTTP 200

```json
{
  "access_token": "<TOKEN>",
  "token_type": "bearer",
  "expires_in": 3600,
  "user_id": 1,
  "email": "student-api-85d4e914@example.com"
}
```

### Wyszukiwanie miejscowości

`GET /api/v1/locations/search?q=Lublin`

Odpowiedź HTTP 200

```json
[
  {
    "name": "Lublin",
    "country_code": "PL",
    "latitude": 51.25058,
    "longitude": 22.57009,
    "timezone": "Europe/Warsaw",
    "id": 6
  }
]
```

## Ulubione miejscowości

Po usunięciu ponowny GET zwrócił pustą listę. Powtórne dodanie istniejącego wpisu daje HTTP 409.

### Dodanie do ulubionych

`POST /api/v1/locations/favorites`

Żądanie JSON

```json
{"user_id": 1, "location_id": 6, "custom_label": "Dom"}
```

Odpowiedź HTTP 201

```json
{"location_id": 6, "name": "Lublin", "custom_label": "Dom"}
```

### Odczyt listy

`GET /api/v1/locations/favorites?user_id=1`

Odpowiedź HTTP 200

```json
{"user_id": 1, "favorites": [{"location_id": 6, "name": "Lublin", "custom_label": "Dom"}]}
```

### Usunięcie z ulubionych

`DELETE /api/v1/locations/favorites/6?user_id=1`

Odpowiedź HTTP 200

```json
{"location_id": 6, "user_id": 1, "deleted": true}
```

### Przykład błędu · brak tokenu

`GET /api/v1/locations/favorites?user_id=1`

Odpowiedź HTTP 401

```json
{"detail": "Nieprawidłowe dane logowania lub brak ważnego tokenu."}
```

## Aktualna pogoda i prognoza

Temperatura jest wyrażona w °C, opady w mm, wiatr w km/h i zachmurzenie w procentach. Prognoza pokazuje średnią temperaturę i zachmurzenie, sumę opadów i maksymalną prędkość wiatru.

### Aktualne warunki

`GET /api/v1/weather/current?location_id=6`

Odpowiedź HTTP 200

```json
{
  "temperature_c": 4.2,
  "precipitation_mm": 0.0,
  "wind_speed_kmh": 13.0,
  "cloud_cover_pct": 100,
  "recorded_at": "2026-12-23T22:45:00Z",
  "location_id": 6,
  "name": "Lublin"
}
```

### Prognoza jednodniowa

`GET /api/v1/weather/forecast?location_id=6&days=1`

Odpowiedź HTTP 200

```json
{
  "location_id": 6,
  "name": "Lublin",
  "days": 1,
  "forecast": [
    {
      "temperature_c": 4.7,
      "precipitation_mm": 15.1,
      "wind_speed_kmh": 13.3,
      "cloud_cover_pct": 100,
      "date": "2026-12-23"
    }
  ]
}
```

### Przykład błędu · prognoza spoza zakresu

`GET /api/v1/weather/forecast?location_id=6&days=15`

Odpowiedź HTTP 422

```json
{
  "detail": [
    {
      "loc": ["query", "days"],
      "msg": "Input should be less than or equal to 14",
      "type": "less_than_equal"
    }
  ]
}
```

## Historia i porównanie pogody

Obie daty filtra historii są włączne i interpretowane w UTC. W przykładzie historii pokazano jeden zapis.

### Historia zapisanego odczytu

`GET /api/v1/weather/history?location_id=6&date_from=2026-12-23&date_to=2026-12-23`

Odpowiedź HTTP 200

```json
{
  "location_id": 6,
  "date_from": "2026-12-23",
  "date_to": "2026-12-23",
  "records": [
    {
      "temperature_c": 4.2,
      "precipitation_mm": 0.0,
      "wind_speed_kmh": 13.0,
      "cloud_cover_pct": 100,
      "recorded_at": "2026-12-23T22:45:00Z"
    }
  ]
}
```

### Porównanie Lublina i Krakowa

`GET /api/v1/weather/compare?location_ids=6,14`

Odpowiedź HTTP 200

```json
{
  "items": [
    {
      "temperature_c": 4.2,
      "precipitation_mm": 0.0,
      "wind_speed_kmh": 13.0,
      "cloud_cover_pct": 100,
      "recorded_at": "2026-12-23T22:45:00Z",
      "location_id": 6,
      "name": "Lublin"
    },
    {
      "temperature_c": 3.2,
      "precipitation_mm": 0.0,
      "wind_speed_kmh": 6.8,
      "cloud_cover_pct": 98,
      "recorded_at": "2026-12-23T22:45:00Z",
      "location_id": 14,
      "name": "Kraków"
    }
  ]
}
```

### Przykład błędu · nieznana lokalizacja

`GET /api/v1/weather/current?location_id=2147483647`

Odpowiedź HTTP 404

```json
{"detail": "Nie znaleziono lokalizacji o ID 2147483647."}
```

## Profile aktywności

Testy potwierdziły HTTP 422 dla odwróconego zakresu temperatur i HTTP 404 przy próbie usunięcia cudzego profilu.

### Utworzenie profilu

`POST /api/v1/activities`

Żądanie JSON

```json
{
  "user_id": 1,
  "name": "Bieganie",
  "min_temp_c": 4,
  "max_temp_c": 22,
  "max_precipitation_mm": 0.5,
  "max_wind_speed_kmh": 20,
  "max_cloud_cover_pct": 90
}
```

Odpowiedź HTTP 201

```json
{
  "user_id": 1,
  "name": "Bieganie",
  "min_temp_c": 4.0,
  "max_temp_c": 22.0,
  "max_precipitation_mm": 0.5,
  "max_wind_speed_kmh": 20.0,
  "max_cloud_cover_pct": 90,
  "id": 1
}
```

### Lista profili

`GET /api/v1/activities?user_id=1`

Odpowiedź HTTP 200

```json
{
  "user_id": 1,
  "activities": [
    {
      "user_id": 1,
      "name": "Bieganie",
      "min_temp_c": 4.0,
      "max_temp_c": 22.0,
      "max_precipitation_mm": 0.5,
      "max_wind_speed_kmh": 20.0,
      "max_cloud_cover_pct": 90,
      "id": 1
    }
  ]
}
```

### Usunięcie profilu

`DELETE /api/v1/activities/1`

Odpowiedź HTTP 200

```json
{"activity_id": 1, "deleted": true}
```

Dane pogodowe i lokalizacje dostarcza [Open-Meteo](https://open-meteo.com/en/docs).
