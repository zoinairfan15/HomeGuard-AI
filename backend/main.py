
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from database import init_db
from auth import router as auth_router
from routers.members import router as members_router
from routers.alerts import router as alerts_router


BASE_DIR = Path(__file__).resolve().parent
PHOTOS_DIR = BASE_DIR / "photos"
CLIPS_DIR = BASE_DIR / "clips"

PHOTOS_DIR.mkdir(parents=True, exist_ok=True)
CLIPS_DIR.mkdir(parents=True, exist_ok=True)


app = FastAPI(
    title="Intruder Detection System API",
    description="Backend for AI Face Recognition Home Security System",
    version="1.0.0"
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        "https://home-guard-ai.vercel.app"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.mount(
    "/photos",
    StaticFiles(directory=str(PHOTOS_DIR)),
    name="photos"
)

app.mount(
    "/clips",
    StaticFiles(directory=str(CLIPS_DIR)),
    name="clips"
)


app.include_router(auth_router)
app.include_router(members_router)
app.include_router(alerts_router)


@app.on_event("startup")
def startup():
    init_db()
    print("[SERVER] Intruder Detection API is running.")


@app.get("/")
def root():
    return {
        "message": "Intruder Detection System API",
        "status": "running"
    }