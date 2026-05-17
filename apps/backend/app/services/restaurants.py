from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import Select, exists, func, select
from sqlalchemy.orm import Session, selectinload

from app.models import MenuItem, Restaurant, RestaurantLocation


def build_restaurant_filters(
    search: str | None,
    cuisine_type: str | None,
    category: str | None,
) -> list[object]:
    filters: list[object] = []

    if search:
        search_pattern = f"%{search.strip()}%"
        filters.append(Restaurant.name.ilike(search_pattern))

    if cuisine_type:
        cuisine_pattern = f"%{cuisine_type.strip()}%"
        filters.append(Restaurant.cuisine_type.ilike(cuisine_pattern))

    if category:
        category_pattern = f"%{category.strip()}%"
        filters.append(
            exists(
                select(MenuItem.id).where(
                    MenuItem.restaurant_id == Restaurant.id,
                    MenuItem.is_active.is_(True),
                    MenuItem.category.ilike(category_pattern),
                )
            )
        )

    return filters


def list_restaurants(
    db: Session,
    *,
    search: str | None,
    cuisine_type: str | None,
    category: str | None,
    page: int,
    page_size: int,
    sort: str,
) -> tuple[list[Restaurant], int]:
    filters = build_restaurant_filters(search, cuisine_type, category)
    order_by = Restaurant.name.desc() if sort == "-name" else Restaurant.name.asc()

    count_query = select(func.count(Restaurant.id)).where(*filters)
    total = db.scalar(count_query) or 0

    query: Select[tuple[Restaurant]] = (
        select(Restaurant)
        .options(selectinload(Restaurant.source_pages), selectinload(Restaurant.locations))
        .where(*filters)
        .order_by(order_by)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return list(db.scalars(query).unique()), total


def get_restaurant(db: Session, restaurant_id: UUID) -> Restaurant:
    restaurant = db.scalar(
        select(Restaurant)
        .options(selectinload(Restaurant.source_pages), selectinload(Restaurant.locations))
        .where(Restaurant.id == restaurant_id)
    )
    if restaurant is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Restaurant not found",
        )
    return restaurant


def get_restaurant_locations(db: Session, restaurant_id: UUID) -> list[RestaurantLocation]:
    restaurant = get_restaurant(db, restaurant_id)
    return sorted(restaurant.locations, key=lambda location: location.address)
