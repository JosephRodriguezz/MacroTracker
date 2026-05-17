# Deployment Guide

This guide prepares the San Antonio Calorie Tracker MVP for a Docker Compose production deployment.

## Production Requirements

- Docker and Docker Compose on the host.
- A DNS name for the frontend and API.
- TLS termination through a managed load balancer, reverse proxy, or platform ingress.
- A secure secret store or uncommitted `.env.production` file.
- Regular PostgreSQL backups.

## Required Environment

Create an uncommitted production environment file:

```sh
cp .env.example .env.production
```

Set these values before deployment:

```sh
POSTGRES_DB=satx_calorie_tracker
POSTGRES_USER=satx_app
POSTGRES_PASSWORD=<strong unique password>
DATABASE_URL=postgresql+psycopg://satx_app:<strong unique password>@postgres:5432/satx_calorie_tracker

ENVIRONMENT=production
LOG_LEVEL=INFO
FRONTEND_ORIGIN=https://your-frontend.example.com
ALLOWED_HOSTS=your-api.example.com,localhost,127.0.0.1
VITE_API_BASE_URL=https://your-api.example.com
LOCAL_USER_EMAIL=local-prod-placeholder@example.com

RATE_LIMIT_ENABLED=true
RATE_LIMIT_REQUESTS=120
RATE_LIMIT_WINDOW_SECONDS=60
SECURITY_HEADERS_ENABLED=true

FIRECRAWL_API_KEY=
FIRECRAWL_API_URL=https://api.firecrawl.dev/v1/scrape
FRONTEND_PORT=80
BACKEND_WORKERS=2
```

Do not commit `.env.production` or real secret values.

## Build and Start

```sh
docker compose --env-file .env.production -f docker-compose.prod.yml up --build -d
```

The backend container runs `alembic upgrade head` before starting Uvicorn workers. The frontend
container serves the static Vite build through Nginx.

## Verify

Check containers:

```sh
docker compose --env-file .env.production -f docker-compose.prod.yml ps
```

Check backend health:

```sh
curl https://your-api.example.com/health
```

Check frontend:

```sh
curl -I https://your-frontend.example.com
```

Confirm expected security headers:

```sh
curl -I https://your-api.example.com/health
curl -I https://your-frontend.example.com
```

## Deployment Checklist

- Replace every placeholder password and host in `.env.production`.
- Confirm `.env.production` is not tracked by git.
- Run backend tests and frontend builds before release.
- Run `alembic upgrade head` against production during deployment.
- Confirm `/health` returns `{"status":"ok","database":"ok"}`.
- Confirm `FRONTEND_ORIGIN` exactly matches the deployed frontend origin.
- Confirm `VITE_API_BASE_URL` points to the deployed API origin.
- Configure TLS at the reverse proxy/load balancer.
- Configure PostgreSQL backups and restore testing.
- Monitor backend logs for failed scrape jobs and unexpected 500 responses.

## Rollback

For application rollback:

```sh
docker compose --env-file .env.production -f docker-compose.prod.yml pull
docker compose --env-file .env.production -f docker-compose.prod.yml up -d
```

For database rollback, restore from a tested backup. Do not manually edit production data unless
there is a documented incident procedure.

## Security Notes

- API docs are disabled when `ENVIRONMENT=production`.
- The backend returns a generic `Internal server error` for unhandled exceptions.
- Security headers are enabled on backend responses and frontend Nginx responses.
- Rate limiting is in-process. For multi-instance deployments, add platform-level or Redis-backed
  rate limiting after MVP.
- Authentication and role-based admin authorization are post-MVP work and must be added before
  exposing admin routes to untrusted users.
