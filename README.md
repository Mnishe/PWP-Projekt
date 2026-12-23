# WeatherWise

Aplikacja do przeglądania i analizy danych pogodowych oraz planowania aktywności na podstawie prognoz.

## Etap 2 — uruchomienie backendu

Wymagania: Python 3.11+ i PostgreSQL. Poniższe polecenia uruchamiają bazę PostgreSQL 17
w Docker Compose. Można też wskazać własną pustą bazę przez `DATABASE_URL`.
Wyszukiwanie i prognozy wymagają dostępu backendu do Open-Meteo.

### Windows (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:POSTGRES_PASSWORD = "lokalne-haslo-weatherwise"
docker compose up -d --wait db
$env:DATABASE_URL = "postgresql://weatherwise:${env:POSTGRES_PASSWORD}@127.0.0.1:5432/weatherwise"
.\.venv\Scripts\python.exe -m app.database
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

### Linux i macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export POSTGRES_PASSWORD='lokalne-haslo-weatherwise'
docker compose up -d --wait db
export DATABASE_URL="postgresql://weatherwise:${POSTGRES_PASSWORD}@127.0.0.1:5432/weatherwise"
python -m app.database
python -m uvicorn app.main:app --reload
```

Hasło w poleceniach jest przykładem do lokalnego środowiska. W adresie połączenia
zakoduj znaki specjalne hasła zgodnie z regułami URL. Polecenie `python -m app.database`
tworzy brakujące tabele i można je powtórzyć na tej samej bazie.

Otwórz [Swagger UI](http://127.0.0.1:8000/docs). Zarejestruj konto i zaloguj się,
a następnie w polu **Authorize** podaj samą wartość `access_token`. W operacjach
na ulubionych i aktywnościach użyj swojego `user_id`. Identyfikator miejscowości
otrzymasz z `GET /api/v1/locations/search?q=Lublin`.

Porównanie pogody obsługuje maksymalnie 10 różnych lokalizacji. Historia obejmuje
bieżące odczyty zapisane przez `current` lub `compare` i pozwala filtrować po
datach UTC. Dzienna prognoza zawiera średnią temperaturę i zachmurzenie, sumę
opadów oraz największą godzinową prędkość wiatru. API korzysta z danych
[Open-Meteo Weather Forecast](https://open-meteo.com/en/docs) i
[Open-Meteo Geocoding](https://open-meteo.com/en/docs/geocoding-api).

### Testy integracyjne

Testy używają PostgreSQL i kontrolowanych odpowiedzi dostawcy pogody. Tworzą
tymczasowy schemat w bazie wskazanej przez `TEST_DATABASE_URL`, dlatego uruchamiaj
je na bazie deweloperskiej, na której użytkownik może tworzyć schematy.

```powershell
$env:TEST_DATABASE_URL = $env:DATABASE_URL
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

W Bashu ustaw `export TEST_DATABASE_URL="$DATABASE_URL"` i uruchom
`python -m unittest discover -s tests -v`.

[Lista działających endpointów, przykłady JSON i wyniki testów](docs/etap-2-api.md)

## Etap 1 — projekt aplikacji

## Struktura projektu
```text
app/
├── __init__.py
└── main.py          # szkielet FastAPI z listą podstawowych endpointów
db/
└── schema.sql       # schemat bazy danych PostgreSQL
.gitignore
requirements.txt
README.md            # opis projektu, podział prac, API, Git
```

## 1. Opis projektu

### Cel
**WeatherWise** pozwala wyszukiwać lokalizacje, pobierać bieżącą pogodę i prognozy z zewnętrznego API (planowane: **Open-Meteo**), zapisywać historię pomiarów oraz planować aktywności w oparciu o preferowane warunki użytkownika.

### Użytkownicy i ich potrzeby
| Grupa użytkowników | Potrzeby |
|---|---|
| Osoby aktywne fizycznie | Sprawdzenie temperatury, opadów i wiatru oraz rekomendacji, kiedy warto wyjść na trening. |
| Turyści i planujący wyjazdy | Zapisywanie ulubionych miast, prognoza na kolejne dni, porównywanie kilku lokalizacji. |
| Użytkownicy analizujący pogodę | Historia pomiarów, wykresy zmian parametrów, zestawienia i raporty. |

### Funkcjonalności
**Podstawowe (MVP):**
- wyszukiwanie miejscowości i lokalizacji,
- pobieranie aktualnych danych pogodowych z zewnętrznego API,
- prognoza pogody na kolejne dni,
- wyświetlanie podstawowych parametrów: temperatura, opady, wiatr, zachmurzenie,
- dodawanie lokalizacji do listy ulubionych,
- porównywanie warunków w kilku wybranych lokalizacjach.

**Rozszerzone:**
- zapisywanie historii pobranych danych pogodowych,
- wykresy zmian temperatury, opadów i prędkości wiatru,
- definiowanie preferowanych warunków pogodowych dla aktywności,
- generowanie rekomendacji aktywności na podstawie prognozy,
- tworzenie zestawień i raportów pogodowych dla wybranych lokalizacji.

**Element Data Science:**
- analiza historycznych danych pogodowych i identyfikowanie trendów,
- klasyfikacja warunków pogodowych pod kątem wybranych aktywności,
- eksperymentalne prognozowanie wybranego parametru na podstawie historii.

### Framework backendowy
- **Backend:** FastAPI (Python) — prosty start, automatyczna dokumentacja Swagger UI (`/docs`), dobra integracja z bibliotekami Data Science.
- **Baza danych:** PostgreSQL (`db/schema.sql`).
- **Zewnętrzne API pogodowe (docelowo):** Open-Meteo (darmowe, bez klucza API).

## 2. Podział obowiązków w zespole (3 osoby)
| Osoba | Obszar odpowiedzialności |
|---|---|
| **Kamil Ławyszko — Backend i API** | Konfiguracja FastAPI, endpointy REST (`/locations`, `/weather`, `/activities`, `/recommendations`), integracja z Open-Meteo, obsługa repozytorium Git. |
| **Mykola Riadynskyi — Baza danych i prezentacja** | Schemat bazy danych (`db/schema.sql`), zapisywanie historii pomiarów, raporty, testy endpointów w Swaggerze / prosty frontend i wykresy. |
| **Kamil Nagórski — Data Science i dokumentacja** | Analiza danych historycznych i trendów, klasyfikacja warunków pod aktywności, eksperymentalna prognoza wybranego parametru, dokumentacja projektu. |

## 3. Schemat bazy danych (`db/schema.sql`)
- `users` — konta użytkowników (`id`, `email`, `password_hash`, `created_at`).
- `locations` — miejscowości (`id`, `name`, `country_code`, `latitude`, `longitude`, `timezone`).
- `favorite_locations` — tabela łącząca `users` i `locations` (relacja N:M) + `custom_label`.
- `weather_records` — historia pomiarów i prognoz (`is_forecast`, temperatura, opady, wiatr, zachmurzenie).
- `activity_profiles` — preferowane zakresy warunków użytkownika dla danej aktywności.
- `weather_reports` — zapisane raporty pogodowe dla zakresu dat (`summary_json`).

**Relacje:**
- `users` 1:N `favorite_locations` N:1 `locations`
- `locations` 1:N `weather_records`
- `users` 1:N `activity_profiles`
- `users` 1:N `weather_reports` oraz `locations` 1:N `weather_reports`

## 4. Lista endpointów API (`/api/v1`)
| Metoda | Endpoint | Opis |
|---|---|---|
| `GET` | `/health` | Status działania aplikacji |
| `POST` | `/api/v1/auth/register` | Rejestracja użytkownika |
| `POST` | `/api/v1/auth/login` | Logowanie użytkownika |
| `GET` | `/api/v1/locations/search?q=...` | Wyszukiwanie miejscowości |
| `GET` | `/api/v1/locations/favorites?user_id=...` | Lista ulubionych lokalizacji |
| `POST` | `/api/v1/locations/favorites` | Dodanie lokalizacji do ulubionych |
| `DELETE` | `/api/v1/locations/favorites/{location_id}?user_id=...` | Usunięcie z ulubionych |
| `GET` | `/api/v1/weather/current?location_id=...` | Aktualna pogoda |
| `GET` | `/api/v1/weather/forecast?location_id=...&days=7` | Prognoza na kolejne dni |
| `GET` | `/api/v1/weather/history?location_id=...` | Historia pogodowa |
| `GET` | `/api/v1/weather/compare?location_ids=1,2,3` | Porównanie kilku lokalizacji |
| `GET` | `/api/v1/activities?user_id=...` | Lista profili aktywności |
| `POST` | `/api/v1/activities` | Nowy profil aktywności |
| `DELETE` | `/api/v1/activities/{activity_id}` | Usunięcie profilu |
| `GET` | `/api/v1/recommendations?location_id=...&activity_id=...` | Rekomendacje dla aktywności |
| `POST` | `/api/v1/reports` | Utworzenie raportu |
| `GET` | `/api/v1/reports/{report_id}` | Pobranie raportu |
| `GET` | `/api/v1/analytics/trends?location_id=...` | Analiza trendów (DS) |
| `GET` | `/api/v1/analytics/predict?location_id=...` | Eksperymentalna prognoza (DS) |

