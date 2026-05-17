from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import SourceType, UserReport, UserReportStatus
from app.schemas.entities import (
    UserReportCreateRequest,
    UserReportDetailRead,
    UserReportListResponse,
    UserReportStatusUpdateRequest,
)
from app.services.user_reports import (
    create_user_report,
    list_user_reports,
    update_user_report_status,
)

router = APIRouter(tags=["user-reports"])


@router.post(
    "/menu-items/{menu_item_id}/reports",
    response_model=UserReportDetailRead,
    status_code=status.HTTP_201_CREATED,
)
def create_menu_item_report(
    menu_item_id: UUID,
    payload: UserReportCreateRequest,
    db: Session = Depends(get_db),
) -> UserReportDetailRead:
    report = create_user_report(db, menu_item_id=menu_item_id, payload=payload)
    return to_user_report_detail(report)


@router.get("/admin/user-reports", response_model=UserReportListResponse)
def list_admin_user_reports(
    report_status: UserReportStatus | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> UserReportListResponse:
    reports, total = list_user_reports(
        db,
        report_status=report_status,
        page=page,
        page_size=page_size,
    )
    pages = (total + page_size - 1) // page_size if total else 0
    return UserReportListResponse(
        items=[to_user_report_detail(report) for report in reports],
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
    )


@router.patch("/admin/user-reports/{report_id}", response_model=UserReportDetailRead)
def update_admin_user_report_status(
    report_id: UUID,
    payload: UserReportStatusUpdateRequest,
    db: Session = Depends(get_db),
) -> UserReportDetailRead:
    report = update_user_report_status(
        db,
        report_id=report_id,
        next_status=payload.status,
        notes=payload.notes,
    )
    return to_user_report_detail(report)


def to_user_report_detail(report: UserReport) -> UserReportDetailRead:
    menu_item = report.menu_item
    nutrition = menu_item.nutrition_facts if menu_item is not None else None
    return UserReportDetailRead(
        id=report.id,
        user_id=report.user_id,
        menu_item_id=report.menu_item_id,
        report_type=report.report_type,
        status=report.status,
        notes=report.notes,
        created_at=report.created_at,
        updated_at=report.updated_at,
        menu_item_name=menu_item.name if menu_item is not None else "Unknown menu item",
        restaurant_name=menu_item.restaurant.name
        if menu_item is not None and menu_item.restaurant is not None
        else None,
        current_calories=nutrition.calories if nutrition is not None else None,
        current_protein_g=nutrition.protein_g if nutrition is not None else None,
        current_carbs_g=nutrition.carbs_g if nutrition is not None else None,
        current_fat_g=nutrition.fat_g if nutrition is not None else None,
        source_type=menu_item.source_type if menu_item is not None else SourceType.UNKNOWN,
    )
