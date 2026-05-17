import uuid

from sqlalchemy import Boolean, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.mixins import TimestampMixin


class User(TimestampMixin, Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(320), nullable=False, unique=True, index=True)
    display_name: Mapped[str | None] = mapped_column(String(120))
    is_admin: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")

    food_logs = relationship("FoodLog", back_populates="user", cascade="all, delete-orphan")
    reports = relationship("UserReport", back_populates="user")
    reviewed_items = relationship("ReviewQueueItem", back_populates="reviewer")
    admin_action_logs = relationship("AdminActionLog", back_populates="admin_user")
