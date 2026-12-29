# Ahoum SpiritualTech — Sessions Marketplace

A full-stack **Sessions Marketplace** web application built for the Ahoum SpiritualTech Full-Stack Developer Intern assignment. Seekers (`USER`) can browse, filter, and book wellness sessions with real-time seat protection and Razorpay checkout; facilitators (`CREATOR`) can create/manage sessions, upload cover images to MinIO/S3, inspect bookings, and track revenue & occupancy analytics.

---

## Architecture Overview

```text
Browser (http://localhost)
   │
   ▼
Nginx Reverse Proxy (:80)  ── rate limiting (limit_req) + security headers + gzip
   ├── /                  ──► Next.js Static Export Container (:3000)
   ├── /api/ & /admin/    ──► Django + DRF + Gunicorn (:8000)
   └── /storage/          ──► MinIO / S3 Object Storage (:9000/ahoum-media/)

Backend Services
   ├── PostgreSQL 16      ──► Persistent relational data + row-level booking locks
   ├── Redis 7            ──► Versioned catalog cache, DRF rate limiting, Celery broker
   ├── Celery Worker      ──► Async booking confirmation emails
   ├── Celery Beat        ──► Expire stale unpaid holds (2m) + upcoming reminders (15m)
   └── Mailpit (:8025)    ──► Local SMTP inbox UI to inspect sent emails
```

---

## Tech Stack

- **Frontend:** Next.js 15 (`output: 'export'`, strictly client-side), React 19, JavaScript, Tailwind CSS
- **Backend:** Django 5.1, Django REST Framework, SimpleJWT, `drf-spectacular` (OpenAPI/Swagger), Celery + Celery Beat, Redis
- **Database:** PostgreSQL 16
- **Authentication:** Google OAuth 2.0 (Authorization Code + PKCE + CSRF `state` cookie) → backend-issued JWT (in-memory access token + rotated `HttpOnly` refresh cookie)
- **Payments:** Razorpay (Test Mode orders, HMAC-SHA256 signature verification, idempotent webhook ledger)
- **Object Storage:** MinIO / S3-compatible (`cgr.dev/chainguard/minio`, wired via `django-storages` + `boto3` so AWS S3 works by swapping env vars)
- **DevOps:** Docker, Docker Compose, Nginx, GitHub Actions CI (`.github/workflows/ci.yml`)

> **Why `cgr.dev/chainguard/minio`?** Official `minio/minio` images were removed from Docker Hub / Quay in October 2025. Using Chainguard's maintained S3/MinIO-compatible image ensures `docker-compose up --build` succeeds cleanly on fresh machines.

---

## Key Engineering Highlights

1. **Booking Concurrency Protection:** `transaction.atomic()` + `Session.objects.select_for_update()` + partial `UniqueConstraint` (`uniq_active_booking_per_user_session`) prevents two users from booking the last available seat simultaneously.
2. **Payment Integrity:** Amounts are always computed server-side (`price_inr * 100`). Both checkout callbacks (`/api/payments/verify/`) and webhooks (`/api/payments/webhook/razorpay/`) verify HMAC-SHA256 signatures with `hmac.compare_digest`.
3. **Idempotent Webhooks:** `WebhookEvent` tracks processed `event_id` values so duplicate Razorpay deliveries safely return `200 {"status": "duplicate_ignored"}`.
4. **Atomic O(1) Redis Catalog Caching:** Catalog responses embed a version counter (`sessions_catalog:v{N}:{hash}`). Mutations call `cache.incr()` to invalidate every filtered page atomically without `KEYS *`.
5. **Dual-Layer Rate Limiting:** Nginx `limit_req_zone` + Redis-backed DRF throttles on auth (`20/min`), booking (`15/min`), payment (`25/min`), uploads (`10/min`), and webhooks (`60/min`).
6. **Strict RBAC & Privacy:** `IsCreator` + `IsSessionOwner` enforce creator ownership; generic `PATCH /api/profile/` cannot escalate roles; session `meeting_link` is hidden from public catalog and revealed only to the creator or confirmed attendees.
7. **Media Upload Hardening:** Pillow image verification, extension/size limits (5 MB max), UUID filenames, and same-origin Nginx `/storage/` proxying.
8. **Celery Background Workflows:** Confirmation emails dispatch on `transaction.on_commit()`, stale `PENDING_PAYMENT` seat holds auto-expire every 2 minutes, and session reminders run every 15 minutes.

---

## Quick Start (One Command)

### 1. Clone & Configure Environment

```bash
git clone <your-repo-url>
cd "Ahoum SpiritualTech"
cp .env.example .env
```

Edit `.env` and fill in:
- `SECRET_KEY` (generate a long random string)
- `GOOGLE_OAUTH_CLIENT_ID` & `GOOGLE_OAUTH_CLIENT_SECRET` (instructions below)
- `RAZORPAY_KEY_ID` (**Test Mode only**: `rzp_test_...`), `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET`
- *(Optional)* For offline local testing without Razorpay keys while `DEBUG=true`, set `PAYMENT_MODE=mock` and `ALLOW_MOCK_PAYMENTS=true` (explicitly displays a "Simulated Test Mode" badge in the UI).

### 2. Start Everything

```bash
docker-compose up --build
```

*(Works identically with `docker compose up --build`.)*

On startup, the backend automatically:
1. Waits for PostgreSQL and Redis
2. Runs Django migrations (`migrate --noinput`)
3. Creates the `ahoum-media` bucket in MinIO with a public-read policy (`init_storage`)
4. Seeds 8 curated wellness sessions across 3 facilitators (`seed_demo`, idempotent)
5. Collects static files and starts Gunicorn

### 3. Open the Services

| Service | URL |
| :--- | :--- |
| **Marketplace Web App** | http://localhost |
| **API Health Check** | http://localhost/api/health/ |
| **Swagger / OpenAPI Docs** | http://localhost/api/docs/ |
| **Django Admin** | http://localhost/admin/ |
| **Mailpit Inbox (Celery Emails)** | http://localhost:8025 |
| **MinIO Console** | http://localhost:9001 |

---

## Google OAuth 2.0 Client Setup

> **Important:** You need an **OAuth 2.0 Client ID** (type: *Web application*), **not** a Google Cloud API Key.

1. Open [Google Cloud Console → APIs & Services](https://console.cloud.google.com/apis/credentials).
2. Configure the **OAuth consent screen** (External → Testing → add your Google email as a Test User).
3. Go to **Credentials → + Create Credentials → OAuth client ID**.
4. Choose **Application type:** `Web application`.
5. Add:
   - **Authorized JavaScript origins:** `http://localhost`
   - **Authorized redirect URIs:** `http://localhost/api/auth/google/callback/`
6. Copy the generated **Client ID** and **Client Secret** into your local `.env`:
   ```env
   GOOGLE_OAUTH_CLIENT_ID=your-client-id.apps.googleusercontent.com
   GOOGLE_OAUTH_CLIENT_SECRET=your-client-secret
   GOOGLE_OAUTH_REDIRECT_URI=http://localhost/api/auth/google/callback/
   ```
7. Restart the backend container: `docker compose up -d backend`.

---

## Razorpay Setup (Test Mode Only)

> **Never use `rzp_live_...` keys for local development or assignments.**

1. Log in to [Razorpay Dashboard → Account & Settings → API Keys](https://dashboard.razorpay.com/app/keys).
2. Switch the top toggle to **Test Mode**.
3. Generate a key pair starting with `rzp_test_...` and copy into `.env`:
   ```env
   PAYMENT_MODE=razorpay
   RAZORPAY_KEY_ID=rzp_test_xxxxxxxxxxxxx
   RAZORPAY_KEY_SECRET=your_test_key_secret
   RAZORPAY_WEBHOOK_SECRET=your_webhook_secret
   NEXT_PUBLIC_RAZORPAY_KEY_ID=rzp_test_xxxxxxxxxxxxx
   ```
4. *(Optional Webhook)* Under **Developers → Webhooks**, configure events `payment.captured`, `order.paid`, and `payment.failed` pointing to `<your-public-tunnel>/api/payments/webhook/razorpay/` with the same `RAZORPAY_WEBHOOK_SECRET`.

---

## Example Demo Flow

1. **Browse Public Catalog (`/`):** Search, filter by category (*Breathwork*, *Sound Healing*, *Meditation*, etc.), price range, date, or available seats only. Notice the `X-Cache: MISS` → `HIT` header on `/api/sessions/`.
2. **Sign In via Google OAuth (`/auth/`):** Click **Continue with Google**. First-time users complete the one-time role selector (`Seeker` vs `Creator`).
3. **Create a Session (`/creator/`):** As a Creator, click **New Session**, fill details (set price to `0` for free or e.g. `499` for paid), upload a cover image (stored in MinIO), and publish.
4. **Book a Session (`/sessions/detail/?id=...`):** As a Seeker (or using a second account), open the session and click **Book Now**.
   - Free sessions confirm instantly.
   - Paid sessions lock a seat for 15 minutes, open Razorpay Test Checkout, and verify the signature on the backend before confirming.
5. **Verify Side Effects:**
   - The private `meeting_link` is now visible on the detail page and User Dashboard (`/dashboard/`).
   - Check **Mailpit** (`http://localhost:8025`) to see the confirmation email sent asynchronously by Celery.
   - Edit your profile name/bio and upload an avatar image to MinIO from `/dashboard/`.
   - Open **Creator Studio** (`/creator/`) to see updated revenue, occupancy %, and attendee bookings.

---

## Running Tests Locally (CI Parity)

```bash
# Backend checks & tests
cd backend
ruff check apps config
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test apps.tests --verbosity=2

# Frontend lint & static export build
cd ../frontend
npm ci
npm run lint
npm run build
```

---

## Pages Implemented

| Route | Purpose |
| :--- | :--- |
| `/` | Home / Public Session Catalog with search, filters, pagination & login CTA |
| `/sessions/detail/?id=<uuid>` | Session details, facilitator bio, live seat meter, Razorpay booking flow |
| `/auth/` & `/auth/callback/` | Google OAuth 2.0 + PKCE login, in-memory JWT hydration & one-time role onboarding |
| `/dashboard/` | User Dashboard: Active/Past bookings, cancellation, profile edit, MinIO avatar upload & "Become a Creator" |
| `/creator/` | Creator Dashboard: KPI analytics, revenue/occupancy chart, Session CRUD + cover upload & Bookings table |
