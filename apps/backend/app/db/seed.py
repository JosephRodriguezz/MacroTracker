from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_session_factory
from app.models import MenuItem, Restaurant, RestaurantLocation, SourcePage, SourceType


SEED_RESTAURANTS = [
    {
        "name": "The Cove",
        "normalized_name": "the-cove",
        "cuisine_type": "American",
        "website_url": "https://thecove.us/",
        "confidence_score": Decimal("0.9000"),
        "locations": [
            {
                "address": "606 W Cypress St",
                "city": "San Antonio",
                "state": "TX",
                "zip_code": "78212",
            }
        ],
        "menu_items": [
            {
                "name": "Seed menu item pending verification",
                "normalized_name": "seed-menu-item-pending-verification",
                "category": "Unverified",
                "description": "Development placeholder. Nutrition facts are not available.",
            }
        ],
    },
    {
        "name": "Mi Tierra Cafe y Panaderia",
        "normalized_name": "mi-tierra-cafe-y-panaderia",
        "cuisine_type": "Mexican",
        "website_url": "https://www.mitierracafe.com/",
        "confidence_score": Decimal("0.9000"),
        "locations": [
            {
                "address": "218 Produce Row",
                "city": "San Antonio",
                "state": "TX",
                "zip_code": "78207",
            }
        ],
        "menu_items": [
            {
                "name": "Seed menu item pending verification",
                "normalized_name": "seed-menu-item-pending-verification",
                "category": "Unverified",
                "description": "Development placeholder. Nutrition facts are not available.",
            }
        ],
    },
    {
        "name": "Beto's Alt-Mex",
        "normalized_name": "betos-alt-mex",
        "cuisine_type": "Mexican",
        "website_url": "https://betosaltmex.com/",
        "confidence_score": Decimal("0.8500"),
        "locations": [
            {
                "address": "8142 Broadway",
                "city": "San Antonio",
                "state": "TX",
                "zip_code": "78209",
            }
        ],
        "menu_items": [
            {
                "name": "Seed menu item pending verification",
                "normalized_name": "seed-menu-item-pending-verification",
                "category": "Unverified",
                "description": "Development placeholder. Nutrition facts are not available.",
            }
        ],
    },
]


def seed_development_data(db: Session) -> None:
    for restaurant_data in SEED_RESTAURANTS:
        existing_restaurant = db.scalar(
            select(Restaurant).where(
                Restaurant.normalized_name == restaurant_data["normalized_name"],
            )
        )
        location_data = restaurant_data["locations"]
        menu_item_data = restaurant_data["menu_items"]
        restaurant_values = {
            key: value
            for key, value in restaurant_data.items()
            if key not in {"locations", "menu_items"}
        }

        if existing_restaurant is None:
            restaurant = Restaurant(**restaurant_values)
            restaurant.locations = [RestaurantLocation(**location) for location in location_data]
            db.add(restaurant)
        else:
            restaurant = existing_restaurant

        if restaurant.website_url is not None and not restaurant.source_pages:
            restaurant.source_pages.append(
                SourcePage(
                    url=restaurant.website_url,
                    title=f"{restaurant.name} website",
                    source_type=SourceType.UNKNOWN,
                )
            )

        existing_menu_names = {menu_item.normalized_name for menu_item in restaurant.menu_items}
        for menu_item in menu_item_data:
            if menu_item["normalized_name"] in existing_menu_names:
                continue
            restaurant.menu_items.append(
                MenuItem(
                    **menu_item,
                    source_type=SourceType.UNKNOWN,
                    source_url=restaurant.website_url,
                    confidence_score=restaurant.confidence_score,
                )
            )

    db.commit()


def main() -> None:
    session_factory = get_session_factory()
    with session_factory() as db:
        seed_development_data(db)


if __name__ == "__main__":
    main()
