# AGENTS.md

## Project Mission

This project is a calorie tracking app for common restaurants in San Antonio, Texas.

The main goal is to provide users with reliable restaurant menu nutrition data and a simple food logging experience.

Accuracy, maintainability, and safety are more important than speed.

## Global Rules

1. Do not invent nutrition data and present it as verified.
2. Every menu item must have a data source type:
   - verified_official
   - scraped_official
   - estimated
   - user_submitted
   - unknown
3. Estimated data must always be labeled clearly in the UI.
4. Scraped data must go through a review queue before becoming public.
5. Never hardcode secrets, API keys, database credentials, or tokens.
6. Use environment variables for all secrets.
7. Do not remove tests unless replacing them with better tests.
8. Do not make large unrelated changes in the same task.
9. Do not silently change the architecture without documenting why.
10. Prefer simple, boring, maintainable code over clever code.

## Code Quality Rules

- Use TypeScript on the frontend.
- Use Pydantic schemas on the backend.
- Validate all API inputs.
- Use database migrations for schema changes.
- Add indexes for commonly searched fields.
- Add unit tests for business logic.
- Add integration tests for API endpoints.
- Use clear names for tables, routes, variables, and components.
- Keep functions small and focused.
- Avoid duplicated logic.

## Frontend Rules

- Use React functional components.
- Use TypeScript types for all props and API responses.
- Use TanStack Query for server state.
- Use simple, accessible UI components.
- Use loading, empty, and error states for every data-fetching screen.
- The app must work well on mobile.
- Do not expose internal database IDs unnecessarily in the UI.

## Backend Rules

- Use FastAPI routers by domain.
- Use SQLAlchemy models.
- Use Alembic migrations.
- Use Pydantic request/response schemas.
- Validate all user input.
- Return consistent error responses.
- Add pagination to list endpoints.
- Never return raw stack traces to the frontend.
- Keep scraping jobs separate from user-facing API routes.

## Database Rules

- Use UUID primary keys.
- Use created_at and updated_at timestamps.
- Enforce foreign keys.
- Use unique constraints where needed.
- Add indexes for restaurant name, location, menu item name, and source type.
- Store source URLs for nutrition facts when available.
- Preserve raw scraped data in a separate table for review/auditing.

## Testing Rules

Before completing any task, run:

Frontend:
- npm run lint
- npm run typecheck
- npm run test
- npm run build

Backend:
- pytest
- alembic upgrade head
- python -m compileall app

If any command fails, fix the issue before marking the task complete.

## Documentation Rules

For every major feature, update:
- README.md
- API docs or route documentation
- Database schema notes if changed
- PLANS.md if the implementation plan changes

## Pull Request Summary Format

Every completed task must include:

1. What changed
2. Why it changed
3. Files changed
4. Tests run
5. Known limitations
6. Next recommended task
