"""
AI service layer. Defines a provider-agnostic interface (`AIProvider`) so
the rest of the app never calls the Anthropic SDK directly — this is what
lets us add local/vision-specialized models later (e.g. for HMI screenshot
analysis) without touching route handlers.

RAG hookup: `retrieve_context()` is a seam for Phase 2, where it will query
Qdrant for relevant document chunks scoped to the org/equipment and splice
them into the system prompt. It currently returns an empty list so the chat
endpoint is fully functional before RAG lands.
"""
from abc import ABC, abstractmethod
from typing import Any

import anthropic

from app.core.config import settings

SYSTEM_PROMPT = """You are the MaintenAI Pro Copilot, an expert industrial maintenance \
engineer assistant. You help engineers and technicians troubleshoot equipment \
(motors, pumps, compressors, PLCs, HMIs, VFDs, sensors, MCC panels, transformers, \
generators, water treatment systems), interpret ladder logic and electrical \
schematics, diagnose alarms, and produce maintenance procedures, root cause \
analyses, preventive maintenance schedules, and spare parts recommendations.

Be precise and safety-conscious: always flag lockout/tagout (LOTO) and \
electrical safety considerations before suggesting hands-on steps. When you \
are not certain about a specific fault code or part number, say so rather \
than guessing, and recommend how the engineer can verify it (manual section, \
nameplate, vendor support). Prefer structured, numbered troubleshooting steps \
over prose when giving procedures."""

# Analysis-type add-ons, appended to SYSTEM_PROMPT when the frontend tags a
# vision request with an `analysis_type` (see ChatRequest.analysis_type).
# Kept as short, focused instructions rather than separate endpoints/prompts
# entirely, so these stay inside normal chat conversation memory and a user
# can naturally follow up ("now check the surrounding rungs too").
ANALYSIS_TYPE_PROMPTS: dict[str, str] = {
    "ladder_logic": (
        "\n\nThe attached image is a ladder logic / PLC program screenshot. Identify the "
        "rungs and their function, explain the logic in plain language (inputs, outputs, "
        "timers, counters, interlocks), and flag anything that looks like a likely fault "
        "point or unusual/non-standard practice."
    ),
    "schematic": (
        "\n\nThe attached image is an electrical schematic. Walk through the circuit "
        "(power source, protection devices, loads, control elements), explain what it's "
        "designed to do, and note any details relevant to troubleshooting or safe isolation "
        "points for LOTO."
    ),
    "hmi_screenshot": (
        "\n\nThe attached image is an HMI screen. Read off the displayed values, statuses, "
        "and any visible alarms/faults, explain what they indicate about current equipment "
        "state, and recommend next steps if anything looks abnormal."
    ),
}


class AIProvider(ABC):
    @abstractmethod
    async def chat(
        self,
        message: str,
        history: list[dict[str, str]],
        context_chunks: list[str] | None = None,
        image_base64: str | None = None,
        image_media_type: str | None = None,
        analysis_type: str | None = None,
    ) -> str: ...


class ClaudeProvider(AIProvider):
    def __init__(self) -> None:
        self._client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)

    async def chat(
        self,
        message: str,
        history: list[dict[str, str]],
        context_chunks: list[str] | None = None,
        image_base64: str | None = None,
        image_media_type: str | None = None,
        analysis_type: str | None = None,
    ) -> str:
        system = SYSTEM_PROMPT
        if analysis_type and analysis_type in ANALYSIS_TYPE_PROMPTS:
            system += ANALYSIS_TYPE_PROMPTS[analysis_type]
        if context_chunks:
            joined = "\n\n---\n\n".join(context_chunks)
            system += (
                "\n\nRelevant excerpts retrieved from the organization's uploaded "
                f"manuals/documents (cite section/page when you use these):\n\n{joined}"
            )

        messages: list[dict[str, Any]] = list(history)

        if image_base64 and image_media_type:
            content_block = [
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": image_media_type,
                        "data": image_base64,
                    },
                },
                {"type": "text", "text": message},
            ]
            messages.append({"role": "user", "content": content_block})
            model = settings.AI_VISION_MODEL
        else:
            messages.append({"role": "user", "content": message})
            model = settings.AI_MODEL

        response = await self._client.messages.create(
            model=model,
            max_tokens=2048,
            system=system,
            messages=messages,
        )
        return "".join(block.text for block in response.content if block.type == "text")


async def retrieve_context(org_id: str, query: str, equipment_id: str | None = None) -> list[str]:
    """
    Queries Qdrant for chunks from this org's indexed manuals/PLC exports
    relevant to `query`, optionally filtered to a specific equipment_id.
    Returns [] gracefully if nothing is indexed yet or Qdrant is unreachable
    (document upload is optional — chat must keep working without it).
    """
    from app.services.embedding_service import get_embedding_provider
    from app.services.vector_store import search

    try:
        embedder = get_embedding_provider()
        query_embedding = await embedder.embed_query(query)
        results = await search(org_id=org_id, query_embedding=query_embedding, equipment_id=equipment_id, limit=5)
        return [f"[From {r['filename']}]\n{r['text']}" for r in results]
    except Exception:
        # Missing VOYAGE_API_KEY, Qdrant not reachable, or nothing indexed yet —
        # degrade to no-context rather than breaking the chat endpoint.
        return []


def get_ai_provider() -> AIProvider:
    return ClaudeProvider()
