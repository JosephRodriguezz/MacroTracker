# PLANS.md

## Build Strategy

This app must be built in phases. Do not build everything at once.

Each phase must be completed, tested, and documented before moving to the next phase.

---

## Phase 1: Foundation

Goal:
Create the basic monorepo, Docker setup, backend app, frontend app, and PostgreSQL database.

Deliverables:
- Monorepo structure
- Docker Compose
- FastAPI backend
- React/Vite frontend
- PostgreSQL service
- Health check endpoint
- Basic README
- Linting and formatting setup

Acceptance Criteria:
- Frontend runs locally
- Backend runs locally
- Database connects successfully
- Health endpoint returns success
- Docker Compose starts all services
- Tests pass

---

## Phase 2: Database Schema

Goal:
Create the core database schema.

Required tables:
- users
- restaurants
- restaurant_locations
- menu_items
- nutrition_facts
- source_pages
- scrape_jobs
- food_logs
- food_log_items
- user_reports
- review_queue

Acceptance Criteria:
- Alembic migrations exist
- All tables have UUID primary keys
- Foreign keys are enforced
- Common search fields are indexed
- Seed data exists for development
- Tests verify table creation and relationships

---

## Phase 3: Restaurant Search

Goal:
Allow users to search restaurants in San Antonio.

Required features:
- Search by restaurant name
- Filter by cuisine/category
- View restaurant detail page
- View locations
- View data source status

Acceptance Criteria:
- API supports paginated restaurant search
- Frontend search page works
- Empty/loading/error states exist
- Seed restaurants appear correctly
- Tests pass

---

## Phase 4: Menu and Nutrition

Goal:
Display menu items and nutrition facts.

Required features:
- Menu item list by restaurant
- Nutrition detail page
- Verified vs estimated label
- Calories and macros display
- Source URL shown when available

Acceptance Criteria:
- Users can view menu items
- Nutrition facts are displayed clearly
- Estimated items are visibly labeled
- API validates all data
- Tests pass

---

## Phase 5: Food Logging

Goal:
Allow users to track daily intake.

Required features:
- Add menu item to daily log
- Set quantity
- View daily totals
- Track calories, protein, carbs, fat, sodium, fiber
- Remove log item
- Update quantity

Acceptance Criteria:
- Daily log works by date
- Totals calculate correctly
- Duplicate items can be added or quantity updated
- Tests verify nutrition calculations

---

## Phase 6: Scraping Pipeline

Goal:
Create a safe data ingestion system.

Required features:
- Create scrape jobs
- Store raw scraped page content
- Extract candidate menu items
- Extract possible nutrition facts
- Save results to review queue
- Do not publish automatically

Acceptance Criteria:
- Scraped data goes to review queue
- Admin can approve/reject data
- Raw source is stored
- Source URL is attached
- Failed scrape jobs log errors
- Tests pass

---

## Phase 7: Admin Review Dashboard

Goal:
Allow manual review of scraped/user-submitted data.

Required features:
- View pending nutrition items
- Compare extracted data with source page
- Approve item
- Reject item
- Edit item before approval
- Mark item as verified or estimated

Acceptance Criteria:
- No scraped data becomes public without approval
- Admin actions are logged
- UI is clear and safe
- Tests pass

---

## Phase 8: User Reports

Goal:
Allow users to report incorrect nutrition data.

Required features:
- Report incorrect calories/macros
- Optional user note
- Link report to menu item
- Admin can review reports

Acceptance Criteria:
- Reports save correctly
- Reports appear in admin dashboard
- User cannot spam unlimited reports
- Tests pass

---

## Phase 9: Polish and Deployment

Goal:
Prepare for production.

Required features:
- Production Docker config
- Environment variable documentation
- Error handling
- Logging
- Rate limiting
- Security headers
- Final README
- Deployment guide

Acceptance Criteria:
- App builds successfully
- Backend tests pass
- Frontend tests pass
- No secrets in repo
- README explains setup clearly
