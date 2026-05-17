from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models import MenuItem, UserReport, UserReportStatus
from app.schemas.entities import UserReportCreateRequest
from app.services.food_logs import get_or_create_local_user


def create_user_report(
    db: Session,
    *,
    menu_item_id: UUID,
    payload: UserReportCreateRequest,
) -> UserReport:
    menu_item = get_active_menu_item(db, menu_item_id)
    user = get_or_create_local_user(db)
    existing_report = db.scalar(
        select(UserReport).where(
            UserReport.menu_item_id == menu_item.id,
            UserReport.user_id == user.id,
            UserReport.report_type == payload.report_type,
            UserReport.status.in_([UserReportStatus.OPEN, UserReportStatus.REVIEWED]),
        )
    )
    if existing_report is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A matching open report already exists for this menu item",
        )

    report = UserReport(
        user_id=user.id,
        menu_item_id=menu_item.id,
        report_type=payload.report_type,
        notes=payload.notes,
    )
    db.add(report)
    db.commit()
    return get_user_report(db, report.id)


def list_user_reports(
    db: Session,
    *,
    report_status: UserReportStatus | None,
    page: int,
    page_size: int,
) -> tuple[list[UserReport], int]:
    filters = []
    if report_status is not None:
        filters.append(UserReport.status == report_status)

    query = (
        select(UserReport)
        .options(
            selectinload(UserReport.menu_item).selectinload(MenuItem.restaurant),
            selectinload(UserReport.menu_item).selectinload(MenuItem.nutrition_facts),
        )
        .where(*filters)
        .order_by(UserReport.created_at.asc())
    )
    total = db.scalar(select(func.count()).select_from(UserReport).where(*filters))
    reports = db.scalars(query.offset((page - 1) * page_size).limit(page_size)).unique().all()
    return list(reports), total or 0


def get_user_report(db: Session, report_id: UUID) -> UserReport:
    report = db.scalar(
        select(UserReport)
        .options(
            selectinload(UserReport.menu_item).selectinload(MenuItem.restaurant),
            selectinload(UserReport.menu_item).selectinload(MenuItem.nutrition_facts),
        )
        .where(UserReport.id == report_id)
    )
    if report is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User report not found",
        )
    return report


def update_user_report_status(
    db: Session,
    *,
    report_id: UUID,
    next_status: UserReportStatus,
    notes: str | None,
) -> UserReport:
    report = get_user_report(db, report_id)
    report.status = next_status
    if notes is not None:
        report.notes = notes
    db.commit()
    return get_user_report(db, report_id)


def get_active_menu_item(db: Session, menu_item_id: UUID) -> MenuItem:
    menu_item = db.scalar(
        select(MenuItem)
        .options(selectinload(MenuItem.nutrition_facts), selectinload(MenuItem.restaurant))
        .where(MenuItem.id == menu_item_id, or_(MenuItem.is_active.is_(True), MenuItem.is_active.is_(None)))
    )
    if menu_item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Menu item not found",
        )
    return menu_item
