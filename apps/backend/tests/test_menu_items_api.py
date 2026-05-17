from collections.abc import Generator
from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.seed import seed_development_data
from app.db.session import get_db
from app.main import app
from app.models import Base, MenuItem, NutritionFact, Restaurant, SourceType


def make_session_factory() -> sessionmaker[Session]:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, connection_record) -> None:
        del connection_record
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine, autocommit=False, autoflush=False)


def make_client() -> TestClient:
    session_factory = make_session_factory()

    with session_factory() as session:
        seed_development_data(session)
        restaurant = session.scalar(
            select(Restaurant).where(Restaurant.normalized_name == "the-cove")
        )
        assert restaurant is not None

        estimated_item = MenuItem(
            restaurant_id=restaurant.id,
            name="Estimated Test Item",
            normalized_name="estimated-test-item",
            category="Test Nutrition",
            source_type=SourceType.ESTIMATED,
            source_url="https://example.test/estimated",
            confidence_score=Decimal("0.2500"),
        )
        estimated_item.nutrition_facts = NutritionFact(
            serving_size="1 item",
            calories=500,
            protein_g=Decimal("20.00"),
            carbs_g=Decimal("50.00"),
            fat_g=Decimal("18.00"),
            sodium_mg=Decimal("700.00"),
            is_estimated=True,
            source_url="https://example.test/estimated-nutrition",
        )

        unknown_item = MenuItem(
            restaurant_id=restaurant.id,
            name="Unknown Source Test Item",
            normalized_name="unknown-source-test-item",
            category="Test Nutrition",
            source_type=SourceType.UNKNOWN,
            source_url="https://example.test/unknown",
            confidence_score=Decimal("0.1000"),
        )
        unknown_item.nutrition_facts = NutritionFact(
            serving_size="1 item",
            calories=300,
            protein_g=Decimal("10.00"),
            carbs_g=Decimal("30.00"),
            fat_g=Decimal("12.00"),
            is_estimated=False,
        )

        session.add_all([estimated_item, unknown_item])
        session.commit()

    def override_get_db() -> Generator[Session, None, None]:
        with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)


def test_restaurant_menu_items_include_nutrition_summary_and_source_type() -> None:
    client = make_client()
    try:
        restaurant_response = client.get("/restaurants", params={"search": "the cove"})
        restaurant_id = restaurant_response.json()["items"][0]["id"]
        response = client.get(f"/restaurants/{restaurant_id}/menu-items")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    items = response.json()
    names = {item["name"] for item in items}
    assert "Seed menu item pending verification" in names
    assert "Estimated Test Item" in names

    seed_item = next(item for item in items if item["name"] == "Seed menu item pending verification")
    assert seed_item["source_type"] == "unknown"
    assert seed_item["nutrition_summary"] == {
        "has_nutrition": False,
        "calories": None,
        "is_estimated": None,
        "source_type": "unknown",
        "source_url": "https://thecove.us/",
    }

    estimated_item = next(item for item in items if item["name"] == "Estimated Test Item")
    assert estimated_item["nutrition_summary"]["has_nutrition"] is True
    assert estimated_item["nutrition_summary"]["calories"] == 500
    assert estimated_item["nutrition_summary"]["is_estimated"] is True


def test_menu_item_detail_and_missing_nutrition_response() -> None:
    client = make_client()
    try:
        restaurant_response = client.get("/restaurants", params={"search": "the cove"})
        restaurant_id = restaurant_response.json()["items"][0]["id"]
        menu_response = client.get(f"/restaurants/{restaurant_id}/menu-items")
        seed_item_id = next(
            item["id"]
            for item in menu_response.json()
            if item["name"] == "Seed menu item pending verification"
        )
        detail_response = client.get(f"/menu-items/{seed_item_id}")
        nutrition_response = client.get(f"/menu-items/{seed_item_id}/nutrition")
    finally:
        app.dependency_overrides.clear()

    assert detail_response.status_code == 200
    assert detail_response.json()["nutrition_summary"]["has_nutrition"] is False
    assert nutrition_response.status_code == 404
    assert nutrition_response.json()["detail"] == "Nutrition facts not available for this menu item"


def test_nutrition_response_labels_estimated_data_clearly() -> None:
    client = make_client()
    try:
        restaurant_response = client.get("/restaurants", params={"search": "the cove"})
        restaurant_id = restaurant_response.json()["items"][0]["id"]
        menu_response = client.get(f"/restaurants/{restaurant_id}/menu-items")
        estimated_item_id = next(
            item["id"] for item in menu_response.json() if item["name"] == "Estimated Test Item"
        )
        response = client.get(f"/menu-items/{estimated_item_id}/nutrition")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    data = response.json()
    assert data["calories"] == 500
    assert data["protein_g"] == "20.00"
    assert data["carbs_g"] == "50.00"
    assert data["fat_g"] == "18.00"
    assert data["metadata"]["source_type"] == "estimated"
    assert data["metadata"]["is_estimated"] is True
    assert data["metadata"]["label"] == "Estimated"
    assert "approximate" in data["metadata"]["warning"]
    assert data["metadata"]["source_url"] == "https://example.test/estimated-nutrition"


def test_unknown_source_nutrition_does_not_look_verified() -> None:
    client = make_client()
    try:
        restaurant_response = client.get("/restaurants", params={"search": "the cove"})
        restaurant_id = restaurant_response.json()["items"][0]["id"]
        menu_response = client.get(f"/restaurants/{restaurant_id}/menu-items")
        unknown_item_id = next(
            item["id"] for item in menu_response.json() if item["name"] == "Unknown Source Test Item"
        )
        response = client.get(f"/menu-items/{unknown_item_id}/nutrition")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    metadata = response.json()["metadata"]
    assert metadata["source_type"] == "unknown"
    assert metadata["is_estimated"] is False
    assert metadata["label"] == "Unknown source"
    assert metadata["warning"] == "Unknown source nutrition is not verified."
