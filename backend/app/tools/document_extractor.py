"""Extracts structured data (holdings, vesting lots, sales, dividends) from a
broker/RSU/ESPP statement PDF using Claude's native PDF understanding.

This is the "AI" step that replaces manually reading a statement and typing
numbers into a spreadsheet — everything downstream (fx_rates, schedule_fa,
capital_gains, report_builder) is deterministic Python that only trusts
numbers it was explicitly given.
"""

from __future__ import annotations

import base64
import json

from app.prompts.extraction_prompts import BROKER_STATEMENT_EXTRACTION_SYSTEM_PROMPT


def _client_and_model():
    # Imported lazily so this module can be loaded (e.g. for unit tests of
    # the rest of the pipeline) without pydantic-settings/.env/anthropic
    # all being present.
    try:
        from anthropic import Anthropic
    except ImportError as e:
        raise ImportError(
            "anthropic SDK is not installed. Run `pip install -r requirements.txt`."
        ) from e
    from app.config import settings

    if not settings.ANTHROPIC_API_KEY:
        raise RuntimeError("ANTHROPIC_API_KEY is not set in .env")
    return Anthropic(api_key=settings.ANTHROPIC_API_KEY), settings.ANTHROPIC_MODEL


def extract_from_pdf(pdf_path: str) -> dict:
    """Sends the PDF to Claude and returns the parsed JSON dict described in
    BROKER_STATEMENT_EXTRACTION_SYSTEM_PROMPT. Raises ValueError if the
    model's response isn't valid JSON (rather than silently guessing)."""
    client, model = _client_and_model()

    with open(pdf_path, "rb") as f:
        pdf_b64 = base64.standard_b64encode(f.read()).decode("utf-8")

    message = client.messages.create(
        model=model,
        max_tokens=4096,
        system=BROKER_STATEMENT_EXTRACTION_SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "document",
                        "source": {
                            "type": "base64",
                            "media_type": "application/pdf",
                            "data": pdf_b64,
                        },
                    },
                    {
                        "type": "text",
                        "text": "Extract the structured data from this statement as specified.",
                    },
                ],
            }
        ],
    )

    raw_text = "".join(
        block.text for block in message.content if getattr(block, "type", None) == "text"
    ).strip()

    # Guard against the model wrapping the JSON in markdown fences despite instructions.
    if raw_text.startswith("```"):
        raw_text = raw_text.strip("`")
        if raw_text.lower().startswith("json"):
            raw_text = raw_text[4:].strip()

    try:
        return json.loads(raw_text)
    except json.JSONDecodeError as e:
        raise ValueError(
            f"Model did not return valid JSON. First 500 chars:\n{raw_text[:500]}"
        ) from e
