from collections.abc import Generator

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.session import get_db
from app.main import app
from app.models import Base, MenuItem, NutritionFact, Restaurant, ReviewQueueItem, SourcePage
from app.services.scraping_providers import ScrapedPage, ScrapeProviderError


class SuccessfulProvider:
    name = "firecrawl"

    def scrape(self, url: str) -> ScrapedPage:
        return ScrapedPage(
            url=url,
            title="Official nutrition page",
            markdown=(
                "# Official Nutrition\n"
                "Chicken Bowl - 550 calories protein 32g carbs 60g fat 18g sodium 900mg fiber 8g\n"
                "Kids Taco - estimated 220 calories protein 10g\n"
            ),
        )


class FailedProvider:
    name = "firecrawl"

    def scrape(self, url: str) -> ScrapedPage:
        raise ScrapeProviderError("provider timeout")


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


def make_client(monkeypatch, provider) -> tuple[TestClient, sessionmaker[Session], Restaurant]:
    session_factory = make_session_factory()
    with session_factory() as session:
        restaurant = Restaurant(
            name="Scrape Test Restaurant",
            normalized_name="scrape-test-restaurant",
            cuisine_type="Test",
        )
        session.add(restaurant)
        session.commit()
        session.refresh(restaurant)
        restaurant_id = restaurant.id

    def override_get_db() -> Generator[Session, None, None]:
        with session_factory() as session:
            yield session

    monkeypatch.setattr("app.services.scraping.get_scrape_provider", lambda provider_name: provider)
    app.dependency_overrides[get_db] = override_get_db

    with session_factory() as session:
        restaurant = session.get(Restaurant, restaurant_id)
        assert restaurant is not None
        return TestClient(app), session_factory, restaurant


def test_scrape_job_stores_raw_source_and_review_items_without_publishing(monkeypatch) -> None:
    client, session_factory, restaurant = make_client(monkeypatch, SuccessfulProvider())
    try:
        response = client.post(
            "/scrape-jobs",
            json={
                "target_url": "https://example.test/nutrition",
                "restaurant_id": str(restaurant.id),
                "provider": "firecrawl",
                "source_type": "unknown",
            },
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "succeeded"
    assert data["result_summary"]["candidate_count"] == 2
    assert data["result_summary"]["review_queue_only"] is True
    assert data["result_summary"]["published"] is False
    assert data["source_page"]["raw_content"].startswith("# Official Nutrition")
    assert data["source_page"]["url"] == "https://example.test/nutrition"
    assert data["source_page"]["fetched_at"] is not None

    review_items = sorted(data["review_queue_items"], key=lambda item: item["proposed_name"])
    assert [item["proposed_name"] for item in review_items] == ["Chicken Bowl", "Kids Taco"]

    chicken = review_items[0]
    assert chicken["status"] == "pending"
    assert chicken["source_type"] == "scraped_official"
    assert chicken["proposed_nutrition_json"] == {
        "calories": 550,
        "protein_g": "32",
        "carbs_g": "60",
        "fat_g": "18",
        "sodium_mg": "900",
        "fiber_g": "8",
        "is_estimated": False,
    }
    assert chicken["raw_payload"]["source_url"] == "https://example.test/nutrition"
    assert chicken["raw_payload"]["extraction_confidence"] is not None
    assert chicken["raw_payload"]["requires_admin_approval"] is True
    assert chicken["raw_payload"]["publish_automatically"] is False

    taco = review_items[1]
    assert taco["source_type"] == "estimated"
    assert taco["proposed_nutrition_json"]["calories"] == 220
    assert taco["proposed_nutrition_json"]["carbs_g"] is None
    assert taco["proposed_nutrition_json"]["is_estimated"] is True

    with session_factory() as session:
        assert session.query(SourcePage).count() == 1
        assert session.query(ReviewQueueItem).count() == 2
        assert session.query(MenuItem).count() == 0
        assert session.query(NutritionFact).count() == 0


def test_failed_scrape_job_logs_error_without_review_items(monkeypatch) -> None:
    client, session_factory, restaurant = make_client(monkeypatch, FailedProvider())
    try:
        response = client.post(
            "/scrape-jobs",
            json={
                "target_url": "https://example.test/fail",
                "restaurant_id": str(restaurant.id),
                "provider": "firecrawl",
            },
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "failed"
    assert data["error_message"] == "provider timeout"
    assert data["result_summary"]["error"] == "provider timeout"
    assert data["result_summary"]["candidate_count"] == 0
    assert data["review_queue_items"] == []

    with session_factory() as session:
        assert session.query(SourcePage).count() == 0
        assert session.query(ReviewQueueItem).count() == 0
        assert session.query(MenuItem).count() == 0
        assert session.query(NutritionFact).count() == 0
