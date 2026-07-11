# MaintenAI Pro

AI-powered Industrial Maintenance Copilot — chat-based troubleshooting, document/RAG intelligence over manuals and PLC exports, predictive maintenance, and multi-tenant maintenance operations management.

## Status: Phase 4 — Reports, notifications, production deployment (functional)

All four planned phases are now complete and functional.

| Phase | Scope | Status |
|---|---|---|
| 1 | Monorepo, Docker stack, Postgres schema, multi-tenant auth (JWT + orgs + RBAC), Next.js dashboard shell, working AI chat (Claude, RAG-ready) | ✅ Done |
| 2 | Document ingestion (PDF/DOCX/XLSX/CSV/images), OCR, Voyage embeddings, Qdrant RAG wired into chat | ✅ Done |
| 3 | Vision analysis (ladder logic/schematics/HMI via chat), health scoring + RUL heuristic, telemetry ingestion, protocol adapters (MQTT/Modbus TCP/OPC UA/S7) | ✅ Done |
| 4 | PDF/Excel report generation, email/WhatsApp/Telegram notifications, production Docker overlay + TLS + CI image publishing | ✅ Done |

This doesn't mean the product is "finished" — see `docs/ADMIN_GUIDE.md`'s "Known gaps" section for what's still genuinely missing (push notifications, admin UI for user/tag management, structured PLC-export parsing, and so on) versus what's built and working.

## Architecture

```
                    ┌─────────────────┐
                    │   Nginx (TLS)   │
                    └────────┬────────┘
              ┌──────────────┼──────────────┐
      ┌───────▼──────┐              ┌───────▼───────┐
      │  Next.js Web  │              │  FastAPI API  │
      │  (dashboard)  │              │   (backend)   │
      └───────────────┘              └───────┬───────┘
                                              │
             ┌────────────────┬──────────────┼──────────────┬────────────────┐
      ┌──────▼─────┐   ┌──────▼─────┐  ┌─────▼──────┐ ┌─────▼──────┐ ┌───────▼───────┐
      │ PostgreSQL │   │   Redis    │  │   Qdrant   │ │   Celery   │ │  Anthropic API │
      │ (core data)│   │(cache/queue)│  │ (vectors)  │ │  (workers) │ │  (Claude AI)   │
      └────────────┘   └────────────┘  └────────────┘ └────────────┘ └────────────────┘
```

**Multi-tenancy**: shared schema, `org_id` row-level scoping enforced at the ORM/query layer. Cheaper to operate at launch; a clean migration path to schema-per-tenant exists for enterprise customers who need hard isolation later.

**AI layer**: a pluggable `AIProvider` interface (`backend/app/services/ai_service.py`) wraps Claude as the primary reasoning engine. Vision analysis (HMI screenshots, schematics) and document RAG both flow through the same interface, so additional/local models can be added without touching business logic. Embeddings run through a parallel `EmbeddingProvider` interface (`backend/app/services/embedding_service.py`), currently backed by Voyage AI — Anthropic's recommended embeddings partner, since Claude itself doesn't expose an embeddings endpoint.

**Document RAG pipeline** (Phase 2): upload → text extraction (`document_service.py`, format-specific: PDF/DOCX/XLSX/CSV parsers, Tesseract OCR for images) → paragraph-aware chunking → Voyage embeddings → Qdrant upsert, all run as a Celery task (`workers/tasks/document_tasks.py`) so uploads return immediately. At chat time, `retrieve_context()` embeds the user's question and searches Qdrant scoped to `org_id` (and `equipment_id` when set), splicing results into Claude's system prompt. If nothing is indexed yet or Qdrant/Voyage is unreachable, retrieval degrades to an empty context rather than breaking chat.

**Vision analysis** (Phase 3): ladder logic, schematics, and HMI screenshots go through the *same* chat endpoint as regular questions — an `analysis_type` field selects a specialized prompt add-on (`ANALYSIS_TYPE_PROMPTS` in `ai_service.py`) rather than routing to a separate endpoint. This keeps an analysis inside normal conversation memory, so a follow-up question ("now check the interlock on rung 4") has full context without the frontend juggling multiple conversation threads.

**Predictive maintenance** (Phase 3): `services/predictive_maintenance.py` computes an explainable health score (0-100) from recent alarm severity/frequency plus sensor-reading volatility (z-score vs. each tag's own recent baseline), and returns every contributing factor alongside the score — deliberately transparent rather than a black-box model, since this feeds safety-relevant prioritization. `remaining_useful_life_days` is explicitly documented as a coarse heuristic, not a fitted reliability model; swapping in real survival analysis later is a drop-in replacement for the scoring function, nothing upstream changes. Scores recompute on-demand (`GET /equipment/{id}/health`) and on a Celery Beat schedule (every 6h) so the fleet-wide dashboard stays fresh.

**Protocol layer** (Phase 3): MQTT, Modbus TCP, OPC UA, and S7 adapters live in `app/protocol_adapters/`, sharing one interface (`ProtocolAdapter.run()`) so a new protocol is a new adapter class, not a new architecture. They run in a standalone `protocol_gateway` container (opt-in via `docker compose --profile protocols up`), reading `TagMapping` config from Postgres and writing normalized readings straight to `SensorReading` — kept fully out of the FastAPI request path so a flaky PLC connection can never slow down or crash the API. S7 support requires the native `libsnap7` library and is clearly flagged as such (see `docs/INSTALL.md`); the other three protocols run with pure-Python/pip dependencies.

**Reports** (Phase 4): generation is async (Celery task, `workers/tasks/report_tasks.py`) — `services/report_content.py` assembles the data (equipment, alarms, and for RCA/failure reports, an AI-drafted narrative via a single-turn Claude call with no chat memory), and `services/report_render.py` turns that into PDF (reportlab) or Excel (openpyxl) bytes. Rendering is deliberately a pure function of the assembled content dict, independent of the DB/AI calls, so it's unit-testable without mocking the whole pipeline.

**Notifications** (Phase 4): email/WhatsApp/Telegram/push share a `NotificationChannel` interface (`services/notification_service.py`). Each channel independently no-ops with a log line if its config is missing, rather than raising — a site that's only set up Telegram doesn't get WhatsApp errors on every alarm. Critical/emergency alarms fan out via a Celery task to every org user whose `NotificationPreference` opts them in at that severity. Push is implemented as an honest placeholder — it logs and no-ops, since real mobile push needs an FCM/APNs integration and device-token registration flow that doesn't exist yet (see `docs/ADMIN_GUIDE.md`).

**Production deployment** (Phase 4): `docker-compose.prod.yml` overlays the dev compose file — no source bind-mounts, gunicorn+uvicorn workers instead of `--reload`, resource limits, and TLS-terminating Nginx (`nginx/nginx.prod.conf`) with Certbot auto-renewal. CI publishes versioned images to GHCR on `v*` tags. Full walkthrough in `docs/DEPLOYMENT.md`.

**Protocol layer** (Phase 3): real-time equipment data (MQTT/Modbus/OPC UA/S7) will run as independent worker services publishing to a normalized "tag" abstraction — kept out of the request path so protocol support grows without destabilizing the API.

## Quick start

```bash
cp .env.example .env   # fill in ANTHROPIC_API_KEY and secrets
docker compose up --build
```

- Web: http://localhost:3000
- API: http://localhost:8000/docs (OpenAPI)
- Default seeded login: `admin@demo.maintenai.pro` / `ChangeMe123!`

See `docs/INSTALL.md` for full setup, `docs/API.md` for endpoint reference, and `docs/ADMIN_GUIDE.md` / `docs/USER_MANUAL.md` for operational docs.
