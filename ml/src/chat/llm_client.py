# //=============================================================================
# // CareMindAI - Unified LLM Client (Groq LPU & Google Gemini)
# // File: ml/src/chat/llm_client.py
# //=============================================================================

import os
import json
import time
import logging
import requests
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger("CareMindAI.LLMClient")


class LLMClient:
    """
    Unified LLM Client providing seamless switching between Groq LPU and Google Gemini.
    Provider is controlled by LLM_PROVIDER in .env ("groq" or "gemini").
    """

    def __init__(
        self,
        provider: Optional[str] = None,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
    ):
        self.provider = (provider or os.getenv("LLM_PROVIDER", "groq")).lower().strip()

        if self.provider == "groq":
            self.api_key = api_key or os.getenv("GROQ_API_KEY", "")
            self.model = model or os.getenv("GROQ_MODEL", "qwen/qwen3.8-27b")
            self.endpoint_url = "https://api.groq.com/openai/v1/chat/completions"
        else:
            self.provider = "gemini"
            self.api_key = api_key or os.getenv("GEMINI_API_KEY", "")
            self.model = model or os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
            self.endpoint_url = (
                f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
                f"?key={self.api_key}"
            )

    # //=============================================================================
    # // Public Generation Methods
    # //=============================================================================

    def generate(
        self,
        messages: List[Dict[str, str]],
        json_mode: bool = False,
        temperature: float = 0.2,
        max_tokens: int = 1024,
        schema: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Generates raw text or JSON string from the configured LLM provider."""
        if self.provider == "groq":
            return self._call_groq(messages, json_mode=json_mode, temperature=temperature, max_tokens=max_tokens)
        else:
            return self._call_gemini(messages, json_mode=json_mode, temperature=temperature, max_tokens=max_tokens, schema=schema)

    def generate_json(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.1,
        max_tokens: int = 1024,
        schema: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Generates and safely parses a JSON object from the LLM provider."""
        raw_text = self.generate(
            messages,
            json_mode=True,
            temperature=temperature,
            max_tokens=max_tokens,
            schema=schema,
        )
        cleaned = self._clean_json_markdown(raw_text)
        return json.loads(cleaned)

    # //=============================================================================
    # // Groq LPU Provider Implementation (OpenAI-compatible)
    # //=============================================================================

    def _call_groq(
        self,
        messages: List[Dict[str, str]],
        json_mode: bool,
        temperature: float,
        max_tokens: int,
    ) -> str:
        if not self.api_key:
            raise ValueError("[LLMClient] GROQ_API_KEY is not configured in environment.")

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        max_retries = 3
        for attempt in range(max_retries):
            resp = requests.post(self.endpoint_url, headers=headers, json=payload, timeout=20)
            if resp.status_code == 200:
                data = resp.json()
                return data["choices"][0]["message"]["content"]

            if resp.status_code in (429, 503) and attempt < max_retries - 1:
                wait_time = 8.0 * (attempt + 1)
                logger.warning(
                    f"[LLMClient Groq {resp.status_code}] Rate limited/unavailable. "
                    f"Waiting {wait_time}s before retry ({attempt + 1}/{max_retries})..."
                )
                time.sleep(wait_time)
                continue

            logger.error(f"[LLMClient Groq Error {resp.status_code}] {resp.text}")
            resp.raise_for_status()

        raise RuntimeError("[LLMClient Groq] Max retries exceeded.")

    # //=============================================================================
    # // Google Gemini Provider Implementation
    # //=============================================================================

    def _call_gemini(
        self,
        messages: List[Dict[str, str]],
        json_mode: bool,
        temperature: float,
        max_tokens: int,
        schema: Optional[Dict[str, Any]] = None,
    ) -> str:
        if not self.api_key:
            raise ValueError("[LLMClient] GEMINI_API_KEY is not configured in environment.")

        contents = []
        for msg in messages:
            role = "user" if msg["role"] in ("user", "system") else "model"
            contents.append({
                "role": role,
                "parts": [{"text": msg["content"]}]
            })

        gen_config: Dict[str, Any] = {
            "temperature": temperature,
            "maxOutputTokens": max_tokens,
        }
        if json_mode:
            gen_config["responseMimeType"] = "application/json"
            if schema:
                gen_config["responseSchema"] = schema

        payload = {
            "contents": contents,
            "generationConfig": gen_config,
        }

        resp = requests.post(
            self.endpoint_url,
            headers={"Content-Type": "application/json"},
            json=payload,
            timeout=25,
        )
        if resp.status_code != 200:
            logger.error(f"[LLMClient Gemini Error {resp.status_code}] {resp.text}")
            resp.raise_for_status()

        data = resp.json()
        candidates = data.get("candidates", [])
        if not candidates or "content" not in candidates[0]:
            raise ValueError("[LLMClient Gemini] Empty candidate response from Gemini API.")

        parts = candidates[0]["content"].get("parts", [])
        if not parts or "text" not in parts[0]:
            raise ValueError("[LLMClient Gemini] Missing text in parts from Gemini API.")

        return parts[0]["text"]

    # //=============================================================================
    # // Helper Utilities
    # //=============================================================================

    @staticmethod
    def _clean_json_markdown(raw_text: str) -> str:
        """Strips markdown code fences (```json ... ```) if present."""
        text = raw_text.strip()
        if text.startswith("```"):
            lines = text.splitlines()
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].startswith("```"):
                lines = lines[:-1]
            text = "\n".join(lines).strip()
        return text
