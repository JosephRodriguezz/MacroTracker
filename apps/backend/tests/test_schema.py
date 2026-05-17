from datetime import date
from decimal import Decimal

from sqlalchemy import create_engine, event, inspect
from sqlalchemy.orm import Session

from app.db.seed import seed_development_data
from app.models import (
    Base,
    FoodLog,
    FoodLogItem,
    MenuItem,
    NutritionFact,
    Restaurant,
    RestaurantLocation,
    ReviewQueueItem,
    ReviewStatus,
    ScrapeJob,
    SourcePage,
    SourceType,
    User,
    UserReport,
)

EXPECTED_TABLES = {
    "admin_action_logs",
    "users",
    "restaurants",
    "restaurant_locations",
    "menu_items",
    "nutrition_facts",
    "source_pages",
    "scrape_jobs",
    "food_logs",
    "food_log_items",
    "user_reports",
    "review_queue",
}


def make_engine():
    engine = create_engine("sqlite+pysqlite:///:memory:")

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, connection_record) -> None:
        del connection_record
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    return engine


def test_metadata_defines_phase_2_tables_constraints_and_indexes() -> None:
    engine = make_engine()
    Base.metadata.create_all(engine)
    inspector = inspect(engine)

    assert set(inspector.get_table_names()) == EXPECTED_TABLES

    for table_name in EXPECTED_TABLES:
        primary_key = inspector.get_pk_constraint(table_name)
        assert primary_key["constrained_columns"] == ["id"]
        columns = {column["name"] for column in inspector.get_columns(table_name)}
        assert {"created_at", "updated_at"}.issubset(columns)

    restaurant_location_fks = inspector.get_foreign_keys("restaurant_locations")
    assert restaurant_location_fks[0]["referred_table"] == "restaurants"

    food_log_item_fks = {
        foreign_key["referred_table"] for foreign_key in inspector.get_foreign_keys("food_log_items")
    }
    assert food_log_item_fks == {"food_logs", "menu_items"}

    menu_item_indexes = {index["name"] for index in inspector.get_indexes("menu_items")}
    assert {"ix_menu_items_normalized_name", "ix_menu_items_source_type"}.issubset(
        menu_item_indexes
    )

    review_constraints = inspector.get_check_constraints("review_queue")
    assert any("status" in constraint["sqltext"] for constraint in review_constraints)
    assert any("source_type" in constraint["sqltext"] for constraint in review_constraints)


def test_core_schema_relationships_accept_valid_records() -> None:
    engine = make_engine()
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        user = User(email="dev@example.com", display_name="Dev User")
        restaurant = Restaurant(
            name="Test Restaurant",
            normalized_name="test-restaurant",
            cuisine_type="Test",
            confidence_score=Decimal("0.9500"),
        )
        location = RestaurantLocation(
            restaurant=restaurant,
            address="100 Test St",
            city="San Antonio",
            state="TX",
            zip_code="78205",
        )
        menu_item = MenuItem(
            restaurant=restaurant,
            name="Test Item",
            normalized_name="test-item",
            category="Entree",
            source_type=SourceType.UNKNOWN,
        )
        nutrition = NutritionFact(
            menu_item=menu_item,
            serving_size="1 item",
            calories=0,
            is_estimated=True,
        )
        source_page = SourcePage(
            restaurant=restaurant,
            url="https://example.test/menu",
            source_type=SourceType.UNKNOWN,
            raw_content="<html></html>",
        )
        scrape_job = ScrapeJob(source_page=source_page, target_url=source_page.url)
        review_item = ReviewQueueItem(
            source_page=source_page,
            scrape_job=scrape_job,
            menu_item=menu_item,
            proposed_name="Test Item",
            status=ReviewStatus.PENDING,
            source_type=SourceType.SCRAPED_OFFICIAL,
            raw_payload={"name": "Test Item"},
        )
        report = UserReport(
            user=user,
            menu_item=menu_item,
            report_type="nutrition_incorrect",
            notes="Development test report",
        )
        food_log = FoodLog(user=user, log_date=date(2026, 5, 15))
        food_log_item = FoodLogItem(food_log=food_log, menu_item=menu_item, quantity=Decimal("1"))

        session.add_all(
            [
                user,
                restaurant,
                location,
                menu_item,
                nutrition,
                source_page,
                scrape_job,
                review_item,
                report,
                food_log,
                food_log_item,
            ]
        )
        session.commit()

        assert restaurant.locations[0].address == "100 Test St"
        assert menu_item.nutrition_facts.calories == 0
        assert source_page.review_queue_items[0].status is ReviewStatus.PENDING
        assert user.food_logs[0].items[0].menu_item is menu_item
        assert user.reports[0].menu_item is menu_item


def test_development_seed_data_is_idempotent() -> None:
    engine = make_engine()
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        seed_development_data(session)
        seed_development_data(session)

        restaurant_count = session.query(Restaurant).count()
        menu_item_count = session.query(MenuItem).count()
        source_page_count = session.query(SourcePage).count()

    assert restaurant_count == 3
    assert menu_item_count == 3
    assert source_page_count == 3
