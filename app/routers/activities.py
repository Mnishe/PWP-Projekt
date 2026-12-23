from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query

from app.database import Database
from app.schemas.activities import Activities, ActivityProfile, ActivityProfileCreate
from app.schemas.common import MAX_ID
from app.security import CurrentUserId, require_owner


router = APIRouter(prefix="/api/v1/activities", tags=["Activities"])


@router.get("", response_model=Activities)
def list_activities(db: Database, owner_id: CurrentUserId,
                    user_id: Annotated[int, Query(gt=0, le=MAX_ID)]):
    require_owner(user_id, owner_id)
    profiles = db.execute(
        "SELECT * FROM activity_profiles WHERE user_id = %s ORDER BY id", (owner_id,)
    ).fetchall()
    return {"user_id": owner_id, "activities": profiles}


@router.post("", status_code=201, response_model=ActivityProfile)
def create_activity(payload: ActivityProfileCreate, db: Database, owner_id: CurrentUserId):
    require_owner(payload.user_id, owner_id)
    return db.execute(
        """
        INSERT INTO activity_profiles (
            user_id, name, min_temp_c, max_temp_c,
            max_precipitation_mm, max_wind_speed_kmh, max_cloud_cover_pct
        ) VALUES (
            %(user_id)s, %(name)s, %(min_temp_c)s, %(max_temp_c)s,
            %(max_precipitation_mm)s, %(max_wind_speed_kmh)s, %(max_cloud_cover_pct)s
        ) RETURNING *
        """,
        payload.model_dump(),
    ).fetchone()


@router.delete("/{activity_id}")
def delete_activity(activity_id: Annotated[int, Path(gt=0, le=MAX_ID)], db: Database,
                    owner_id: CurrentUserId):
    deleted = db.execute(
        "DELETE FROM activity_profiles WHERE id = %s AND user_id = %s",
        (activity_id, owner_id),
    )
    if deleted.rowcount == 0:
        raise HTTPException(status_code=404, detail="Nie znaleziono profilu aktywności.")
    return {"activity_id": activity_id, "deleted": True}
