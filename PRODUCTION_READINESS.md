# PRODUCTION_READINESS.md

Generated: 2026-05-17

## Scope

This audit reviews the completed MVP through Phase 9 before any new feature work.

The application has a solid Phase 1-9 structure, but it is not production-ready yet. The largest blockers are missing authentication, unprotected admin capabilities, weak production-grade rate limiting, scraping safety gaps, and incomplete operational readiness.

---

## 1. Authentication and Authorization

### Issue: No real user authentication exists

- Severity: critical
- Current problem: The backend uses a local development user identity instead of real authentication. API requests do not require login, session tokens, JWTs, OAuth, or any equivalent identity proof.
- Why it matters: Food logs, reports, admin review actions, and future user data cannot be safely separated by user. Any client can call user-facing or admin-facing APIs.
- Recommended fix: Add an authentication layer before production. Use a proven provider or well-reviewed implementation, require authenticated users for mutable endpoints, and derive user identity server-side from the token/session rather than request body fields.
- Files likely involved:
  - `apps/backend/app/core/config.py`
  - `apps/backend/app/api/dependencies.py`
  - `apps/backend/app/api/routers/food_logs.py`
  - `apps/backend/app/api/routers/user_reports.py`
  - `apps/backend/app/models/user.py`
  - `apps/frontend/src/lib/api.ts`
  - `apps/frontend/src/App.tsx`

### Issue: Food logs are tied to a shared local user

- Severity: high
- Current problem: Food logging uses a configured local development email rather than the real requester.
- Why it matters: In production, users would share or overwrite the same food log identity, which creates privacy and correctness failures.
- Recommended fix: Replace local-user lookup with authenticated user resolution. Add tests proving one user cannot read, update, or delete another user's logs.
- Files likely involved:
  - `apps/backend/app/services/food_logs.py`
  - `apps/backend/app/api/routers/food_logs.py`
  - `apps/backend/app/core/config.py`
  - `apps/backend/tests/test_food_logs.py`

---

## 2. Admin Role Protection

### Issue: Admin endpoints are publicly callable

- Severity: critical
- Current problem: Admin review and user report admin routes are exposed without authentication or role checks.
- Why it matters: Anyone who can reach the API can approve scraped data, reject review items, edit extracted nutrition values, or update report statuses.
- Recommended fix: Add authenticated admin-only dependencies to every `/admin/*` route and every admin mutation. Verify the admin role from the authenticated user record, not from client-submitted data.
- Files likely involved:
  - `apps/backend/app/api/routers/admin_review.py`
  - `apps/backend/app/api/routers/user_reports.py`
  - `apps/backend/app/api/dependencies.py`
  - `apps/backend/app/models/user.py`
  - `apps/backend/tests/test_admin_review.py`
  - `apps/backend/tests/test_user_reports.py`

### Issue: Admin action attribution can be client-supplied

- Severity: high
- Current problem: Admin approval/rejection flows accept optional admin identifiers from requests.
- Why it matters: Audit logs can be forged or incomplete. This undermines accountability for nutrition publication decisions.
- Recommended fix: Remove client-supplied admin identity from admin mutation schemas. Populate `admin_user_id` only from the authenticated admin session.
- Files likely involved:
  - `apps/backend/app/schemas/admin_review.py`
  - `apps/backend/app/services/review_queue.py`
  - `apps/backend/app/models/admin_action_log.py`

### Issue: Admin pages are visible to all frontend users

- Severity: high
- Current problem: The main navigation exposes admin review and admin reports links without user role awareness.
- Why it matters: Even after backend protection is added, this creates confusing UX and increases attack surface visibility.
- Recommended fix: Add frontend auth state and role-aware route guards. Hide admin navigation unless the authenticated user has admin access.
- Files likely involved:
  - `apps/frontend/src/App.tsx`
  - `apps/frontend/src/pages/AdminReviewPage.tsx`
  - `apps/frontend/src/pages/AdminReportsPage.tsx`
  - `apps/frontend/src/lib/api.ts`

---

## 3. Database Security

### Issue: Database transport security is not enforced

- Severity: high
- Current problem: The application accepts a normal database URL and does not enforce SSL/TLS for production database connections.
- Why it matters: Managed production databases commonly require TLS. Without enforcing it, credentials and data may be exposed on misconfigured networks.
- Recommended fix: Document and validate production database URLs with SSL requirements. Add production startup validation for `sslmode=require` or equivalent provider-specific settings.
- Files likely involved:
  - `apps/backend/app/core/config.py`
  - `.env.example`
  - `README.md`
  - `DEPLOYMENT.md`

### Issue: Local Docker database exposes Postgres on the host

- Severity: medium
- Current problem: The development Compose file publishes Postgres on `5432:5432`.
- Why it matters: This is acceptable for local development, but unsafe if the development Compose file is accidentally used on a shared or public host.
- Recommended fix: Keep this clearly documented as local-only. Require `docker-compose.prod.yml` for production and consider binding local Postgres to `127.0.0.1`.
- Files likely involved:
  - `docker-compose.yml`
  - `docker-compose.prod.yml`
  - `README.md`
  - `DEPLOYMENT.md`

### Issue: Raw scraped content can grow without bounds

- Severity: high
- Current problem: Raw source content is stored in the database without clear size limits, retention rules, or classification.
- Why it matters: Large pages can bloat the database, slow backups, increase storage cost, and potentially store copyrighted content or accidental personal data.
- Recommended fix: Add maximum content size, retention policy, optional object storage, content hashing, and clear rules for what raw data may be retained.
- Files likely involved:
  - `apps/backend/app/models/source_page.py`
  - `apps/backend/app/services/scraping.py`
  - `apps/backend/alembic/versions/0001_phase_2_core_schema.py`

---

## 4. Environment Variables and Secrets

### Issue: Application has development defaults for sensitive configuration

- Severity: medium
- Current problem: The backend configuration includes development defaults such as a placeholder database URL and local user email.
- Why it matters: Production can accidentally start with unsafe defaults if environment validation is missed.
- Recommended fix: Add strict production validation that refuses startup when required secrets, database URLs, hostnames, origins, or default placeholder values are used.
- Files likely involved:
  - `apps/backend/app/core/config.py`
  - `.env.example`
  - `docker-compose.prod.yml`

### Issue: No documented secret manager strategy

- Severity: medium
- Current problem: Environment variables are documented, but there is no concrete guidance for secret rotation, managed secrets, or CI/CD secret injection.
- Why it matters: Manual secret handling commonly leads to leaked credentials and inconsistent deployments.
- Recommended fix: Document supported secret storage options for the target platform and include rotation expectations for database credentials and scraping provider keys.
- Files likely involved:
  - `DEPLOYMENT.md`
  - `README.md`
  - `.env.example`

### Issue: Frontend API base URL is build-time only

- Severity: medium
- Current problem: The frontend uses a Vite build-time API URL.
- Why it matters: The same frontend image cannot be promoted across environments without rebuilding, and a wrong value requires a new build.
- Recommended fix: Add runtime frontend configuration through Nginx-served config, environment substitution at container start, or same-origin API routing.
- Files likely involved:
  - `apps/frontend/src/lib/api.ts`
  - `apps/frontend/Dockerfile`
  - `apps/frontend/nginx.conf`
  - `docker-compose.prod.yml`

---

## 5. Rate Limiting

### Issue: Rate limiting is in-memory and single-instance only

- Severity: high
- Current problem: The rate limiter stores counters in process memory.
- Why it matters: Limits reset on restart and do not work correctly across multiple backend workers or multiple containers.
- Recommended fix: Move production rate limiting to Redis, an API gateway, a load balancer, or another shared enforcement layer.
- Files likely involved:
  - `apps/backend/app/core/middleware.py`
  - `apps/backend/app/core/config.py`
  - `docker-compose.prod.yml`
  - `DEPLOYMENT.md`

### Issue: Client IP detection trusts spoofable headers

- Severity: high
- Current problem: Rate limiting uses `X-Forwarded-For` without validating that the request came through a trusted proxy.
- Why it matters: Attackers can rotate spoofed header values to bypass limits.
- Recommended fix: Only honor forwarded headers from trusted proxy IPs, or enforce rate limiting at the reverse proxy where the true client IP is known.
- Files likely involved:
  - `apps/backend/app/core/middleware.py`
  - `DEPLOYMENT.md`

### Issue: Rate limits are not endpoint-specific

- Severity: medium
- Current problem: The current limiter applies broad request limits rather than stricter controls for expensive operations.
- Why it matters: Scraping, reporting, and write-heavy endpoints need different protections than simple reads.
- Recommended fix: Add endpoint-specific limits, especially for scrape job creation, user report creation, login, and admin mutations.
- Files likely involved:
  - `apps/backend/app/core/middleware.py`
  - `apps/backend/app/api/routers/scrape_jobs.py`
  - `apps/backend/app/api/routers/user_reports.py`

---

## 6. Scraping Safety and Legal/Data-Quality Concerns

### Issue: Scrape job creation is not protected

- Severity: critical
- Current problem: Scrape job endpoints can be called without admin authentication.
- Why it matters: Anyone can trigger outbound scraping, consume provider credits, fill storage, and create legal or operational risk.
- Recommended fix: Require admin authentication and explicit authorization for scrape job creation and execution.
- Files likely involved:
  - `apps/backend/app/api/routers/scrape_jobs.py`
  - `apps/backend/app/services/scraping.py`
  - `apps/backend/tests/test_scrape_jobs.py`

### Issue: Arbitrary target URLs create SSRF and abuse risk

- Severity: critical
- Current problem: Scrape jobs accept arbitrary source URLs and send them to a scraping provider or crawler abstraction.
- Why it matters: Attackers may target internal services, private IPs, metadata endpoints, or prohibited sites.
- Recommended fix: Add URL validation, hostname allowlists, private-network blocking, scheme restrictions, DNS rebinding protections, and provider-side restrictions where possible.
- Files likely involved:
  - `apps/backend/app/schemas/scrape_jobs.py`
  - `apps/backend/app/services/scraping.py`
  - `apps/backend/app/services/scraping_providers.py`

### Issue: Robots.txt, site terms, and source licensing are not enforced

- Severity: high
- Current problem: The scraper does not check robots.txt, site terms, crawl permissions, or source licensing before storing content.
- Why it matters: Restaurant websites and third-party sources may prohibit scraping or reuse. Nutrition data may also be copyrighted or licensed.
- Recommended fix: Add a source policy layer that records source type, allowed use, robots status, terms review status, and approved domains before scraping.
- Files likely involved:
  - `apps/backend/app/services/scraping.py`
  - `apps/backend/app/models/source_page.py`
  - `apps/backend/app/models/scrape_job.py`
  - `apps/backend/app/schemas/scrape_jobs.py`

### Issue: Extraction confidence is not enough for publication safety

- Severity: high
- Current problem: Extracted nutrition candidates are queued, but confidence scores alone do not prove official status, freshness, serving size, or restaurant match.
- Why it matters: Incorrect calories/macros can harm user trust and health-related decision-making.
- Recommended fix: Require reviewer-visible evidence fields: source page title, extracted surrounding text, official-source flag, extraction method, scrape timestamp, and reviewer checklist before approval.
- Files likely involved:
  - `apps/backend/app/models/review_queue.py`
  - `apps/backend/app/services/scraping.py`
  - `apps/frontend/src/pages/AdminReviewPage.tsx`

### Issue: Scraping runs synchronously in request flow

- Severity: medium
- Current problem: Scrape execution happens as part of API request handling rather than in a background worker.
- Why it matters: Slow provider responses can tie up web workers, cause timeouts, and make retries unreliable.
- Recommended fix: Move scraping execution to a background queue with retry policy, timeout controls, idempotency keys, and job cancellation.
- Files likely involved:
  - `apps/backend/app/api/routers/scrape_jobs.py`
  - `apps/backend/app/services/scraping.py`
  - `docker-compose.prod.yml`

---

## 7. Error Handling

### Issue: API error responses are not fully standardized

- Severity: medium
- Current problem: Some errors use FastAPI defaults while unhandled exceptions use a custom generic shape.
- Why it matters: Frontend handling, monitoring, and client integrations are harder when errors do not share a consistent format.
- Recommended fix: Define a standard error schema with code, message, request ID, and optional field errors. Apply it consistently across routers.
- Files likely involved:
  - `apps/backend/app/main.py`
  - `apps/backend/app/schemas`
  - `apps/frontend/src/lib/api.ts`

### Issue: Frontend API client hides useful error details

- Severity: medium
- Current problem: The API client generally throws a generic status-based error.
- Why it matters: Users and admins may see vague failures and cannot easily correct validation errors.
- Recommended fix: Parse backend error payloads, display safe user-facing messages, and preserve structured details for forms.
- Files likely involved:
  - `apps/frontend/src/lib/api.ts`
  - `apps/frontend/src/pages`

### Issue: No request correlation IDs

- Severity: medium
- Current problem: Requests are not assigned or returned with a correlation ID.
- Why it matters: Debugging production issues across frontend, backend, proxy, and database logs becomes slow and unreliable.
- Recommended fix: Add request ID middleware, include IDs in response headers, and include IDs in all logs and error responses.
- Files likely involved:
  - `apps/backend/app/core/middleware.py`
  - `apps/backend/app/core/logging.py`
  - `apps/backend/app/main.py`

---

## 8. Logging and Observability

### Issue: Logging is basic and not production-structured

- Severity: high
- Current problem: The backend configures standard logging but does not emit structured JSON logs with request, user, route, duration, and outcome fields.
- Why it matters: Production incident response requires searchable, consistent logs.
- Recommended fix: Add structured logging, request timing, user/admin identifiers where safe, route names, response status, and exception metadata.
- Files likely involved:
  - `apps/backend/app/core/logging.py`
  - `apps/backend/app/core/middleware.py`
  - `apps/backend/app/main.py`

### Issue: No metrics, tracing, or uptime monitoring hooks

- Severity: high
- Current problem: The app has health checks but no metrics endpoint, distributed tracing, Sentry-style error reporting, or external uptime check guidance.
- Why it matters: Failures may go unnoticed until users report them.
- Recommended fix: Add metrics for request latency, error rates, DB connectivity, scrape jobs, queue depth, and admin approvals. Add error reporting and uptime monitoring.
- Files likely involved:
  - `apps/backend/app/main.py`
  - `apps/backend/app/api/routers/health.py`
  - `DEPLOYMENT.md`

### Issue: Admin and data publication events need stronger auditability

- Severity: high
- Current problem: Admin action logs exist, but production-grade audit requirements are incomplete without immutable actor identity, request metadata, before/after values, and retention policy.
- Why it matters: Nutrition publication decisions need accountability and traceability.
- Recommended fix: Expand audit logs to include authenticated actor, action reason, before/after payloads, request ID, IP/proxy metadata, and retention rules.
- Files likely involved:
  - `apps/backend/app/models/admin_action_log.py`
  - `apps/backend/app/services/review_queue.py`
  - `apps/backend/alembic/versions`

---

## 9. Backups and Migrations

### Issue: No implemented backup and restore process

- Severity: high
- Current problem: Documentation mentions deployment, but there is no concrete backup schedule, restore procedure, or tested recovery workflow in the repository.
- Why it matters: User logs, restaurant data, review decisions, and scraped source evidence can be lost permanently.
- Recommended fix: Add documented automated backups, restore drills, retention policy, encryption expectations, and production runbooks.
- Files likely involved:
  - `DEPLOYMENT.md`
  - `README.md`
  - `docker-compose.prod.yml`

### Issue: Migrations run during backend startup

- Severity: high
- Current problem: Production Compose runs `alembic upgrade head` as part of the backend container command.
- Why it matters: Multiple replicas can race migrations. A failed migration can prevent the app from starting and complicate rollback.
- Recommended fix: Run migrations as a separate one-off release step or migration job with locking and rollback guidance.
- Files likely involved:
  - `docker-compose.prod.yml`
  - `apps/backend/alembic`
  - `DEPLOYMENT.md`

### Issue: Tests do not fully validate Postgres migration behavior

- Severity: medium
- Current problem: Unit/integration tests use SQLite for many paths, while production uses Postgres.
- Why it matters: UUIDs, JSON fields, indexes, constraints, and migration behavior can differ between SQLite and Postgres.
- Recommended fix: Add CI tests that run migrations and critical API flows against Postgres.
- Files likely involved:
  - `apps/backend/tests`
  - `docker-compose.yml`
  - `.github/workflows` or equivalent CI configuration

---

## 10. Frontend UX Gaps

### Issue: No authentication UX exists

- Severity: critical
- Current problem: There are no login, logout, session expiry, or role-aware flows.
- Why it matters: Users cannot securely own food logs or access protected admin features.
- Recommended fix: Add auth screens, protected routes, session state, logout, and clear unauthenticated/unauthorized states.
- Files likely involved:
  - `apps/frontend/src/App.tsx`
  - `apps/frontend/src/lib/api.ts`
  - `apps/frontend/src/pages`

### Issue: Admin review pages can display very large raw source content

- Severity: medium
- Current problem: Raw source content is displayed directly in admin views.
- Why it matters: Large source pages can freeze the browser, create poor reviewer UX, and obscure the extracted fields that matter.
- Recommended fix: Add truncation, expandable source preview, search/highlighting around extracted snippets, and links to stored source evidence.
- Files likely involved:
  - `apps/frontend/src/pages/AdminReviewPage.tsx`

### Issue: Mutation flows need stronger confirmation and recovery

- Severity: medium
- Current problem: Some admin and food log actions are simple button-based mutations with limited undo/retry guidance.
- Why it matters: Accidental approval, rejection, deletion, or quantity edits can create data quality or user trust issues.
- Recommended fix: Add confirmation for destructive/publication actions, optimistic update rollback, and clearer success/failure messages.
- Files likely involved:
  - `apps/frontend/src/pages/AdminReviewPage.tsx`
  - `apps/frontend/src/pages/AdminReportsPage.tsx`
  - `apps/frontend/src/pages/FoodLogPage.tsx`

---

## 11. Mobile Usability

### Issue: Navigation may not scale on small screens

- Severity: medium
- Current problem: The app has several top-level links, including admin links, in a simple header layout.
- Why it matters: On mobile, navigation can wrap poorly or consume too much vertical space.
- Recommended fix: Add a mobile navigation pattern, hide admin items for non-admin users, and test common viewport widths.
- Files likely involved:
  - `apps/frontend/src/App.tsx`

### Issue: Complex admin and table-like workflows are not mobile-optimized

- Severity: low
- Current problem: Admin review and reporting workflows contain dense data, forms, and source previews.
- Why it matters: Admin users may struggle to review data accurately on smaller screens.
- Recommended fix: Prefer card-based layouts, collapsible sections, sticky action areas, and responsive source previews.
- Files likely involved:
  - `apps/frontend/src/pages/AdminReviewPage.tsx`
  - `apps/frontend/src/pages/AdminReportsPage.tsx`

---

## 12. Testing Gaps

### Issue: No authentication or authorization tests

- Severity: critical
- Current problem: Auth is not implemented, so there are no tests proving user isolation or admin-only access.
- Why it matters: These are production gatekeeping controls.
- Recommended fix: Add backend tests for unauthenticated, authenticated non-admin, and authenticated admin access across all protected endpoints.
- Files likely involved:
  - `apps/backend/tests`
  - `apps/backend/app/api/dependencies.py`

### Issue: No end-to-end browser tests

- Severity: high
- Current problem: Frontend tests are mostly component or route smoke tests.
- Why it matters: Full flows like search, detail viewing, report submission, food logging, and admin review can break across API/frontend boundaries.
- Recommended fix: Add Playwright or equivalent E2E tests against a seeded local stack.
- Files likely involved:
  - `apps/frontend`
  - `apps/backend/tests`
  - `docker-compose.yml`

### Issue: No accessibility test coverage

- Severity: medium
- Current problem: The UI uses accessible intentions, but automated accessibility checks are not present.
- Why it matters: Forms, navigation, badges, and admin workflows can become inaccessible without detection.
- Recommended fix: Add accessibility checks through Testing Library, axe, and targeted manual review for key pages.
- Files likely involved:
  - `apps/frontend/src/App.test.tsx`
  - `apps/frontend/src/pages`

### Issue: Scraping provider behavior is not contract-tested

- Severity: medium
- Current problem: The scraper abstraction is testable, but provider-specific failure modes, payload shapes, and timeout behavior need stronger coverage.
- Why it matters: Provider API changes can silently break ingestion.
- Recommended fix: Add mocked contract tests for each provider and integration tests gated behind explicit environment variables.
- Files likely involved:
  - `apps/backend/app/services/scraping_providers.py`
  - `apps/backend/tests/test_scrape_jobs.py`

---

## 13. Deployment Risks

### Issue: No TLS termination configuration is included

- Severity: high
- Current problem: Production Compose serves frontend over HTTP unless placed behind an external TLS-terminating proxy.
- Why it matters: Authentication, admin actions, and user data must not travel over plaintext networks.
- Recommended fix: Document and provide a reference reverse proxy setup with HTTPS, HSTS, trusted proxy headers, and certificate renewal.
- Files likely involved:
  - `docker-compose.prod.yml`
  - `apps/frontend/nginx.conf`
  - `DEPLOYMENT.md`

### Issue: Production containers lack explicit resource limits

- Severity: medium
- Current problem: Compose does not define CPU, memory, restart, or resource constraints comprehensively for all services.
- Why it matters: Scraping, large responses, or unexpected load can exhaust host resources.
- Recommended fix: Add deployment-specific resource limits and document sizing expectations.
- Files likely involved:
  - `docker-compose.prod.yml`
  - `DEPLOYMENT.md`

### Issue: No CI/CD pipeline is present

- Severity: high
- Current problem: The repository has scripts and Docker files but no automated release pipeline.
- Why it matters: Production deploys can skip linting, tests, migrations, image scanning, and environment validation.
- Recommended fix: Add CI that runs backend checks, frontend checks, Docker builds, migration tests, security scans, and artifact publishing.
- Files likely involved:
  - `.github/workflows` or equivalent CI configuration
  - `apps/backend/pyproject.toml`
  - `apps/frontend/package.json`
  - `package.json`

### Issue: NPM audit warnings remain unresolved

- Severity: medium
- Current problem: Frontend Docker build reports moderate npm audit vulnerabilities.
- Why it matters: Known vulnerable dependencies can become production exposure depending on package usage.
- Recommended fix: Review `npm audit`, update dependencies where safe, and document accepted residual risk if any.
- Files likely involved:
  - `apps/frontend/package.json`
  - `apps/frontend/package-lock.json`

---

## 14. Data Accuracy Risks

### Issue: Verified status can be assigned without strong evidence controls

- Severity: high
- Current problem: Source type values support verified and scraped official states, but the review workflow needs stronger evidence requirements before publishing.
- Why it matters: The app's mission depends on reliable nutrition data. Incorrect verified labels are worse than unknown labels.
- Recommended fix: Require official source URL, reviewer identity, verification timestamp, source excerpt, and possibly second-review for verified official data.
- Files likely involved:
  - `apps/backend/app/models/menu_item.py`
  - `apps/backend/app/models/nutrition_fact.py`
  - `apps/backend/app/models/review_queue.py`
  - `apps/backend/app/services/review_queue.py`
  - `apps/frontend/src/pages/AdminReviewPage.tsx`

### Issue: Nutrition facts lack versioning/history

- Severity: high
- Current problem: Published nutrition records can be updated, but there is no explicit historical version table for changed nutrition values.
- Why it matters: Restaurant menus change. Auditing previous values and explaining changes is important for trust and corrections.
- Recommended fix: Add nutrition versioning or audit history with effective dates, previous values, source URL, and reviewer.
- Files likely involved:
  - `apps/backend/app/models/nutrition_fact.py`
  - `apps/backend/app/models/admin_action_log.py`
  - `apps/backend/alembic/versions`

### Issue: Seed or estimated data can be mistaken for production data

- Severity: medium
- Current problem: The MVP relies on seed data and estimated/unknown source labels for local development.
- Why it matters: If seed data reaches production, users may treat placeholder data as reliable.
- Recommended fix: Separate development seed data from production bootstrap. Add production checks preventing dev seed execution unless explicitly enabled.
- Files likely involved:
  - `apps/backend/app/db/seed.py`
  - `apps/backend/app/models/menu_item.py`
  - `apps/backend/app/models/nutrition_fact.py`
  - `DEPLOYMENT.md`

### Issue: Data freshness is not tracked or enforced

- Severity: medium
- Current problem: Nutrition facts have source URLs and verification timestamps, but there is no freshness policy or stale-data labeling.
- Why it matters: Restaurant nutrition pages change, and old verified data may become inaccurate.
- Recommended fix: Add freshness windows, stale badges, scheduled re-review, and source recrawl tasks.
- Files likely involved:
  - `apps/backend/app/models/nutrition_fact.py`
  - `apps/backend/app/models/source_page.py`
  - `apps/frontend/src/pages/MenuItemDetailPage.tsx`

---

## 15. Other Production Break Risks

### Issue: Health checks are basic

- Severity: medium
- Current problem: Health routes exist, but production readiness needs separate liveness and readiness behavior for database connectivity and dependencies.
- Why it matters: Orchestrators and load balancers need to know whether the app should receive traffic.
- Recommended fix: Split `/health/live` and `/health/ready`; include database connectivity in readiness without exposing sensitive details.
- Files likely involved:
  - `apps/backend/app/api/routers/health.py`
  - `docker-compose.prod.yml`
  - `DEPLOYMENT.md`

### Issue: Security headers may need environment-specific tuning

- Severity: medium
- Current problem: Backend and Nginx add useful security headers, but CSP values and API connectivity rules are broad in some places.
- Why it matters: Overly broad CSP weakens browser-side protection, while overly strict CSP can break legitimate production integrations.
- Recommended fix: Define final production CSP based on actual domains, remove unnecessary broad `https:` allowances, and test in report-only mode before enforcing.
- Files likely involved:
  - `apps/backend/app/core/middleware.py`
  - `apps/frontend/nginx.conf`

### Issue: No dependency vulnerability scanning for Python

- Severity: medium
- Current problem: There is no documented Python dependency scanning step.
- Why it matters: Backend dependencies such as FastAPI, SQLAlchemy, and scraping integrations need ongoing vulnerability monitoring.
- Recommended fix: Add `pip-audit`, Safety, Dependabot, or equivalent to CI.
- Files likely involved:
  - `apps/backend/pyproject.toml`
  - `.github/workflows` or equivalent CI configuration

### Issue: No documented incident response runbook

- Severity: low
- Current problem: Deployment docs do not include incident response steps for bad nutrition data, leaked secrets, scraping abuse, or database restore.
- Why it matters: Production incidents require fast, consistent response.
- Recommended fix: Add runbooks for disabling scraping, revoking keys, rolling back deploys, restoring backups, and unpublishing bad nutrition data.
- Files likely involved:
  - `DEPLOYMENT.md`
  - `README.md`
  - `PRODUCTION_READINESS.md`

---

## Production Readiness Verdict

The MVP is functionally complete through Phase 9, but it should not be launched publicly until the critical and high-severity items are resolved.

Minimum production gate:

1. Implement real authentication.
2. Protect all admin and scraping endpoints with server-side admin role checks.
3. Replace local shared user behavior with authenticated user ownership.
4. Harden scraping URL validation, legal review, and rate limits.
5. Add production-grade rate limiting and request observability.
6. Add backup/restore procedures and migration deployment discipline.
7. Add CI coverage for backend, frontend, Docker builds, migrations, and security scans.
8. Add production deployment validation for secrets, origins, hosts, and database TLS.

