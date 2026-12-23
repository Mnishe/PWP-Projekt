# # ---------------------------------------------------------------------------
# # Raporty
# # ---------------------------------------------------------------------------

from fastapi import APIRouter, HTTPException

from app.schemas.reports import ReportCreate, ReportSummary

router = APIRouter(prefix='/api/v1/reports', tags=['Reports'])

@router.post("", status_code=201)
def create_report(payload: ReportCreate):
    if payload.date_from > payload.date_to:
        raise HTTPException(status_code=422, detail="date_from nie moze byc pozniejsze niz date_to.")
    return {"message": "Wygenerowano raport pogodowy (stub).", "data": payload}


@router.get("/{report_id}")
def get_report(report_id: int):
    return {
        "report_id": report_id,
        "summary": {
            "avg_temp_c": 0.4,
            "total_precipitation_mm": 1.2,
            "avg_wind_speed_kmh": 13.5,
        },
        "note": "Przykladowy raport (stub).",
    }

