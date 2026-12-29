# Ahoum SpiritualTech — Sessions Marketplace

Technical documentation for the **Ahoum SpiritualTech Full-Stack Developer Intern** Sessions Marketplace repository. This document maps every requirement from the assessment specification directly to source paths, configurations, API contracts, data models, background jobs, and container topology verified in this codebase.

---

## Table of Contents

1. [Project Overview and Objectives](#1-project-overview-and-objectives)
2. [Repository Structure](#2-repository-structure)
3. [Features and Functionality](#3-features-and-functionality)
4. [Technology Stack](#4-technology-stack)
5. [Assessment Requirement Mapping](#5-assessment-requirement-mapping)
6. [System Architecture and Request Flow](#6-system-architecture-and-request-flow)
7. [Frontend Architecture](#7-frontend-architecture)
8. [Backend Architecture](#8-backend-architecture)
9. [Database Design, Schemas, and Relationships](#9-database-design-schemas-and-relationships)
10. [API Endpoints and Integrations](#10-api-endpoints-and-integrations)
11. [Authentication and Authorization](#11-authentication-and-authorization)
12. [Background Processing, Task Queues, and Scheduling](#12-background-processing-task-queues-and-scheduling)
13. [Redis Caching and Data Flow](#13-redis-caching-and-data-flow)
14. [Error Handling, Validation, and Security](#14-error-handling-validation-and-security)
15. [Docker Configuration and Deployment Architecture](#15-docker-configuration-and-deployment-architecture)
16. [Environment Variables and Configuration](#16-environment-variables-and-configuration)
17. [Installation, Running Locally, and Evaluation Walkthrough](#17-installation-running-locally-and-evaluation-walkthrough)
18. [Testing, CI/CD, and Known Boundaries](#18-testing-cicd-and-known-boundaries)

---

## 1. Project Overview and Objectives

The application is a two-sided **Sessions Marketplace** web platform where:

- **Seekers (`USER`)** browse a public catalog of live wellness and personal-growth sessions, filter offerings by category/price/date/availability, authenticate via Google OAuth 2.0, book free or paid seats, cancel upcoming bookings, manage profile details and avatars, and review active versus past bookings.
- **Facilitators (`CREATOR`)** publish, edit, draft, or cancel their own sessions, upload cover images to S3-compatible object storage, monitor attendee bookings, and view revenue and occupancy analytics. They can also book sessions hosted by other facilitators while remaining blocked from booking their own sessions.

Engineering objectives addressed by the codebase:

- Single-command reproducible multi-container startup via `docker-compose.yml` behind an Nginx reverse proxy on port `80`.
- Strictly client-side static Next.js frontend export communicating with a Django REST Framework (DRF) API over JSON and multipart uploads.
- Stateless short-lived JWT access tokens kept only in JavaScript memory paired with rotated, blacklisted `HttpOnly` refresh cookies.
- ACID booking integrity using PostgreSQL row-level locking (`select_for_update()`) and a partial unique database constraint to prevent overselling.
- Server-verified Razorpay payment workflows with HMAC-SHA256 signature verification and idempotent webhook processing.
- Redis-backed versioned catalog caching, distributed rate limiting, and Celery task processing with Mailpit SMTP capture for local inspection.

---

## 2. Repository Structure

```text
.
├── .env.example                       # Reference environment configuration (no secrets)
├── .gitignore                         # Excludes .env, SQLite db, venv, node_modules, build artifacts
├── docker-compose.yml                 # 9-service container stack on bridge network `ahoum_net`
├── .github/
│   └── workflows/
│       └── ci.yml                     # GitHub Actions: backend lint/tests, frontend lint/build, compose check
├── nginx/
│   ├── Dockerfile                     # nginx:1.27-alpine reverse proxy image
│   └── nginx.conf                     # Rate limiting, gzip, security headers, API/frontend/MinIO routing
├── backend/
│   ├── Dockerfile                     # python:3.12-slim non-root container (`appuser`)
│   ├── .dockerignore
│   ├── entrypoint.sh                  # Dependency wait, migrations, bucket init, demo seed, role exec
│   ├── manage.py
│   ├── requirements.txt               # Pinned runtime dependency ranges
│   ├── ruff.toml                      # Ruff lint rules (E, F, I, B; py312 target)
│   ├── config/
│   │   ├── __init__.py                # Exports Celery application instance
│   │   ├── asgi.py / wsgi.py
│   │   ├── celery.py                  # Celery configuration and autodiscovery
│   │   ├── settings.py                # Primary PostgreSQL, Redis, MinIO, JWT, Razorpay, Celery settings
│   │   ├── settings_local.py          # Non-Docker local dev override (SQLite, LocMemCache, eager Celery)
│   │   └── urls.py                    # Admin, health check, OpenAPI schema/docs, app routers
│   └── apps/
│       ├── accounts/                  # Custom User model, Google OAuth + PKCE, JWT cookies, RBAC, avatar upload
│       ├── marketplace/               # Session CRUD, filtering, Redis cache versioning, MinIO storage, commands
│       │   └── management/commands/
│       │       ├── init_storage.py    # Creates MinIO bucket and applies public-read object policy
│       │       └── seed_demo.py       # Idempotent seed of 3 creators and 8 wellness sessions
│       ├── bookings/                  # Atomic booking lock, Razorpay orders/verify/webhook, analytics, Celery tasks
│       └── tests/                     # 12 Django TestCase tests across auth, sessions/cache, bookings/payments
└── frontend/
    ├── Dockerfile                     # Multi-stage node:22-alpine static build -> nginx:1.27-alpine (:3000)
    ├── .dockerignore
    ├── nginx.conf                     # Static file serving and SPA fallback
    ├── next.config.mjs                # `output: "export"`, `trailingSlash: true`, `images.unoptimized: true`
    ├── package.json / package-lock.json
    ├── eslint.config.mjs
    ├── jsconfig.json                  # `@/*` alias mapped to `./src/*`
    ├── postcss.config.mjs
    ├── tailwind.config.js             # Custom palette (`ivory`, `sand`, `sage`, `clay`, `ink`) and typography
    └── src/
        ├── app/
        │   ├── layout.js              # Root shell, Google Fonts links, AuthProvider, ToastProvider
        │   ├── globals.css            # Tailwind directives and reusable utility component classes
        │   ├── page.js                # `/` — Public session catalog with search, filters, pagination
        │   ├── sessions/detail/page.js# `/sessions/detail/?id=<uuid>` — Session detail and booking flow
        │   ├── auth/page.js           # `/auth/` — Google OAuth sign-in screen
        │   ├── auth/callback/page.js  # `/auth/callback/` — Cookie-to-JWT hydration and role picker
        │   ├── dashboard/page.js      # `/dashboard/` — Seeker bookings, profile, avatar upload, role upgrade
        │   └── creator/page.js        # `/creator/` — Creator KPIs, chart, session CRUD, attendee bookings
        ├── components/
        │   ├── Navbar.js / Footer.js
        │   ├── SessionCard.js / SessionModal.js
        │   ├── AnalyticsChart.js      # CSS/bar visualization for revenue and occupancy per session
        │   ├── StatusBadge.js / EmptyState.js / LoadingSkeleton.js / Toast.js
        └── lib/
            ├── api.js                 # Fetch client with in-memory Bearer token and auto-refresh on 401
            ├── auth-context.js        # React context exposing auth state, capability flags, logout
            ├── format.js              # INR currency, IST-friendly date/time formatting, category labels
            └── razorpay.js            # Lazy loader for Razorpay Checkout script
```

---

## 3. Features and Functionality

### Public Discovery
- Browse upcoming `PUBLISHED` sessions (`end_time >= now`) ordered by start time by default.
- Debounced (300 ms) search across `title`, `subtitle`, `description`, `creator__name`, and `language`.
- Filter by `category` (7 wellness categories), `min_price`, `max_price`, `date_from`, `date_to`, and `available_only` (`seats_taken < capacity`), with sorting by `start_time`, `price_inr`, `-price_inr`, or `-created_at`.
- Stale-request protection via `AbortController` and a monotonic request sequence counter (`frontend/src/app/page.js`).
- Pagination at 12 sessions per page (`PAGE_SIZE = 12`).
- Live seat availability (`seats_taken`, `seats_left`) computed directly from active `Booking` rows.

### Authentication, Onboarding, and Profile Management
- Google OAuth 2.0 Authorization Code flow with PKCE (`S256`) and HMAC-signed CSRF `state` cookie.
- One-time role selection (`USER` or `CREATOR`) after initial Google login; users default to `USER` until choosing.
- Explicit role upgrade endpoint (`POST /api/profile/upgrade-role/`) allowing existing seekers to become creators; generic `PATCH /api/profile/` marks `role` read-only.
- View and edit display `name` and `bio`.
- Upload profile avatar (`POST /api/profile/avatar/`) validated by extension, file size (5 MB), and Pillow image verification, stored in MinIO/S3.

### Booking and Payment Workflows
- Free sessions (`price_inr == 0`) confirm immediately inside an atomic transaction and queue a confirmation email task after commit.
- Paid sessions create a `PENDING_PAYMENT` seat hold expiring after `BOOKING_HOLD_MINUTES` (default 15 minutes) and initialize a Razorpay order using server-calculated `amount_paise = price_inr * 100`.
- Re-attempting booking while holding an active `PENDING_PAYMENT` reservation reuses the existing hold and payment order.
- Checkout verification checks HMAC-SHA256 signature (`order_id|payment_id`) server-side with `hmac.compare_digest`.
- Razorpay webhook handler verifies raw-body HMAC-SHA256 signatures and enforces idempotency through the `WebhookEvent` table.
- Optional DEBUG-only mock payment simulator activates only when `PAYMENT_MODE=mock`, `ALLOW_MOCK_PAYMENTS=true`, and `DEBUG=true`.
- Private `meeting_link` values remain omitted from public catalog and unbooked detail responses and appear only to the session creator or authenticated users with a `CONFIRMED` booking.
- Users can view active vs. past/cancelled/expired bookings and cancel upcoming bookings to release seats immediately.

### Creator Studio
- Create, edit, publish, draft, or remove sessions (`POST/PATCH/DELETE /api/creator/sessions/`).
- Soft-cancellation safeguard: deleting a session that already has bookings transitions `status` to `CANCELLED` instead of deleting historical payment records.
- Upload session cover images (`POST /api/creator/sessions/<uuid>/cover/`) stored in MinIO/S3.
- Filter attendee bookings across owned sessions by `session_id` or `status`.
- Revenue and occupancy analytics endpoint (`GET /api/creator/analytics/`) returning total confirmed revenue, confirmed booking count, active session count, average occupancy percentage, and per-session breakdown rendered via `AnalyticsChart.js`.

### Background Automation and Operations
- Asynchronous booking confirmation emails sent via Celery worker to Mailpit (`:1025` SMTP, `:8025` web UI).
- Periodic Celery Beat task every 2 minutes to expire stale `PENDING_PAYMENT` seat holds and invalidate the catalog cache.
- Periodic Celery Beat task every 15 minutes to email confirmed attendees whose sessions start within the next 2 hours.
- Interactive OpenAPI 3.0 specification (`/api/schema/`) and Swagger UI (`/api/docs/`).
- Live database and Redis readiness probe (`/api/health/`).

---

## 4. Technology Stack

| Layer | Technology / Package | Version Constraint | Usage in Repository |
| :--- | :--- | :--- | :--- |
| Frontend Framework | Next.js (`output: "export"`) | `^15.1.6` | Static client-side SPA routes in `frontend/src/app/` |
| UI Library | React / React DOM | `^19.0.0` | Client components, hooks, context providers |
| Language (Frontend) | JavaScript (ES Modules) | Node 22 build | All frontend source files (`.js` / `.mjs`) |
| Styling | Tailwind CSS / PostCSS / Autoprefixer | `^3.4.17` | Design tokens in `frontend/tailwind.config.js` |
| Icons | `lucide-react` | `^0.469.0` | UI icons across navigation, cards, modals, dashboards |
| Backend Framework | Django | `>=5.1,<5.2` | Core app, ORM, migrations, admin (`backend/config/`) |
| REST API | Django REST Framework | `>=3.15,<3.16` | Views, serializers, permissions, throttling, pagination |
| Filtering | `django-filter` | `>=24.3,<25.2` | `SessionFilter` in `backend/apps/marketplace/filters.py` |
| JWT Auth | `djangorestframework-simplejwt` | `>=5.3,<5.5` | Access/refresh tokens + `token_blacklist` rotation |
| OAuth Verification | `google-auth` / `requests` | `>=2.35,<2.40` / `>=2.32,<2.33` | Code exchange and Google ID token verification |
| API Docs | `drf-spectacular` | `>=0.27,<0.29` | OpenAPI schema and Swagger UI |
| CORS | `django-cors-headers` | `>=4.4,<4.8` | Cross-origin credentials handling |
| Database | PostgreSQL (`psycopg2-binary`, `dj-database-url`) | `postgres:16-alpine` | Primary relational database (`DATABASE_URL`) |
| Cache & Broker | Redis (`django-redis`, `redis`) | `redis:7-alpine` / `>=5.2,<5.4` | Catalog cache, DRF throttles, Celery broker/results |
| Task Queue | Celery / Kombu | `>=5.5,<5.6` | Async emails and Beat periodic tasks |
| Payments | Razorpay Python SDK + Checkout JS | `>=2.0,<3.0` | Orders API, HMAC verification, Checkout modal |
| Object Storage | MinIO (`cgr.dev/chainguard/minio`) + `django-storages` + `boto3` | `1.14` / `1.35` | S3-compatible media uploads (`PublicMinIOStorage`) |
| Image Validation | Pillow | `>=10.4,<11.2` | `Image.open().verify()` upload inspection |
| WSGI / Static | Gunicorn / WhiteNoise | `>=23.0,<24.0` / `>=6.7,<6.9` | WSGI app server and compressed Django static assets |
| Email Sandbox | Mailpit | `axllent/mailpit:latest` | Local SMTP capture and web inbox (`:8025`) |
| Reverse Proxy | Nginx | `nginx:1.27-alpine` | Unified origin `:80`, rate limiting, `/storage/` proxy |
| Containerization | Docker / Docker Compose | Compose spec | Multi-container orchestration (`docker-compose.yml`) |
| CI/CD | GitHub Actions | `ci.yml` | Backend lint/tests, frontend lint/build, Compose validation |
| Backend Linter | Ruff | `backend/ruff.toml` | Rules `E`, `F`, `I`, `B` targeting Python 3.12 |

---

## 5. Assessment Requirement Mapping

### A. Core PDF Assignment Requirements

| Assessment Requirement | Repository Component | How It Works |
| :--- | :--- | :--- |
| Frontend: React or Next.js (client-side only) | `frontend/next.config.mjs`, `frontend/Dockerfile` | Next.js 15 exports static HTML/JS/CSS (`output: "export"`, `trailingSlash: true`) served by an Nginx container without a Node.js runtime server. |
| Backend: Django + DRF | `backend/config/`, `backend/apps/` | Django 5.1 with DRF provides REST APIs, pagination, filtering, permissions, throttling, and OpenAPI docs. |
| Database: PostgreSQL | `docker-compose.yml`, `backend/config/settings.py` | PostgreSQL 16 (`postgres:16-alpine`) stores users, sessions, bookings, payments, webhook events, and JWT blacklist tables. |
| Docker (separate frontend, backend, database, reverse proxy) | `docker-compose.yml`, `nginx/nginx.conf` | Dedicated containers for `frontend`, `backend`, `db`, and `nginx`, plus `redis`, `celery_worker`, `celery_beat`, `minio`, and `mailpit`. |
| One command `docker-compose up --build` | `docker-compose.yml`, `backend/entrypoint.sh` | Starts services in dependency order, waits for DB/Redis, runs migrations, initializes storage, seeds demo catalog, collects static assets, and starts Gunicorn. |
| OAuth login (Google or GitHub) with backend JWT | `backend/apps/accounts/services.py`, `views.py` | Google OAuth 2.0 Authorization Code + PKCE flow verifies Google ID tokens server-side and issues SimpleJWT access/refresh tokens. GitHub OAuth is not present (assessment specifies Google *or* GitHub). |
| Two roles: `User` and `Creator` | `backend/apps/accounts/models.py`, `permissions.py` | `UserRole` defines `USER` and `CREATOR`; DRF classes `IsCreator` and `IsSessionOwner` enforce access server-side. |
| Profile page: view/update name and avatar | `frontend/src/app/dashboard/page.js`, `POST /api/profile/avatar/` | Displays user email/role, updates `name` and `bio`, and uploads validated avatar images to MinIO/S3. |
| Public catalog of sessions | `frontend/src/app/page.js`, `GET /api/sessions/` | Lists published upcoming sessions with search, category/price/date/availability filters, and pagination. |
| Session detail page with "Book Now" | `frontend/src/app/sessions/detail/page.js` | Shows session details, live seat meter, facilitator info, private meeting link (if confirmed), and booking trigger. |
| Booking flow records user bookings | `POST /api/bookings/`, `backend/apps/bookings/services.py` | Locks the `Session` row, checks capacity and duplicate active booking constraints, and records `Booking` (plus `Payment` for paid sessions). |
| User views active and past bookings | `frontend/src/app/dashboard/page.js`, `GET /api/bookings/` | Separates upcoming `CONFIRMED`/`PENDING_PAYMENT` bookings from ended, cancelled, expired, or failed bookings. |
| Creator manages own sessions | `frontend/src/app/creator/page.js`, `CreatorSessionDetailView` | Full CRUD scoped by `IsCreator` and `IsSessionOwner` (`obj.creator_id == request.user.id`). |
| User Dashboard (bookings and profile) | `frontend/src/app/dashboard/page.js` | Three tabs: Active Bookings, Past & Cancelled, and Profile & Avatar (plus "Become a Creator" upgrade). |
| Creator Dashboard (sessions & booking overview) | `frontend/src/app/creator/page.js` | Three tabs: My Sessions, Bookings Overview (status filter), and Session Performance analytics chart. |

### B. Bonus Assessment Features

| Bonus Requirement | Repository Component | How It Works |
| :--- | :--- | :--- |
| Payment Gateway (Stripe or Razorpay, test mode) | `backend/apps/bookings/services.py`, `frontend/src/lib/razorpay.js` | Integrates Razorpay Orders API, Checkout modal, HMAC-SHA256 signature verification, and idempotent webhooks. Stripe is not present. |
| MinIO / S3 Uploads | `docker-compose.yml`, `backend/apps/marketplace/storage.py`, `init_storage.py` | Uses `cgr.dev/chainguard/minio:latest` with `django-storages` + `boto3` and Nginx `/storage/` read proxying. |
| Rate Limiting on sensitive endpoints | `nginx/nginx.conf`, `backend/apps/accounts/throttles.py` | Combines Nginx `limit_req_zone` rules (`auth_limit`, `booking_limit`, `api_limit`) with Redis-backed DRF throttles. |

### C. Required Pages & Deliverables

| Deliverable / Page | Location |
| :--- | :--- |
| Home / Catalog | `frontend/src/app/page.js` (`/`) |
| Session Detail | `frontend/src/app/sessions/detail/page.js` (`/sessions/detail/?id=<uuid>`) |
| Auth Flow | `frontend/src/app/auth/page.js` (`/auth/`) & `callback/page.js` (`/auth/callback/`) |
| User Dashboard | `frontend/src/app/dashboard/page.js` (`/dashboard/`) |
| Creator Dashboard | `frontend/src/app/creator/page.js` (`/creator/`) |
| Sample env file | `.env.example` |
| Setup, OAuth setup, demo flow | `README.md` (Sections 16–17) |
| Docker Compose setup | `docker-compose.yml` |
| Git repository & CI | `.github/workflows/ci.yml` |

### D. Job Description Tech Stack Matrix

| JD Technology | Status in Repository | Notes |
| :--- | :--- | :--- |
| React.js | Present | React `^19.0.0` across `frontend/src/` |
| Next.js | Present | Next.js `^15.1.6` configured as static export (`output: "export"`) |
| JavaScript | Present | All frontend files written in JavaScript (no TypeScript) |
| Tailwind CSS | Present | Tailwind CSS `^3.4.17` with custom palette in `tailwind.config.js` |
| Django | Present | Django `5.1.x` + DRF `3.15.x` |
| Flask | Not present | Avoids duplicate backend frameworks alongside the required Django/DRF stack |
| Redis | Present | Logical DB `/0` (cache + throttles), `/1` (Celery broker), `/2` (Celery result backend) |
| Celery | Present | `celery_worker` and `celery_beat` services running `config.celery.app` |
| PostgreSQL | Present | PostgreSQL 16 (`postgres:16-alpine`) with row-level locks and partial unique constraints |
| MongoDB | Not present | Transactional seat booking and payment reconciliation rely on PostgreSQL ACID guarantees |
| Git | Present | `.gitignore`, conventional monorepo layout |
| Docker | Present | Dockerfiles for `frontend`, `backend`, `nginx` + Compose orchestration |
| CI/CD Pipelines | Present | GitHub Actions workflow `.github/workflows/ci.yml` (CI verification; no automated CD deploy step) |

---

## 6. System Architecture and Request Flow

### High-Level System Architecture

```mermaid
flowchart TB
    Browser["Browser Client (http://localhost)"]
    Google["Google OAuth 2.0 / OIDC"]
    Razorpay["Razorpay API & Checkout"]

    subgraph Proxy["Reverse Proxy Layer"]
        Nginx["Nginx Container (:80)"]
    end

    subgraph App["Application Layer"]
        Frontend["Frontend Container (Nginx serving Next.js export :3000)"]
        Backend["Backend Container (Gunicorn + Django/DRF :8000)"]
        Worker["Celery Worker Container"]
        Beat["Celery Beat Container"]
    end

    subgraph Data["Data & Infrastructure Layer"]
        Postgres["PostgreSQL 16 (:5432)"]
        Redis["Redis 7 (:6379 DB 0/1/2)"]
        MinIO["MinIO S3 Storage (:9000 API / :9001 UI)"]
        Mailpit["Mailpit SMTP (:1025 / :8025 UI)"]
    end

    Browser -->|"HTTP :80"| Nginx
    Nginx -->|"/"| Frontend
    Nginx -->|"/api/ and /admin/ and /static/"| Backend
    Nginx -->|"/storage/ (GET, HEAD only)"| MinIO

    Browser -->|"OAuth Redirect"| Google
    Browser -->|"Checkout Modal"| Razorpay

    Backend --> Postgres
    Backend --> Redis
    Backend -->|"boto3 S3v4"| MinIO
    Backend -->|"ID Token Verify"| Google
    Backend -->|"Order Create"| Razorpay
    Razorpay -->|"Webhook POST"| Nginx

    Backend -->|"Enqueue Task (DB 1)"| Redis
    Beat -->|"Cron Schedule (DB 1)"| Redis
    Redis --> Worker
    Worker --> Postgres
    Worker -->|"Cache Invalidate (DB 0)"| Redis
    Worker -->|"SMTP :1025"| Mailpit
```

### Frontend-to-Backend Request Flow

```mermaid
sequenceDiagram
    participant U as Browser (React Client)
    participant N as Nginx (:80)
    participant D as Django / DRF (:8000)
    participant R as Redis (DB 0)
    participant P as PostgreSQL 16

    U->>N: GET /api/sessions/?category=BREATHWORK
    N->>N: Apply limit_req zone (api_limit)
    N->>D: Forward request + X-Forwarded-* headers
    D->>R: Check DRF throttle counter
    D->>R: GET sessions_catalog:v{N}:{query_hash}
    alt Cache HIT
        R-->>D: Cached JSON payload
        D-->>N: 200 OK (X-Cache: HIT)
    else Cache MISS
        D->>P: Query Session annotated with active Booking counts
        P-->>D: Rows
        D->>R: SET key (TTL 120s)
        D-->>N: 200 OK (X-Cache: MISS)
    end
    N-->>U: JSON response (gzip + security headers)

    Note over U,D: Authenticated mutation when access token expired
    U->>N: POST /api/bookings/ (expired Bearer token)
    N->>D: Forward
    D-->>U: 401 Unauthorized
    U->>N: POST /api/auth/token/refresh/ (HttpOnly cookie + X-Requested-With)
    N->>D: Rotate & blacklist old refresh token
    D-->>U: 200 OK (new in-memory access token + Set-Cookie)
    U->>N: Retry POST /api/bookings/ (fresh Bearer token)
    N->>D: Forward
    D-->>U: 201 Created
```

### Key Architectural Decisions

- **Static Next.js export behind Nginx:** Keeps the frontend strictly client-side per the assessment PDF and eliminates running a separate Node.js server in production. Dynamic session detail URLs use `/sessions/detail/?id=<uuid>` rather than build-time dynamic path segments so refreshes and bookmarks never 404 on static hosting.
- **Same-origin reverse proxy:** Nginx serves frontend, API, Django admin, and MinIO reads from `http://localhost`, keeping `HttpOnly` refresh cookies scoped cleanly to `/api/auth/` and removing browser CORS issues against internal Docker hostnames (`http://minio:9000`).
- **Dual-database absence of MongoDB & single backend framework:** A single Django/DRF service with PostgreSQL matches the relational structure (`User -> Session -> Booking -> Payment`) where transactional row locks and unique constraints prevent race conditions.
- **Chainguard MinIO image (`cgr.dev/chainguard/minio:latest`):** Official `minio/minio` images were removed from Docker Hub in October 2025; Chainguard publishes maintained S3/MinIO-compatible container images used directly by `docker-compose.yml`, while bucket creation runs from Python (`init_storage.py`) via `boto3` to avoid extra shell-client image dependencies.
- **Computed seat counts instead of denormalized counter columns:** `seats_taken` is derived using a single annotated SQL `Count` on active bookings (`CONFIRMED`, or `PENDING_PAYMENT` with `expires_at > now`), preventing counter drift while row-level locking protects writes.

---

## 7. Frontend Architecture

- **Framework mode:** Next.js 15 App Router configured with `output: "export"`, `trailingSlash: true`, and `images: { unoptimized: true }` (`frontend/next.config.mjs`). Components reading `useSearchParams()` (`/auth/`, `/sessions/detail/`) are wrapped in `<Suspense>` boundaries to satisfy static prerendering.
- **State management:**
  - `AuthProvider` (`frontend/src/lib/auth-context.js`) hydrates public capability flags (`/api/auth/config/`) and attempts silent session hydration via `POST /api/auth/token/refresh/` on initial load.
  - `ToastProvider` (`frontend/src/components/Toast.js`) exposes `success`, `error`, and `info` transient notifications.
- **HTTP client (`frontend/src/lib/api.js`):**
  - Stores the JWT access token strictly in a module-scoped variable (`let accessToken = null`), never in `localStorage` or `sessionStorage`.
  - Attaches `credentials: "include"` and `X-Requested-With: XMLHttpRequest` to every request.
  - Deduplicates concurrent refresh calls through a shared `refreshPromise` lock.
  - Automatically retries non-`/auth/` requests once after refreshing on HTTP `401`.
- **Styling system:** Warm alabaster (`#FAF7F2`), deep sage (`#1E3F35`), terracotta clay (`#B56542`), and sand borders (`#E7E0D5`) defined in `frontend/tailwind.config.js`. Fonts (`Cormorant Garamond` and `Plus Jakarta Sans`) load via Google Fonts `<link>` tags in `layout.js` with serif/sans fallbacks so offline Docker builds do not fail fetching fonts at compile time.
- **Razorpay script loading:** `frontend/src/lib/razorpay.js` dynamically injects `https://checkout.razorpay.com/v1/checkout.js` only when a user initiates checkout on a paid session.

---

## 8. Backend Architecture

The Django project separates configuration (`backend/config/`) from three cohesive domain apps (`backend/apps/`):

- **`apps.accounts`:** Custom UUID `User` model (`USERNAME_FIELD = "email"`), Google OAuth 2.0 + PKCE helpers (`services.py`), DRF permission classes (`IsCreator`, `IsCreatorOrReadOnly`, `IsSessionOwner`), scoped throttle classes (`throttles.py`), image validation (`validate_image_file`), and cookie-backed JWT rotation/blacklisting views.
- **`apps.marketplace`:** `Session` model, `SessionFilter` (`django-filter`), versioned Redis catalog caching (`cache.py`), S3/MinIO storage backend (`PublicMinIOStorage` in `storage.py`), public vs. creator CRUD views, and management commands (`init_storage`, `seed_demo`).
- **`apps.bookings`:** `Booking`, `Payment`, and `WebhookEvent` models, transactional domain services (`services.py`: seat-locked creation, HMAC verification, idempotent webhook ledger, cancellation), Celery tasks (`tasks.py`), and creator booking/analytics endpoints.

Service-layer separation keeps DRF views focused on HTTP parsing, permissions, throttling, and serialization while database transactions, external API calls, and side-effect scheduling reside in `services.py`.

---

## 9. Database Design, Schemas, and Relationships

### Entity-Relationship Diagram

```mermaid
erDiagram
    USER ||--o{ SESSION : "creates (creator_id)"
    USER ||--o{ BOOKING : "makes (user_id)"
    SESSION ||--o{ BOOKING : "receives (session_id)"
    BOOKING ||--o| PAYMENT : "has (booking_id)"

    USER {
        uuid id PK
        string email UK
        string name
        text bio
        string role "USER or CREATOR"
        bool role_selected
        string google_sub UK "nullable"
        string avatar "ImageField path"
        string avatar_url
        bool is_active
        bool is_staff
        datetime date_joined
        datetime updated_at
    }

    SESSION {
        uuid id PK
        uuid creator_id FK
        string title
        string subtitle
        text description
        string category "7 enum choices"
        decimal price_inr "Min 0.00"
        int capacity "Min 1"
        datetime start_time
        datetime end_time
        int duration_minutes
        string language
        string format_type
        string meeting_link "gated"
        json highlights
        string cover_image "ImageField path"
        string cover_image_url
        string status "DRAFT, PUBLISHED, CANCELLED"
        datetime created_at
        datetime updated_at
    }

    BOOKING {
        uuid id PK
        uuid user_id FK
        uuid session_id FK
        string status "PENDING_PAYMENT, CONFIRMED, CANCELLED, EXPIRED, FAILED"
        string payment_status "NOT_REQUIRED, PENDING, PAID, FAILED, REFUNDED"
        decimal amount_inr
        datetime expires_at "nullable"
        bool confirmation_email_sent
        bool reminder_sent
        datetime created_at
        datetime updated_at
    }

    PAYMENT {
        uuid id PK
        uuid booking_id FK "unique OneToOne"
        string provider "razorpay or mock"
        string razorpay_order_id UK "nullable"
        string razorpay_payment_id UK "nullable"
        string razorpay_signature
        int amount_paise
        string currency "INR"
        string status
        json raw_metadata
        datetime verified_at "nullable"
        datetime created_at
        datetime updated_at
    }

    WEBHOOK_EVENT {
        uuid id PK
        string event_id UK
        string event_type
        json payload
        bool processed
        datetime processed_at "nullable"
        datetime created_at
    }
```

### Key Indexes and Constraints

| Table | Index / Constraint | Purpose |
| :--- | :--- | :--- |
| `accounts_user` | `email` (unique + indexed), `google_sub` (unique), `role` (indexed) | Fast OAuth lookups and role filtering |
| `marketplace_session` | `mkt_sess_status_start_idx` `(status, start_time)` | Public catalog listing query |
| `marketplace_session` | `mkt_sess_cat_status_idx` `(category, status)` | Category-filtered queries |
| `marketplace_session` | `mkt_sess_creator_status_idx` `(creator, status)` | Creator Studio management queries |
| `bookings_booking` | `bkg_user_status_idx` `(user, status)` | User dashboard active/past views |
| `bookings_booking` | `bkg_session_status_idx` `(session, status)` | Live seat counts and analytics |
| `bookings_booking` | `uniq_active_booking_per_user_session` (partial `UniqueConstraint` on `(user, session)` where `status IN ['PENDING_PAYMENT', 'CONFIRMED']`) | Guarantees at most one active booking per user per session even under concurrent writes |
| `bookings_payment` | `booking_id` (`OneToOne`), `razorpay_order_id` (unique), `razorpay_payment_id` (unique) | Prevents duplicate payment records for one booking or Razorpay ID |
| `bookings_webhook_event` | `event_id` (unique + indexed) | Idempotency ledger for webhook retries |

Additional tables managed by Django/SimpleJWT: `django_migrations`, `django_admin_log`, `auth_group`, `auth_permission`, `django_session`, `token_blacklist_outstandingtoken`, and `token_blacklist_blacklistedtoken`.

### Booking Concurrency and Database Interaction Flow

```mermaid
sequenceDiagram
    participant U1 as User A
    participant U2 as User B
    participant S as Booking Service
    participant DB as PostgreSQL 16
    participant R as Redis Cache
    participant C as Celery Worker

    par Concurrent requests for final seat (capacity = 1)
        U1->>S: POST /api/bookings/
        U2->>S: POST /api/bookings/
    end
    S->>DB: BEGIN transaction
    S->>DB: SELECT * FROM marketplace_session WHERE id=? FOR UPDATE (User A acquires lock)
    Note over DB,U2: User B blocks waiting on row lock
    S->>DB: Reclaim expired PENDING_PAYMENT holds
    S->>DB: COUNT active bookings (0 < 1)
    S->>DB: INSERT bookings_booking (CONFIRMED or PENDING_PAYMENT)
    S->>DB: COMMIT (releases lock)
    S->>R: INCR sessions_catalog_version
    S->>C: on_commit -> send_booking_confirmation_email (if free)
    S-->>U1: 201 Created

    DB-->>S: Lock acquired by User B
    S->>DB: COUNT active bookings (1 >= 1)
    S->>DB: ROLLBACK
    S-->>U2: 409 Conflict (code: sold_out)
```

---

## 10. API Endpoints and Integrations

All endpoints are prefixed with `/api/` (plus Django Admin at `/admin/`). Global pagination uses `PageNumberPagination` (`PAGE_SIZE = 12`). Creator session listing disables pagination (`pagination_class = None`) so facilitators view their full catalog in Creator Studio.

### Platform & Documentation

| Method | Path | Auth | Purpose |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/health/` | Public | Executes `SELECT 1` on DB and ping write/read on Redis (`200` or `503`) |
| `GET` | `/api/schema/` | Public | OpenAPI 3.0 YAML/JSON schema (`drf-spectacular`) |
| `GET` | `/api/docs/` | Public | Interactive Swagger UI |
| `GET` | `/admin/` | Django staff | Django Admin console |

### Authentication & Profile (`apps/accounts/urls.py`)

| Method | Path | Auth / Throttle | Request / Response Highlights |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/auth/config/` | Public (`no auth`) | Returns `google_oauth_enabled`, `razorpay_enabled`, `razorpay_key_id`, `payment_mode`, `mock_payments_enabled` |
| `GET` | `/api/auth/google/login/` | Public / `auth` | Sets signed `ahoum_oauth_state` cookie (PKCE verifier + state), redirects `302` to Google |
| `GET` | `/api/auth/google/callback/` | Public / `auth` | Validates `state`, exchanges `code`, verifies ID token, upserts user, sets `HttpOnly` refresh cookie, redirects to `/auth/callback/` |
| `POST` | `/api/auth/token/refresh/` | Cookie + CSRF / `auth` | Validates `Origin` + `X-Requested-With`, rotates/blacklists cookie, returns `{ access, user }` |
| `POST` | `/api/auth/logout/` | Cookie + CSRF / `auth` | Blacklists refresh token if present and clears `ahoum_refresh` cookie |
| `POST` | `/api/auth/onboarding/role/` | JWT / `auth` | One-time selection (`{"role": "USER" \| "CREATOR"}`); reissues JWT with updated `role` claim |
| `GET` | `/api/profile/` | JWT | Returns current user profile |
| `PATCH` | `/api/profile/` | JWT | Updates `name` and `bio` only (`role`, `email`, `role_selected`, `avatar` are read-only) |
| `POST` | `/api/profile/avatar/` | JWT / `upload` | Multipart field `avatar` (max 5 MB; `.jpg`, `.jpeg`, `.png`, `.webp`); uploads to MinIO/S3 |
| `POST` | `/api/profile/upgrade-role/` | JWT / `auth` | Upgrades `USER` to `CREATOR` and reissues JWT + refresh cookie |

### Sessions Catalog (`apps/marketplace/urls.py`)

| Method | Path | Auth / Throttle | Notes |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/categories/` | Public | Returns list of 7 `{ value, label }` category options |
| `GET` | `/api/sessions/` | Public | Supports `search`, `category`, `min_price`, `max_price`, `date_from`, `date_to`, `available_only`, `ordering`, `page`; sets `X-Cache: HIT \| MISS` |
| `GET` | `/api/sessions/<uuid:pk>/` | Optional JWT | Returns detail + `highlights` + `user_booking`; exposes `meeting_link` only to creator or confirmed attendee |
| `GET` | `/api/creator/sessions/` | `IsCreator` | Unpaginated list of creator's own sessions (all statuses) |
| `POST` | `/api/creator/sessions/` | `IsCreator` | Creates session (`end_time > start_time`, future `start_time`), invalidates catalog cache |
| `GET/PUT/PATCH/DELETE` | `/api/creator/sessions/<uuid:pk>/` | `IsCreator` + `IsSessionOwner` | `DELETE` soft-cancels if bookings exist; invalidates catalog cache |
| `POST` | `/api/creator/sessions/<uuid:pk>/cover/` | `IsCreator` + `IsSessionOwner` / `upload` | Multipart field `cover_image`; replaces previous stored object, invalidates catalog cache |

### Bookings, Payments & Analytics (`apps/bookings/urls.py`)

| Method | Path | Auth / Throttle | Notes |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/bookings/` | JWT | Supports `?scope=all \| active \| past`; exposes `meeting_link` only on `CONFIRMED` bookings |
| `POST` | `/api/bookings/` | JWT / `booking` | Body `{"session_id": "<uuid>"}`; returns `{ booking, created, payment_order? }` (`201` new, `200` reused hold, `409` sold out/already booked) |
| `POST` | `/api/bookings/<uuid:pk>/cancel/` | JWT / `booking` | Marks active upcoming booking `CANCELLED` (and local `PAID` status `REFUNDED`), releases seat, invalidates cache |
| `POST` | `/api/payments/verify/` | JWT / `payment` | Body `{ razorpay_order_id, razorpay_payment_id, razorpay_signature }`; verifies HMAC-SHA256 and confirms booking |
| `POST` | `/api/payments/webhook/razorpay/` | Public HMAC / `webhook` | Verifies raw-body `X-Razorpay-Signature`, deduplicates by `X-Razorpay-Event-Id` (or SHA-256 fallback); handles `payment.captured`, `order.paid`, `payment.failed` |
| `GET` | `/api/creator/bookings/` | `IsCreator` | Bookings across owned sessions; optional `session_id` and `status` filters |
| `GET` | `/api/creator/analytics/` | `IsCreator` | Returns aggregate revenue, confirmed bookings, active sessions, average occupancy %, and per-session breakdown |

### External Integrations

- **Google OAuth 2.0 / OIDC:** Uses `https://accounts.google.com/o/oauth2/v2/auth` and `https://oauth2.googleapis.com/token`. Verifies `id_token` signatures via `google.oauth2.id_token.verify_oauth2_token` with `clock_skew_in_seconds=10` and enforces `email_verified == True`.
- **Razorpay:** Server initializes orders using `razorpay.Client` (`currency: "INR"`, `amount` in paise derived from database `price_inr`). Checkout callback and webhook signatures are verified with `hmac.compare_digest`. Setting `PAYMENT_MODE=razorpay` with missing credentials returns HTTP `503` (`code: payment_not_configured`) unless local mock mode is explicitly enabled.

---

## 11. Authentication and Authorization

### Google OAuth 2.0 + PKCE + JWT Cookie Flow

```mermaid
sequenceDiagram
    participant U as Browser
    participant FE as Next.js Client
    participant BE as Django Backend
    participant G as Google OAuth 2.0
    participant DB as PostgreSQL

    U->>FE: Click "Continue with Google"
    FE->>BE: GET /api/auth/google/login/
    BE->>BE: Generate random state + PKCE verifier/S256 challenge
    BE-->>U: 302 Google Auth URL + Set-Cookie ahoum_oauth_state (signed, HttpOnly, 300s)

    U->>G: Sign in and consent (openid email profile)
    G-->>BE: GET /api/auth/google/callback/?code=...&state=...
    BE->>BE: Verify signed cookie & constant-time compare state
    BE->>G: POST /token (code + code_verifier + client_secret)
    G-->>BE: id_token
    BE->>BE: Verify id_token signature & email_verified=true
    BE->>DB: Upsert User by google_sub (or link by verified email without overwriting role)
    BE->>BE: Issue JWT access (15m) + refresh (7d) with role & email claims
    BE-->>U: 302 /auth/callback/ + Set-Cookie ahoum_refresh (HttpOnly, Path=/api/auth/) + delete state cookie

    FE->>BE: POST /api/auth/token/refresh/ (cookie + X-Requested-With header)
    BE->>BE: Validate Origin & header, blacklist old refresh, rotate cookie
    BE-->>FE: 200 { access, user } (access stored in JS memory only)

    alt user.role_selected == false
        FE->>U: Display Seeker vs Creator onboarding picker
        U->>FE: Select role
        FE->>BE: POST /api/auth/onboarding/role/
        BE->>DB: Save role & role_selected=true
        BE-->>FE: 200 { access, user } + rotated refresh cookie
    end
```

### Role-Based Access Matrix

| Action | Anonymous | `USER` | `CREATOR` (Other's Session) | `CREATOR` (Own Session) |
| :--- | :---: | :---: | :---: | :---: |
| Browse catalog & categories | Allowed | Allowed | Allowed | Allowed |
| View public session detail | Allowed | Allowed | Allowed | Allowed |
| View private `meeting_link` | Hidden | Only if `CONFIRMED` | Only if `CONFIRMED` | Allowed |
| Book a session | `401` | Allowed | Allowed | Blocked (`400 self_booking`) |
| Edit own profile / avatar | `401` | Allowed | Allowed | Allowed |
| Upgrade role to `CREATOR` | `401` | Allowed (dedicated endpoint) | Already creator (`400`) | Already creator (`400`) |
| Create session | `401` | `403` | Allowed | Allowed |
| Edit / delete / upload cover | `401` | `403` | `403` (`IsSessionOwner`) | Allowed |
| View creator bookings / analytics | `401` | `403` | Own sessions only | Allowed |

Public authentication endpoints (`GoogleLoginView`, `GoogleCallbackView`, `AuthConfigView`, `TokenRefreshCookieView`, `LogoutView`) and `RazorpayWebhookView` set `authentication_classes = []` so an expired `Bearer` header never blocks login, refresh, logout, or webhooks.

---

## 12. Background Processing, Task Queues, and Scheduling

Celery (`backend/config/celery.py`) uses Redis logical DB `/1` as broker and DB `/2` as result backend with `CELERY_TASK_ACKS_LATE = True` and JSON serialization.

```mermaid
flowchart LR
    API["Django API (on_commit)"] -->|"send_booking_confirmation_email"| Broker["Redis DB 1 (Broker)"]
    Beat["Celery Beat (PersistentScheduler)"] -->|"Every 2 min: expire_stale_bookings"| Broker
    Beat -->|"Every 15 min: send_upcoming_session_reminders"| Broker

    Broker --> Worker["Celery Worker (concurrency=2)"]
    Worker --> Postgres["PostgreSQL 16"]
    Worker --> Cache["Redis DB 0 (bump_catalog_version)"]
    Worker --> SMTP["Mailpit SMTP (:1025)"]
    SMTP --> UI["Mailpit Web UI (:8025)"]
```

Registered tasks in `backend/apps/bookings/tasks.py`:

| Task | Trigger | Behavior |
| :--- | :--- | :--- |
| `send_booking_confirmation_email(booking_id)` | Dispatched via `transaction.on_commit()` on free confirmation or verified payment | Skips if `confirmation_email_sent` is already `True`; sends booking summary including `meeting_link`; retries up to 3 times (`default_retry_delay = 30s`). |
| `expire_stale_bookings()` | Celery Beat `crontab(minute="*/2")` | Transitions `PENDING_PAYMENT` rows with `expires_at <= now` to `EXPIRED` and bumps catalog cache version if rows changed. |
| `send_upcoming_session_reminders()` | Celery Beat `crontab(minute="*/15")` | Emails confirmed attendees whose session starts within the next 2 hours (`reminder_sent = False`) and flags `reminder_sent = True`. |

`celery_beat` stores its schedule file at `/tmp/celerybeat-schedule` so the non-root `appuser` has write access without volume permission errors.

---

## 13. Redis Caching and Data Flow

Redis 7 (`redis:7-alpine`, append-only persistence enabled) serves three isolated logical databases:

| Redis DB | Env Variable | Role |
| :--- | :--- | :--- |
| `/0` | `REDIS_URL` | Django default cache (`KEY_PREFIX = "ahoum"`): versioned session catalog cache and DRF throttle counters shared across all Gunicorn workers |
| `/1` | `CELERY_BROKER_URL` | Celery task message broker |
| `/2` | `CELERY_RESULT_BACKEND` | Celery task result storage |

### Versioned O(1) Catalog Cache Invalidation

Defined in `backend/apps/marketplace/cache.py`:

- Every `GET /api/sessions/` query computes a SHA-256 digest (first 24 hex chars) of its sorted query parameters and reads `sessions_catalog:v{version}:{digest}` (`TTL = 120s`).
- Responses expose `X-Cache: HIT` or `X-Cache: MISS`.
- Any mutation that changes catalog contents or remaining seat counts (session create/update/delete/cover upload, booking creation, payment confirmation, cancellation, stale hold expiry) invokes `bump_catalog_version()`, executing an atomic `cache.incr("sessions_catalog_version")`.
- Old query variants expire naturally via TTL without blocking Redis with `KEYS *` or `SCAN`.

---

## 14. Error Handling, Validation, and Security

### Dual-Layer Rate Limiting

| Layer | Scope | Limit |
| :--- | :--- | :--- |
| Nginx `limit_req` | `/api/auth/` (`auth_limit`) | `10r/s`, `burst=20 nodelay`, HTTP `429` |
| Nginx `limit_req` | `/api/bookings/` & `/api/payments/` (`booking_limit`) | `10r/s`, `burst=20 nodelay`, HTTP `429` |
| Nginx `limit_req` | `/api/` (`api_limit`) | `30r/s`, `burst=50 nodelay`, HTTP `429` |
| DRF Throttle (Redis) | `anon` / `user` | `120/min` / `300/min` |
| DRF Throttle (Redis) | `auth` | `20/min` |
| DRF Throttle (Redis) | `booking` | `15/min` |
| DRF Throttle (Redis) | `payment` | `25/min` |
| DRF Throttle (Redis) | `upload` | `10/min` |
| DRF Throttle (Redis) | `webhook` | `60/min` |

### Application Security & Validation Controls

- **OAuth CSRF & interception protection:** Signed 300-second `HttpOnly` cookie holds random `state` and PKCE `code_verifier`; state comparison uses `secrets.compare_digest`.
- **JWT XSS/CSRF defense:** Access tokens (15m) live exclusively in JS memory; refresh tokens (7d) live in `HttpOnly`, `SameSite=Lax`, path-scoped (`/api/auth/`) cookies. Cookie refresh/logout endpoints require matching `Origin` (when sent) and `X-Requested-With: XMLHttpRequest`, returning `403` otherwise.
- **Role escalation prevention:** `UserProfileSerializer` locks `role`, `role_selected`, `email`, and `avatar` as `read_only_fields`.
- **Meeting link confidentiality:** Hidden from public endpoints and unbooked or unpaid session details; revealed only to the creator or a `CONFIRMED` attendee.
- **Payment integrity:** Server computes `amount_paise` from database pricing; rejects invalid Checkout or Webhook HMAC-SHA256 signatures using `hmac.compare_digest`; rolls back bookings cleanly on Razorpay order creation errors.
- **Upload hardening:** Enforces `MAX_IMAGE_UPLOAD_BYTES = 5 MB`, extension whitelist (`.jpg`, `.jpeg`, `.png`, `.webp`), Pillow `Image.open().verify()` inspection, UUID filenames, and Nginx `limit_except GET HEAD { deny all; }` on `/storage/`.
- **Single non-duplicated response headers:** Nginx hides upstream Django `X-Frame-Options`, `X-Content-Type-Options`, and `Referrer-Policy` headers on `/api/` and `/admin/` and applies one consistent set (`SAMEORIGIN`, `nosniff`, `strict-origin-when-cross-origin`).
- **Non-root backend execution:** Backend, Celery worker, and Celery beat containers execute as `appuser`.
- **Container build hygiene:** `backend/.dockerignore` and `frontend/.dockerignore` exclude `.venv`, `db.sqlite3`, `node_modules`, `.next`, and `out`.

### Error Handling Behavior
- Domain errors raise `BookingDomainError(message, status_code, code)` mapped to JSON `{ detail, code }` (`400`, `403`, `404`, `409`, `502`, `503`).
- Frontend `parseErrorMessage` extracts DRF `detail` strings or field-level validation messages, shows toast/inline alerts, and offers retry actions on catalog load failures.

---

## 15. Docker Configuration and Deployment Architecture

### Deployment Topology

```mermaid
flowchart TB
    Host["Host Ports (:80, :8025, :9001)"]

    subgraph Net["Docker Bridge Network: ahoum_net"]
        Nginx["nginx (:80 -> host :80)"]
        FE["frontend (:3000 internal)"]
        BE["backend (Gunicorn :8000 internal, healthcheck)"]
        CW["celery_worker (concurrency=2)"]
        CB["celery_beat (cron scheduler)"]
        DB["db (postgres:16-alpine :5432, healthcheck)"]
        RD["redis (redis:7-alpine :6379, healthcheck)"]
        MN["minio (chainguard/minio :9000 / :9001 -> host :9001)"]
        MP["mailpit (SMTP :1025 / UI :8025 -> host :8025)"]
    end

    subgraph Vols["Named Docker Volumes"]
        VPG["postgres_data"]
        VRD["redis_data"]
        VMN["minio_data"]
    end

    Host --> Nginx
    Host --> MP
    Host --> MN
    Nginx --> FE
    Nginx --> BE
    Nginx --> MN
    BE --> DB
    BE --> RD
    BE --> MN
    CW --> DB
    CW --> RD
    CW --> MP
    CB --> DB
    CB --> RD
    DB --- VPG
    RD --- VRD
    MN --- VMN
```

### Service Reference (`docker-compose.yml`)

| Service | Image / Build | Startup Ordering | Role |
| :--- | :--- | :--- | :--- |
| `db` | `postgres:16-alpine` | Healthcheck (`pg_isready`) | Relational persistence (`postgres_data` volume) |
| `redis` | `redis:7-alpine` | Healthcheck (`redis-cli ping`) | Cache, throttles, Celery broker (`redis_data` volume) |
| `minio` | `cgr.dev/chainguard/minio:latest` | Independent | S3-compatible object storage (`minio_data` volume, console `:9001`) |
| `mailpit` | `axllent/mailpit:latest` | Independent | Local SMTP sandbox (`:8025`) |
| `backend` | `./backend/Dockerfile` (`SERVICE_ROLE=web`) | Waits for healthy `db`, `redis`, started `minio` | Runs `migrate`, `init_storage`, `seed_demo` (if `SEED_DEMO_DATA=true`), `collectstatic`, Gunicorn (`3` workers) |
| `celery_worker` | `./backend/Dockerfile` (`SERVICE_ROLE=celery_worker`) | Waits for healthy `db`, `redis`, `backend` | Executes async confirmation emails and scheduled tasks |
| `celery_beat` | `./backend/Dockerfile` (`SERVICE_ROLE=celery_beat`) | Waits for healthy `db`, `redis`, `backend` | Schedules expiry (2m) and reminder (15m) jobs |
| `frontend` | `./frontend/Dockerfile` (multi-stage) | Independent | Builds static export on `node:22-alpine`, serves via `nginx:1.27-alpine` on `:3000` |
| `nginx` | `./nginx/Dockerfile` | Waits for healthy `backend`, started `frontend`, `minio` | Public entrypoint on `:80` |

`backend/Dockerfile` strips CRLF line endings from `entrypoint.sh` during image build (`sed -i 's/\r$//' /app/entrypoint.sh`) to avoid `/bin/sh^M` errors on Windows hosts.

---

## 16. Environment Variables and Configuration

Every variable referenced in `.env.example`:

| Variable | Default in `.env.example` | Description |
| :--- | :--- | :--- |
| `DEBUG` | `true` | Django debug flag (must be `false` in production; mock payments are disabled when `false`) |
| `SECRET_KEY` | placeholder | Django signing key and OAuth state cookie key (generate 50+ random chars) |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1,backend,nginx` | Comma-separated host whitelist |
| `TIME_ZONE` | `Asia/Kolkata` | Django and Celery timezone |
| `SITE_URL` | `http://localhost` | Backend base URL |
| `FRONTEND_URL` | `http://localhost` | Redirect target after OAuth and links in email templates |
| `CSRF_TRUSTED_ORIGINS` | `http://localhost,http://127.0.0.1` | Comma-separated trusted origins for CSRF checks |
| `CORS_ALLOWED_ORIGINS` | `http://localhost,http://127.0.0.1` | Allowed origins for CORS + `Origin` validation on cookie auth endpoints |
| `POSTGRES_DB` / `POSTGRES_USER` / `POSTGRES_PASSWORD` | `ahoum_db` / `ahoum_user` / dev password | Postgres container bootstrap credentials |
| `POSTGRES_HOST` / `POSTGRES_PORT` | `db` / `5432` | Fallback host/port used by `entrypoint.sh` |
| `DATABASE_URL` | `postgresql://...@db:5432/ahoum_db` | Parsed by `dj-database-url` (`conn_max_age=60`) |
| `REDIS_URL` | `redis://redis:6379/0` | Cache and DRF throttling Redis URI |
| `CELERY_BROKER_URL` | `redis://redis:6379/1` | Celery broker Redis URI |
| `CELERY_RESULT_BACKEND` | `redis://redis:6379/2` | Celery result backend Redis URI |
| `JWT_ACCESS_MINUTES` | `15` | Access token lifetime |
| `JWT_REFRESH_DAYS` | `7` | Refresh cookie lifetime |
| `COOKIE_SECURE` | `false` | Set `true` behind HTTPS |
| `COOKIE_SAMESITE` | `Lax` | Cookie SameSite policy |
| `GOOGLE_OAUTH_CLIENT_ID` | *(empty)* | Google Web Application OAuth 2.0 Client ID |
| `GOOGLE_OAUTH_CLIENT_SECRET` | *(empty)* | Google OAuth 2.0 Client Secret |
| `GOOGLE_OAUTH_REDIRECT_URI` | `http://localhost/api/auth/google/callback/` | Registered callback URL |
| `PAYMENT_MODE` | `razorpay` | `razorpay` or `mock` |
| `ALLOW_MOCK_PAYMENTS` | `false` | Explicit guard required alongside `PAYMENT_MODE=mock` and `DEBUG=true` |
| `RAZORPAY_KEY_ID` | *(empty)* | Razorpay Key ID (use `rzp_test_...` for evaluation) |
| `RAZORPAY_KEY_SECRET` | *(empty)* | Razorpay Key Secret |
| `RAZORPAY_WEBHOOK_SECRET` | *(empty)* | Shared HMAC secret for `/api/payments/webhook/razorpay/` |
| `BOOKING_HOLD_MINUTES` | `15` | Seat hold window before Celery Beat expires unpaid reservations |
| `USE_S3_STORAGE` | `true` | Switches between `PublicMinIOStorage` and local `FileSystemStorage` |
| `MINIO_ROOT_USER` / `MINIO_ROOT_PASSWORD` | `ahoum_minio` / dev password | MinIO root credentials |
| `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` | `ahoum_minio` / dev password | `boto3` credentials (swap for AWS IAM keys in cloud deployment) |
| `AWS_STORAGE_BUCKET_NAME` | `ahoum-media` | Bucket created by `init_storage` |
| `AWS_S3_ENDPOINT_URL` | `http://minio:9000` | Internal S3 endpoint |
| `AWS_S3_REGION_NAME` | `us-east-1` | S3 signing region |
| `PUBLIC_STORAGE_BASE_URL` | `http://localhost/storage` | Browser-facing prefix rewritten by `PublicMinIOStorage.url()` |
| `EMAIL_BACKEND` | `django.core.mail.backends.smtp.EmailBackend` | SMTP backend (switch to console/locmem or transactional provider) |
| `EMAIL_HOST` / `EMAIL_PORT` / `EMAIL_USE_TLS` | `mailpit` / `1025` / `false` | Outbound SMTP connection settings |
| `EMAIL_HOST_USER` / `EMAIL_HOST_PASSWORD` | *(empty)* | Optional SMTP auth credentials |
| `DEFAULT_FROM_EMAIL` | `Ahoum Marketplace <noreply@ahoum.local>` | Sender header for confirmation/reminder emails |
| `SEED_DEMO_DATA` | `true` | Runs idempotent `seed_demo` on web container start when `Session` table is empty |
| `NEXT_PUBLIC_API_URL` | `/api` | Build-time API base URL embedded into static bundle |
| `NEXT_PUBLIC_RAZORPAY_KEY_ID` | *(empty)* | Optional build-time fallback (backend also supplies `key_id` dynamically) |
| `NEXT_PUBLIC_SITE_URL` | `http://localhost` | Public frontend origin |

---

## 17. Installation, Running Locally, and Evaluation Walkthrough

### Prerequisites
- Docker Desktop (with Compose v2) and Git.
- Google Cloud **OAuth 2.0 Client ID** (type: *Web application*, not an API key).
- Razorpay **Test Mode** API keys (`rzp_test_...`) — or opt-in local simulation (`PAYMENT_MODE=mock`, `ALLOW_MOCK_PAYMENTS=true`).

### Option A: Docker Compose (Recommended — Matches Assessment Specification)

```bash
git clone https://github.com/aniketraman011/Ahoum-SpiritualTech.git
cd Ahoum-SpiritualTech
cp .env.example .env
```

Update `.env` with a strong `SECRET_KEY`, Google OAuth 2.0 credentials, and Razorpay Test Mode keys (never commit `.env`). Then start all 9 containers:

```bash
docker-compose up --build
```

Access points:

| Service | URL |
| :--- | :--- |
| Web Application | `http://localhost` |
| API Health Check | `http://localhost/api/health/` |
| Swagger UI / OpenAPI | `http://localhost/api/docs/` (`http://localhost/api/schema/`) |
| Django Admin | `http://localhost/admin/` |
| Mailpit Inbox | `http://localhost:8025` |
| MinIO Web Console | `http://localhost:9001` |

### Option B: Non-Docker Local Development Override

`backend/config/settings_local.py` loads root `.env`, switches to SQLite (`backend/db.sqlite3`), `LocMemCache`, eager Celery tasks, console email output, local `media/` serving, and overrides `FRONTEND_URL=http://localhost:3000` and `GOOGLE_OAUTH_REDIRECT_URI=http://localhost:8000/api/auth/google/callback/`.

```bash
# Terminal 1: Backend
cd backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
export DJANGO_SETTINGS_MODULE=config.settings_local  # PowerShell: $env:DJANGO_SETTINGS_MODULE="config.settings_local"
python manage.py migrate
python manage.py seed_demo
python manage.py runserver 127.0.0.1:8000

# Terminal 2: Frontend
cd frontend
npm ci
NEXT_PUBLIC_API_URL=http://localhost:8000/api NEXT_PUBLIC_SITE_URL=http://localhost:3000 npm run dev -- --port 3000
```

### Google OAuth 2.0 Client Setup

1. Open Google Cloud Console → **APIs & Services → OAuth consent screen** (External → Testing → add your Google email as a Test User).
2. Navigate to **Credentials → + Create Credentials → OAuth client ID → Web application**.
3. Register:
   - **Authorized JavaScript origins:** `http://localhost` (plus `http://localhost:3000` if using Option B)
   - **Authorized redirect URIs:** `http://localhost/api/auth/google/callback/` (plus `http://localhost:8000/api/auth/google/callback/` if using Option B)
4. Store the Client ID and Client Secret in `.env` as `GOOGLE_OAUTH_CLIENT_ID` and `GOOGLE_OAUTH_CLIENT_SECRET`, then recreate `backend`: `docker compose up -d backend`.

### Razorpay Test Mode Setup

1. Open Razorpay Dashboard → **Account & Settings → API Keys** with the mode toggle switched to **Test Mode**.
2. Generate keys beginning with `rzp_test_` and populate `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `NEXT_PUBLIC_RAZORPAY_KEY_ID`, and a random `RAZORPAY_WEBHOOK_SECRET` in `.env`.
3. Recreate services: `docker compose up --build -d frontend backend celery_worker celery_beat`.
4. *(Optional webhook forwarding)* Expose port `80` with a tunnel and subscribe Razorpay webhooks to `payment.captured`, `order.paid`, and `payment.failed` targeting `/api/payments/webhook/razorpay/`.

### Evaluation Walkthrough

1. Open `http://localhost/` and test search, category chips, `min_price`/`max_price` (300 ms debounced), `date_from`, `available_only`, and empty-state reset. Inspect `X-Cache: MISS` followed by `X-Cache: HIT` on `/api/sessions/`.
2. Navigate to `http://localhost/auth/` and select **Continue with Google**. Choose `Seeker (User)` or `Facilitator (Creator)` during first-time onboarding.
3. From **Creator Studio** (`/creator/`), create a session (price `0` for instant booking or `> 0` for Razorpay checkout) and upload a cover image. Confirm the stored image loads via `/storage/covers/...`.
4. From the catalog, open `/sessions/detail/?id=<uuid>` with a second account (or as another user) and click **Book Now**.
   - Free sessions confirm immediately and reveal the private `meeting_link`.
   - Paid sessions hold a seat for 15 minutes and open Razorpay Test Checkout; backend signature verification confirms the booking.
5. Open Mailpit (`http://localhost:8025`) to inspect the Celery-dispatched confirmation email, check `/dashboard/` for Active Bookings / profile editing / avatar upload, and review updated revenue and occupancy figures in `/creator/`.

### Production Deployment Considerations

The current Compose configuration targets local evaluation over HTTP. Before exposing the stack on a public domain:

- Set `DEBUG=false`, `COOKIE_SECURE=true`, `ALLOW_MOCK_PAYMENTS=false`, strong unique `SECRET_KEY` and database/MinIO passwords, and exact domain values in `ALLOWED_HOSTS`, `SITE_URL`, `FRONTEND_URL`, `CORS_ALLOWED_ORIGINS`, and `CSRF_TRUSTED_ORIGINS`.
- Terminate TLS/HTTPS in front of Nginx (or managed load balancer) and switch `EMAIL_BACKEND` / SMTP variables from Mailpit to a production transactional email provider.
- Replace `minio` with managed S3 (or S3-compatible object storage) by updating `AWS_*` and `PUBLIC_STORAGE_BASE_URL` environment variables, keeping `USE_S3_STORAGE=true`.

---

## 18. Testing, CI/CD, and Known Boundaries

### Backend Test Inventory (`backend/apps/tests/`)

12 `django.test.TestCase` methods covering security, caching, concurrency, and payments:

- `test_auth_rbac.py`
  - `test_unauthenticated_profile_rejected`
  - `test_profile_patch_cannot_escalate_role`
  - `test_onboarding_role_selection_once`
  - `test_explicit_upgrade_to_creator`
  - `test_user_cannot_access_creator_endpoints`
  - `test_refresh_cookie_requires_csrf_header`
- `test_sessions_cache.py`
  - `test_public_catalog_caches_and_invalidates_on_create`
  - `test_meeting_link_hidden_from_public`
  - `test_creator_cannot_modify_another_creators_session`
- `test_bookings_payments.py`
  - `test_single_seat_prevents_overbooking_and_reveals_link_after_booking`
  - `test_creator_cannot_book_own_session`
  - `test_razorpay_signature_verification_and_idempotent_webhook`

### Running Checks Locally

```bash
# Inside running Docker backend (PostgreSQL + Redis)
docker compose exec backend python manage.py check
docker compose exec backend python manage.py makemigrations --check --dry-run
docker compose exec backend python manage.py test apps.tests --verbosity=2

# Backend linter (with local Python venv or CI environment)
cd backend && ruff check apps config

# Frontend lint & static export build
cd frontend && npm ci && npm run lint && npm run build

# Docker Compose schema check
docker compose config --quiet
```

### GitHub Actions CI (`.github/workflows/ci.yml`)

Triggered on pushes and pull requests to `main`, `master`, and `develop`:

1. **`backend`:** Starts `postgres:16-alpine` and `redis:7-alpine` service containers, installs `backend/requirements.txt` + `ruff`, executes `ruff check apps config`, `python manage.py check`, `python manage.py makemigrations --check --dry-run`, and `python manage.py test apps.tests --verbosity=2`.
2. **`frontend`:** Uses Node 22, runs `npm ci`, `npm run lint`, and `npm run build` (static export check).
3. **`docker-validate`:** Copies `.env.example` to `.env` and validates `docker-compose.yml` via `docker compose config --quiet`.

### Scope Boundaries and Absent / Optional Items

- **Authentication provider:** Only Google OAuth 2.0 is present; GitHub OAuth is absent (optional alternative in the assessment specification).
- **Payment provider:** Only Razorpay is present; Stripe is absent (optional alternative). Cancelling a paid booking releases the seat and marks local `Booking.payment_status` / `Payment.status` as `REFUNDED` without calling Razorpay's external refund API.
- **Automated frontend tests:** No Jest, Vitest, or Playwright test suites are present; CI checks ESLint and static export compilation for the frontend.
- **Cloud deployment manifests:** No Kubernetes, Terraform, Helm, or automated CD deployment stage is present; `.github/workflows/ci.yml` performs CI validation only.
- **Additional JD technologies not used:** Flask and MongoDB are excluded in favor of Django/DRF and PostgreSQL as specified by the assessment PDF.
