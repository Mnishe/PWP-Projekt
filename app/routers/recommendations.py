## ---------------------------------------------------------------------------
## Rekomendacje
## ---------------------------------------------------------------------------

from fastapi import APIRouter, HTTPException, Query

router = APIRouter(prefix='/api/v1/recommendations', tags=['Recommendations'])


@router.get("")
def get_recommendations(location_id: int = Query(..., gt=0), activity_id: int = Query(..., gt=0)):
    return {
        "location_id": location_id,
        "activity_id": activity_id,
        "status": "akceptowalne",
        "reason": "Przykladowa rekomendacja (stub) - docelowo na podstawie prognozy i profilu z DB.",
    }
