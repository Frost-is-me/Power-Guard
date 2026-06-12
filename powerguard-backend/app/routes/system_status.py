from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app import crud, schemas
from app.database import get_db
from app.services.ai_service import ai_service
from app.services import mqtt_service, socket_service

router = APIRouter(prefix="/status", tags=["System Status"])


@router.get("/health", response_model=schemas.SystemHealthResponse)
async def get_system_health(db: AsyncSession = Depends(get_db)):
    """Current system health snapshot for the dashboard header."""
    latest = await crud.get_latest_telemetry(db)
    critical_count = await crud.count_logs_by_severity(
        db, schemas.Severity.CRITICAL, hours=24
    )
    warning_count = await crud.count_logs_by_severity(
        db, schemas.Severity.WARNING, hours=24
    )

    if critical_count > 0:
        status = "critical"
    elif warning_count > 0:
        status = "degraded"
    else:
        status = "healthy"

    return schemas.SystemHealthResponse(
        status=status,
        latest_telemetry=(
            schemas.TelemetryRead.model_validate(latest) if latest else None
        ),
        active_critical_count=critical_count,
        active_warning_count=warning_count,
        relay_states=dict(mqtt_service.relay_states),
    )


@router.get("/relay")
async def get_relay_states():
    """Return current in-memory relay channel states."""
    return {
        "channels": [
            {"channel": ch, "state": state}
            for ch, state in sorted(mqtt_service.relay_states.items())
        ],
        "mqtt_connected": mqtt_service.is_connected(),
    }


@router.post("/relay", response_model=schemas.RelayControlResponse)
async def control_relay(
    request: schemas.RelayControlRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Manually toggle the 4-channel relay module.

    Publishes to MQTT topic `powerguard/relay/command` and logs the action.
    """
    if not mqtt_service.is_connected():
        raise HTTPException(
            status_code=503,
            detail="MQTT broker not connected — relay command cannot be sent",
        )

    published = mqtt_service.publish_relay_command(request.channels)
    if not published:
        raise HTTPException(status_code=502, detail="Failed to publish relay command")

    channel_summary = ", ".join(
        f"CH{c.channel}={'ON' if c.state else 'OFF'}" for c in request.channels
    )
    description_ar = await ai_service.generate_arabic_diagnostic(
        schemas.EventType.MANUAL_RELAY,
        schemas.Severity.WARNING,
        {"channels": channel_summary},
    )

    await crud.create_system_log(
        db,
        schemas.SystemLogCreate(
            event_type=schemas.EventType.MANUAL_RELAY,
            severity=schemas.Severity.WARNING,
            description_ar=description_ar,
            relay_triggered=any(c.state for c in request.channels),
        ),
    )

    relay_payload = {"channels": dict(mqtt_service.relay_states)}
    await socket_service.emit_relay_state(relay_payload)

    return schemas.RelayControlResponse(
        success=True,
        message=f"Relay updated: {channel_summary}",
        channels=request.channels,
    )


@router.get("/logs", response_model=list[schemas.SystemLogRead])
async def get_incident_logs(
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
):
    """Recent system incidents (alias of analytics logs for status page)."""
    return await crud.get_recent_system_logs(db, limit=limit)
