from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from database import init_db
from auth import router as auth_router
from routers.members import router as members_router
from routers.alerts import router as alerts_router
import os

app = FastAPI(
    title="Intruder Detection System API",
    description="Backend for AI Face Recognition Home Security System",
    version="1.0.0"
)

# Allow React frontend to connect
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve uploaded photos as static files
os.makedirs("photos", exist_ok=True)
os.makedirs("clips", exist_ok=True)
app.mount("/photos", StaticFiles(directory="photos"), name="photos")
app.mount("/clips", StaticFiles(directory="clips"), name="clips")

# Register all routers
app.include_router(auth_router)
app.include_router(members_router)
app.include_router(alerts_router)


@app.on_event("startup")
def startup():
    init_db()
    print("[SERVER] Intruder Detection API is running.")


@app.get("/")
def root():
    return {"message": "Intruder Detection System API", "status": "running"}
