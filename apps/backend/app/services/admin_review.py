from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
import re
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models import (
    AdminActionLog,
    AdminActionType,
    MenuItem,
    NutritionFact,
    ReviewQueueItem,
    ReviewStatus,
    SourcePage,
    SourceType,
)
from app.schemas.entities import AdminReviewDecisionRequest, AdminReviewItemEditRequest


def list_review_queue_items(
    db: Session,
    *,
    review_status: ReviewStatus,
    page: int,
    page_size: int,
) -> tuple[list[ReviewQueueItem], int]:
    query = (
        select(ReviewQueueItem)
        .options(
            selectinload(ReviewQueueItem.source_page).selectinload(SourcePage.restaurant),
            selectinload(ReviewQueueItem.action_logs),
            selectinload(ReviewQueueItem.menu_item).selectinload(MenuItem.restaurant),
        )
        .where(ReviewQueueItem.status == review_status)
        .order_by(ReviewQueueItem.created_at.asc())
    )
    total = db.scalar(
        select(func.count()).select_from(ReviewQueueItem).where(ReviewQueueItem.status == review_status)
    )
    items = db.scalars(query.offset((page - 1) * page_size).limit(page_size)).unique().all()
    return list(items), total or 0


def get_review_queue_item(db: Session, review_queue_item_id: UUID) -> ReviewQueueItem:
    item = db.scalar(
        select(ReviewQueueItem)
        .options(
            selectinload(ReviewQueueItem.source_page).selectinload(SourcePage.restaurant),
            selectinload(ReviewQueueItem.action_logs),
            selectinload(ReviewQueueItem.menu_item).selectinload(MenuItem.restaurant),
        )
        .where(ReviewQueueItem.id == review_queue_item_id)
    )
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Review queue item not found",
        )
    return item


def edit_review_queue_item(
    db: Session,
    review_queue_item_id: UUID,
    payload: AdminReviewItemEditRequest,
) -> ReviewQueueItem:
    item = get_review_queue_item(db, review_queue_item_id)
    ensure_editable(item)

    apply_review_edits(item, payload)
    item.action_logs.append(
        build_action_log(
            item=item,
            action=AdminActionType.EDIT,
            admin_user_id=payload.admin_user_id,
            notes=payload.decision_notes,
            payload={"edited_values": decision_payload(payload)},
        )
    )
    db.commit()
    return get_review_queue_item(db, review_queue_item_id)


def approve_review_queue_item(
    db: Session,
    review_queue_item_id: UUID,
    payload: AdminReviewDecisionRequest,
) -> ReviewQueueItem:
    item = get_review_queue_item(db, review_queue_item_id)
    ensure_editable(item)
    apply_review_edits(item, payload)

    menu_item = publish_menu_item(db, item, payload)
    publish_nutrition_fact(db, menu_item, item, payload)

    item.status = ReviewStatus.APPROVED
    item.menu_item_id = menu_item.id
    item.reviewer_user_id = payload.admin_user_id
    item.reviewed_at = datetime.now(UTC)
    item.decision_notes = payload.decision_notes
    item.action_logs.append(
        build_action_log(
            item=item,
            action=AdminActionType.APPROVE,
            admin_user_id=payload.admin_user_id,
            notes=payload.decision_notes,
            payload={
                "published_menu_item_id": str(menu_item.id),
                "source_type": payload.source_type.value,
                "nutrition": decision_nutrition_payload(payload),
            },
        )
    )
    db.commit()
    return get_review_queue_item(db, review_queue_item_id)


def reject_review_queue_item(
    db: Session,
    review_queue_item_id: UUID,
    *,
    admin_user_id: UUID | None,
    decision_notes: str,
) -> ReviewQueueItem:
    item = get_review_queue_item(db, review_queue_item_id)
    ensure_editable(item)

    item.status = ReviewStatus.REJECTED
    item.reviewer_user_id = admin_user_id
    item.reviewed_at = datetime.now(UTC)
    item.decision_notes = decision_notes
    item.action_logs.append(
        build_action_log(
            item=item,
            action=AdminActionType.REJECT,
            admin_user_id=admin_user_id,
            notes=decision_notes,
            payload={"published": False},
        )
    )
    db.commit()
    return get_review_queue_item(db, review_queue_item_id)


def ensure_editable(item: ReviewQueueItem) -> None:
    if item.status not in {ReviewStatus.PENDING, ReviewStatus.NEEDS_CHANGES}:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only pending review queue items can be changed",
        )


def apply_review_edits(item: ReviewQueueItem, payload: AdminReviewItemEditRequest) -> None:
    item.proposed_name = payload.proposed_name
    item.proposed_nutrition_json = decision_nutrition_payload(payload)
    item.source_type = payload.source_type
    item.decision_notes = payload.decision_notes

    raw_payload = dict(item.raw_payload or {})
    raw_payload["review_edit"] = {
        "category": payload.category,
        "description": payload.description,
        "price_cents": payload.price_cents,
        "confidence_score": decimal_to_json(payload.confidence_score),
    }
    item.raw_payload = raw_payload


def publish_menu_item(
    db: Session,
    item: ReviewQueueItem,
    payload: AdminReviewDecisionRequest,
) -> MenuItem:
    restaurant_id = resolve_restaurant_id(item)
    if restaurant_id is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Review item needs a restaurant before approval",
        )
    if not payload.proposed_name:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Approved review item needs a menu item name",
        )

    normalized_name = normalize_name(payload.proposed_name)
    menu_item = item.menu_item
    if menu_item is None:
        menu_item = db.scalar(
            select(MenuItem).where(
                MenuItem.restaurant_id == restaurant_id,
                MenuItem.normalized_name == normalized_name,
                MenuItem.category == payload.category,
            )
        )
    if menu_item is None:
        menu_item = MenuItem(restaurant_id=restaurant_id)
        db.add(menu_item)

    source_url = payload.proposed_nutrition.source_url or source_url_for_review_item(item)
    confidence_score = payload.confidence_score or extraction_confidence(item) or Decimal("0")

    menu_item.name = payload.proposed_name
    menu_item.normalized_name = normalized_name
    menu_item.category = payload.category
    menu_item.description = payload.description
    menu_item.price_cents = payload.price_cents
    menu_item.source_type = payload.source_type
    menu_item.source_url = source_url
    menu_item.confidence_score = confidence_score
    menu_item.is_active = True
    db.flush()
    return menu_item


def publish_nutrition_fact(
    db: Session,
    menu_item: MenuItem,
    item: ReviewQueueItem,
    payload: AdminReviewDecisionRequest,
) -> None:
    nutrition = payload.proposed_nutrition
    if not has_nutrition_values(payload):
        return

    nutrition_fact = menu_item.nutrition_facts
    if nutrition_fact is None:
        nutrition_fact = NutritionFact(menu_item=menu_item)
        db.add(nutrition_fact)

    nutrition_fact.serving_size = nutrition.serving_size
    nutrition_fact.calories = nutrition.calories
    nutrition_fact.protein_g = nutrition.protein_g
    nutrition_fact.carbs_g = nutrition.carbs_g
    nutrition_fact.fat_g = nutrition.fat_g
    nutrition_fact.saturated_fat_g = nutrition.saturated_fat_g
    nutrition_fact.trans_fat_g = nutrition.trans_fat_g
    nutrition_fact.fiber_g = nutrition.fiber_g
    nutrition_fact.sugar_g = nutrition.sugar_g
    nutrition_fact.sodium_mg = nutrition.sodium_mg
    nutrition_fact.cholesterol_mg = nutrition.cholesterol_mg
    nutrition_fact.is_estimated = payload.source_type == SourceType.ESTIMATED or nutrition.is_estimated
    nutrition_fact.source_url = nutrition.source_url or source_url_for_review_item(item)
    nutrition_fact.verified_at = datetime.now(UTC) if payload.source_type == SourceType.VERIFIED_OFFICIAL else None


def build_action_log(
    *,
    item: ReviewQueueItem,
    action: AdminActionType,
    admin_user_id: UUID | None,
    notes: str | None,
    payload: dict[str, object],
) -> AdminActionLog:
    return AdminActionLog(
        review_queue_item_id=item.id,
        admin_user_id=admin_user_id,
        action=action,
        notes=notes,
        payload=payload,
    )


def resolve_restaurant_id(item: ReviewQueueItem) -> UUID | None:
    if item.menu_item is not None:
        return item.menu_item.restaurant_id
    if item.source_page is not None:
        return item.source_page.restaurant_id
    return None


def source_url_for_review_item(item: ReviewQueueItem) -> str | None:
    raw_payload = item.raw_payload or {}
    source_url = raw_payload.get("source_url")
    if isinstance(source_url, str):
        return source_url
    if item.source_page is not None:
        return item.source_page.url
    return None


def extraction_confidence(item: ReviewQueueItem) -> Decimal | None:
    raw_payload = item.raw_payload or {}
    raw_confidence = raw_payload.get("extraction_confidence")
    if raw_confidence is None:
        return None
    try:
        confidence = Decimal(str(raw_confidence))
    except InvalidOperation:
        return None
    if confidence < 0 or confidence > 1:
        return None
    return confidence


def normalize_name(name: str) -> str:
    normalized = re.sub(r"[^a-z0-9]+", "-", name.casefold()).strip("-")
    return normalized or name.casefold()


def has_nutrition_values(payload: AdminReviewDecisionRequest) -> bool:
    nutrition = payload.proposed_nutrition
    return any(
        value is not None
        for value in [
            nutrition.serving_size,
            nutrition.calories,
            nutrition.protein_g,
            nutrition.carbs_g,
            nutrition.fat_g,
            nutrition.saturated_fat_g,
            nutrition.trans_fat_g,
            nutrition.fiber_g,
            nutrition.sugar_g,
            nutrition.sodium_mg,
            nutrition.cholesterol_mg,
            nutrition.source_url,
        ]
    )


def decision_payload(payload: AdminReviewItemEditRequest) -> dict[str, object]:
    return {
        "proposed_name": payload.proposed_name,
        "category": payload.category,
        "description": payload.description,
        "price_cents": payload.price_cents,
        "source_type": payload.source_type.value,
        "confidence_score": decimal_to_json(payload.confidence_score),
        "proposed_nutrition": decision_nutrition_payload(payload),
    }


def decision_nutrition_payload(payload: AdminReviewItemEditRequest) -> dict[str, object]:
    nutrition = payload.proposed_nutrition
    return {
        "serving_size": nutrition.serving_size,
        "calories": nutrition.calories,
        "protein_g": decimal_to_json(nutrition.protein_g),
        "carbs_g": decimal_to_json(nutrition.carbs_g),
        "fat_g": decimal_to_json(nutrition.fat_g),
        "saturated_fat_g": decimal_to_json(nutrition.saturated_fat_g),
        "trans_fat_g": decimal_to_json(nutrition.trans_fat_g),
        "fiber_g": decimal_to_json(nutrition.fiber_g),
        "sugar_g": decimal_to_json(nutrition.sugar_g),
        "sodium_mg": decimal_to_json(nutrition.sodium_mg),
        "cholesterol_mg": decimal_to_json(nutrition.cholesterol_mg),
        "is_estimated": payload.source_type == SourceType.ESTIMATED or nutrition.is_estimated,
        "source_url": nutrition.source_url,
    }


def decimal_to_json(value: Decimal | None) -> str | None:
    return str(value) if value is not None else None
