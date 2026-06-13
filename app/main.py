import os
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager

from app.db.database import engine, Base
from app.db.config import get_settings
from app.modules.auth.handlers import router as auth_router
from app.modules.prediction.handlers import router as prediction_router
from app.modules.history.handlers import router as history_router
from app.modules.statistics.handlers import router as statistics_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve player portrait photos (drop files into this folder as <slug>.jpg)
_photos_dir = os.path.join(
    os.path.dirname(__file__), "modules", "prediction", "data", "photos"
)
os.makedirs(_photos_dir, exist_ok=True)
app.mount("/static/players", StaticFiles(directory=_photos_dir), name="player-photos")


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )


app.include_router(auth_router)
app.include_router(prediction_router)
app.include_router(history_router)
app.include_router(statistics_router)


@app.get("/", tags=["Root"])
async def root():
    return {
        "message": "Tennis Match Predictor API",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.get("/health", tags=["Health"])
async def health_check():
    return {"status": "healthy"}
