import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path

import socketio
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.database import close_db, init_db
from app.routes.analytics import router as analytics_router
from app.routes.system_status import router as system_status_router
from app.routes.chat import router as chat_router
from app.services import mqtt_service
from app.services.socket_service import sio

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("powerguard.main")

FRONTEND_DIST = Path(__file__).resolve().parent.parent.parent / "powerguard-frontend" / "dist"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: DB tables + MQTT background loop. Shutdown: clean disconnect."""
    logger.info("Starting %s v%s", settings.PROJECT_NAME, settings.PROJECT_VERSION)
    logger.info(
        "Chat mode=%s | Gemini key configured=%s | Gemini model=%s",
        settings.POWERGUARD_MODE,
        bool(settings.GEMINI_API_KEY and settings.GEMINI_API_KEY != "your-api-key-here"),
        settings.GEMINI_MODEL,
    )

    await init_db()
    logger.info("Database initialized at %s", settings.data_dir)

    loop = asyncio.get_running_loop()
    mqtt_service.start_mqtt(loop)

    yield

    mqtt_service.stop_mqtt()
    await close_db()
    logger.info("Shutdown complete")


fastapi_app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.PROJECT_VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

fastapi_app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

fastapi_app.include_router(analytics_router, prefix="/api")
fastapi_app.include_router(system_status_router, prefix="/api")
fastapi_app.include_router(chat_router, prefix="/api")


@fastapi_app.get("/api-info")
async def api_info():
    return {
        "status": "running",
        "project": settings.PROJECT_NAME,
        "version": settings.PROJECT_VERSION,
        "mqtt_connected": mqtt_service.is_connected(),
        "docs": "/docs",
        "dashboard": "/" if FRONTEND_DIST.exists() else "Build frontend first",
    }


@fastapi_app.get("/health")
async def health_check():
    return {
        "status": "ok",
        "mqtt_connected": mqtt_service.is_connected(),
    }


if FRONTEND_DIST.exists():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.exists():
        fastapi_app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @fastapi_app.get("/")
    async def serve_dashboard():
        return FileResponse(FRONTEND_DIST / "index.html")

    @fastapi_app.get("/{path:path}")
    async def serve_spa(path: str):
        if path.startswith(("api/", "socket.io", "docs", "redoc", "openapi.json", "health")):
            raise HTTPException(status_code=404, detail="Not found")
        file_path = FRONTEND_DIST / path
        if file_path.is_file():
            return FileResponse(file_path)
        return FileResponse(FRONTEND_DIST / "index.html")
else:
    @fastapi_app.get("/")
    async def root():
        return {
            "status": "running",
            "project": settings.PROJECT_NAME,
            "message": "Frontend not built. Run: cd powerguard-frontend && npm install && npm run build",
            "api_docs": "/docs",
        }


app = socketio.ASGIApp(
    sio,
    other_asgi_app=fastapi_app,
    socketio_path="/socket.io",
)
