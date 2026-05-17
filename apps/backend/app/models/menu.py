import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.enums import SourceType
from app.models.mixins import TimestampMixin


def enum_values(enum_type: type[SourceType]) -> list[str]:
    return [item.value for item in enum_type]


source_type_column = Enum(
    SourceType,
    values_callable=enum_values,
    native_enum=False,
    create_constraint=True,
    length=32,
)


class MenuItem(TimestampMixin, Base):
    __tablename__ = "menu_items"
    __table_args__ = (
        CheckConstraint("price_cents IS NULL OR price_cents >= 0", name="ck_menu_items_price_cents"),
        CheckConstraint(
            "confidence_score >= 0 AND confidence_score <= 1",
            name="ck_menu_items_confidence_score_range",
        ),
        UniqueConstraint(
            "restaurant_id",
            "normalized_name",
            "category",
            name="uq_menu_items_restaurant_normalized_category",
        ),
        Index("ix_menu_items_restaurant_id", "restaurant_id"),
        Index("ix_menu_items_normalized_name", "normalized_name"),
        Index("ix_menu_items_source_type", "source_type"),
        Index("ix_menu_items_is_active", "is_active"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    restaurant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("restaurants.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    category: Mapped[str | None] = mapped_column(String(120))
    price_cents: Mapped[int | None] = mapped_column(Integer)
    source_type: Mapped[SourceType] = mapped_column(
        source_type_column,
        nullable=False,
        default=SourceType.UNKNOWN,
        server_default=SourceType.UNKNOWN.value,
    )
    source_url: Mapped[str | None] = mapped_column(Text)
    confidence_score: Mapped[Decimal] = mapped_column(
        Numeric(5, 4),
        nullable=False,
        default=Decimal("0.0000"),
        server_default="0",
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")

    restaurant = relationship("Restaurant", back_populates="menu_items")
    nutrition_facts = relationship(
        "NutritionFact",
        back_populates="menu_item",
        cascade="all, delete-orphan",
        uselist=False,
    )
    food_log_items = relationship("FoodLogItem", back_populates="menu_item")
    reports = relationship("UserReport", back_populates="menu_item")
    review_queue_items = relationship("ReviewQueueItem", back_populates="menu_item")


class NutritionFact(TimestampMixin, Base):
    __tablename__ = "nutrition_facts"
    __table_args__ = (
        CheckConstraint("calories IS NULL OR calories >= 0", name="ck_nutrition_facts_calories"),
        CheckConstraint("protein_g IS NULL OR protein_g >= 0", name="ck_nutrition_facts_protein_g"),
        CheckConstraint("carbs_g IS NULL OR carbs_g >= 0", name="ck_nutrition_facts_carbs_g"),
        CheckConstraint("fat_g IS NULL OR fat_g >= 0", name="ck_nutrition_facts_fat_g"),
        CheckConstraint("sodium_mg IS NULL OR sodium_mg >= 0", name="ck_nutrition_facts_sodium_mg"),
        Index("ix_nutrition_facts_menu_item_id", "menu_item_id"),
        Index("ix_nutrition_facts_is_estimated", "is_estimated"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    menu_item_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("menu_items.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    serving_size: Mapped[str | None] = mapped_column(String(120))
    calories: Mapped[int | None] = mapped_column(Integer)
    protein_g: Mapped[Decimal | None] = mapped_column(Numeric(8, 2))
    carbs_g: Mapped[Decimal | None] = mapped_column(Numeric(8, 2))
    fat_g: Mapped[Decimal | None] = mapped_column(Numeric(8, 2))
    saturated_fat_g: Mapped[Decimal | None] = mapped_column(Numeric(8, 2))
    trans_fat_g: Mapped[Decimal | None] = mapped_column(Numeric(8, 2))
    fiber_g: Mapped[Decimal | None] = mapped_column(Numeric(8, 2))
    sugar_g: Mapped[Decimal | None] = mapped_column(Numeric(8, 2))
    sodium_mg: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    cholesterol_mg: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    is_estimated: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false",
    )
    source_url: Mapped[str | None] = mapped_column(Text)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    menu_item = relationship("MenuItem", back_populates="nutrition_facts")
