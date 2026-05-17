from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import ReviewQueueItem, ReviewStatus
from app.schemas.entities import (
    AdminActionLogRead,
    AdminReviewDecisionRequest,
    AdminReviewItemEditRequest,
    AdminReviewQueueItemRead,
    AdminReviewQueueResponse,
    AdminReviewRejectRequest,
    SourcePageRead,
)
from app.services.admin_review import (
    approve_review_queue_item,
    edit_review_queue_item,
    extraction_confidence,
    get_review_queue_item,
    list_review_queue_items,
    reject_review_queue_item,
    source_url_for_review_item,
)

router = APIRouter(prefix="/admin/review-queue", tags=["admin-review"])


@router.get("", response_model=AdminReviewQueueResponse)
def list_admin_review_queue(
    status: ReviewStatus = Query(default=ReviewStatus.PENDING),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> AdminReviewQueueResponse:
    items, total = list_review_queue_items(
        db,
        review_status=status,
        page=page,
        page_size=page_size,
    )
    pages = (total + page_size - 1) // page_size if total else 0
    return AdminReviewQueueResponse(
        items=[to_admin_review_item(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
    )


@router.get("/{review_queue_item_id}", response_model=AdminReviewQueueItemRead)
def read_admin_review_item(
    review_queue_item_id: UUID,
    db: Session = Depends(get_db),
) -> AdminReviewQueueItemRead:
    return to_admin_review_item(get_review_queue_item(db, review_queue_item_id))


@router.patch("/{review_queue_item_id}", response_model=AdminReviewQueueItemRead)
def update_admin_review_item(
    review_queue_item_id: UUID,
    payload: AdminReviewItemEditRequest,
    db: Session = Depends(get_db),
) -> AdminReviewQueueItemRead:
    return to_admin_review_item(edit_review_queue_item(db, review_queue_item_id, payload))


@router.post("/{review_queue_item_id}/approve", response_model=AdminReviewQueueItemRead)
def approve_admin_review_item(
    review_queue_item_id: UUID,
    payload: AdminReviewDecisionRequest,
    db: Session = Depends(get_db),
) -> AdminReviewQueueItemRead:
    return to_admin_review_item(approve_review_queue_item(db, review_queue_item_id, payload))


@router.post("/{review_queue_item_id}/reject", response_model=AdminReviewQueueItemRead)
def reject_admin_review_item(
    review_queue_item_id: UUID,
    payload: AdminReviewRejectRequest,
    db: Session = Depends(get_db),
) -> AdminReviewQueueItemRead:
    return to_admin_review_item(
        reject_review_queue_item(
            db,
            review_queue_item_id,
            admin_user_id=payload.admin_user_id,
            decision_notes=payload.decision_notes,
        )
    )


def to_admin_review_item(item: ReviewQueueItem) -> AdminReviewQueueItemRead:
    source_page = SourcePageRead.model_validate(item.source_page) if item.source_page else None
    confidence = extraction_confidence(item)
    return AdminReviewQueueItemRead(
        id=item.id,
        source_page_id=item.source_page_id,
        scrape_job_id=item.scrape_job_id,
        menu_item_id=item.menu_item_id,
        proposed_name=item.proposed_name,
        proposed_nutrition_json=item.proposed_nutrition_json,
        raw_payload=item.raw_payload,
        source_type=item.source_type,
        status=item.status,
        reviewer_user_id=item.reviewer_user_id,
        reviewed_at=item.reviewed_at,
        decision_notes=item.decision_notes,
        created_at=item.created_at,
        updated_at=item.updated_at,
        source_page=source_page,
        action_logs=[AdminActionLogRead.model_validate(action) for action in item.action_logs],
        source_url=source_url_for_review_item(item),
        raw_source_text=item.source_page.raw_content if item.source_page else None,
        extraction_confidence=Decimal(confidence) if confidence is not None else None,
        restaurant_name=restaurant_name_for_review_item(item),
    )


def restaurant_name_for_review_item(item: ReviewQueueItem) -> str | None:
    if item.menu_item is not None and item.menu_item.restaurant is not None:
        return item.menu_item.restaurant.name
    if item.source_page is not None and item.source_page.restaurant is not None:
        return item.source_page.restaurant.name
    return None
