from datetime import UTC, datetime, timedelta
from fastapi import APIRouter, HTTPException, Query

from app.services.sample_data import SAMPLE_LOCATIONS, SAMPLE_WEATHER

router = APIRouter(prefix='/api/v1/weather', tags=['Weather'])

@router.get('/current')
def get_current_weather(location_id: int = Query(..., gt=0)):
    loc = SAMPLE_LOCATIONS.get(location_id)
    if loc is None:
        raise HTTPException(status_code=404, detail='Nie znaleziono lokacji.')
    return {
        'location_id': location_id,
        'name': loc['name'],
        'recorded_at': datetime.now(UTC).isoformat(),
        **SAMPLE_WEATHER[location_id]
    }