from collections.abc import Generator
from decimal import Decimal
from uuid import UUID

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.session import get_db
from app.main import app
from app.models import (
    AdminActionLog,
    Base,
    MenuItem,
    NutritionFact,
    Restaurant,
    ReviewQueueItem,
    ReviewStatus,
    SourcePage,
    SourceType,
)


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


def make_client() -> tuple[TestClient, sessionmaker[Session], UUID, UUID]:
    session_factory = make_session_factory()
    with session_factory() as session:
        restaurant = Restaurant(
            name="Admin Review Restaurant",
            normalized_name="admin-review-restaurant",
            cuisine_type="Test",
        )
        source_page = SourcePage(
            restaurant=restaurant,
            url="https://example.test/nutrition",
            title="Official Nutrition",
            source_type=SourceType.SCRAPED_OFFICIAL,
            raw_content="Chicken Bowl - 550 calories protein 32g",
        )
        pending_item = ReviewQueueItem(
            source_page=source_page,
            proposed_name="Chicken Bowl",
            proposed_nutrition_json={
                "calories": 550,
                "protein_g": "32",
                "carbs_g": None,
                "fat_g": None,
                "sodium_mg": None,
                "fiber_g": None,
                "is_estimated": False,
            },
            raw_payload={
                "raw_text": "Chicken Bowl - 550 calories protein 32g",
                "source_url": "https://example.test/nutrition",
                "extraction_confidence": "0.70",
            },
            source_type=SourceType.SCRAPED_OFFICIAL,
        )
        reject_item = ReviewQueueItem(
            source_page=source_page,
            proposed_name="Bad Item",
            proposed_nutrition_json={"calories": None, "is_estimated": False},
            raw_payload={"raw_text": "Bad Item", "extraction_confidence": "0.20"},
            source_type=SourceType.UNKNOWN,
        )
        session.add_all([restaurant, source_page, pending_item, reject_item])
        session.commit()
        pending_item_id = pending_item.id
        reject_item_id = reject_item.id

    def override_get_db() -> Generator[Session, None, None]:
        with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app), session_factory, pending_item_id, reject_item_id


def approval_payload() -> dict[str, object]:
    return {
        "proposed_name": "Chicken Bowl Edited",
        "category": "Bowls",
        "description": "Reviewed against source page.",
        "price_cents": None,
        "source_type": "verified_official",
        "confidence_score": "0.95",
        "decision_notes": "Official page reviewed.",
        "proposed_nutrition": {
            "serving_size": "1 bowl",
            "calories": 555,
            "protein_g": "33",
            "carbs_g": "60",
            "fat_g": "18",
            "sodium_mg": "900",
            "fiber_g": "8",
            "is_estimated": False,
            "source_url": "https://example.test/nutrition",
        },
    }


def test_pending_review_queue_shows_source_context() -> None:
    client, _, _, _ = make_client()
    try:
        response = client.get("/admin/review-queue")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 2
    item = next(item for item in data["items"] if item["proposed_name"] == "Chicken Bowl")
    assert item["source_url"] == "https://example.test/nutrition"
    assert item["raw_source_text"] == "Chicken Bowl - 550 calories protein 32g"
    assert item["extraction_confidence"] == "0.70"
    assert item["restaurant_name"] == "Admin Review Restaurant"


def test_approval_publishes_menu_item_and_nutrition_with_action_log() -> None:
    client, session_factory, pending_item_id, _ = make_client()
    try:
        response = client.post(
            f"/admin/review-queue/{pending_item_id}/approve",
            json=approval_payload(),
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "approved"
    assert data["menu_item_id"] is not None
    assert data["action_logs"][0]["action"] == "approve"

    with session_factory() as session:
        review_item = session.get(ReviewQueueItem, pending_item_id)
        assert review_item is not None
        assert review_item.status is ReviewStatus.APPROVED
        assert session.query(AdminActionLog).count() == 1

        menu_item = session.get(MenuItem, review_item.menu_item_id)
        assert menu_item is not None
        assert menu_item.name == "Chicken Bowl Edited"
        assert menu_item.source_type is SourceType.VERIFIED_OFFICIAL
        assert menu_item.confidence_score == Decimal("0.9500")

        nutrition = session.query(NutritionFact).filter_by(menu_item_id=menu_item.id).one()
        assert nutrition.calories == 555
        assert nutrition.protein_g == Decimal("33.00")
        assert nutrition.is_estimated is False
        assert nutrition.verified_at is not None


def test_reject_logs_action_without_publishing() -> None:
    client, session_factory, _, reject_item_id = make_client()
    try:
        response = client.post(
            f"/admin/review-queue/{reject_item_id}/reject",
            json={"decision_notes": "Could not verify against source."},
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json()["status"] == "rejected"

    with session_factory() as session:
        review_item = session.get(ReviewQueueItem, reject_item_id)
        assert review_item is not None
        assert review_item.status is ReviewStatus.REJECTED
        assert review_item.menu_item_id is None
        assert session.query(AdminActionLog).count() == 1
        assert session.query(MenuItem).count() == 0
        assert session.query(NutritionFact).count() == 0


def test_estimated_approval_marks_nutrition_estimated() -> None:
    client, session_factory, pending_item_id, _ = make_client()
    payload = approval_payload()
    payload["source_type"] = "estimated"
    nutrition = payload["proposed_nutrition"]
    assert isinstance(nutrition, dict)
    nutrition["is_estimated"] = True

    try:
        response = client.post(f"/admin/review-queue/{pending_item_id}/approve", json=payload)
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    with session_factory() as session:
        nutrition_fact = session.query(NutritionFact).one()
        menu_item = session.query(MenuItem).one()
        assert nutrition_fact.is_estimated is True
        assert menu_item.source_type is SourceType.ESTIMATED
