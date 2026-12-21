import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from app.api import routes_auth, routes_syllabus, routes_questions, routes_assembly, routes_release, routes_audit, routes_ocr, routes_faculty
from app.core.config import settings
from app.assembly.cp_sat_solver import cp_sat_engine
from app.db.data_store import db

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="PrashnaKavach: Secure, AI-assisted, just-in-time question paper generation"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API Routers
app.include_router(routes_auth.router, prefix="/api")
app.include_router(routes_syllabus.router, prefix="/api")
app.include_router(routes_questions.router, prefix="/api")
app.include_router(routes_assembly.router, prefix="/api")
app.include_router(routes_release.router, prefix="/api")
app.include_router(routes_audit.router, prefix="/api")
app.include_router(routes_ocr.router, prefix="/api")
app.include_router(routes_faculty.router, prefix="/api")

# Serve built frontend if exists
frontend_dist = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../frontend/dist"))
if os.path.exists(frontend_dist):
    app.mount("/assets", StaticFiles(directory=os.path.join(frontend_dist, "assets")), name="assets")

@app.on_event("startup")
def startup_event():
    # Leave papers empty on fresh startup so T-40 simulation / manual assembly runs cleanly.
    # Set AUTO_ASSEMBLE_ON_STARTUP=true to pre-generate Set A & Set B at boot.
    if os.getenv("AUTO_ASSEMBLE_ON_STARTUP", "false").lower() == "true":
        pool = db.get_questions(decrypt_for_display=True)
        set_a, set_b = cp_sat_engine.assemble_set_a_and_b(pool)
        if set_a:
            db.store_paper(set_a)
        if set_b:
            db.store_paper(set_b)

@app.get("/{full_path:path}")
def serve_frontend_spa(full_path: str):
    if full_path.startswith("api") or full_path.startswith("docs") or full_path.startswith("openapi.json"):
        return {"error": "Not Found"}
    index_file = os.path.join(frontend_dist, "index.html")
    if os.path.exists(index_file):
        return FileResponse(index_file)
    return {
        "project": "PrashnaKavach",
        "description": "Secure, AI-assisted, just-in-time question paper generation",
        "pilot": "Software Project Management (VTU 21CS51)",
        "docs": "/docs"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
