import logging

import socketio

from app.config import settings

logger = logging.getLogger("powerguard.sockets")

sio = socketio.AsyncServer(
    async_mode="asgi",
    cors_allowed_origins=settings.socket_cors_origins_list,
    logger=False,
    engineio_logger=False,
)


@sio.event
async def connect(sid, environ, auth=None):
    logger.info("Client connected: %s", sid)
    await sio.emit(
        "connection_ack",
        {"status": "connected", "project": settings.PROJECT_NAME},
        to=sid,
    )


@sio.event
async def disconnect(sid):
    logger.info("Client disconnected: %s", sid)


async def emit_live_telemetry(data: dict) -> None:
    """Broadcast a new sensor reading to all connected React dashboards."""
    await sio.emit("live_telemetry", data)


async def emit_system_alert(data: dict) -> None:
    """Broadcast a new incident / AI diagnostic to dashboards."""
    await sio.emit("system_alert", data)


async def emit_relay_state(data: dict) -> None:
    """Broadcast relay channel state changes after manual or auto triggers."""
    await sio.emit("relay_state", data)
