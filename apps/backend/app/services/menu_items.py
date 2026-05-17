from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import MenuItem, NutritionFact


def list_restaurant_menu_items(db: Session, restaurant_id: UUID) -> list[MenuItem]:
    query = (
        select(MenuItem)
        .options(selectinload(MenuItem.nutrition_facts))
        .where(MenuItem.restaurant_id == restaurant_id, MenuItem.is_active.is_(True))
        .order_by(MenuItem.category.asc().nulls_last(), MenuItem.name.asc())
    )
    return list(db.scalars(query).unique())


def get_menu_item(db: Session, menu_item_id: UUID) -> MenuItem:
    menu_item = db.scalar(
        select(MenuItem)
        .options(selectinload(MenuItem.nutrition_facts), selectinload(MenuItem.restaurant))
        .where(MenuItem.id == menu_item_id)
    )
    if menu_item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Menu item not found",
        )
    return menu_item


def get_menu_item_nutrition(db: Session, menu_item_id: UUID) -> tuple[MenuItem, NutritionFact]:
    menu_item = get_menu_item(db, menu_item_id)
    if menu_item.nutrition_facts is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Nutrition facts not available for this menu item",
        )
    return menu_item, menu_item.nutrition_facts
