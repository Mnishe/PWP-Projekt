# # ---------------------------------------------------------------------------
# # Data Science
# # ---------------------------------------------------------------------------



from fastapi import APIRouter, Query

router = APIRouter(prefix='/api/v1/analytics', tags=['Analytics (DS)'])


@router.get("/trends")
def get_trends(location_id: int = Query(..., gt=0), days: int = Query(30, ge=7, le=365)):
    return {
        "location_id": location_id,
        "days": days,
        "trend": "brak danych historycznych (stub)",
        "note": "Docelowo analiza trendow na podstawie tabeli weather_records.",
    }


@router.get("/predict")
def predict_parameter(
    location_id: int = Query(..., gt=0),
    param: str = Query("temperature_c"),
    days: int = Query(3, ge=1, le=7),
):
    return {
        "location_id": location_id,
        "parameter": param,
        "days": days,
        "experimental": True,
        "predictions": [],
        "note": "Eksperymentalna prognoza analityczna (stub pod model Data Science).",
    }