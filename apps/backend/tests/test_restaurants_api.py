from collections.abc import Generator

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.seed import seed_development_data
from app.db.session import get_db
from app.main import app
from app.models import Base, MenuItem, Restaurant, SourceType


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
        betos = session.scalar(
            select(Restaurant).where(Restaurant.normalized_name == "betos-alt-mex")
        )
        assert betos is not None
        session.add(
            MenuItem(
                restaurant_id=betos.id,
                name="Test Taco",
                normalized_name="test-taco",
                category="Tacos",
                source_type=SourceType.UNKNOWN,
            )
        )
        session.commit()

    def override_get_db() -> Generator[Session, None, None]:
        with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)


def test_restaurant_search_returns_seeded_restaurants_with_metadata() -> None:
    client = make_client()
    try:
        response = client.get("/restaurants")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 3
    assert data["page"] == 1
    assert data["page_size"] == 20
    assert [item["name"] for item in data["items"]] == [
        "Beto's Alt-Mex",
        "Mi Tierra Cafe y Panaderia",
        "The Cove",
    ]
    assert data["items"][0]["metadata"]["source_types"] == ["unknown"]
    assert data["items"][0]["location_count"] == 1


def test_restaurant_search_supports_name_cuisine_category_and_pagination() -> None:
    client = make_client()
    try:
        name_response = client.get("/restaurants", params={"search": "mi tierra"})
        cuisine_response = client.get("/restaurants", params={"cuisine_type": "mexican"})
        category_response = client.get("/restaurants", params={"category": "tacos"})
        pagination_response = client.get("/restaurants", params={"page_size": 1, "page": 2})
        descending_response = client.get("/restaurants", params={"sort": "-name"})
    finally:
        app.dependency_overrides.clear()

    assert name_response.status_code == 200
    assert [item["name"] for item in name_response.json()["items"]] == [
        "Mi Tierra Cafe y Panaderia"
    ]

    assert cuisine_response.status_code == 200
    assert cuisine_response.json()["total"] == 2

    assert category_response.status_code == 200
    assert [item["name"] for item in category_response.json()["items"]] == ["Beto's Alt-Mex"]

    assert pagination_response.status_code == 200
    pagination_data = pagination_response.json()
    assert pagination_data["total"] == 3
    assert pagination_data["pages"] == 3
    assert pagination_data["items"][0]["name"] == "Mi Tierra Cafe y Panaderia"

    assert descending_response.status_code == 200
    assert descending_response.json()["items"][0]["name"] == "The Cove"


def test_restaurant_detail_and_locations_endpoints() -> None:
    client = make_client()
    try:
        search_response = client.get("/restaurants", params={"search": "the cove"})
        restaurant_id = search_response.json()["items"][0]["id"]
        detail_response = client.get(f"/restaurants/{restaurant_id}")
        locations_response = client.get(f"/restaurants/{restaurant_id}/locations")
        missing_response = client.get("/restaurants/00000000-0000-0000-0000-000000000000")
    finally:
        app.dependency_overrides.clear()

    assert detail_response.status_code == 200
    detail = detail_response.json()
    assert detail["name"] == "The Cove"
    assert detail["metadata"]["source_urls"] == ["https://thecove.us/"]

    assert locations_response.status_code == 200
    locations = locations_response.json()
    assert locations[0]["city"] == "San Antonio"
    assert locations[0]["state"] == "TX"

    assert missing_response.status_code == 404
