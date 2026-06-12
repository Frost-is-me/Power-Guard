from datetime import datetime, timedelta, timezone

from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app import models, schemas


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


# ---------------------------------------------------------------------------
# Telemetry
# ---------------------------------------------------------------------------


async def create_telemetry(
    db: AsyncSession,
    payload: schemas.TelemetryCreate,
) -> models.Telemetry:
    record = models.Telemetry(
        timestamp=payload.timestamp or _utcnow(),
        voltage=payload.voltage,
        current=payload.current,
        temperature=payload.temperature,
    )
    db.add(record)
    await db.commit()
    await db.refresh(record)
    return record


async def get_latest_telemetry(db: AsyncSession) -> models.Telemetry | None:
    result = await db.execute(
        select(models.Telemetry).order_by(desc(models.Telemetry.timestamp)).limit(1)
    )
    return result.scalar_one_or_none()


async def get_historical_telemetry(
    db: AsyncSession,
    *,
    limit: int = 500,
    hours: int | None = 24,
) -> list[models.Telemetry]:
    query = select(models.Telemetry).order_by(models.Telemetry.timestamp.asc())

    if hours is not None:
        cutoff = _utcnow() - timedelta(hours=hours)
        query = query.where(models.Telemetry.timestamp >= cutoff)

    query = query.limit(limit)
    result = await db.execute(query)
    return list(result.scalars().all())


async def get_telemetry_for_ai(
    db: AsyncSession,
    *,
    limit: int = 60,
) -> list[models.Telemetry]:
    """Recent readings for ML forecasting stubs (last ~5 min at 5 s intervals)."""
    result = await db.execute(
        select(models.Telemetry)
        .order_by(desc(models.Telemetry.timestamp))
        .limit(limit)
    )
    rows = list(result.scalars().all())
    rows.reverse()
    return rows


# ---------------------------------------------------------------------------
# System logs
# ---------------------------------------------------------------------------


async def create_system_log(
    db: AsyncSession,
    payload: schemas.SystemLogCreate,
) -> models.SystemLog:
    record = models.SystemLog(
        timestamp=payload.timestamp or _utcnow(),
        event_type=models.EventType(payload.event_type.value),
        severity=models.Severity(payload.severity.value),
        description_ar=payload.description_ar,
        relay_triggered=payload.relay_triggered,
    )
    db.add(record)
    await db.commit()
    await db.refresh(record)
    return record


async def get_recent_system_logs(
    db: AsyncSession,
    *,
    limit: int = 50,
) -> list[models.SystemLog]:
    result = await db.execute(
        select(models.SystemLog)
        .order_by(desc(models.SystemLog.timestamp))
        .limit(limit)
    )
    return list(result.scalars().all())


async def count_logs_by_severity(
    db: AsyncSession,
    severity: schemas.Severity,
    *,
    hours: int = 24,
) -> int:
    cutoff = _utcnow() - timedelta(hours=hours)
    result = await db.execute(
        select(func.count(models.SystemLog.id)).where(
            models.SystemLog.severity == models.Severity(severity.value),
            models.SystemLog.timestamp >= cutoff,
        )
    )
    return int(result.scalar_one())
