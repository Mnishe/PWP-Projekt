from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query

from app.database import Database
from app.schemas.common import MAX_ID
from app.schemas.locations import Favorite, FavoriteCreate, Favorites, Location
from app.security import CurrentUserId, require_owner
from app.services.open_meteo import WeatherProvider


router = APIRouter(prefix="/api/v1/locations", tags=["Locations"])


@router.get("/search", response_model=list[Location])
def search_locations(q: Annotated[str, Query(min_length=2, max_length=120)], db: Database,
                     provider: WeatherProvider):
    query = q.strip()
    if len(query) < 2:
        raise HTTPException(status_code=422, detail="Podaj co najmniej dwa znaki nazwy.")
    locations = provider.search(query)
    # Stała kolejność zapisów ogranicza konflikt blokad przy równoległych wyszukiwaniach.
    by_coordinates = {}
    for location in sorted(locations, key=lambda item: (item.latitude, item.longitude)):
        key = (location.latitude, location.longitude)
        if key in by_coordinates:
            continue
        by_coordinates[key] = db.execute(
            """
            INSERT INTO locations (name, country_code, latitude, longitude, timezone)
            VALUES (%(name)s, %(country_code)s, %(latitude)s, %(longitude)s, %(timezone)s)
            ON CONFLICT (latitude, longitude) DO UPDATE SET
                name = EXCLUDED.name, country_code = EXCLUDED.country_code,
                timezone = EXCLUDED.timezone
            RETURNING id, name, country_code, latitude, longitude, timezone
            """,
            location.model_dump(),
        ).fetchone()
    keys = dict.fromkeys((item.latitude, item.longitude) for item in locations)
    return [by_coordinates[key] for key in keys]


@router.get("/favorites", response_model=Favorites)
def get_favorites(db: Database, owner_id: CurrentUserId,
                  user_id: Annotated[int, Query(gt=0, le=MAX_ID)]):
    require_owner(user_id, owner_id)
    favorites = db.execute(
        """
        SELECT f.location_id, l.name, f.custom_label
        FROM favorite_locations AS f JOIN locations AS l ON l.id = f.location_id
        WHERE f.user_id = %s ORDER BY f.id
        """,
        (owner_id,),
    ).fetchall()
    return {"user_id": owner_id, "favorites": favorites}


@router.post("/favorites", status_code=201, response_model=Favorite)
def add_favorite(payload: FavoriteCreate, db: Database, owner_id: CurrentUserId):
    require_owner(payload.user_id, owner_id)
    location = db.execute(
        "SELECT name FROM locations WHERE id = %s", (payload.location_id,)
    ).fetchone()
    if location is None:
        raise HTTPException(status_code=404, detail="Nie znaleziono lokalizacji.")
    favorite = db.execute(
        """
        INSERT INTO favorite_locations (user_id, location_id, custom_label)
        VALUES (%s, %s, %s) ON CONFLICT (user_id, location_id) DO NOTHING
        RETURNING location_id, custom_label
        """,
        (owner_id, payload.location_id, payload.custom_label),
    ).fetchone()
    if favorite is None:
        raise HTTPException(status_code=409, detail="Lokalizacja jest już w ulubionych.")
    return {**favorite, "name": location["name"]}


@router.delete("/favorites/{location_id}")
def delete_favorite(
    location_id: Annotated[int, Path(gt=0, le=MAX_ID)],
    db: Database,
    owner_id: CurrentUserId,
    user_id: Annotated[int, Query(gt=0, le=MAX_ID)],
):
    require_owner(user_id, owner_id)
    deleted = db.execute(
        "DELETE FROM favorite_locations WHERE user_id = %s AND location_id = %s",
        (owner_id, location_id),
    )
    if deleted.rowcount == 0:
        raise HTTPException(status_code=404, detail="Lokalizacja nie jest w ulubionych.")
    return {"location_id": location_id, "user_id": owner_id, "deleted": True}
