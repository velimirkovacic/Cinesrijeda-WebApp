# Cinesrijeda

Cinesrijeda is a film catalog and community web application for proposing films, recording ratings, and choosing a monthly theme. The application is available at [cinesrijeda.velimir-kovacic.from.hr](https://cinesrijeda.velimir-kovacic.from.hr).

This repository contains the React frontend, Django REST API, PostgreSQL data model, and Docker Compose configuration for local development and production deployment.

## What it does

- Browse the film catalog and calendar by month.
- Search films by title, director, or year, then filter by length and rating.
- View film details, posters, countries, themes, proposer information, and ratings.
- Add or edit film entries and record ratings, subject to the signed-in user's group and Django permissions.
- Sign in with an account or use the guest sign-in flow.
- Propose a monthly theme and, when eligible, rank the other proposals and the “no theme” option.
- Embed role-specific Metabase analytics dashboards in the application.
- Manage application data and theme-election phases through Django admin.

### Monthly theme voting

Theme elections move through proposal, voting, and finished phases. Each eligible proposer can maintain one proposal for the active election. An administrator opens voting in Django admin. Proposers then rank the other proposals and the “no theme” option; their own proposal is excluded from their ballot. The first choice receives the most points, with points decreasing by rank.

Voting finishes automatically after all proposals have received a ballot. An administrator can also close voting early. The winning theme is published to the next month's calendar. Ties are resolved by proposal submission order, with “no theme” last.

## Architecture

```mermaid
flowchart LR
    Browser[React and TypeScript frontend] -->|/api and /media| API[Django REST Framework API]
    API --> DB[(PostgreSQL)]
    API --> Media[Poster uploads]
    Browser -->|/admin| Admin[Django admin]
    Browser -->|embedded dashboard| MB[Metabase]
```

In development, Vite proxies `/api` and `/media` requests to Django. In production, Nginx serves the compiled frontend, proxies API and admin requests to Django, and serves media and static files from mounted volumes. The frontend calls the API with browser credentials and CSRF tokens; authentication uses Django sessions.

PostgreSQL stores user, proposer, film, country, theme, proposition, rating, and theme-election data. Uploaded film posters are stored under Django's media directory and shared with the frontend container in production.

## Technologies

- React 19 and TypeScript
- Vite 8 and React Router 7
- Django 6.1 and Django REST Framework 3.18
- PostgreSQL 17 with psycopg 3
- Docker Compose
- Nginx for production frontend serving and reverse proxying
- Gunicorn for the production Django server
- Pillow for uploaded image handling
- GitHub Actions for checks and container image publishing

## Repository structure

```text
.
├── backend/
│   ├── api/                    # REST endpoints, serializers, and API tests
│   ├── config/                 # Django settings and URL configuration
│   ├── data/                   # Models, migrations, admin, and voting logic
│   ├── requirements.txt
│   ├── Dockerfile
│   └── Dockerfile.prod
├── frontend/
│   ├── src/
│   │   ├── components/         # Shared interface components
│   │   ├── pages/              # Catalog, calendar, voting, and account pages
│   │   ├── services/api.ts     # Frontend API client
│   │   └── types/              # API data types
│   ├── package.json
│   ├── package-lock.json
│   └── Dockerfile.prod
├── documentation/
│   ├── api_specs_openapi.yml   # OpenAPI reference
│   └── diagram.dbml            # Database diagram source
├── deploy/nginx/               # Host Nginx configuration
├── docker-compose.dev.yml
├── docker-compose.prod.yml
└── .github/workflows/ci.yml
```

## Screenshots

A current application screenshot is not included in the repository yet.

## Run locally

### Requirements

- Docker with the Docker Compose plugin.
- Git, if cloning the repository.

The development Compose stack provides PostgreSQL 17, the Django backend, and the Vite development server.

1. Create a `.env.dev` file in the repository root:

   ```dotenv
   POSTGRES_PASSWORD=choose_a_local_development_password
   DJANGO_SECRET_KEY=replace_with_a_long_random_development_secret
   ```

2. Start the development services:

   ```bash
   docker compose --env-file .env.dev -f docker-compose.dev.yml up --build -d
   ```

3. Apply database migrations:

   ```bash
   docker compose --env-file .env.dev -f docker-compose.dev.yml exec backend python manage.py migrate
   ```

4. Create an administrator account:

   ```bash
   docker compose --env-file .env.dev -f docker-compose.dev.yml exec backend python manage.py createsuperuser
   ```

Open the frontend at [http://localhost:5173](http://localhost:5173), the Django admin at [http://localhost:8000/admin/](http://localhost:8000/admin/), and the backend API under `http://localhost:8000/api/`.

Use Django admin to manage users, groups, permissions, films, and theme elections. Proposer and Viewer access is controlled through Django groups and model permissions. The development stack sets a guest username of `guest`; guest sign-in requires an active `guest` account in the `Viewer` group and not in the `Proposer` group.

To stop the local stack:

```bash
docker compose --env-file .env.dev -f docker-compose.dev.yml down
```

Add `-v` only when you intend to delete the local database and dependency volumes.

## Configuration

### Development

The development Compose file requires these values through `.env.dev`:

| Variable | Purpose |
| --- | --- |
| `POSTGRES_PASSWORD` | Password for the local development database. |
| `DJANGO_SECRET_KEY` | Django development secret key. |

The Compose file supplies the other local database and host settings. Keep `.env.dev` out of version control and use development-only credentials.

### Production

The production Compose file requires values from a deployment environment file, commonly `.env.prod`:

| Variable | Purpose |
| --- | --- |
| `POSTGRES_DB` | Production database name. |
| `POSTGRES_USER` | Production database user. |
| `POSTGRES_PASSWORD` | Production database password. |
| `DJANGO_SECRET_KEY` | Django signing key. |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated allowed host names. |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Comma-separated trusted origins, including their schemes. |
| `CLOUDFLARE_TUNNEL_TOKEN` | Token used by the production Cloudflare Tunnel container. |

Production also expects PostgreSQL TLS files at `/opt/cinesrijeda/postgres-tls` and the external Docker network `cinesrijeda-prod_db_publish`. Never commit real values or certificate files.

## API

The backend routes are mounted under `/api/`. The OpenAPI reference for the authentication, catalog, film, and rating routes is in [documentation/api_specs_openapi.yml](documentation/api_specs_openapi.yml). Theme-voting routes are implemented in Django but are not yet listed in that OpenAPI file.

| Area | Routes |
| --- | --- |
| Authentication | `/auth/login/`, `/auth/guest/`, `/auth/logout/`, `/auth/me/`, `/auth/csrf/`, `/auth/change-password/` |
| Films | `/films/`, `/films/{id}/`, `/films/{film_id}/ratings/` |
| Ratings | `/ratings/`, `/ratings/{film_id}/`, `/ratings/me/` |
| Catalog lookups | `/themes/`, `/proposers/`, `/countries/` |
| Theme voting | `/theme-voting/`, `/theme-voting/ballot/` |

The API uses Django session authentication and CSRF protection. Film editing, ratings, and theme voting are restricted by group membership and model permissions. Theme-election routes require authentication; proposal and ballot actions also require an eligible proposer.

## Tests and checks

The GitHub Actions workflow runs Django checks and tests against PostgreSQL, runs frontend ESLint and the production build, and builds both production Docker images.

Run the backend checks locally:

```bash
docker compose --env-file .env.dev -f docker-compose.dev.yml exec backend python manage.py check
docker compose --env-file .env.dev -f docker-compose.dev.yml exec backend python manage.py test
```

Run frontend lint and build checks:

```bash
docker compose --env-file .env.dev -f docker-compose.dev.yml exec frontend npm run lint
docker compose --env-file .env.dev -f docker-compose.dev.yml exec frontend npm run build
```

## Authors and contributors

- [velimirkovacic](https://github.com/velimirkovacic)
- [VlasnikTvorniceOraha](https://github.com/VlasnikTvorniceOraha)
