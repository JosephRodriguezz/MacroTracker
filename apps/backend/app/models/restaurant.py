import uuid
from decimal import Decimal
from typing import Any

from sqlalchemy import CheckConstraint, ForeignKey, Index, Numeric, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from app.models.base import Base
from app.models.mixins import TimestampMixin


class Restaurant(TimestampMixin, Base):
    __tablename__ = "restaurants"
    __table_args__ = (
        CheckConstraint(
            "confidence_score >= 0 AND confidence_score <= 1",
            name="ck_restaurants_confidence_score_range",
        ),
        Index("ix_restaurants_name", "name"),
        Index("ix_restaurants_normalized_name", "normalized_name"),
        Index("ix_restaurants_cuisine_type", "cuisine_type"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    cuisine_type: Mapped[str | None] = mapped_column(String(100))
    website_url: Mapped[str | None] = mapped_column(Text)
    yelp_id: Mapped[str | None] = mapped_column(String(255), unique=True)
    google_place_id: Mapped[str | None] = mapped_column(String(255), unique=True)
    osm_id: Mapped[str | None] = mapped_column(String(255), unique=True)
    confidence_score: Mapped[Decimal] = mapped_column(
        Numeric(5, 4),
        nullable=False,
        default=Decimal("0.0000"),
        server_default="0",
    )

    locations = relationship(
        "RestaurantLocation",
        back_populates="restaurant",
        cascade="all, delete-orphan",
    )
    menu_items = relationship("MenuItem", back_populates="restaurant", cascade="all, delete-orphan")
    source_pages = relationship("SourcePage", back_populates="restaurant")


class RestaurantLocation(TimestampMixin, Base):
    __tablename__ = "restaurant_locations"
    __table_args__ = (
        UniqueConstraint(
            "restaurant_id",
            "address",
            "city",
            "state",
            "zip_code",
            name="uq_restaurant_locations_restaurant_address",
        ),
        Index("ix_restaurant_locations_restaurant_id", "restaurant_id"),
        Index("ix_restaurant_locations_city_state_zip", "city", "state", "zip_code"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    restaurant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("restaurants.id", ondelete="CASCADE"),
        nullable=False,
    )
    address: Mapped[str] = mapped_column(String(255), nullable=False)
    city: Mapped[str] = mapped_column(String(120), nullable=False, default="San Antonio")
    state: Mapped[str] = mapped_column(String(2), nullable=False, default="TX")
    zip_code: Mapped[str | None] = mapped_column(String(20))
    latitude: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))
    longitude: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))
    phone: Mapped[str | None] = mapped_column(String(30))
    hours_json: Mapped[dict[str, Any] | None] = mapped_column(JSON)

    restaurant = relationship("Restaurant", back_populates="locations")
