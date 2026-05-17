"""Create Phase 2 core schema.

Revision ID: 0001_phase_2_core_schema
Revises:
Create Date: 2026-05-15 19:45:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001_phase_2_core_schema"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SOURCE_TYPES = ("verified_official", "scraped_official", "estimated", "user_submitted", "unknown")
REVIEW_STATUSES = ("pending", "approved", "rejected", "needs_changes")
SCRAPE_JOB_STATUSES = ("queued", "running", "succeeded", "failed")
USER_REPORT_STATUSES = ("open", "reviewed", "resolved", "dismissed")


def source_type_enum() -> sa.Enum:
    return sa.Enum(
        *SOURCE_TYPES,
        name="source_type",
        native_enum=False,
        create_constraint=True,
        length=32,
    )


def review_status_enum() -> sa.Enum:
    return sa.Enum(
        *REVIEW_STATUSES,
        name="review_status",
        native_enum=False,
        create_constraint=True,
        length=32,
    )


def scrape_job_status_enum() -> sa.Enum:
    return sa.Enum(
        *SCRAPE_JOB_STATUSES,
        name="scrape_job_status",
        native_enum=False,
        create_constraint=True,
        length=32,
    )


def user_report_status_enum() -> sa.Enum:
    return sa.Enum(
        *USER_REPORT_STATUSES,
        name="user_report_status",
        native_enum=False,
        create_constraint=True,
        length=32,
    )


def timestamp_columns() -> tuple[sa.Column, sa.Column]:
    return (
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("display_name", sa.String(length=120), nullable=True),
        sa.Column("is_admin", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        *timestamp_columns(),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email", name="uq_users_email"),
    )
    op.create_index("ix_users_email", "users", ["email"])

    op.create_table(
        "restaurants",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("normalized_name", sa.String(length=255), nullable=False),
        sa.Column("cuisine_type", sa.String(length=100), nullable=True),
        sa.Column("website_url", sa.Text(), nullable=True),
        sa.Column("yelp_id", sa.String(length=255), nullable=True),
        sa.Column("google_place_id", sa.String(length=255), nullable=True),
        sa.Column("osm_id", sa.String(length=255), nullable=True),
        sa.Column("confidence_score", sa.Numeric(5, 4), server_default="0", nullable=False),
        *timestamp_columns(),
        sa.CheckConstraint(
            "confidence_score >= 0 AND confidence_score <= 1",
            name="ck_restaurants_confidence_score_range",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("google_place_id", name="uq_restaurants_google_place_id"),
        sa.UniqueConstraint("normalized_name", name="uq_restaurants_normalized_name"),
        sa.UniqueConstraint("osm_id", name="uq_restaurants_osm_id"),
        sa.UniqueConstraint("yelp_id", name="uq_restaurants_yelp_id"),
    )
    op.create_index("ix_restaurants_cuisine_type", "restaurants", ["cuisine_type"])
    op.create_index("ix_restaurants_name", "restaurants", ["name"])
    op.create_index("ix_restaurants_normalized_name", "restaurants", ["normalized_name"])

    op.create_table(
        "restaurant_locations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("restaurant_id", sa.Uuid(), nullable=False),
        sa.Column("address", sa.String(length=255), nullable=False),
        sa.Column("city", sa.String(length=120), nullable=False),
        sa.Column("state", sa.String(length=2), nullable=False),
        sa.Column("zip_code", sa.String(length=20), nullable=True),
        sa.Column("latitude", sa.Numeric(9, 6), nullable=True),
        sa.Column("longitude", sa.Numeric(9, 6), nullable=True),
        sa.Column("phone", sa.String(length=30), nullable=True),
        sa.Column("hours_json", sa.JSON(), nullable=True),
        *timestamp_columns(),
        sa.ForeignKeyConstraint(["restaurant_id"], ["restaurants.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "restaurant_id",
            "address",
            "city",
            "state",
            "zip_code",
            name="uq_restaurant_locations_restaurant_address",
        ),
    )
    op.create_index(
        "ix_restaurant_locations_city_state_zip",
        "restaurant_locations",
        ["city", "state", "zip_code"],
    )
    op.create_index(
        "ix_restaurant_locations_restaurant_id",
        "restaurant_locations",
        ["restaurant_id"],
    )

    op.create_table(
        "menu_items",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("restaurant_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("normalized_name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("category", sa.String(length=120), nullable=True),
        sa.Column("price_cents", sa.Integer(), nullable=True),
        sa.Column("source_type", source_type_enum(), server_default="unknown", nullable=False),
        sa.Column("source_url", sa.Text(), nullable=True),
        sa.Column("confidence_score", sa.Numeric(5, 4), server_default="0", nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        *timestamp_columns(),
        sa.CheckConstraint("price_cents IS NULL OR price_cents >= 0", name="ck_menu_items_price_cents"),
        sa.CheckConstraint(
            "confidence_score >= 0 AND confidence_score <= 1",
            name="ck_menu_items_confidence_score_range",
        ),
        sa.ForeignKeyConstraint(["restaurant_id"], ["restaurants.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "restaurant_id",
            "normalized_name",
            "category",
            name="uq_menu_items_restaurant_normalized_category",
        ),
    )
    op.create_index("ix_menu_items_is_active", "menu_items", ["is_active"])
    op.create_index("ix_menu_items_normalized_name", "menu_items", ["normalized_name"])
    op.create_index("ix_menu_items_restaurant_id", "menu_items", ["restaurant_id"])
    op.create_index("ix_menu_items_source_type", "menu_items", ["source_type"])

    op.create_table(
        "nutrition_facts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("menu_item_id", sa.Uuid(), nullable=False),
        sa.Column("serving_size", sa.String(length=120), nullable=True),
        sa.Column("calories", sa.Integer(), nullable=True),
        sa.Column("protein_g", sa.Numeric(8, 2), nullable=True),
        sa.Column("carbs_g", sa.Numeric(8, 2), nullable=True),
        sa.Column("fat_g", sa.Numeric(8, 2), nullable=True),
        sa.Column("saturated_fat_g", sa.Numeric(8, 2), nullable=True),
        sa.Column("trans_fat_g", sa.Numeric(8, 2), nullable=True),
        sa.Column("fiber_g", sa.Numeric(8, 2), nullable=True),
        sa.Column("sugar_g", sa.Numeric(8, 2), nullable=True),
        sa.Column("sodium_mg", sa.Numeric(10, 2), nullable=True),
        sa.Column("cholesterol_mg", sa.Numeric(10, 2), nullable=True),
        sa.Column("is_estimated", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("source_url", sa.Text(), nullable=True),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        *timestamp_columns(),
        sa.CheckConstraint("calories IS NULL OR calories >= 0", name="ck_nutrition_facts_calories"),
        sa.CheckConstraint("protein_g IS NULL OR protein_g >= 0", name="ck_nutrition_facts_protein_g"),
        sa.CheckConstraint("carbs_g IS NULL OR carbs_g >= 0", name="ck_nutrition_facts_carbs_g"),
        sa.CheckConstraint("fat_g IS NULL OR fat_g >= 0", name="ck_nutrition_facts_fat_g"),
        sa.CheckConstraint("sodium_mg IS NULL OR sodium_mg >= 0", name="ck_nutrition_facts_sodium_mg"),
        sa.ForeignKeyConstraint(["menu_item_id"], ["menu_items.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("menu_item_id", name="uq_nutrition_facts_menu_item_id"),
    )
    op.create_index("ix_nutrition_facts_is_estimated", "nutrition_facts", ["is_estimated"])
    op.create_index("ix_nutrition_facts_menu_item_id", "nutrition_facts", ["menu_item_id"])

    op.create_table(
        "source_pages",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("restaurant_id", sa.Uuid(), nullable=True),
        sa.Column("url", sa.Text(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=True),
        sa.Column("source_type", source_type_enum(), server_default="unknown", nullable=False),
        sa.Column("content_hash", sa.String(length=128), nullable=True),
        sa.Column("raw_content", sa.Text(), nullable=True),
        sa.Column("fetched_at", sa.DateTime(timezone=True), nullable=True),
        *timestamp_columns(),
        sa.ForeignKeyConstraint(["restaurant_id"], ["restaurants.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("url", name="uq_source_pages_url"),
    )
    op.create_index("ix_source_pages_restaurant_id", "source_pages", ["restaurant_id"])
    op.create_index("ix_source_pages_source_type", "source_pages", ["source_type"])

    op.create_table(
        "scrape_jobs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("source_page_id", sa.Uuid(), nullable=True),
        sa.Column("target_url", sa.Text(), nullable=False),
        sa.Column("status", scrape_job_status_enum(), server_default="queued", nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("result_summary", sa.JSON(), nullable=True),
        *timestamp_columns(),
        sa.ForeignKeyConstraint(["source_page_id"], ["source_pages.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_scrape_jobs_source_page_id", "scrape_jobs", ["source_page_id"])
    op.create_index("ix_scrape_jobs_status", "scrape_jobs", ["status"])

    op.create_table(
        "food_logs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("log_date", sa.Date(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        *timestamp_columns(),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "log_date", name="uq_food_logs_user_date"),
    )
    op.create_index("ix_food_logs_log_date", "food_logs", ["log_date"])
    op.create_index("ix_food_logs_user_id", "food_logs", ["user_id"])

    op.create_table(
        "food_log_items",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("food_log_id", sa.Uuid(), nullable=False),
        sa.Column("menu_item_id", sa.Uuid(), nullable=False),
        sa.Column("quantity", sa.Numeric(8, 2), server_default="1", nullable=False),
        *timestamp_columns(),
        sa.CheckConstraint("quantity > 0", name="ck_food_log_items_quantity_positive"),
        sa.ForeignKeyConstraint(["food_log_id"], ["food_logs.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["menu_item_id"], ["menu_items.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_food_log_items_food_log_id", "food_log_items", ["food_log_id"])
    op.create_index("ix_food_log_items_menu_item_id", "food_log_items", ["menu_item_id"])

    op.create_table(
        "user_reports",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=True),
        sa.Column("menu_item_id", sa.Uuid(), nullable=False),
        sa.Column("report_type", sa.String(length=100), nullable=False),
        sa.Column("status", user_report_status_enum(), server_default="open", nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        *timestamp_columns(),
        sa.ForeignKeyConstraint(["menu_item_id"], ["menu_items.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_user_reports_menu_item_id", "user_reports", ["menu_item_id"])
    op.create_index("ix_user_reports_status", "user_reports", ["status"])
    op.create_index("ix_user_reports_user_id", "user_reports", ["user_id"])

    op.create_table(
        "review_queue",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("source_page_id", sa.Uuid(), nullable=True),
        sa.Column("scrape_job_id", sa.Uuid(), nullable=True),
        sa.Column("menu_item_id", sa.Uuid(), nullable=True),
        sa.Column("proposed_name", sa.String(length=255), nullable=True),
        sa.Column("proposed_nutrition_json", sa.JSON(), nullable=True),
        sa.Column("raw_payload", sa.JSON(), nullable=True),
        sa.Column("source_type", source_type_enum(), server_default="unknown", nullable=False),
        sa.Column("status", review_status_enum(), server_default="pending", nullable=False),
        sa.Column("reviewer_user_id", sa.Uuid(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("decision_notes", sa.Text(), nullable=True),
        *timestamp_columns(),
        sa.ForeignKeyConstraint(["menu_item_id"], ["menu_items.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["reviewer_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["scrape_job_id"], ["scrape_jobs.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["source_page_id"], ["source_pages.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_review_queue_scrape_job_id", "review_queue", ["scrape_job_id"])
    op.create_index("ix_review_queue_source_page_id", "review_queue", ["source_page_id"])
    op.create_index("ix_review_queue_source_type", "review_queue", ["source_type"])
    op.create_index("ix_review_queue_status", "review_queue", ["status"])


def downgrade() -> None:
    op.drop_table("review_queue")
    op.drop_table("user_reports")
    op.drop_table("food_log_items")
    op.drop_table("food_logs")
    op.drop_table("scrape_jobs")
    op.drop_table("source_pages")
    op.drop_table("nutrition_facts")
    op.drop_table("menu_items")
    op.drop_table("restaurant_locations")
    op.drop_table("restaurants")
    op.drop_table("users")
