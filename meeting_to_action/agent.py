import json
import os

import anthropic

_client = None


def _get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    return _client


SYSTEM_PROMPT = """You are an expert meeting analyst. Extract structured intelligence from meeting transcripts.

Always return valid JSON with exactly this structure — no markdown, no commentary:
{
  "title": "meeting title (infer from context if not stated)",
  "date": "YYYY-MM-DD if mentioned, else null",
  "attendees": ["full names of all speakers/participants mentioned"],
  "summary": "2-3 sentence executive summary of what was discussed and decided",
  "decisions": [
    {"decision": "what was decided", "context": "brief why or impact"}
  ],
  "action_items": [
    {
      "task": "specific thing to be done",
      "owner": "person responsible, or 'Unassigned'",
      "due": "deadline if mentioned, else null",
      "priority": "High | Medium | Low"
    }
  ],
  "key_topics": ["short phrase per major topic discussed"]
}

Be exhaustive with action items — capture every commitment, follow-up, next step, or 'I will' statement.
Infer priority from urgency language: 'ASAP/urgent/critical' = High, 'soon/this week' = Medium, else Low."""


def extract_meeting_intelligence(transcript: str, title_hint: str = "") -> dict:
    user_content = f"Meeting title hint: {title_hint}\n\nTranscript:\n{transcript}"

    message = _get_client().messages.create(
        model="claude-opus-4-8",
        max_tokens=2048,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_content}],
    )

    raw = message.content[0].text.strip()

    # Strip accidental markdown fences
    if raw.startswith("```"):
        parts = raw.split("```")
        raw = parts[1]
        if raw.startswith("json"):
            raw = raw[4:]

    try:
        return json.loads(raw.strip())
    except json.JSONDecodeError as e:
        raise ValueError(f"Claude returned invalid JSON: {e}\n\nRaw response:\n{raw}")
