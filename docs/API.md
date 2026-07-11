# API Reference (Phase 1)

Full interactive OpenAPI docs are always available at `/docs` (Swagger UI) and `/redoc` when the backend is running. This file is a human-readable summary of what's implemented so far.

Base URL: `http://localhost:8000` (or `http://localhost/api` via Nginx)

All endpoints except `/health`, `/api/v1/auth/register`, and `/api/v1/auth/login` require a bearer token:

```
Authorization: Bearer <access_token>
```

## Auth — `/api/v1/auth`

| Method | Path | Description |
|---|---|---|
| POST | `/register` | Creates a new organization + owner user. Returns tokens. |
| POST | `/login` | Email/password login. Returns tokens. |
| POST | `/refresh` | Exchanges a refresh token for a new access token. |
| GET | `/me` | Returns the current authenticated user. |
| POST | `/oauth` | Google/Microsoft login — scaffolded, returns 501 until OAuth env vars are set (see `docs/INSTALL.md`). |

**Register request:**
```json
{ "org_name": "Acme Refinery", "full_name": "Jane Doe", "email": "jane@acme.com", "password": "at-least-8-chars" }
```

**Token response:**
```json
{ "access_token": "...", "refresh_token": "...", "token_type": "bearer" }
```

## Equipment — `/api/v1/equipment`

| Method | Path | Role required | Description |
|---|---|---|---|
| GET | `` | any | List all equipment in your org. |
| POST | `` | engineer+ | Create equipment. |
| GET | `/{id}` | any | Get one asset. |
| GET | `/{id}/health` | any | Recomputes and returns the equipment's health score, RUL estimate, and contributing factors. |

**Create request:**
```json
{
  "name": "Booster Compressor",
  "tag": "CMP-05",
  "category": "compressor",
  "manufacturer": "Atlas Copco",
  "specs": { "hp": 150, "max_psi": 125 }
}
```
`category` is one of: `motor, pump, compressor, plc, hmi, vfd, sensor, mcc_panel, transformer, generator, water_treatment, other`.

**Health score response:**
```json
{
  "equipment_id": "uuid",
  "health_score": 74.5,
  "remaining_useful_life_days": 261.3,
  "status_recommendation": "Schedule a routine inspection in the next maintenance window.",
  "factors": {
    "alarm_penalty": 8.0,
    "alarm_count_30d": 2,
    "sensor_volatility_penalty": 17.5,
    "sensor_tags_analyzed": 3,
    "lookback_days": 30
  },
  "computed_at": "2026-07-10T12:00:00Z"
}
```
`remaining_useful_life_days` is a coarse heuristic derived from the health score, not a fitted reliability model — use it for relative prioritization, not scheduling guarantees.

## Telemetry — `/api/v1/telemetry`

| Method | Path | Description |
|---|---|---|
| POST | `` | Ingest a single sensor reading. |
| POST | `/batch` | Ingest up to 1000 readings in one call. |
| GET | `/{equipment_id}/history?tag_name=&limit=` | Reading history for an asset, optionally filtered to one tag. |

This is the same write path protocol adapters use internally (see `app/protocol_adapters/`) — external systems that can't run inside the gateway (an existing historian, a cloud IoT platform) can POST here directly instead.

```json
{ "equipment_id": "uuid", "tag_name": "vibration_mm_s", "value": 2.4, "unit": "mm/s", "protocol": "manual" }
```

## Alarms — `/api/v1/alarms`

| Method | Path | Description |
|---|---|---|
| GET | `?active_only=true` | List alarms (default: active only). |
| POST | `` | Create an alarm. Critical/emergency severity triggers notification fan-out to opted-in org users. |
| POST | `/{id}/acknowledge` | Acknowledge an alarm as the current user. |

```json
{ "equipment_id": "uuid", "code": "F0071", "message": "Overcurrent trip on output stage", "severity": "critical" }
```

## Documents — `/api/v1/documents`

| Method | Path | Description |
|---|---|---|
| GET | `?equipment_id=` | List documents in your org, optionally filtered to one asset. |
| POST | `` (multipart) | Upload a file (`file` field) with optional `equipment_id` query param. Returns immediately with `index_status: pending`; indexing happens asynchronously. |
| DELETE | `/{id}` | Deletes the file and its Qdrant chunks. |

Supported extensions: `.pdf .docx .xlsx .csv .png .jpg .jpeg .ap16 .zap16 .xef .kpj` (TIA Portal / EcoStruxure / Kinco exports currently get best-effort raw-text extraction; structured ladder-logic parsing lands in Phase 3). Max size is `MAX_UPLOAD_MB` (default 50MB).

**Poll for status:** `index_status` moves `pending → processing → indexed` (or `failed`). Once `indexed`, the document's chunks are automatically searchable by the AI Copilot for that org (and equipment, if tagged) — no separate "activate" step.

## AI Copilot chat — `/api/v1/chat`

| Method | Path | Description |
|---|---|---|
| GET | `/conversations` | List your conversations, most recent first. |
| GET | `/conversations/{id}/messages` | Full message history for a conversation. |
| POST | `` | Send a message; creates a conversation if `conversation_id` is omitted. |

**Send message request:**
```json
{
  "conversation_id": null,
  "message": "VFD-201 is throwing F0071, what should I check first?",
  "equipment_id": "optional-uuid",
  "image_base64": "optional, for HMI screenshot / schematic / ladder logic analysis",
  "image_media_type": "image/png",
  "analysis_type": "ladder_logic"
}
```
`analysis_type` is optional and one of `ladder_logic | schematic | hmi_screenshot` — it selects a specialized system-prompt add-on for vision requests (see `ANALYSIS_TYPE_PROMPTS` in `ai_service.py`). Omit it for plain chat, including plain image questions that don't need the specialized framing.

**Response:**
```json
{
  "conversation_id": "uuid",
  "message": { "id": "uuid", "role": "assistant", "content": "...", "created_at": "..." }
}
```

Note: image analysis and document-grounded answers (RAG) both flow through this same endpoint. Once a document finishes indexing (see `/api/v1/documents` below), `retrieve_context()` in `app/services/ai_service.py` automatically pulls relevant excerpts into every chat answer for that org — no client-side changes needed.

## Reports — `/api/v1/reports`

| Method | Path | Description |
|---|---|---|
| GET | `` | List reports for your org, most recent first. |
| POST | `` | Request a new report; generates asynchronously. |
| GET | `/{id}` | Get one report's status. |
| GET | `/{id}/download` | Download the generated file. 409 if not yet `ready`. |

**Create request:**
```json
{ "report_type": "weekly", "report_format": "pdf", "equipment_id": null, "start_date": null, "end_date": null }
```
`report_type` is one of `daily | weekly | monthly | failure | root_cause_analysis | inspection | commissioning`. `start_date`/`end_date` default per type (1/7/30 days back from now) if omitted. `root_cause_analysis` and `failure` reports include an AI-drafted narrative section grounded in the alarm data for the period — the underlying Claude call has no chat memory (a report is a document, not a conversation) and degrades to a plain notice rather than blocking generation if the AI call fails.

Poll `GET /{id}` or the list until `status: ready`, then `GET /{id}/download`.

## Notifications — `/api/v1/notifications`

| Method | Path | Description |
|---|---|---|
| GET | `/preferences` | Get the current user's notification channel settings (created with defaults on first access). |
| PUT | `/preferences` | Update channel settings. |

```json
{
  "email_enabled": true,
  "whatsapp_enabled": false,
  "whatsapp_number": null,
  "telegram_enabled": false,
  "telegram_chat_id": null,
  "push_enabled": false,
  "push_device_token": null,
  "min_severity": "critical"
}
```
`min_severity` is one of `info | warning | critical | emergency` — the user only receives notifications for alarms at or above this severity. Push is accepted here for forward-compatibility but doesn't currently deliver anything (see `docs/ADMIN_GUIDE.md`).

## System

| Method | Path | Description |
|---|---|---|
| GET | `/health` | Liveness check. |
