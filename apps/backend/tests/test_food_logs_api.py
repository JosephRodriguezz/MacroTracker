from collections.abc import Generator
from decimal import Decimal
from uuid import UUID

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.session import get_db
from app.main import app
from app.models import Base, MenuItem, NutritionFact, Restaurant, SourceType
from app.services.food_logs import nutrition_totals_for_item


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


def make_client() -> tuple[TestClient, UUID, UUID]:
    session_factory = make_session_factory()

    with session_factory() as session:
        restaurant = Restaurant(
            name="Food Log Test Restaurant",
            normalized_name="food-log-test-restaurant",
            cuisine_type="Test",
        )
        complete_item = MenuItem(
            restaurant=restaurant,
            name="Complete Nutrition Item",
            normalized_name="complete-nutrition-item",
            category="Test",
            source_type=SourceType.ESTIMATED,
        )
        complete_item.nutrition_facts = NutritionFact(
            serving_size="1 item",
            calories=100,
            protein_g=Decimal("10.00"),
            carbs_g=Decimal("20.00"),
            fat_g=Decimal("5.00"),
            sodium_mg=Decimal("300.00"),
            fiber_g=Decimal("4.00"),
            is_estimated=True,
        )
        no_nutrition_item = MenuItem(
            restaurant=restaurant,
            name="No Nutrition Item",
            normalized_name="no-nutrition-item",
            category="Test",
            source_type=SourceType.UNKNOWN,
        )
        session.add_all([restaurant, complete_item, no_nutrition_item])
        session.commit()
        complete_item_id = complete_item.id
        no_nutrition_item_id = no_nutrition_item.id

    def override_get_db() -> Generator[Session, None, None]:
        with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app), complete_item_id, no_nutrition_item_id


def decimal_value(value: str | int | float) -> Decimal:
    return Decimal(str(value))


def test_nutrition_totals_for_item_multiply_by_quantity() -> None:
    nutrition = NutritionFact(
        calories=125,
        protein_g=Decimal("7.50"),
        carbs_g=Decimal("12.25"),
        fat_g=Decimal("3.00"),
        sodium_mg=Decimal("410.00"),
        fiber_g=Decimal("2.50"),
    )

    totals = nutrition_totals_for_item(nutrition, Decimal("2.5"))

    assert totals["calories"] == Decimal("312.5")
    assert totals["protein_g"] == Decimal("18.750")
    assert totals["carbs_g"] == Decimal("30.625")
    assert totals["fat_g"] == Decimal("7.500")
    assert totals["sodium_mg"] == Decimal("1025.000")
    assert totals["fiber_g"] == Decimal("6.250")


def test_daily_food_log_adds_items_and_calculates_totals() -> None:
    client, menu_item_id, no_nutrition_item_id = make_client()
    try:
        first_response = client.post(
            "/food-logs/2026-05-15/items",
            json={"menu_item_id": str(menu_item_id), "quantity": "2.5"},
        )
        second_response = client.post(
            "/food-logs/2026-05-15/items",
            json={"menu_item_id": str(no_nutrition_item_id), "quantity": "3"},
        )
        get_response = client.get("/food-logs/2026-05-15")
    finally:
        app.dependency_overrides.clear()

    assert first_response.status_code == 201
    assert second_response.status_code == 201
    assert get_response.status_code == 200

    data = get_response.json()
    assert len(data["items"]) == 2
    assert decimal_value(data["totals"]["calories"]) == Decimal("250.0")
    assert decimal_value(data["totals"]["protein_g"]) == Decimal("25.000")
    assert decimal_value(data["totals"]["carbs_g"]) == Decimal("50.000")
    assert decimal_value(data["totals"]["fat_g"]) == Decimal("12.500")
    assert decimal_value(data["totals"]["sodium_mg"]) == Decimal("750.000")
    assert decimal_value(data["totals"]["fiber_g"]) == Decimal("10.000")


def test_duplicate_add_increments_quantity_and_patch_recalculates() -> None:
    client, menu_item_id, _ = make_client()
    try:
        client.post(
            "/food-logs/2026-05-15/items",
            json={"menu_item_id": str(menu_item_id), "quantity": "1"},
        )
        duplicate_response = client.post(
            "/food-logs/2026-05-15/items",
            json={"menu_item_id": str(menu_item_id), "quantity": "0.5"},
        )
        item_id = duplicate_response.json()["items"][0]["id"]
        patch_response = client.patch(
            f"/food-log-items/{item_id}",
            json={"quantity": "3"},
        )
        get_response = client.get("/food-logs/2026-05-15")
    finally:
        app.dependency_overrides.clear()

    assert duplicate_response.status_code == 201
    assert decimal_value(duplicate_response.json()["items"][0]["quantity"]) == Decimal("1.50")
    assert patch_response.status_code == 200
    assert decimal_value(patch_response.json()["quantity"]) == Decimal("3.00")
    assert decimal_value(get_response.json()["totals"]["calories"]) == Decimal("300.00")


def test_delete_food_log_item_removes_totals() -> None:
    client, menu_item_id, _ = make_client()
    try:
        add_response = client.post(
            "/food-logs/2026-05-15/items",
            json={"menu_item_id": str(menu_item_id), "quantity": "2"},
        )
        item_id = add_response.json()["items"][0]["id"]
        delete_response = client.delete(f"/food-log-items/{item_id}")
        get_response = client.get("/food-logs/2026-05-15")
    finally:
        app.dependency_overrides.clear()

    assert delete_response.status_code == 204
    data = get_response.json()
    assert data["items"] == []
    assert decimal_value(data["totals"]["calories"]) == Decimal("0")
