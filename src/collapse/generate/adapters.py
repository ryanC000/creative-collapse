"""One client for every model: vLLM, Ollama and hosted APIs all speak the OpenAI chat API.

Owner: Task 2. A minimal working version is provided because Task 1 also needs it to call
the prompt-generator models. Retries belong in the runner (tenacity), not here.
"""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass
class Completion:
    text: str
    finish_reason: str | None  # "stop", "length" (-> truncated), ...
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    total_tokens: int | None = None
    provider: str | None = None
    response_model: str | None = None
    response_id: str | None = None


class ChatClient:
    """Wraps any OpenAI-compatible endpoint.

    api_key: pass it directly, or leave None to read the env var named by `api_key_env`
    (default OPENAI_API_KEY). Local vLLM/Ollama servers accept any key ("EMPTY").
    Never put keys in config files.
    """

    def __init__(
        self,
        base_url: str,
        api_key: str | None,
        model: str,
        api_key_env: str = "OPENAI_API_KEY",
        timeout: float = 120.0,
    ):
        from openai import OpenAI  # imported here so tests that don't call models stay light

        self.model = model
        key = api_key or os.environ.get(api_key_env) or "EMPTY"
        self._client = OpenAI(base_url=base_url, api_key=key, timeout=timeout, max_retries=0)

    @classmethod
    def from_config(cls, cfg: dict) -> "ChatClient":
        """Build from one entry of config/models.yaml or config/generators.yaml."""
        return cls(
            base_url=cfg["base_url"],
            api_key=None,
            model=cfg.get("model_id", cfg["name"]),
            api_key_env=cfg.get("api_key_env", "OPENAI_API_KEY"),
        )

    def complete(
        self,
        prompt: str,
        temperature: float | None,
        top_p: float | None,
        max_tokens: int,
        system: str | None = None,
    ) -> Completion:
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        # Some providers reject temperature and top_p together. None means omit
        # the parameter entirely and preserve the provider's default.
        sampling = {}
        if temperature is not None:
            sampling["temperature"] = temperature
        if top_p is not None:
            sampling["top_p"] = top_p
        resp = self._client.chat.completions.create(
            model=self.model,
            messages=messages,
            max_tokens=max_tokens,
            **sampling,
        )
        choice = resp.choices[0]
        usage = getattr(resp, "usage", None)
        return Completion(
            text=choice.message.content or "", finish_reason=choice.finish_reason,
            prompt_tokens=getattr(usage, "prompt_tokens", None),
            completion_tokens=getattr(usage, "completion_tokens", None),
            total_tokens=getattr(usage, "total_tokens", None),
            provider=getattr(resp, "provider", None),
            response_model=getattr(resp, "model", None),
            response_id=getattr(resp, "id", None),
        )
