-- WeatherWise - podstawowy schemat bazy danych (PostgreSQL)
-- Tabele: users, locations, favorite_locations, weather_records,
--         activity_profiles, weather_reports

CREATE TABLE IF NOT EXISTS users (
    id              SERIAL PRIMARY KEY,
    email           VARCHAR(255) NOT NULL UNIQUE,
    password_hash   VARCHAR(255) NOT NULL,
    created_at      TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS locations (
    id              SERIAL PRIMARY KEY,
    name            VARCHAR(120) NOT NULL,
    country_code    CHAR(2) NOT NULL,
    latitude        DOUBLE PRECISION NOT NULL CHECK (latitude BETWEEN -90 AND 90),
    longitude       DOUBLE PRECISION NOT NULL CHECK (longitude BETWEEN -180 AND 180),
    timezone        VARCHAR(64) NOT NULL DEFAULT 'UTC',
    CONSTRAINT uq_location_coords UNIQUE (latitude, longitude)
);

-- Tabela laczaca uzytkownikow z ulubionymi lokalizacjami (relacja N:M)
CREATE TABLE IF NOT EXISTS favorite_locations (
    id              SERIAL PRIMARY KEY,
    user_id         INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    location_id     INTEGER NOT NULL REFERENCES locations(id) ON DELETE CASCADE,
    custom_label    VARCHAR(80),
    added_at        TIMESTAMP NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_user_location UNIQUE (user_id, location_id)
);

-- Historia pomiarow oraz zapisane prognozy pogody
CREATE TABLE IF NOT EXISTS weather_records (
    id                  BIGSERIAL PRIMARY KEY,
    location_id         INTEGER NOT NULL REFERENCES locations(id) ON DELETE CASCADE,
    recorded_at         TIMESTAMP NOT NULL,
    is_forecast         BOOLEAN NOT NULL DEFAULT FALSE,
    temperature_c       REAL NOT NULL,
    precipitation_mm    REAL NOT NULL DEFAULT 0 CHECK (precipitation_mm >= 0),
    wind_speed_kmh      REAL NOT NULL CHECK (wind_speed_kmh >= 0),
    cloud_cover_pct     SMALLINT NOT NULL CHECK (cloud_cover_pct BETWEEN 0 AND 100),
    fetched_at          TIMESTAMP NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_weather_record UNIQUE (location_id, recorded_at, is_forecast)
);

CREATE INDEX IF NOT EXISTS idx_weather_records_loc_time
    ON weather_records (location_id, recorded_at);

-- Preferowane warunki pogodowe zdefiniowane dla aktywnosci
CREATE TABLE IF NOT EXISTS activity_profiles (
    id                      SERIAL PRIMARY KEY,
    user_id                 INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name                    VARCHAR(80) NOT NULL,
    min_temp_c              REAL NOT NULL,
    max_temp_c              REAL NOT NULL,
    max_precipitation_mm    REAL NOT NULL DEFAULT 0 CHECK (max_precipitation_mm >= 0),
    max_wind_speed_kmh      REAL NOT NULL CHECK (max_wind_speed_kmh >= 0),
    max_cloud_cover_pct     SMALLINT CHECK (max_cloud_cover_pct BETWEEN 0 AND 100),
    CONSTRAINT chk_activity_temp CHECK (min_temp_c <= max_temp_c)
);

-- Wygenerowane zestawienia i raporty pogodowe
CREATE TABLE IF NOT EXISTS weather_reports (
    id              SERIAL PRIMARY KEY,
    user_id         INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    location_id     INTEGER NOT NULL REFERENCES locations(id) ON DELETE CASCADE,
    date_from       DATE NOT NULL,
    date_to         DATE NOT NULL,
    summary_json    JSONB NOT NULL,
    created_at      TIMESTAMP NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_report_dates CHECK (date_from <= date_to)
);

-- Sesje API. W bazie przechowywany jest skrót tokenu, a nie sam token.
CREATE TABLE IF NOT EXISTS auth_sessions (
    token_hash      CHAR(64) PRIMARY KEY,
    user_id         INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    expires_at      TIMESTAMPTZ NOT NULL
);
