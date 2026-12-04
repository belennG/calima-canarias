import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from calima_api.monitoring import init_sentry
from calima_api.routers import episode_measurements, episodes, stations, verification

# Before the app exists, so the SDK instruments FastAPI from the first request.
init_sentry()

app = FastAPI(
    title="Calima API",
    description="Backend for Calima Canarias App",
    version="1.0.0"
)

# CORS_ORIGINS is comma-separated so the deployed frontend's origin can be added via
# .env without touching code - the Angular dev server stays the default for local work.
cors_origins = os.environ.get("CORS_ORIGINS", "http://localhost:4200").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_methods=["GET"],
)

app.include_router(stations.router, prefix="/api/v1")
app.include_router(episodes.router, prefix="/api/v1")
app.include_router(episode_measurements.router, prefix="/api/v1")
app.include_router(verification.router, prefix="/api/v1")

@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "message": "API works"
    }