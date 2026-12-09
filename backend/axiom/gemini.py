"""Classify fixed fictional voice turns without transmitting session data."""
import json
import logging
import os

import httpx


log = logging.getLogger(__name__)
MODEL = "gemini-3.5-flash-lite"
QUESTIONS = {
    "strategy": "What is the strategy?",
    "duration": "What is the loan duration?",
    "sectors": "Which sectors does the fund cover?",
    "minimum": "What is the minimum commitment?",
}
REHEARSALS = {
    "strategy": ("Founder stage", "Before we go further, I'm wondering whether a company fresh from its Series B is in your wheelhouse."),
    "duration": ("Loan term", "Our committee needs to know when the principal would usually come back to you."),
    "sectors": ("Sector fit", "I'm trying to understand whether fintech or climate businesses would be in your wheelhouse."),
    "minimum": ("Minimum commitment", "For our allocations, I'd want to understand the smallest position we could take."),
}


def enabled():
    return os.getenv("VERCEL_ENV") == "preview" and bool(os.getenv("GEMINI_API_KEY", "").strip())


def classify(example):
    """Return an allowed topic or let the caller use the local fallback."""
    if not enabled():
        return None
    prompt = (
        "Classify the question implicit in this fictional sentence. "
        "Use strategy for eligible startup stages, duration for loan term or time to repayment, "
        "sectors for industries, or minimum for the smallest investor commitment to the fund. "
        "Return only the requested JSON object.\n\nSentence: " + REHEARSALS[example][1]
    )
    try:
        response = httpx.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent",
            headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"].strip()},
            json={
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {
                    "maxOutputTokens": 128,
                    "thinkingConfig": {"thinkingLevel": "MINIMAL"},
                    "responseMimeType": "application/json",
                    "responseSchema": {
                        "type": "OBJECT",
                        "properties": {"topic": {"type": "STRING", "enum": list(QUESTIONS)}},
                        "required": ["topic"],
                    },
                },
            },
            timeout=httpx.Timeout(15, connect=5),
        )
        response.raise_for_status()
        candidate = response.json()["candidates"][0]
        if candidate.get("finishReason") != "STOP":
            return None
        parts = candidate["content"]["parts"]
        result = json.loads("".join(part.get("text", "") for part in parts if not part.get("thought")))
        topic = result.get("topic")
        if isinstance(topic, str) and topic in QUESTIONS:
            return topic
    except httpx.HTTPStatusError as exc:
        log.info("Gemini rehearsal returned HTTP %s", exc.response.status_code)
    except httpx.TimeoutException:
        log.info("Gemini rehearsal timed out")
    except (httpx.RequestError, ValueError, KeyError, IndexError, TypeError, AttributeError):
        log.info("Gemini rehearsal could not classify the sample")
    return None
