from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os

from database import init_db, get_db, SessionLocal
from seed_data import seed_database, add_more_questions
from routers import auth, grades, chat, exam, wrong_answers, reports, admin


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown events."""
    # Startup: create tables and seed data
    init_db()
    db = SessionLocal()
    try:
        seed_database(db)
        add_more_questions(db)
    finally:
        db.close()
    yield


app = FastAPI(title="AI 学习平台", lifespan=lifespan)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Health check endpoint
@app.get("/api/health")
async def health_check():
    return {"status": "ok", "message": "AI Learning Platform API"}

# Mount routers
app.include_router(auth.router)
app.include_router(grades.router)
app.include_router(chat.router)
app.include_router(exam.router)
app.include_router(wrong_answers.router)
app.include_router(reports.router)
app.include_router(admin.router)

# Static folder mount for uploads
os.makedirs("uploads", exist_ok=True)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

# Mount frontend static files (Vite build output)
frontend_dist = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "frontend", "dist")
index_path = os.path.join(frontend_dist, "index.html")

# Catch-all: serve static files or SPA index.html
if os.path.isdir(frontend_dist) and os.path.exists(index_path):
    @app.get("/{full_path:path}")
    async def serve_frontend(full_path: str):
        # Don't intercept API or uploads paths
        if full_path.startswith("api/") or full_path.startswith("uploads/"):
            from fastapi.responses import JSONResponse
            return JSONResponse({"detail": "Not Found"}, status_code=404)

        file_path = os.path.normpath(os.path.join(frontend_dist, full_path))
        # Security: ensure file is within frontend_dist
        if not file_path.startswith(os.path.normpath(frontend_dist)):
            return JSONResponse({"detail": "Forbidden"}, status_code=403)

        # Try to serve the exact file (JS, CSS, images, favicon, etc.)
        if os.path.isfile(file_path):
            return FileResponse(file_path)

        # For SPA routes: serve index.html (Vite handles routing client-side)
        return FileResponse(index_path)

    @app.get("/")
    async def serve_root():
        return FileResponse(index_path)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8080)
