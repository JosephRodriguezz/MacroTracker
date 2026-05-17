import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import CheckConstraint, DateTime, Enum, ForeignKey, Index, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from app.models.base import Base
from app.models.enums import AdminActionType, ReviewStatus, SourceType, UserReportStatus
from app.models.menu import enum_values
from app.models.mixins import TimestampMixin


review_status_column = Enum(
    ReviewStatus,
    values_callable=enum_values,
    native_enum=False,
    create_constraint=True,
    length=32,
)
source_type_column = Enum(
    SourceType,
    values_callable=enum_values,
    native_enum=False,
    create_constraint=True,
    length=32,
)
user_report_status_column = Enum(
    UserReportStatus,
    values_callable=enum_values,
    native_enum=False,
    create_constraint=True,
    length=32,
)
admin_action_type_column = Enum(
    AdminActionType,
    values_callable=enum_values,
    native_enum=False,
    create_constraint=True,
    length=32,
)


class UserReport(TimestampMixin, Base):
    __tablename__ = "user_reports"
    __table_args__ = (
        Index("ix_user_reports_menu_item_id", "menu_item_id"),
        Index("ix_user_reports_status", "status"),
        Index("ix_user_reports_user_id", "user_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
    )
    menu_item_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("menu_items.id", ondelete="CASCADE"),
        nullable=False,
    )
    report_type: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[UserReportStatus] = mapped_column(
        user_report_status_column,
        nullable=False,
        default=UserReportStatus.OPEN,
        server_default=UserReportStatus.OPEN.value,
    )
    notes: Mapped[str | None] = mapped_column(Text)

    user = relationship("User", back_populates="reports")
    menu_item = relationship("MenuItem", back_populates="reports")


class ReviewQueueItem(TimestampMixin, Base):
    __tablename__ = "review_queue"
    __table_args__ = (
        Index("ix_review_queue_status", "status"),
        Index("ix_review_queue_source_type", "source_type"),
        Index("ix_review_queue_source_page_id", "source_page_id"),
        Index("ix_review_queue_scrape_job_id", "scrape_job_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_page_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("source_pages.id", ondelete="SET NULL"),
    )
    scrape_job_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("scrape_jobs.id", ondelete="SET NULL"),
    )
    menu_item_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("menu_items.id", ondelete="SET NULL"),
    )
    proposed_name: Mapped[str | None] = mapped_column(String(255))
    proposed_nutrition_json: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    raw_payload: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    source_type: Mapped[SourceType] = mapped_column(
        source_type_column,
        nullable=False,
        default=SourceType.UNKNOWN,
        server_default=SourceType.UNKNOWN.value,
    )
    status: Mapped[ReviewStatus] = mapped_column(
        review_status_column,
        nullable=False,
        default=ReviewStatus.PENDING,
        server_default=ReviewStatus.PENDING.value,
    )
    reviewer_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    decision_notes: Mapped[str | None] = mapped_column(Text)

    source_page = relationship("SourcePage", back_populates="review_queue_items")
    scrape_job = relationship("ScrapeJob", back_populates="review_queue_items")
    menu_item = relationship("MenuItem", back_populates="review_queue_items")
    reviewer = relationship("User", back_populates="reviewed_items")
    action_logs = relationship(
        "AdminActionLog",
        back_populates="review_queue_item",
        cascade="all, delete-orphan",
    )


class AdminActionLog(TimestampMixin, Base):
    __tablename__ = "admin_action_logs"
    __table_args__ = (
        CheckConstraint("action IN ('edit', 'approve', 'reject')", name="ck_admin_action_logs_action"),
        Index("ix_admin_action_logs_review_queue_item_id", "review_queue_item_id"),
        Index("ix_admin_action_logs_admin_user_id", "admin_user_id"),
        Index("ix_admin_action_logs_action", "action"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    review_queue_item_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("review_queue.id", ondelete="CASCADE"),
        nullable=False,
    )
    admin_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
    )
    action: Mapped[AdminActionType] = mapped_column(admin_action_type_column, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    payload: Mapped[dict[str, Any] | None] = mapped_column(JSON)

    review_queue_item = relationship("ReviewQueueItem", back_populates="action_logs")
    admin_user = relationship("User", back_populates="admin_action_logs")
