# San Antonio Calorie Tracker

Calorie tracking app for common restaurants in San Antonio, Texas. The app emphasizes reliable
nutrition provenance, clear estimated-data labels, safe scraping review, and simple daily food logs.

## Stack

- Frontend: React, Vite, TypeScript, Tailwind CSS, React Router, TanStack Query
- Backend: FastAPI, Pydantic settings, SQLAlchemy, Alembic
- Database: PostgreSQL
- Deployment: Docker Compose with production-oriented backend and static frontend containers

## Repository Layout

- `apps/frontend` - React/Vite web app served by Nginx in Docker
- `apps/backend` - FastAPI API, SQLAlchemy models, Alembic migrations
- `packages/shared` - shared TypeScript API types
- `docker-compose.yml` - local Docker stack
- `docker-compose.prod.yml` - production Docker stack template
- `DEPLOYMENT.md` - deployment checklist and environment variable guide

## Local Setup

1. Copy environment defaults:

   ```sh
   cp .env.example .env
   ```

2. Install frontend dependencies:

   ```sh
   npm install
   ```

3. Install backend dependencies:

   ```sh
   cd apps/backend
   python -m venv .venv
   source .venv/bin/activate
   pip install -e ".[dev]"
   ```

4. Start PostgreSQL:

   ```sh
   docker compose up -d postgres
   ```

5. Run migrations and seed development data:

   ```sh
   cd apps/backend
   .venv/bin/alembic upgrade head
   .venv/bin/python -m app.db.seed
   ```

6. Run the backend:

   ```sh
   cd apps/backend
   .venv/bin/uvicorn app.main:app --reload
   ```

7. Run the frontend:

   ```sh
   npm run dev --workspace apps/frontend
   ```

The frontend runs at `http://localhost:5173`, and the backend runs at `http://localhost:8000`.

## Docker Setup

Run the local Docker stack:

```sh
docker compose up --build
```

The local stack starts PostgreSQL, builds the FastAPI backend, and serves the frontend through Nginx
on `http://localhost:5173`.

## Validation

Frontend:

```sh
cd apps/frontend
npm run lint
npm run typecheck
npm run test
npm run build
```

Backend:

```sh
cd apps/backend
.venv/bin/ruff check app tests
.venv/bin/pytest
.venv/bin/alembic upgrade head
.venv/bin/python -m compileall app
```

Workspace:

```sh
npm run lint
npm run typecheck
npm run test
npm run build
```

## Environment Variables

See `.env.example` for the complete set. Important production variables:

- `DATABASE_URL` - PostgreSQL connection string.
- `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` - database container settings.
- `ENVIRONMENT=production` - disables API docs and enables production security behavior.
- `FRONTEND_ORIGIN` - comma-separated allowed frontend origins for CORS.
- `ALLOWED_HOSTS` - comma-separated trusted backend hostnames.
- `VITE_API_BASE_URL` - API URL baked into the frontend build.
- `RATE_LIMIT_ENABLED`, `RATE_LIMIT_REQUESTS`, `RATE_LIMIT_WINDOW_SECONDS` - in-process API rate limit.
- `SECURITY_HEADERS_ENABLED` - enables API security headers.
- `FIRECRAWL_API_KEY` - optional scraping provider key; leave blank if unused.
- `LOCAL_USER_EMAIL` - local placeholder user until real authentication exists.

Do not commit real `.env` files or secrets.

## API Summary

- `GET /health` - backend and database health check.
- `GET /restaurants` - restaurant search with pagination and filters.
- `GET /restaurants/{id}` - restaurant details.
- `GET /restaurants/{id}/locations` - restaurant locations.
- `GET /restaurants/{id}/menu-items` - active menu items.
- `GET /menu-items/{id}` - menu item detail.
- `GET /menu-items/{id}/nutrition` - nutrition detail when available.
- `GET /food-logs/{date}` - daily food log.
- `POST /food-logs/{date}/items` - add menu item to log.
- `PATCH /food-log-items/{id}` - update logged quantity.
- `DELETE /food-log-items/{id}` - remove logged item.
- `POST /scrape-jobs` - scrape into source pages and review queue only.
- `GET /scrape-jobs/{id}` - scrape job status and extracted candidates.
- `GET /admin/review-queue` - pending scraped/user-submitted candidates.
- `PATCH /admin/review-queue/{id}` - edit candidate before approval.
- `POST /admin/review-queue/{id}/approve` - publish reviewed data.
- `POST /admin/review-queue/{id}/reject` - reject without publishing.
- `POST /menu-items/{id}/reports` - report incorrect nutrition.
- `GET /admin/user-reports` - list user reports for admin review.
- `PATCH /admin/user-reports/{id}` - update user report status.

## Safety Model

- Scraped data never goes directly into public menu items or nutrition facts.
- Scraped candidates are stored in `source_pages` and `review_queue` for admin review.
- User reports never automatically change public nutrition values.
- Estimated nutrition remains labeled as estimated in API responses and UI.
- Unknown-source nutrition is not styled or described as verified.
- Admin approvals, edits, and rejections are logged in `admin_action_logs`.

## Production Deployment

Use `DEPLOYMENT.md` for the deployment checklist. Minimal Docker Compose production flow:

```sh
cp .env.example .env.production
# Edit .env.production with real production values. Do not commit it.
docker compose --env-file .env.production -f docker-compose.prod.yml up --build -d
```

After deployment:

```sh
curl https://your-api.example.com/health
```

## Phase Scope

The MVP phases through Phase 9 are implemented. Authentication, role-based authorization, managed
scraping workers, observability dashboards, and external production infrastructure are intentionally
left as post-MVP work.
