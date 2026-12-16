from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.services import frankfurter

router = APIRouter(prefix="/rates", tags=["rates"])


def _clean(code: str) -> str:
    code = code.strip().upper()
    if len(code) != 3 or not code.isalpha():
        raise HTTPException(status_code=422, detail=f"Invalid currency code: {code!r}")
    return code


@router.post("/refresh", response_model=list[schemas.RateOut])
def refresh_rates(
    base: str = Query("EUR", description="Base currency, e.g. EUR"),
    targets: str = Query("RON,USD,GBP", description="Comma-separated target currencies"),
    db: Session = Depends(get_db),
):
    """Fetch the latest rates from the provider and store them (one row per pair per day)."""
    base = _clean(base)
    target_list = [_clean(t) for t in targets.split(",") if t.strip()]
    if not target_list:
        raise HTTPException(status_code=422, detail="Provide at least one target currency")

    try:
        data = frankfurter.fetch_latest(base, target_list)
    except frankfurter.RateProviderError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    rate_date = date.fromisoformat(data["date"])
    saved: list[models.ExchangeRate] = []
    for target, value in data["rates"].items():
        existing = db.scalar(
            select(models.ExchangeRate).where(
                models.ExchangeRate.base == base,
                models.ExchangeRate.target == target,
                models.ExchangeRate.rate_date == rate_date,
            )
        )
        if existing:
            existing.rate = value  # update instead of duplicating
            saved.append(existing)
        else:
            row = models.ExchangeRate(base=base, target=target, rate=value, rate_date=rate_date)
            db.add(row)
            saved.append(row)
    db.commit()
    return saved


@router.get("", response_model=list[schemas.RateOut])
def list_rates(
    base: str | None = None,
    target: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    """List stored rates, newest first, with optional filters and pagination."""
    query = select(models.ExchangeRate)
    if base:
        query = query.where(models.ExchangeRate.base == _clean(base))
    if target:
        query = query.where(models.ExchangeRate.target == _clean(target))
    if date_from:
        query = query.where(models.ExchangeRate.rate_date >= date_from)
    if date_to:
        query = query.where(models.ExchangeRate.rate_date <= date_to)
    query = query.order_by(models.ExchangeRate.rate_date.desc()).limit(limit).offset(offset)
    return db.scalars(query).all()


@router.get("/stats", response_model=schemas.StatsOut)
def rate_stats(base: str, target: str, db: Session = Depends(get_db)):
    """Min / max / average of the stored rates for one currency pair."""
    base, target = _clean(base), _clean(target)
    row = db.execute(
        select(
            func.count(models.ExchangeRate.id),
            func.min(models.ExchangeRate.rate),
            func.max(models.ExchangeRate.rate),
            func.avg(models.ExchangeRate.rate),
        ).where(models.ExchangeRate.base == base, models.ExchangeRate.target == target)
    ).one()
    if row[0] == 0:
        raise HTTPException(status_code=404, detail="No stored rates for this pair. Call POST /rates/refresh first.")
    return schemas.StatsOut(
        base=base, target=target, samples=row[0],
        min_rate=row[1], max_rate=row[2], avg_rate=round(row[3], 6),
    )
