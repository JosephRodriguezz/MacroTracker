from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import FoodLog, FoodLogItem
from app.schemas.entities import (
    FoodLogDayRead,
    FoodLogItemAddRequest,
    FoodLogItemPatchRequest,
    FoodLogItemReadDetail,
    FoodLogTotals,
)
from app.services.food_logs import (
    add_food_log_item,
    delete_food_log_item,
    nutrition_totals_for_item,
    nutrition_totals_for_items,
    read_food_log,
    update_food_log_item,
)

router = APIRouter(tags=["food-logs"])


@router.get("/food-logs/{log_date}", response_model=FoodLogDayRead)
def read_daily_food_log(log_date: date, db: Session = Depends(get_db)) -> FoodLogDayRead:
    food_log = read_food_log(db, log_date)
    return to_food_log_day(food_log)


@router.post(
    "/food-logs/{log_date}/items",
    response_model=FoodLogDayRead,
    status_code=status.HTTP_201_CREATED,
)
def add_daily_food_log_item(
    log_date: date,
    payload: FoodLogItemAddRequest,
    db: Session = Depends(get_db),
) -> FoodLogDayRead:
    food_log = add_food_log_item(
        db,
        log_date=log_date,
        menu_item_id=payload.menu_item_id,
        quantity=payload.quantity,
    )
    return to_food_log_day(food_log)


@router.patch("/food-log-items/{item_id}", response_model=FoodLogItemReadDetail)
def patch_food_log_item(
    item_id: UUID,
    payload: FoodLogItemPatchRequest,
    db: Session = Depends(get_db),
) -> FoodLogItemReadDetail:
    food_log_item = update_food_log_item(db, item_id, payload.quantity)
    return to_food_log_item(food_log_item)


@router.delete("/food-log-items/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_food_log_item(item_id: UUID, db: Session = Depends(get_db)) -> Response:
    delete_food_log_item(db, item_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


def to_food_log_day(food_log: FoodLog) -> FoodLogDayRead:
    items = sorted(food_log.items, key=lambda item: item.created_at)
    return FoodLogDayRead(
        id=food_log.id,
        log_date=food_log.log_date,
        totals=FoodLogTotals(**nutrition_totals_for_items(items)),
        items=[to_food_log_item(item) for item in items],
        created_at=food_log.created_at,
        updated_at=food_log.updated_at,
    )


def to_food_log_item(food_log_item: FoodLogItem) -> FoodLogItemReadDetail:
    menu_item = food_log_item.menu_item
    nutrition = menu_item.nutrition_facts if menu_item is not None else None
    item_totals = nutrition_totals_for_item(nutrition, food_log_item.quantity)
    return FoodLogItemReadDetail(
        id=food_log_item.id,
        food_log_id=food_log_item.food_log_id,
        menu_item_id=food_log_item.menu_item_id,
        menu_item_name=menu_item.name if menu_item is not None else "Unknown menu item",
        restaurant_id=menu_item.restaurant_id if menu_item is not None else None,
        category=menu_item.category if menu_item is not None else None,
        quantity=food_log_item.quantity,
        totals=FoodLogTotals(**item_totals),
        has_nutrition=nutrition is not None,
        source_type=menu_item.source_type if menu_item is not None else None,
        created_at=food_log_item.created_at,
        updated_at=food_log_item.updated_at,
    )
