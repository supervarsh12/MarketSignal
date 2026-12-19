"""Groq LLM client with retry, rate-limit handling and safe errors.

Never logs the API key. Reads GROQ_API_KEY / GROQ_MODEL from the environment.
"""
from __future__ import annotations

import logging
import time
from typing import Optional

from groq import Groq
from groq import APIError, APIConnectionError, RateLimitError, APIStatusError

from backend.config import AppConfig

logger = logging.getLogger("marketsignal.groq")


class RequestTooLarge(RuntimeError):
    """The caller must rebuild the prompt before submitting another completion."""


class GroqClient:
    """Wrapper around the Groq SDK with retries and graceful degradation."""

    def __init__(self, config: AppConfig):
        self.config = config
        self._client: Optional[Groq] = None
        self._init_error: Optional[str] = None
        if config.offline_mode:
            self._init_error = "Offline mode is on. Groq calls are disabled."
        elif config.groq.api_key:
            try:
                self._client = Groq(api_key=config.groq.api_key, timeout=45, max_retries=0)
            except Exception as exc:  # noqa: BLE001
                self._init_error = "Failed to initialize Groq. Check the SDK and configuration."
                logger.warning(self._init_error)
        else:
            self._init_error = "GROQ_API_KEY is not configured."

    @property
    def available(self) -> bool:
        return self._client is not None and self._init_error is None

    def init_error(self) -> Optional[str]:
        return self._init_error

    def test_connection(self) -> None:
        """Read model availability without generating a completion."""
        if not self.available:
            raise RuntimeError(self._init_error or "Groq unavailable.")
        try:
            models = self._client.models.list().data
        except Exception:
            raise RuntimeError("Groq model list unavailable. Check network and API key.") from None
        if self.config.groq.model not in {m.id for m in models}:
            raise RuntimeError("Configured GROQ_MODEL is unavailable for this account.")

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        *,
        temperature: float = 0.2,
        max_tokens: int = 2500,
        model: Optional[str] = None,
    ) -> str:
        """Generate a completion. Retries on rate limits / transient errors.

        Raises RuntimeError with a user-friendly message when all attempts fail.
        """
        if not self.available:
            raise RuntimeError(self._init_error or "Groq client not available.")

        model_name = model or self.config.groq.model
        last_error: Optional[str] = None
        attempts = 3
        for attempt in range(1, attempts + 1):
            try:
                completion = self._client.chat.completions.create(
                    model=model_name,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    temperature=temperature,
                    max_completion_tokens=max_tokens,
                    **({"reasoning_effort": "low"} if model_name.startswith("openai/gpt-oss-") else {}),
                )
                answer = completion.choices[0].message.content if completion.choices else None
                if not answer:
                    raise RuntimeError("Groq returned an empty answer.")
                return answer
            except RateLimitError:
                last_error = "Groq rate limit reached. Wait a moment and retry."
                logger.warning("Groq rate limit on attempt %s/%s", attempt, attempts)
            except APIConnectionError:
                last_error = "Could not reach Groq. Check your internet connection."
                logger.warning("Groq connection error on attempt %s/%s", attempt, attempts)
            except APIStatusError as exc:
                status = getattr(exc, "status_code", 0)
                if status == 404:
                    last_error = (
                        f"Groq model '{model_name}' is not available for your account. "
                        "Set GROQ_MODEL to a model listed in your Groq console "
                        "(e.g. openai/gpt-oss-120b or qwen/qwen3-32b)."
                    )
                    logger.error("Groq model not found")
                    break  # no point retrying a 404
                if status in (401, 403):
                    last_error = "Groq authentication failed. Check GROQ_API_KEY."
                    logger.error("Groq authentication failed")
                    break
                last_error = f"Groq API error (HTTP {status})."
                if status == 413 or (status == 400 and getattr(exc, "code", None) == "context_length_exceeded"):
                    raise RequestTooLarge("Groq rejected the request size.") from None
                if status < 500 and status != 408:
                    break
            except APIError:
                last_error = "Groq API error. Check the selected model."
                break
            except Exception:
                last_error = "Groq returned no usable response. Check your model and retry."
                break

            if attempt < attempts:
                time.sleep(1.5 * attempt)

        raise RuntimeError(last_error or "Groq request failed after multiple attempts.")
