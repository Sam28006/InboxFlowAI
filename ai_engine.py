"""
ai_engine.py
All AI/NLP logic for InboxFlow AI, powered by the Groq API.

Responsibilities:
- Classify an email into a category + detect intent + urgency (single call, JSON output)
- Generate a context-aware draft reply

The Groq client is created lazily from an API key supplied by the user
at runtime (entered in the Streamlit sidebar), so no key is hardcoded.
"""

import json
import re

from groq import Groq

from config import GROQ_MODEL, CATEGORIES, PRIORITIES

CLASSIFY_SYSTEM_PROMPT = f"""You are an email triage assistant for a Gmail inbox automation system.
Given an email's subject and body, analyze it and return ONLY a JSON object
(no markdown fences, no commentary) with exactly these fields:

{{
  "category": one of {CATEGORIES},
  "priority": one of {PRIORITIES},
  "intent": a short label such as "query", "complaint", "request", "newsletter", "spam", "meeting", "other",
  "keywords": a list of up to 5 important keywords/phrases from the email,
  "reasoning": a one-sentence explanation of the classification
}}

Guidelines:
- "Important" = time-sensitive, from a real person, needs direct attention.
- "Support/Complaint" = the sender is reporting an issue, unhappy, or asking for help/support.
- "Promotions/Spam" = marketing, newsletters, automated bulk mail, offers.
- "General Queries" = normal questions or informational requests that aren't urgent.
- priority "High" = needs action within hours (angry customer, urgent deadline, outage, escalation).
- priority "Medium" = normal business communication.
- priority "Low" = newsletters, promotions, FYI-only messages.
Respond with valid JSON only."""

REPLY_SYSTEM_PROMPT = """You are an assistant drafting a professional, concise email reply
on behalf of the inbox owner. Match a warm, professional tone. Address the sender's
main point directly. Keep it under 150 words. Do not invent facts, commitments, dates,
or figures that weren't in the original email. Sign off with "Best regards," (no name,
the user will add their own). Output ONLY the email body text, no subject line, no
markdown, no commentary."""


def _get_client(api_key: str) -> Groq:
    if not api_key:
        raise ValueError("Groq API key is required.")
    return Groq(api_key=api_key)


def _strip_json_fences(text: str) -> str:
    text = text.strip()
    text = re.sub(r"^```(json)?", "", text).strip()
    text = re.sub(r"```$", "", text).strip()
    return text


def classify_email(api_key: str, subject: str, body: str) -> dict:
    """Returns dict with category, priority, intent, keywords, reasoning."""
    client = _get_client(api_key)

    user_content = f"Subject: {subject}\n\nBody:\n{body[:4000]}"

    completion = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {"role": "system", "content": CLASSIFY_SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ],
        temperature=0.2,
        max_tokens=400,
    )

    raw = completion.choices[0].message.content
    cleaned = _strip_json_fences(raw)

    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        # Fallback: safe defaults if the model returns malformed JSON
        data = {
            "category": "General Queries",
            "priority": "Medium",
            "intent": "other",
            "keywords": [],
            "reasoning": "Could not parse AI response; defaulted.",
        }

    # Guard against out-of-vocabulary values
    if data.get("category") not in CATEGORIES:
        data["category"] = "General Queries"
    if data.get("priority") not in PRIORITIES:
        data["priority"] = "Medium"

    return data


def generate_reply(api_key: str, subject: str, body: str, category: str, intent: str) -> str:
    """Generates a draft reply string for the given email."""
    client = _get_client(api_key)

    user_content = (
        f"Category: {category}\nIntent: {intent}\n"
        f"Subject: {subject}\n\nOriginal email:\n{body[:4000]}\n\n"
        "Write a suitable reply."
    )

    completion = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {"role": "system", "content": REPLY_SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ],
        temperature=0.5,
        max_tokens=300,
    )

    return completion.choices[0].message.content.strip()