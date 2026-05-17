from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import Restaurant
from app.schemas.entities import (
    MenuItemListItem,
    RestaurantDetailRead,
    RestaurantLocationRead,
    RestaurantSearchItem,
    RestaurantSearchResponse,
    RestaurantSourceMetadata,
)
from app.services.menu_items import list_restaurant_menu_items
from app.api.routers.menu_items import build_nutrition_summary
from app.services.restaurants import get_restaurant, get_restaurant_locations, list_restaurants

router = APIRouter(prefix="/restaurants", tags=["restaurants"])


@router.get("", response_model=RestaurantSearchResponse)
def search_restaurants(
    search: str | None = Query(default=None, min_length=1, max_length=120),
    cuisine_type: str | None = Query(default=None, min_length=1, max_length=100),
    category: str | None = Query(default=None, min_length=1, max_length=120),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    sort: Literal["name", "-name"] = "name",
    db: Session = Depends(get_db),
) -> RestaurantSearchResponse:
    restaurants, total = list_restaurants(
        db,
        search=search,
        cuisine_type=cuisine_type,
        category=category,
        page=page,
        page_size=page_size,
        sort=sort,
    )
    pages = (total + page_size - 1) // page_size if total else 0
    return RestaurantSearchResponse(
        items=[to_search_item(restaurant) for restaurant in restaurants],
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
    )


@router.get("/{restaurant_id}", response_model=RestaurantDetailRead)
def read_restaurant(restaurant_id: UUID, db: Session = Depends(get_db)) -> RestaurantDetailRead:
    restaurant = get_restaurant(db, restaurant_id)
    return RestaurantDetailRead(
        **restaurant_to_dict(restaurant),
        metadata=build_source_metadata(restaurant),
        location_count=len(restaurant.locations),
    )


@router.get("/{restaurant_id}/locations", response_model=list[RestaurantLocationRead])
def read_restaurant_locations(
    restaurant_id: UUID,
    db: Session = Depends(get_db),
) -> list[RestaurantLocationRead]:
    return get_restaurant_locations(db, restaurant_id)


@router.get("/{restaurant_id}/menu-items", response_model=list[MenuItemListItem])
def read_restaurant_menu_items(
    restaurant_id: UUID,
    db: Session = Depends(get_db),
) -> list[MenuItemListItem]:
    get_restaurant(db, restaurant_id)
    menu_items = list_restaurant_menu_items(db, restaurant_id)
    return [
        MenuItemListItem(
            id=menu_item.id,
            restaurant_id=menu_item.restaurant_id,
            name=menu_item.name,
            normalized_name=menu_item.normalized_name,
            description=menu_item.description,
            category=menu_item.category,
            price_cents=menu_item.price_cents,
            source_type=menu_item.source_type,
            source_url=menu_item.source_url,
            confidence_score=menu_item.confidence_score,
            is_active=menu_item.is_active,
            created_at=menu_item.created_at,
            updated_at=menu_item.updated_at,
            nutrition_summary=build_nutrition_summary(menu_item),
        )
        for menu_item in menu_items
    ]


def to_search_item(restaurant: Restaurant) -> RestaurantSearchItem:
    return RestaurantSearchItem(
        **restaurant_to_dict(restaurant),
        metadata=build_source_metadata(restaurant),
        location_count=len(restaurant.locations),
    )


def restaurant_to_dict(restaurant: Restaurant) -> dict[str, object]:
    return {
        "id": restaurant.id,
        "name": restaurant.name,
        "normalized_name": restaurant.normalized_name,
        "cuisine_type": restaurant.cuisine_type,
        "website_url": restaurant.website_url,
        "yelp_id": restaurant.yelp_id,
        "google_place_id": restaurant.google_place_id,
        "osm_id": restaurant.osm_id,
        "confidence_score": restaurant.confidence_score,
        "created_at": restaurant.created_at,
        "updated_at": restaurant.updated_at,
    }


def build_source_metadata(restaurant: Restaurant) -> RestaurantSourceMetadata:
    source_types = sorted({source_page.source_type for source_page in restaurant.source_pages})
    source_urls = sorted({source_page.url for source_page in restaurant.source_pages})
    return RestaurantSourceMetadata(
        confidence_score=restaurant.confidence_score,
        source_types=source_types,
        source_urls=source_urls,
    )
