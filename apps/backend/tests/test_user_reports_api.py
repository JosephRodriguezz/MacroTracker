from collections.abc import Generator
from decimal import Decimal
from uuid import UUID

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.session import get_db
from app.main import app
from app.models import Base, MenuItem, NutritionFact, Restaurant, UserReport, UserReportStatus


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


def make_client() -> tuple[TestClient, sessionmaker[Session], UUID]:
    session_factory = make_session_factory()
    with session_factory() as session:
        restaurant = Restaurant(
            name="Report Test Restaurant",
            normalized_name="report-test-restaurant",
            cuisine_type="Test",
        )
        menu_item = MenuItem(
            restaurant=restaurant,
            name="Report Test Bowl",
            normalized_name="report-test-bowl",
            category="Bowls",
        )
        menu_item.nutrition_facts = NutritionFact(
            serving_size="1 bowl",
            calories=500,
            protein_g=Decimal("20.00"),
            carbs_g=Decimal("40.00"),
            fat_g=Decimal("15.00"),
        )
        session.add_all([restaurant, menu_item])
        session.commit()
        menu_item_id = menu_item.id

    def override_get_db() -> Generator[Session, None, None]:
        with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app), session_factory, menu_item_id


def test_create_user_report_links_menu_item_without_changing_nutrition() -> None:
    client, session_factory, menu_item_id = make_client()
    try:
        response = client.post(
            f"/menu-items/{menu_item_id}/reports",
            json={
                "report_type": "incorrect_calories",
                "notes": "The source page says this is closer to 450 calories.",
            },
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 201
    data = response.json()
    assert data["menu_item_id"] == str(menu_item_id)
    assert data["menu_item_name"] == "Report Test Bowl"
    assert data["report_type"] == "incorrect_calories"
    assert data["status"] == "open"
    assert data["current_calories"] == 500

    with session_factory() as session:
        assert session.query(UserReport).count() == 1
        nutrition = session.query(NutritionFact).one()
        assert nutrition.calories == 500


def test_duplicate_open_report_is_rejected_to_limit_spam() -> None:
    client, session_factory, menu_item_id = make_client()
    try:
        first_response = client.post(
            f"/menu-items/{menu_item_id}/reports",
            json={"report_type": "incorrect_macros", "notes": "Protein looks wrong."},
        )
        duplicate_response = client.post(
            f"/menu-items/{menu_item_id}/reports",
            json={"report_type": "incorrect_macros", "notes": "Submitting again."},
        )
    finally:
        app.dependency_overrides.clear()

    assert first_response.status_code == 201
    assert duplicate_response.status_code == 409
    assert "already exists" in duplicate_response.json()["detail"]

    with session_factory() as session:
        assert session.query(UserReport).count() == 1


def test_admin_lists_and_updates_report_status() -> None:
    client, session_factory, menu_item_id = make_client()
    try:
        create_response = client.post(
            f"/menu-items/{menu_item_id}/reports",
            json={"report_type": "other", "notes": "Serving size might be wrong."},
        )
        report_id = create_response.json()["id"]
        list_response = client.get("/admin/user-reports", params={"status": "open"})
        update_response = client.patch(
            f"/admin/user-reports/{report_id}",
            json={"status": "reviewed", "notes": "Checked by admin; needs source follow-up."},
        )
    finally:
        app.dependency_overrides.clear()

    assert list_response.status_code == 200
    data = list_response.json()
    assert data["total"] == 1
    assert data["items"][0]["menu_item_name"] == "Report Test Bowl"

    assert update_response.status_code == 200
    assert update_response.json()["status"] == "reviewed"
    assert "admin" in update_response.json()["notes"]

    with session_factory() as session:
        report = session.get(UserReport, UUID(report_id))
        assert report is not None
        assert report.status is UserReportStatus.REVIEWED
