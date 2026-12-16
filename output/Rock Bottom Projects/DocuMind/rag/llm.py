"""
Thin wrapper around the Google Gemini API (google-genai SDK).

* Tries a list of models in order, so the app keeps working if one model
  name is retired or rate-limited.
* Supports plain text and JSON (structured) output.
"""

from __future__ import annotations

import json
import os
import re

DEFAULT_MODELS = ["gemini-3.5-flash", "gemini-3.8-flash", "gemini-3.5-flash-lite"]


class LLMError(RuntimeError):
    pass


class GeminiLLM:
    def __init__(self, api_key: str, model: str | None = None, temperature: float = 0.2):
        from google import genai

        self.client = genai.Client(api_key=api_key)
        preferred = model or os.getenv("GEMINI_MODEL")
        self.models = [preferred] + [m for m in DEFAULT_MODELS if m != preferred] if preferred else DEFAULT_MODELS
        self.temperature = temperature
        self.last_model_used = None

    def generate(self, prompt: str, system: str | None = None, json_mode: bool = False,
                 temperature: float | None = None) -> str:
        from google.genai import types

        config = types.GenerateContentConfig(
            system_instruction=system,
            temperature=self.temperature if temperature is None else temperature,
            response_mime_type="application/json" if json_mode else "text/plain",
        )
        errors = []
        for model in self.models:
            try:
                response = self.client.models.generate_content(
                    model=model, contents=prompt, config=config
                )
                text = (response.text or "").strip()
                if text:
                    self.last_model_used = model
                    return text
                errors.append(f"{model}: empty response")
            except Exception as error:
                errors.append(f"{model}: {error}")
                # A bad API key fails the same way on every model; stop early.
                if "API key" in str(error) or "API_KEY_INVALID" in str(error):
                    break
        raise LLMError("All Gemini models failed:\n" + "\n".join(errors))

    def generate_json(self, prompt: str, system: str | None = None) -> dict:
        return parse_json(self.generate(prompt, system=system, json_mode=True, temperature=0.4))


def parse_json(text: str) -> dict:
    """Parse JSON even if the model wrapped it in ```json fences."""
    text = text.strip()
    fenced = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if fenced:
        text = fenced.group(1)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start != -1 and end > start:
            return json.loads(text[start:end + 1])
        raise
