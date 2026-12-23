# ---------------------------------------------------------------------------
# Aktywnosci
# ---------------------------------------------------------------------------

from fastapi import APIRouter, HTTPException, Query

from app.schemas.activities import ActivityProfileCreate

router = APIRouter(prefix='/api/v1/activities', tags=['Activities'])


@router.get("/activities")
def list_activities(user_id: int = Query(..., gt=0)):
    return {
        "user_id": user_id,
        "activities": [
            {
                "id": 1,
                "name": "Bieganie",
                "min_temp_c": 2.0,
                "max_temp_c": 22.0,
                "max_precipitation_mm": 0.5,
                "max_wind_speed_kmh": 20.0,
                "max_cloud_cover_pct": 90,
            }
        ],
    }


@router.post("/activities", status_code=201)
def create_activity(payload: ActivityProfileCreate):
    if payload.min_temp_c > payload.max_temp_c:
        raise HTTPException(status_code=422, detail="min_temp_c nie moze byc wieksze niz max_temp_c.")
    return {"message": "Utworzono profil aktywnosci (stub).", "data": payload}


@router.delete("/api/v1/activities/{activity_id}")
def delete_activity(activity_id: int):
    return {"message": "Usunieto profil aktywnosci (stub).", "activity_id": activity_id}

