from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import ScrapeJob
from app.schemas.entities import ScrapeJobCreateRequest, ScrapeJobDetailRead
from app.services.scraping import create_and_run_scrape_job, get_scrape_job

router = APIRouter(prefix="/scrape-jobs", tags=["scrape-jobs"])


@router.post("", response_model=ScrapeJobDetailRead, status_code=201)
def create_scrape_job(
    payload: ScrapeJobCreateRequest,
    db: Session = Depends(get_db),
) -> ScrapeJobDetailRead:
    scrape_job = create_and_run_scrape_job(
        db,
        target_url=payload.target_url,
        restaurant_id=payload.restaurant_id,
        provider_name=payload.provider,
        requested_source_type=payload.source_type,
    )
    return scrape_job


@router.get("/{scrape_job_id}", response_model=ScrapeJobDetailRead)
def read_scrape_job(scrape_job_id: UUID, db: Session = Depends(get_db)) -> ScrapeJob:
    return get_scrape_job(db, scrape_job_id)
