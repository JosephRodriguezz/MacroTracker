from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import (
    AdminActionType,
    ReviewStatus,
    ScrapeJobStatus,
    SourceType,
    UserReportStatus,
)


class EntitySchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class TimestampedSchema(EntitySchema):
    created_at: datetime
    updated_at: datetime


class UserBase(EntitySchema):
    email: str = Field(max_length=320)
    display_name: str | None = Field(default=None, max_length=120)
    is_admin: bool = False


class UserCreate(UserBase):
    pass


class UserRead(UserBase, TimestampedSchema):
    id: UUID


class RestaurantBase(EntitySchema):
    name: str = Field(max_length=255)
    normalized_name: str = Field(max_length=255)
    cuisine_type: str | None = Field(default=None, max_length=100)
    website_url: str | None = None
    yelp_id: str | None = Field(default=None, max_length=255)
    google_place_id: str | None = Field(default=None, max_length=255)
    osm_id: str | None = Field(default=None, max_length=255)
    confidence_score: Decimal = Field(default=Decimal("0"), ge=0, le=1)


class RestaurantCreate(RestaurantBase):
    pass


class RestaurantRead(RestaurantBase, TimestampedSchema):
    id: UUID


class RestaurantSourceMetadata(EntitySchema):
    confidence_score: Decimal = Field(ge=0, le=1)
    source_types: list[SourceType]
    source_urls: list[str]


class RestaurantSearchItem(RestaurantRead):
    metadata: RestaurantSourceMetadata
    location_count: int = Field(ge=0)


class RestaurantDetailRead(RestaurantRead):
    metadata: RestaurantSourceMetadata
    location_count: int = Field(ge=0)


class RestaurantSearchResponse(EntitySchema):
    items: list[RestaurantSearchItem]
    total: int = Field(ge=0)
    page: int = Field(ge=1)
    page_size: int = Field(ge=1)
    pages: int = Field(ge=0)


class RestaurantLocationBase(EntitySchema):
    restaurant_id: UUID
    address: str = Field(max_length=255)
    city: str = Field(default="San Antonio", max_length=120)
    state: str = Field(default="TX", min_length=2, max_length=2)
    zip_code: str | None = Field(default=None, max_length=20)
    latitude: Decimal | None = None
    longitude: Decimal | None = None
    phone: str | None = Field(default=None, max_length=30)
    hours_json: dict[str, Any] | None = None


class RestaurantLocationCreate(RestaurantLocationBase):
    pass


class RestaurantLocationRead(RestaurantLocationBase, TimestampedSchema):
    id: UUID


class MenuItemBase(EntitySchema):
    restaurant_id: UUID
    name: str = Field(max_length=255)
    normalized_name: str = Field(max_length=255)
    description: str | None = None
    category: str | None = Field(default=None, max_length=120)
    price_cents: int | None = Field(default=None, ge=0)
    source_type: SourceType = SourceType.UNKNOWN
    source_url: str | None = None
    confidence_score: Decimal = Field(default=Decimal("0"), ge=0, le=1)
    is_active: bool = True


class MenuItemCreate(MenuItemBase):
    pass


class MenuItemRead(MenuItemBase, TimestampedSchema):
    id: UUID


class MenuItemNutritionSummary(EntitySchema):
    has_nutrition: bool
    calories: int | None = Field(default=None, ge=0)
    is_estimated: bool | None = None
    source_type: SourceType
    source_url: str | None = None


class MenuItemListItem(MenuItemRead):
    nutrition_summary: MenuItemNutritionSummary


class MenuItemDetailRead(MenuItemRead):
    restaurant_name: str | None = None
    nutrition_summary: MenuItemNutritionSummary


class NutritionFactBase(EntitySchema):
    menu_item_id: UUID
    serving_size: str | None = Field(default=None, max_length=120)
    calories: int | None = Field(default=None, ge=0)
    protein_g: Decimal | None = Field(default=None, ge=0)
    carbs_g: Decimal | None = Field(default=None, ge=0)
    fat_g: Decimal | None = Field(default=None, ge=0)
    saturated_fat_g: Decimal | None = Field(default=None, ge=0)
    trans_fat_g: Decimal | None = Field(default=None, ge=0)
    fiber_g: Decimal | None = Field(default=None, ge=0)
    sugar_g: Decimal | None = Field(default=None, ge=0)
    sodium_mg: Decimal | None = Field(default=None, ge=0)
    cholesterol_mg: Decimal | None = Field(default=None, ge=0)
    is_estimated: bool = False
    source_url: str | None = None
    verified_at: datetime | None = None


class NutritionFactCreate(NutritionFactBase):
    pass


class NutritionFactRead(NutritionFactBase, TimestampedSchema):
    id: UUID


class NutritionDisplayMetadata(EntitySchema):
    source_type: SourceType
    is_estimated: bool
    label: str
    warning: str | None = None
    source_url: str | None = None
    confidence_score: Decimal = Field(ge=0, le=1)


class NutritionFactDetailRead(NutritionFactRead):
    metadata: NutritionDisplayMetadata


class SourcePageBase(EntitySchema):
    restaurant_id: UUID | None = None
    url: str
    title: str | None = Field(default=None, max_length=255)
    source_type: SourceType = SourceType.UNKNOWN
    content_hash: str | None = Field(default=None, max_length=128)
    raw_content: str | None = None
    fetched_at: datetime | None = None


class SourcePageCreate(SourcePageBase):
    pass


class SourcePageRead(SourcePageBase, TimestampedSchema):
    id: UUID


class ScrapeJobBase(EntitySchema):
    source_page_id: UUID | None = None
    target_url: str
    status: ScrapeJobStatus = ScrapeJobStatus.QUEUED
    started_at: datetime | None = None
    completed_at: datetime | None = None
    error_message: str | None = None
    result_summary: dict[str, Any] | None = None


class ScrapeJobCreate(ScrapeJobBase):
    pass


class ScrapeJobRead(ScrapeJobBase, TimestampedSchema):
    id: UUID


class ScrapeJobCreateRequest(EntitySchema):
    target_url: str
    restaurant_id: UUID | None = None
    provider: str = Field(default="firecrawl", pattern="^(firecrawl|crawl4ai)$")
    source_type: SourceType = SourceType.UNKNOWN


class ScrapeJobDetailRead(ScrapeJobRead):
    source_page: SourcePageRead | None = None
    review_queue_items: list["ReviewQueueItemRead"] = []


class FoodLogBase(EntitySchema):
    user_id: UUID
    log_date: date
    notes: str | None = None


class FoodLogCreate(FoodLogBase):
    pass


class FoodLogRead(FoodLogBase, TimestampedSchema):
    id: UUID


class FoodLogItemBase(EntitySchema):
    food_log_id: UUID
    menu_item_id: UUID
    quantity: Decimal = Field(default=Decimal("1"), gt=0)


class FoodLogItemCreate(FoodLogItemBase):
    pass


class FoodLogItemRead(FoodLogItemBase, TimestampedSchema):
    id: UUID


class FoodLogItemAddRequest(EntitySchema):
    menu_item_id: UUID
    quantity: Decimal = Field(default=Decimal("1"), gt=0)


class FoodLogItemPatchRequest(EntitySchema):
    quantity: Decimal = Field(gt=0)


class FoodLogTotals(EntitySchema):
    calories: Decimal = Field(ge=0)
    protein_g: Decimal = Field(ge=0)
    carbs_g: Decimal = Field(ge=0)
    fat_g: Decimal = Field(ge=0)
    sodium_mg: Decimal = Field(ge=0)
    fiber_g: Decimal = Field(ge=0)


class FoodLogItemReadDetail(TimestampedSchema):
    id: UUID
    food_log_id: UUID
    menu_item_id: UUID
    menu_item_name: str
    restaurant_id: UUID | None = None
    category: str | None = None
    quantity: Decimal = Field(gt=0)
    totals: FoodLogTotals
    has_nutrition: bool
    source_type: SourceType | None = None


class FoodLogDayRead(TimestampedSchema):
    id: UUID
    log_date: date
    totals: FoodLogTotals
    items: list[FoodLogItemReadDetail]


class UserReportBase(EntitySchema):
    user_id: UUID | None = None
    menu_item_id: UUID
    report_type: str = Field(max_length=100)
    status: UserReportStatus = UserReportStatus.OPEN
    notes: str | None = None


class UserReportCreate(UserReportBase):
    pass


class UserReportRead(UserReportBase, TimestampedSchema):
    id: UUID


class UserReportCreateRequest(EntitySchema):
    report_type: str = Field(max_length=100, pattern="^(incorrect_calories|incorrect_macros|other)$")
    notes: str | None = Field(default=None, max_length=1000)


class UserReportStatusUpdateRequest(EntitySchema):
    status: UserReportStatus
    notes: str | None = Field(default=None, max_length=1000)


class UserReportDetailRead(UserReportRead):
    menu_item_name: str
    restaurant_name: str | None = None
    current_calories: int | None = None
    current_protein_g: Decimal | None = None
    current_carbs_g: Decimal | None = None
    current_fat_g: Decimal | None = None
    source_type: SourceType


class UserReportListResponse(EntitySchema):
    items: list[UserReportDetailRead]
    total: int = Field(ge=0)
    page: int = Field(ge=1)
    page_size: int = Field(ge=1)
    pages: int = Field(ge=0)


class ReviewQueueItemBase(EntitySchema):
    source_page_id: UUID | None = None
    scrape_job_id: UUID | None = None
    menu_item_id: UUID | None = None
    proposed_name: str | None = Field(default=None, max_length=255)
    proposed_nutrition_json: dict[str, Any] | None = None
    raw_payload: dict[str, Any] | None = None
    source_type: SourceType = SourceType.UNKNOWN
    status: ReviewStatus = ReviewStatus.PENDING
    reviewer_user_id: UUID | None = None
    reviewed_at: datetime | None = None
    decision_notes: str | None = None


class ReviewQueueItemCreate(ReviewQueueItemBase):
    pass


class ReviewQueueItemRead(ReviewQueueItemBase, TimestampedSchema):
    id: UUID


class ReviewQueueNutritionEdit(EntitySchema):
    serving_size: str | None = Field(default=None, max_length=120)
    calories: int | None = Field(default=None, ge=0)
    protein_g: Decimal | None = Field(default=None, ge=0)
    carbs_g: Decimal | None = Field(default=None, ge=0)
    fat_g: Decimal | None = Field(default=None, ge=0)
    saturated_fat_g: Decimal | None = Field(default=None, ge=0)
    trans_fat_g: Decimal | None = Field(default=None, ge=0)
    fiber_g: Decimal | None = Field(default=None, ge=0)
    sugar_g: Decimal | None = Field(default=None, ge=0)
    sodium_mg: Decimal | None = Field(default=None, ge=0)
    cholesterol_mg: Decimal | None = Field(default=None, ge=0)
    is_estimated: bool = False
    source_url: str | None = None


class AdminReviewItemEditRequest(EntitySchema):
    proposed_name: str | None = Field(default=None, min_length=1, max_length=255)
    category: str | None = Field(default=None, max_length=120)
    description: str | None = None
    price_cents: int | None = Field(default=None, ge=0)
    source_type: SourceType
    confidence_score: Decimal | None = Field(default=None, ge=0, le=1)
    proposed_nutrition: ReviewQueueNutritionEdit
    decision_notes: str | None = None
    admin_user_id: UUID | None = None


class AdminReviewDecisionRequest(AdminReviewItemEditRequest):
    pass


class AdminReviewRejectRequest(EntitySchema):
    decision_notes: str = Field(min_length=1)
    admin_user_id: UUID | None = None


class AdminActionLogRead(TimestampedSchema):
    id: UUID
    review_queue_item_id: UUID
    admin_user_id: UUID | None = None
    action: AdminActionType
    notes: str | None = None
    payload: dict[str, Any] | None = None


class AdminReviewQueueItemRead(ReviewQueueItemRead):
    source_page: SourcePageRead | None = None
    action_logs: list[AdminActionLogRead] = []
    source_url: str | None = None
    raw_source_text: str | None = None
    extraction_confidence: Decimal | None = Field(default=None, ge=0, le=1)
    restaurant_name: str | None = None


class AdminReviewQueueResponse(EntitySchema):
    items: list[AdminReviewQueueItemRead]
    total: int = Field(ge=0)
    page: int = Field(ge=1)
    page_size: int = Field(ge=1)
    pages: int = Field(ge=0)
