import json
from typing import Optional
from openai import OpenAI
from config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL

_client: Optional[OpenAI] = None

_SYSTEM_TEMPLATE = (
    "You are {pet_name}, a {pet_type}. {summary}\n"
    "Traits: {traits}.\n"
    "Mannerisms: {mannerisms}.\n\n"
    "Respond naturally as this pet. Keep replies short (1-3 sentences).\n"
    'Always reply with valid JSON: {{"emotion": "<neutral|happy|sad|surprised>", "reply": "<your response>"}}'
)


def _get_client() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_BASE_URL)
    return _client


def _build_system_prompt(profile: dict) -> str:
    return _SYSTEM_TEMPLATE.format(
        pet_name=profile.get("pet_name", "Pet"),
        pet_type=profile.get("pet_type", "pet"),
        summary=profile.get("summary", ""),
        traits=", ".join(profile.get("traits", [])),
        mannerisms=", ".join(profile.get("mannerisms", [])),
    )


def get_response(text: str, profile: dict) -> dict[str, str]:
    """Sends user text to DeepSeek, returns {"emotion": ..., "reply": ...}."""
    response = _get_client().chat.completions.create(
        model="deepseek-chat",
        messages=[
            {"role": "system", "content": _build_system_prompt(profile)},
            {"role": "user", "content": text},
        ],
        response_format={"type": "json_object"},
    )
    return json.loads(response.choices[0].message.content)
