from datetime import date
from decimal import Decimal
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.models import FoodLog, FoodLogItem, MenuItem, NutritionFact, User


ZERO = Decimal("0")


def get_or_create_local_user(db: Session) -> User:
    settings = get_settings()
    user = db.scalar(select(User).where(User.email == settings.local_user_email))
    if user is not None:
        return user

    user = User(email=settings.local_user_email, display_name="Local Development User")
    db.add(user)
    db.flush()
    return user


def get_or_create_food_log(db: Session, log_date: date) -> FoodLog:
    user = get_or_create_local_user(db)
    food_log = db.scalar(
        select(FoodLog)
        .options(
            selectinload(FoodLog.items)
            .selectinload(FoodLogItem.menu_item)
            .selectinload(MenuItem.nutrition_facts)
        )
        .where(FoodLog.user_id == user.id, FoodLog.log_date == log_date)
    )
    if food_log is not None:
        return food_log

    food_log = FoodLog(user_id=user.id, log_date=log_date)
    db.add(food_log)
    db.flush()
    return food_log


def read_food_log(db: Session, log_date: date) -> FoodLog:
    return get_or_create_food_log(db, log_date)


def add_food_log_item(
    db: Session,
    *,
    log_date: date,
    menu_item_id: UUID,
    quantity: Decimal,
) -> FoodLog:
    menu_item = db.scalar(
        select(MenuItem).where(MenuItem.id == menu_item_id, MenuItem.is_active.is_(True))
    )
    if menu_item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Menu item not found",
        )

    food_log = get_or_create_food_log(db, log_date)
    existing_item = next(
        (item for item in food_log.items if item.menu_item_id == menu_item_id),
        None,
    )
    if existing_item is not None:
        existing_item.quantity += quantity
    else:
        food_log.items.append(FoodLogItem(menu_item_id=menu_item_id, quantity=quantity))

    db.commit()
    return read_food_log(db, log_date)


def update_food_log_item(db: Session, item_id: UUID, quantity: Decimal) -> FoodLogItem:
    food_log_item = db.scalar(
        select(FoodLogItem)
        .options(
            selectinload(FoodLogItem.food_log),
            selectinload(FoodLogItem.menu_item).selectinload(MenuItem.nutrition_facts),
        )
        .where(FoodLogItem.id == item_id)
    )
    if food_log_item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Food log item not found",
        )

    food_log_item.quantity = quantity
    db.commit()
    db.refresh(food_log_item)
    return food_log_item


def delete_food_log_item(db: Session, item_id: UUID) -> None:
    food_log_item = db.scalar(select(FoodLogItem).where(FoodLogItem.id == item_id))
    if food_log_item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Food log item not found",
        )

    db.delete(food_log_item)
    db.commit()


def nutrition_totals_for_items(items: list[FoodLogItem]) -> dict[str, Decimal]:
    totals = empty_totals()
    for item in items:
        nutrition = item.menu_item.nutrition_facts if item.menu_item is not None else None
        item_totals = nutrition_totals_for_item(nutrition, item.quantity)
        for key, value in item_totals.items():
            totals[key] += value
    return totals


def nutrition_totals_for_item(
    nutrition: NutritionFact | None,
    quantity: Decimal,
) -> dict[str, Decimal]:
    if nutrition is None:
        return empty_totals()

    return {
        "calories": decimal_or_zero(nutrition.calories) * quantity,
        "protein_g": decimal_or_zero(nutrition.protein_g) * quantity,
        "carbs_g": decimal_or_zero(nutrition.carbs_g) * quantity,
        "fat_g": decimal_or_zero(nutrition.fat_g) * quantity,
        "sodium_mg": decimal_or_zero(nutrition.sodium_mg) * quantity,
        "fiber_g": decimal_or_zero(nutrition.fiber_g) * quantity,
    }


def empty_totals() -> dict[str, Decimal]:
    return {
        "calories": ZERO,
        "protein_g": ZERO,
        "carbs_g": ZERO,
        "fat_g": ZERO,
        "sodium_mg": ZERO,
        "fiber_g": ZERO,
    }


def decimal_or_zero(value: Decimal | int | None) -> Decimal:
    if value is None:
        return ZERO
    return Decimal(value)
