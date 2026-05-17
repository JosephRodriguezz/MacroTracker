import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, Enum, ForeignKey, Index, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from app.models.base import Base
from app.models.enums import ScrapeJobStatus, SourceType
from app.models.menu import enum_values
from app.models.mixins import TimestampMixin


source_type_column = Enum(
    SourceType,
    values_callable=enum_values,
    native_enum=False,
    create_constraint=True,
    length=32,
)
scrape_job_status_column = Enum(
    ScrapeJobStatus,
    values_callable=enum_values,
    native_enum=False,
    create_constraint=True,
    length=32,
)


class SourcePage(TimestampMixin, Base):
    __tablename__ = "source_pages"
    __table_args__ = (
        Index("ix_source_pages_restaurant_id", "restaurant_id"),
        Index("ix_source_pages_source_type", "source_type"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    restaurant_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("restaurants.id", ondelete="SET NULL"),
    )
    url: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    title: Mapped[str | None] = mapped_column(String(255))
    source_type: Mapped[SourceType] = mapped_column(
        source_type_column,
        nullable=False,
        default=SourceType.UNKNOWN,
        server_default=SourceType.UNKNOWN.value,
    )
    content_hash: Mapped[str | None] = mapped_column(String(128))
    raw_content: Mapped[str | None] = mapped_column(Text)
    fetched_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    restaurant = relationship("Restaurant", back_populates="source_pages")
    scrape_jobs = relationship("ScrapeJob", back_populates="source_page")
    review_queue_items = relationship("ReviewQueueItem", back_populates="source_page")


class ScrapeJob(TimestampMixin, Base):
    __tablename__ = "scrape_jobs"
    __table_args__ = (
        Index("ix_scrape_jobs_status", "status"),
        Index("ix_scrape_jobs_source_page_id", "source_page_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_page_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("source_pages.id", ondelete="SET NULL"),
    )
    target_url: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[ScrapeJobStatus] = mapped_column(
        scrape_job_status_column,
        nullable=False,
        default=ScrapeJobStatus.QUEUED,
        server_default=ScrapeJobStatus.QUEUED.value,
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    error_message: Mapped[str | None] = mapped_column(Text)
    result_summary: Mapped[dict[str, Any] | None] = mapped_column(JSON)

    source_page = relationship("SourcePage", back_populates="scrape_jobs")
    review_queue_items = relationship("ReviewQueueItem", back_populates="scrape_job")
