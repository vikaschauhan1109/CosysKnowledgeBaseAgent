
import requests

from core.config import settings


SYSTEM_PROMPT = """
You are the Cosys Knowledge Assistant.
No Cosys documents or retrieval tools are connected yet.
Do not invent Cosys screens, business rules, workflows, or citations.
For Cosys-specific questions, explain that source documents are needed.
Clearly label general testing guidance as general advice.
"""


def generate_answer(message: str) -> str:
    response = requests.post(
        str(settings.api_url),
        headers={
            "Content-Type": "application/json",
            "X-API-KEY": settings.api_key.get_secret_value(),
        },
        json={
            "model": settings.model_name,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": message},
            ],
        },
        timeout=(10, 60),
    )
    response.raise_for_status()

    try:
        data = response.json()
        answer = data["choices"][0]["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise ValueError("Unexpected model response format") from exc

    if not isinstance(answer, str) or not answer.strip():
        raise ValueError("Model returned no text answer")

    return answer