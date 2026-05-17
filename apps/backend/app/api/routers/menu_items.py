from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import MenuItem, NutritionFact, SourceType
from app.schemas.entities import (
    MenuItemDetailRead,
    MenuItemNutritionSummary,
    NutritionDisplayMetadata,
    NutritionFactDetailRead,
)
from app.services.menu_items import get_menu_item, get_menu_item_nutrition

router = APIRouter(prefix="/menu-items", tags=["menu-items"])


@router.get("/{menu_item_id}", response_model=MenuItemDetailRead)
def read_menu_item(menu_item_id: UUID, db: Session = Depends(get_db)) -> MenuItemDetailRead:
    menu_item = get_menu_item(db, menu_item_id)
    return to_menu_item_detail(menu_item)


@router.get("/{menu_item_id}/nutrition", response_model=NutritionFactDetailRead)
def read_menu_item_nutrition(
    menu_item_id: UUID,
    db: Session = Depends(get_db),
) -> NutritionFactDetailRead:
    menu_item, nutrition = get_menu_item_nutrition(db, menu_item_id)
    return to_nutrition_detail(menu_item, nutrition)


def to_menu_item_detail(menu_item: MenuItem) -> MenuItemDetailRead:
    return MenuItemDetailRead(
        id=menu_item.id,
        restaurant_id=menu_item.restaurant_id,
        restaurant_name=menu_item.restaurant.name if menu_item.restaurant else None,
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


def to_nutrition_detail(menu_item: MenuItem, nutrition: NutritionFact) -> NutritionFactDetailRead:
    return NutritionFactDetailRead(
        id=nutrition.id,
        menu_item_id=nutrition.menu_item_id,
        serving_size=nutrition.serving_size,
        calories=nutrition.calories,
        protein_g=nutrition.protein_g,
        carbs_g=nutrition.carbs_g,
        fat_g=nutrition.fat_g,
        saturated_fat_g=nutrition.saturated_fat_g,
        trans_fat_g=nutrition.trans_fat_g,
        fiber_g=nutrition.fiber_g,
        sugar_g=nutrition.sugar_g,
        sodium_mg=nutrition.sodium_mg,
        cholesterol_mg=nutrition.cholesterol_mg,
        is_estimated=nutrition.is_estimated,
        source_url=nutrition.source_url,
        verified_at=nutrition.verified_at,
        created_at=nutrition.created_at,
        updated_at=nutrition.updated_at,
        metadata=build_nutrition_metadata(menu_item, nutrition),
    )


def build_nutrition_summary(menu_item: MenuItem) -> MenuItemNutritionSummary:
    nutrition = menu_item.nutrition_facts
    if nutrition is None:
        return MenuItemNutritionSummary(
            has_nutrition=False,
            calories=None,
            is_estimated=None,
            source_type=menu_item.source_type,
            source_url=menu_item.source_url,
        )

    return MenuItemNutritionSummary(
        has_nutrition=True,
        calories=nutrition.calories,
        is_estimated=nutrition.is_estimated,
        source_type=menu_item.source_type,
        source_url=nutrition.source_url or menu_item.source_url,
    )


def build_nutrition_metadata(
    menu_item: MenuItem,
    nutrition: NutritionFact,
) -> NutritionDisplayMetadata:
    source_url = nutrition.source_url or menu_item.source_url
    if nutrition.is_estimated:
        label = "Estimated"
        warning = "Estimated nutrition must be treated as approximate."
    elif menu_item.source_type == SourceType.VERIFIED_OFFICIAL:
        label = "Verified official"
        warning = None
    elif menu_item.source_type == SourceType.SCRAPED_OFFICIAL:
        label = "Official source, pending review context"
        warning = "Scraped official data should be reviewed before being treated as verified."
    elif menu_item.source_type == SourceType.USER_SUBMITTED:
        label = "User submitted"
        warning = "User submitted nutrition is not verified."
    else:
        label = "Unknown source"
        warning = "Unknown source nutrition is not verified."

    return NutritionDisplayMetadata(
        source_type=menu_item.source_type,
        is_estimated=nutrition.is_estimated,
        label=label,
        warning=warning,
        source_url=source_url,
        confidence_score=menu_item.confidence_score,
    )
