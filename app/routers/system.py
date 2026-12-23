from fastapi import APIRouter, HTTPException
from psycopg.errors import UndefinedTable

from app.database import Database


router = APIRouter(tags=["System"])


@router.get("/health")
def health_check(db: Database):
    try:
        db.execute("SELECT 1 FROM locations LIMIT 1")
    except UndefinedTable as error:
        raise HTTPException(status_code=503, detail="Schemat bazy danych nie został utworzony.") from error
    return {"status": "ok", "service": "weatherwise-api", "database": "ok"}
