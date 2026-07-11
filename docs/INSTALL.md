# Installation Guide

## Prerequisites

- Docker & Docker Compose v2
- An Anthropic API key (for the AI Copilot)
- (Optional, Phase 1) Google/Microsoft OAuth app credentials

## 1. Clone and configure

```bash
git clone <your-repo-url> maintenai-pro
cd maintenai-pro
cp .env.example .env
```

Edit `.env`:

- `SECRET_KEY` — generate with `openssl rand -hex 32`
- `ANTHROPIC_API_KEY` — required for the AI Copilot to respond
- `VOYAGE_API_KEY` — required for document upload/RAG (get one at https://www.voyageai.com); chat still works without it, just without document grounding
- `POSTGRES_*` — change from defaults before any real deployment
- `GOOGLE_CLIENT_ID` / `MICROSOFT_CLIENT_ID` — optional, see "OAuth setup" below

## 2. Start the stack

```bash
docker compose up --build
```

This starts: `postgres`, `redis`, `qdrant`, `backend` (FastAPI on :8000), `celery_worker`, `frontend` (Next.js on :3000), and `nginx` (reverse proxy on :80).

## 3. Run database migrations

```bash
docker compose exec backend alembic upgrade head
```

## 4. Seed demo data (optional but recommended for first run)

```bash
docker compose exec backend python -m scripts.seed
```

This creates a demo organization with a login of `admin@demo.maintenai.pro` / `ChangeMe123!`, five sample assets, and two sample alarms.

## 5. Open the app

- Dashboard: http://localhost:3000
- API docs (Swagger): http://localhost:8000/docs
- Via Nginx (production-style routing): http://localhost

## OAuth setup (Google / Microsoft)

1. **Google**: create an OAuth 2.0 Client ID at https://console.cloud.google.com/apis/credentials, set the authorized redirect URI to `http://localhost:3000/api/auth/callback/google` (or your domain), and put the client ID/secret in `.env`.
2. **Microsoft**: register an app at https://portal.azure.com under Azure AD App registrations, add redirect URI `http://localhost:3000/api/auth/callback/microsoft`, and put the client ID/secret/tenant ID in `.env`.
3. Restart the stack. Note: the backend `/api/v1/auth/oauth` endpoint is scaffolded but returns `501` until this configuration is completed — see the code comment in `backend/app/api/routes/auth.py` for the exact wiring left to do.

## Production deployment notes

This section covers the essentials; for the full walkthrough (TLS via Certbot, secrets handling, zero-downtime deploys, backups, monitoring, scaling order) see **`docs/DEPLOYMENT.md`**.

- Put a real TLS certificate in front of `nginx` (Certbot/Let's Encrypt, or terminate TLS at a managed load balancer) — the shipped `nginx.conf` is HTTP-only for local development; use `nginx/nginx.prod.conf` + `docker-compose.prod.yml` for production.
- Set `ENVIRONMENT=production`, rotate `SECRET_KEY`, and move `POSTGRES_PASSWORD`/`ANTHROPIC_API_KEY`/`VOYAGE_API_KEY` into a secrets manager rather than a plain `.env` file.
- Configure `SMTP_*`, `WHATSAPP_API_TOKEN`/`WHATSAPP_PHONE_NUMBER_ID`, and/or `TELEGRAM_BOT_TOKEN` if you want alarm notifications to actually send — see `docs/ADMIN_GUIDE.md` "Notifications".
- Run `celery_worker` and `celery_beat` (nightly health recompute + all async tasks) with a process supervisor (the Compose file's `restart: unless-stopped` is a minimum, not a substitute for proper orchestration at scale).
- Point `DATABASE_URL` at a managed Postgres instance with backups enabled before storing real customer data.
- Scale `backend` and `frontend` horizontally behind `nginx`/a load balancer; both are stateless (sessions live in JWTs, not server memory).

## Protocol adapters (Phase 3, optional)

The `protocol_gateway` service polls/subscribes to MQTT, Modbus TCP, OPC UA, and S7 sources and writes normalized readings into the predictive maintenance pipeline. It's **opt-in** — it doesn't start with a plain `docker compose up`:

```bash
docker compose --profile protocols up -d protocol_gateway
```

Before it does anything useful, add `TagMapping` rows (one per PLC tag/register you want polled) — there's no admin UI for this yet, so insert them directly:

```sql
INSERT INTO tag_mappings (id, org_id, equipment_id, protocol, tag_name, unit, connection, poll_interval_seconds, is_active)
VALUES (
  gen_random_uuid(), '<org-id>', '<equipment-id>', 'modbus_tcp', 'motor_current_a', 'A',
  '{"host": "192.168.1.50", "port": 502, "unit_id": 1, "register": 3040, "register_type": "holding", "data_type": "float32"}',
  30, true
);
```

See the docstring at the top of each adapter (`backend/app/protocol_adapters/*.py`) for the exact `connection` JSON shape per protocol.

**S7 requires an extra step.** `python-snap7` wraps the native `libsnap7` C library, which isn't installed by `pip install python-snap7` alone. To enable S7:

1. Uncomment `python-snap7==2.0.2` in `backend/requirements.txt`.
2. Add to `backend/Dockerfile` (before the `pip install` line): `RUN apt-get update && apt-get install -y libsnap7-1 libsnap7-dev && rm -rf /var/lib/apt/lists/*` (or build `libsnap7` from source — see https://github.com/gijzelaerr/python-snap7 for platform-specific instructions).
3. Rebuild: `docker compose build backend protocol_gateway`.

Without this, MQTT/Modbus TCP/OPC UA tags still work normally — the S7 adapter logs a clear error and skips itself rather than crashing the gateway.

## Running tests

```bash
docker compose exec backend pytest tests/ -v
docker compose exec frontend npm run lint
```
