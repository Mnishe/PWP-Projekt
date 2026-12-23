# # ---------------------------------------------------------------------------
# # Lokalizacje i ulubione
# # ---------------------------------------------------------------------------

from fastapi import APIRouter, Query
from app.database import Database
from app.schemas.locations import FavoriteCreate

router = APIRouter(prefix='/api/v1/locations', tags=['Locations'])

@router.get("/search")
def search_locations(db: Database, q: str = Query(..., min_length=2, max_length=120)):
    return db.execute(
        """
        SELECT id, name, country_code, latitude, longitude
        FROM locations
        WHERE strpos(lower(name), lower(%s)) > 0
        ORDER BY id
        """,
        (q,),
    ).fetchall()


@router.get("/favorites")
def get_favorites(user_id: int = Query(..., gt=0)):
    return {
        "user_id": user_id,
        "favorites": [
            {"location_id": 1, "name": "Lublin", "custom_label": "Dom"},
        ],
    }


@router.post("/favorites", status_code=201)
def add_favorite(payload: FavoriteCreate):
    return {"message": "Dodano lokalizacje do ulubionych (stub).", "data": payload}


@router.delete("/favorites/{location_id}")
def delete_favorite(location_id: int, user_id: int = Query(..., gt=0)):
    return {"message": "Usunieto lokalizacje z ulubionych (stub).", "location_id": location_id, "user_id": user_id}
