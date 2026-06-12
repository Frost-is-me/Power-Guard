from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app import crud, schemas
from app.database import get_db
from app.services.ai_service import ai_service

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/telemetry", response_model=list[schemas.TelemetryRead])
async def get_historical_telemetry(
    limit: int = Query(default=500, ge=1, le=5000),
    hours: int | None = Query(default=24, ge=1, le=168),
    db: AsyncSession = Depends(get_db),
):
    """
    Historical telemetry sorted by timestamp ascending — ready for Recharts.
    """
    rows = await crud.get_historical_telemetry(db, limit=limit, hours=hours)
    return rows


@router.get("/telemetry/latest", response_model=schemas.TelemetryRead | None)
async def get_latest_telemetry(db: AsyncSession = Depends(get_db)):
    """Most recent sensor reading."""
    return await crud.get_latest_telemetry(db)


@router.get("/logs", response_model=list[schemas.SystemLogRead])
async def get_system_logs(
    limit: int = Query(default=50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    """Recent AI diagnostics and incident history."""
    return await crud.get_recent_system_logs(db, limit=limit)


@router.get("/forecast")
async def get_outage_forecast(db: AsyncSession = Depends(get_db)):
    """
    24-hour outage forecast stub (TensorFlow Lite placeholder).
    Returns chart-ready data for the React dashboard.
    """
    history = await crud.get_telemetry_for_ai(db, limit=60)
    history_dicts = [
        {
            "voltage": r.voltage,
            "current": r.current,
            "temperature": r.temperature,
            "timestamp": r.timestamp.isoformat(),
        }
        for r in history
    ]
    forecast = ai_service.forecast_outage(history_dicts)
    chart = ai_service.build_forecast_chart(history_dicts)
    return {"summary": forecast, "chart": chart}


@router.post("/diagnose")
async def run_ai_diagnostic(db: AsyncSession = Depends(get_db)):
    """
    Trigger YOLOv8 visual check stub + Claude Arabic summary for latest reading.
    """
    latest = await crud.get_latest_telemetry(db)
    if latest is None:
        return {"status": "no_data", "message": "No telemetry available yet"}

    yolo = ai_service.detect_visual_fault()
    ctx = {
        "voltage": latest.voltage,
        "current": latest.current,
        "temperature": latest.temperature,
    }
    description_ar = await ai_service.generate_arabic_diagnostic(
        schemas.EventType.SYSTEM,
        schemas.Severity.WARNING,
        ctx,
    )
    return {
        "telemetry": schemas.TelemetryRead.model_validate(latest),
        "yolo": yolo,
        "description_ar": description_ar,
    }
