from datetime import date, datetime, time, timedelta
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import Base, engine, get_db
from app.models import Advertisement
from app.schemas import AdvertisementCreate, AdvertisementResponse, AdvertisementUpdate


app = FastAPI(
    title="Advertisement API",
    description="REST API for buying and selling advertisements",
    version="1.0.0",
)


Base.metadata.create_all(bind=engine)


DbSession = Annotated[Session, Depends(get_db)]


@app.get("/")
def root():
    return {"message": "Advertisement API is running"}


@app.post(
    "/advertisement",
    response_model=AdvertisementResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_advertisement(
    advertisement_data: AdvertisementCreate,
    db: DbSession,
):
    advertisement = Advertisement(
        title=advertisement_data.title,
        description=advertisement_data.description,
        price=advertisement_data.price,
        author=advertisement_data.author,
    )

    db.add(advertisement)
    db.commit()
    db.refresh(advertisement)

    return advertisement


@app.get(
    "/advertisement/{advertisement_id}",
    response_model=AdvertisementResponse,
)
def get_advertisement(
    advertisement_id: int,
    db: DbSession,
):
    advertisement = db.get(Advertisement, advertisement_id)

    if advertisement is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Advertisement not found",
        )

    return advertisement


@app.patch(
    "/advertisement/{advertisement_id}",
    response_model=AdvertisementResponse,
)
def update_advertisement(
    advertisement_id: int,
    advertisement_data: AdvertisementUpdate,
    db: DbSession,
):
    advertisement = db.get(Advertisement, advertisement_id)

    if advertisement is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Advertisement not found",
        )

    update_data = advertisement_data.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        setattr(advertisement, field, value)

    db.commit()
    db.refresh(advertisement)

    return advertisement


@app.delete("/advertisement/{advertisement_id}")
def delete_advertisement(
    advertisement_id: int,
    db: DbSession,
):
    advertisement = db.get(Advertisement, advertisement_id)

    if advertisement is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Advertisement not found",
        )

    db.delete(advertisement)
    db.commit()

    return {"message": "Advertisement deleted"}


@app.get(
    "/advertisement",
    response_model=list[AdvertisementResponse],
)
def search_advertisements(
    db: DbSession,
    title: str | None = Query(default=None),
    description: str | None = Query(default=None),
    author: str | None = Query(default=None),
    price: float | None = Query(default=None, gt=0),
    price_from: float | None = Query(default=None, gt=0),
    price_to: float | None = Query(default=None, gt=0),
    created_at: date | None = Query(
        default=None,
        description="Filter by exact creation date. Format: YYYY-MM-DD",
    ),
    created_at_from: date | None = Query(
        default=None,
        description="Filter advertisements created from this date. Format: YYYY-MM-DD",
    ),
    created_at_to: date | None = Query(
        default=None,
        description="Filter advertisements created up to this date. Format: YYYY-MM-DD",
    ),
):
    query = select(Advertisement)

    if title:
        query = query.where(Advertisement.title.ilike(f"%{title}%"))

    if description:
        query = query.where(Advertisement.description.ilike(f"%{description}%"))

    if author:
        query = query.where(Advertisement.author.ilike(f"%{author}%"))

    if price is not None:
        query = query.where(Advertisement.price == price)

    if price_from is not None:
        query = query.where(Advertisement.price >= price_from)

    if price_to is not None:
        query = query.where(Advertisement.price <= price_to)

    if created_at is not None:
        start_datetime = datetime.combine(created_at, time.min)
        end_datetime = start_datetime + timedelta(days=1)

        query = query.where(Advertisement.created_at >= start_datetime)
        query = query.where(Advertisement.created_at < end_datetime)
    else:
        if created_at_from is not None:
            start_datetime = datetime.combine(created_at_from, time.min)
            query = query.where(Advertisement.created_at >= start_datetime)

        if created_at_to is not None:
            end_datetime = datetime.combine(
                created_at_to + timedelta(days=1),
                time.min,
            )
            query = query.where(Advertisement.created_at < end_datetime)

    query = query.order_by(Advertisement.id)

    advertisements = db.scalars(query).all()

    return advertisements
