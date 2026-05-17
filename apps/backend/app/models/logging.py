import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import CheckConstraint, Date, ForeignKey, Index, Numeric, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.mixins import TimestampMixin


class FoodLog(TimestampMixin, Base):
    __tablename__ = "food_logs"
    __table_args__ = (
        UniqueConstraint("user_id", "log_date", name="uq_food_logs_user_date"),
        Index("ix_food_logs_user_id", "user_id"),
        Index("ix_food_logs_log_date", "log_date"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    log_date: Mapped[date] = mapped_column(Date, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)

    user = relationship("User", back_populates="food_logs")
    items = relationship("FoodLogItem", back_populates="food_log", cascade="all, delete-orphan")


class FoodLogItem(TimestampMixin, Base):
    __tablename__ = "food_log_items"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_food_log_items_quantity_positive"),
        Index("ix_food_log_items_food_log_id", "food_log_id"),
        Index("ix_food_log_items_menu_item_id", "menu_item_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    food_log_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("food_logs.id", ondelete="CASCADE"),
        nullable=False,
    )
    menu_item_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("menu_items.id", ondelete="RESTRICT"),
        nullable=False,
    )
    quantity: Mapped[Decimal] = mapped_column(
        Numeric(8, 2),
        nullable=False,
        default=Decimal("1.00"),
        server_default="1",
    )

    food_log = relationship("FoodLog", back_populates="items")
    menu_item = relationship("MenuItem", back_populates="food_log_items")
