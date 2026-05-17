from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from hashlib import sha256
import re
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import (
    Restaurant,
    ReviewQueueItem,
    ScrapeJob,
    ScrapeJobStatus,
    SourcePage,
    SourceType,
)
from app.services.scraping_providers import ScrapeProvider, ScrapeProviderError, get_scrape_provider

CALORIES_RE = re.compile(r"(?P<value>\d{1,5})\s*(?:calories|cal|kcal)\b", re.IGNORECASE)
NUTRIENT_RE = re.compile(
    r"(?P<label>protein|carbs|carbohydrates|fat|sodium|fiber)\s*:?\s*(?P<value>\d+(?:\.\d+)?)\s*(?P<unit>g|mg)?",
    re.IGNORECASE,
)
PRICE_RE = re.compile(r"\$\s*\d+(?:\.\d{2})?")


@dataclass(frozen=True)
class CandidateNutrition:
    calories: int | None = None
    protein_g: Decimal | None = None
    carbs_g: Decimal | None = None
    fat_g: Decimal | None = None
    sodium_mg: Decimal | None = None
    fiber_g: Decimal | None = None
    is_estimated: bool = False


@dataclass(frozen=True)
class CandidateMenuItem:
    name: str
    raw_text: str
    confidence: Decimal
    source_type: SourceType
    nutrition: CandidateNutrition


def create_and_run_scrape_job(
    db: Session,
    *,
    target_url: str,
    restaurant_id: UUID | None,
    provider_name: str,
    requested_source_type: SourceType,
    provider: ScrapeProvider | None = None,
) -> ScrapeJob:
    if restaurant_id is not None:
        restaurant = db.get(Restaurant, restaurant_id)
        if restaurant is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Restaurant not found",
            )

    scrape_job = ScrapeJob(target_url=target_url, status=ScrapeJobStatus.QUEUED)
    db.add(scrape_job)
    db.flush()

    provider = provider or get_scrape_provider(provider_name)
    started_at = datetime.now(UTC)
    scrape_job.status = ScrapeJobStatus.RUNNING
    scrape_job.started_at = started_at
    scrape_job.result_summary = {"provider": provider.name}
    db.commit()

    try:
        scraped_page = provider.scrape(target_url)
        fetched_at = datetime.now(UTC)
        source_page = upsert_source_page(
            db,
            restaurant_id=restaurant_id,
            url=scraped_page.url,
            title=scraped_page.title,
            raw_content=scraped_page.markdown,
            source_type=requested_source_type,
            fetched_at=fetched_at,
        )
        scrape_job.source_page_id = source_page.id

        candidates = extract_candidate_menu_items(
            scraped_page.markdown,
            requested_source_type=requested_source_type,
        )
        review_items = [
            build_review_queue_item(
                source_page=source_page,
                scrape_job=scrape_job,
                candidate=candidate,
                target_url=target_url,
                fetched_at=fetched_at,
            )
            for candidate in candidates
        ]
        db.add_all(review_items)

        scrape_job.status = ScrapeJobStatus.SUCCEEDED
        scrape_job.completed_at = datetime.now(UTC)
        scrape_job.error_message = None
        scrape_job.result_summary = {
            "provider": provider.name,
            "source_url": source_page.url,
            "candidate_count": len(review_items),
            "review_queue_only": True,
            "published": False,
        }
        db.commit()
    except (ScrapeProviderError, ValueError) as exc:
        scrape_job.status = ScrapeJobStatus.FAILED
        scrape_job.completed_at = datetime.now(UTC)
        scrape_job.error_message = str(exc)
        scrape_job.result_summary = {
            "provider": provider.name,
            "source_url": target_url,
            "candidate_count": 0,
            "review_queue_only": True,
            "published": False,
            "error": str(exc),
        }
        db.commit()

    return get_scrape_job(db, scrape_job.id)


def get_scrape_job(db: Session, scrape_job_id: UUID) -> ScrapeJob:
    scrape_job = db.scalar(
        select(ScrapeJob)
        .options(
            selectinload(ScrapeJob.source_page),
            selectinload(ScrapeJob.review_queue_items),
        )
        .where(ScrapeJob.id == scrape_job_id)
    )
    if scrape_job is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scrape job not found",
        )
    return scrape_job


def upsert_source_page(
    db: Session,
    *,
    restaurant_id: UUID | None,
    url: str,
    title: str | None,
    raw_content: str,
    source_type: SourceType,
    fetched_at: datetime,
) -> SourcePage:
    if not raw_content.strip():
        raise ValueError("Scraped page content was empty")

    source_page = db.scalar(select(SourcePage).where(SourcePage.url == url))
    content_hash = sha256(raw_content.encode("utf-8")).hexdigest()
    if source_page is None:
        source_page = SourcePage(url=url)
        db.add(source_page)

    source_page.restaurant_id = restaurant_id
    source_page.title = title
    source_page.source_type = source_type
    source_page.content_hash = content_hash
    source_page.raw_content = raw_content
    source_page.fetched_at = fetched_at
    db.flush()
    return source_page


def extract_candidate_menu_items(
    raw_content: str,
    *,
    requested_source_type: SourceType,
) -> list[CandidateMenuItem]:
    candidates: list[CandidateMenuItem] = []
    seen_names: set[str] = set()
    for line in raw_content.splitlines():
        cleaned_line = normalize_line(line)
        if not should_consider_line(cleaned_line):
            continue

        name = extract_candidate_name(cleaned_line)
        normalized_name = name.casefold()
        if not name or normalized_name in seen_names:
            continue

        nutrition = extract_nutrition(cleaned_line)
        confidence = calculate_extraction_confidence(cleaned_line, nutrition)
        source_type = infer_candidate_source_type(
            cleaned_line,
            raw_content=raw_content,
            requested_source_type=requested_source_type,
            is_estimated=nutrition.is_estimated,
        )
        candidates.append(
            CandidateMenuItem(
                name=name,
                raw_text=cleaned_line,
                confidence=confidence,
                source_type=source_type,
                nutrition=nutrition,
            )
        )
        seen_names.add(normalized_name)

    return candidates


def normalize_line(line: str) -> str:
    return re.sub(r"\s+", " ", line.strip(" -*\t"))


def should_consider_line(line: str) -> bool:
    if len(line) < 4:
        return False
    return bool(CALORIES_RE.search(line) or PRICE_RE.search(line))


def extract_candidate_name(line: str) -> str:
    name = re.split(r"\s[-|•]\s|\s{2,}|:", line, maxsplit=1)[0]
    name = CALORIES_RE.split(name, maxsplit=1)[0]
    name = PRICE_RE.split(name, maxsplit=1)[0]
    return name.strip(" -|•")


def extract_nutrition(line: str) -> CandidateNutrition:
    calories_match = CALORIES_RE.search(line)
    nutrients: dict[str, Decimal] = {}
    for match in NUTRIENT_RE.finditer(line):
        label = match.group("label").lower()
        if label == "carbohydrates":
            label = "carbs"
        nutrients[label] = Decimal(match.group("value"))

    is_estimated = "estimated" in line.casefold() or "estimate" in line.casefold()
    return CandidateNutrition(
        calories=int(calories_match.group("value")) if calories_match else None,
        protein_g=nutrients.get("protein"),
        carbs_g=nutrients.get("carbs"),
        fat_g=nutrients.get("fat"),
        sodium_mg=nutrients.get("sodium"),
        fiber_g=nutrients.get("fiber"),
        is_estimated=is_estimated,
    )


def calculate_extraction_confidence(line: str, nutrition: CandidateNutrition) -> Decimal:
    confidence = Decimal("0.35")
    if nutrition.calories is not None:
        confidence += Decimal("0.25")
    populated_macros = sum(
        value is not None
        for value in [
            nutrition.protein_g,
            nutrition.carbs_g,
            nutrition.fat_g,
            nutrition.sodium_mg,
            nutrition.fiber_g,
        ]
    )
    confidence += Decimal("0.05") * populated_macros
    if PRICE_RE.search(line):
        confidence += Decimal("0.10")
    return min(confidence, Decimal("0.95"))


def infer_candidate_source_type(
    line: str,
    *,
    raw_content: str,
    requested_source_type: SourceType,
    is_estimated: bool,
) -> SourceType:
    if is_estimated:
        return SourceType.ESTIMATED
    if requested_source_type in {SourceType.SCRAPED_OFFICIAL, SourceType.VERIFIED_OFFICIAL}:
        return requested_source_type
    official_text = f"{line}\n{raw_content[:1000]}".casefold()
    if "official" in official_text or "nutrition" in official_text:
        return SourceType.SCRAPED_OFFICIAL
    return SourceType.UNKNOWN


def build_review_queue_item(
    *,
    source_page: SourcePage,
    scrape_job: ScrapeJob,
    candidate: CandidateMenuItem,
    target_url: str,
    fetched_at: datetime,
) -> ReviewQueueItem:
    proposed_nutrition = candidate_nutrition_payload(candidate.nutrition)
    return ReviewQueueItem(
        source_page_id=source_page.id,
        scrape_job_id=scrape_job.id,
        proposed_name=candidate.name,
        proposed_nutrition_json=proposed_nutrition,
        raw_payload={
            "raw_text": candidate.raw_text,
            "source_url": source_page.url,
            "target_url": target_url,
            "fetched_at": fetched_at.isoformat(),
            "extraction_confidence": str(candidate.confidence),
            "requires_admin_approval": True,
            "publish_automatically": False,
        },
        source_type=candidate.source_type,
    )


def candidate_nutrition_payload(nutrition: CandidateNutrition) -> dict[str, object]:
    return {
        "calories": nutrition.calories,
        "protein_g": decimal_to_json(nutrition.protein_g),
        "carbs_g": decimal_to_json(nutrition.carbs_g),
        "fat_g": decimal_to_json(nutrition.fat_g),
        "sodium_mg": decimal_to_json(nutrition.sodium_mg),
        "fiber_g": decimal_to_json(nutrition.fiber_g),
        "is_estimated": nutrition.is_estimated,
    }


def decimal_to_json(value: Decimal | None) -> str | None:
    return str(value) if value is not None else None
