from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from psycopg import OperationalError

from app.routers import activities, auth, locations, system, weather


app = FastAPI(
    title="WeatherWise API",
    description="Pogoda, ulubione miejscowości i profile aktywności (Etap 2).",
    version="0.2.0",
)

for router in (system.router, auth.router, locations.router, weather.router, activities.router):
    app.include_router(router)


@app.exception_handler(RequestValidationError)
async def validation_error(_request: Request, error: RequestValidationError):
    details = [
        {"loc": item["loc"], "msg": item["msg"], "type": item["type"]}
        for item in error.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": details})


@app.exception_handler(OperationalError)
async def database_error(_request: Request, _error: OperationalError):
    return JSONResponse(status_code=503, content={"detail": "Baza danych jest niedostępna."})
