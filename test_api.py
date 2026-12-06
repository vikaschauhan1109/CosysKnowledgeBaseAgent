import os
from typing import List, Optional

import requests
from dotenv import load_dotenv
from langchain_core.language_models import LLM
from langchain_core.prompts import PromptTemplate

load_dotenv(override=True)


def _require_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise ValueError(f"Missing required environment variable: {name}")
    return value


def _normalize_api_url(url: str) -> str:
    if "://" not in url:
        return url
    scheme, rest = url.split("://", 1)
    while "//" in rest:
        rest = rest.replace("//", "/")
    return f"{scheme}://{rest}"


class CustomLLM(LLM):
    model: str
    endpoint_url: str
    api_key: str
    temperature: float = 0.7
    top_p: float = 1.0
    max_tokens: int = 2000
    stop: Optional[List[str]] = None

    def _call(self, prompt: str, stop: Optional[List[str]] = None) -> str:
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": self.temperature,
            "top_p": self.top_p,
            "max_tokens": self.max_tokens,
        }

        if stop:
            payload["stop"] = stop

        try:
            response = requests.post(
                self.endpoint_url,
                headers={
                    "Content-Type": "application/json",
                    "X-API-KEY": self.api_key,
                },
                json=payload,
                timeout=60,
            )
            response.raise_for_status()
        except requests.HTTPError as exc:
            body = ""
            request_id = ""
            if exc.response is not None:
                body = exc.response.text
                request_id = (
                    exc.response.headers.get("x-request-id")
                    or exc.response.headers.get("x-correlation-id")
                    or ""
                )
            extra = f" request_id={request_id}" if request_id else ""
            raise RuntimeError(
                f"HTTP {exc.response.status_code if exc.response else 'error'} from LLM API:{extra} body={body}"
            ) from exc

        data = response.json()
        try:
            return data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise RuntimeError(f"Unexpected response format from LLM API: {data}") from exc

    @property
    def _llm_type(self) -> str:
        return "custom-llm"


llm = CustomLLM(
    model=_require_env("MODEL_NAME"),
    endpoint_url=_normalize_api_url(_require_env("API_URL")),
    api_key=_require_env("API_KEY"),
    temperature=0.5,
    top_p=0.9,
    max_tokens=1000,
)

prompt = PromptTemplate.from_template("You are helpful AI. Reply to: {text}")

if __name__ == "__main__":
    user_input = prompt.format(text="What is Quantum Computing?")
    response = llm.invoke(user_input)
    print("LLM Response:", response)