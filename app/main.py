from fastapi import FastAPI
from pydantic import BaseModel, Field
from app.routers import activities, analytics, auth, locations, reports, system, weather, recommendations


app = FastAPI(
    title="WeatherWise API",
    description="Podstawowy szkielet API do analizy pogody i planowania aktywnosci (Etap 1).",
    version="0.1.0",
)

for router in (
    system.router,
    auth.router,
    locations.router,
    weather.router,
    activities.router,
    reports.router,
    analytics.router,
    recommendations.router
):
    app.include_router(router)