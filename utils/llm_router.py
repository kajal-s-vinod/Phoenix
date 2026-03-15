"""
utils/llm_router.py
Round-Robin LLM Router — rotates across multiple free AI providers
based on credit availability and rate limits.

Supported providers: Groq, Google Gemini, Ollama (local), Together AI, Cerebras

Priority order:
  1. Groq (cloud) — fastest inference
  2. Gemini (cloud) — Google AI
  3. Ollama (local, offline) — auto-detected at http://localhost:11434
  4. Together AI (cloud)
  5. Cerebras (cloud)

Ollama Integration:
  - Auto-detected when running at http://localhost:11434
  - Used as 3rd priority (offline fallback when cloud is down)
  - Configure model via OLLAMA_MODEL env var (default: llama3.2)
  - Install: https://ollama.com → then run: ollama pull llama3.2
"""

import os
import time
import json
import threading
from dataclasses import dataclass, field
from typing import Optional

from dotenv import load_dotenv

load_dotenv()


@dataclass
class ProviderStatus:
    """Tracks the health and credit usage of a single LLM provider."""
    name: str
    api_key: str
    model: str
    provider_type: str          # "groq", "gemini", "together", "cerebras"
    max_requests_per_minute: int = 30
    requests_made: int = 0
    requests_failed: int = 0
    total_requests: int = 0
    last_request_time: float = 0
    last_failure_time: float = 0
    is_exhausted: bool = False
    cooldown_until: float = 0   # timestamp when cooldown expires
    window_start: float = field(default_factory=time.time)

    @property
    def is_available(self) -> bool:
        """Check if this provider can accept a request right now."""
        now = time.time()

        # Still in cooldown from a failure
        if now < self.cooldown_until:
            return False

        # Reset window every 60 seconds
        if now - self.window_start > 60:
            self.requests_made = 0
            self.window_start = now
            self.is_exhausted = False

        # Check rate limit
        if self.requests_made >= self.max_requests_per_minute:
            self.is_exhausted = True
            return False

        return bool(self.api_key)

    @property
    def credits_remaining(self) -> int:
        """Estimated remaining requests in current window."""
        if not self.api_key:
            return 0
        return max(0, self.max_requests_per_minute - self.requests_made)


class LLMRouter:
    """
    Round-Robin LLM Router that distributes requests across multiple
    free AI providers based on credit availability.

    Features:
    - Round-robin scheduling across providers
    - Automatic failover when a provider's credits are exhausted
    - Rate limit tracking per provider
    - Cooldown on failures (backs off for 60s after errors)
    - Thread-safe for concurrent pipeline usage
    """

    def __init__(self):
        self._lock = threading.Lock()
        self._current_index = 0

        # Initialize all configured providers
        self.providers: list[ProviderStatus] = []
        self._init_providers()

        print(f"[LLM ROUTER] Initialized with {len(self.providers)} provider(s): "
              f"{', '.join(p.name for p in self.providers)}")

    def _init_providers(self):
        """
        Detect and register all configured LLM providers from env vars.
        
        Priority order:
          1. Groq (cloud) — fastest inference
          2. Gemini (cloud) — Google AI
          3. Ollama (local, free, offline) — auto-detected if running
          4. Together AI (cloud)
          5. Cerebras (cloud)

        Key naming convention:
          GROQ_API_KEY       → 1st Groq key
          GROQ_API_KEY_2     → 2nd Groq key
          (same pattern for GEMINI, TOGETHER, CEREBRAS)
          OLLAMA_MODEL       → model name for Ollama (default: llama3.2)
          OLLAMA_BASE_URL    → Ollama server URL (default: http://localhost:11434)
        """

        # ── All provider definitions: (env_prefix, name, model, type, rpm)
        provider_defs = [
            ("GROQ_API_KEY",     "Groq",        "llama-3.3-70b-versatile",               "groq",     30),
            ("GEMINI_API_KEY",   "Gemini",      "gemini-2.0-flash",                      "gemini",   15),
            ("TOGETHER_API_KEY", "Together AI",  "meta-llama/Llama-3.3-70B-Instruct-Turbo", "together", 20),
            ("CEREBRAS_API_KEY", "Cerebras",     "llama-3.3-70b",                         "cerebras", 30),
        ]

        # ── 1. Auto-detect Ollama (priority local offline — 1st priority) ────────
        self._register_ollama()

        # ── 2 - 5. Register cloud providers (Groq, Gemini, Together, Cerebras) ───
        for env_prefix, display_name, model, ptype, rpm in provider_defs:
            self._register_cloud_provider(env_prefix, display_name, model, ptype, rpm)

    def _register_cloud_provider(self, env_prefix, display_name, model, ptype, rpm):
        """Register a cloud LLM provider from environment variables."""
        keys_found = []
        base_key = os.getenv(env_prefix, "")
        if base_key:
            keys_found.append(base_key)

        for i in range(2, 11):
            numbered_key = os.getenv(f"{env_prefix}_{i}", "")
            if numbered_key:
                keys_found.append(numbered_key)

        for idx, api_key in enumerate(keys_found, 1):
            suffix = f" #{idx}" if len(keys_found) > 1 else ""
            self.providers.append(ProviderStatus(
                name=f"{display_name}{suffix}",
                api_key=api_key,
                model=model,
                provider_type=ptype,
                max_requests_per_minute=rpm,
            ))

    def _register_ollama(self):
        """Auto-detect and register Ollama if it's running locally."""
        ollama_base = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        ollama_model = os.getenv("OLLAMA_MODEL", "llama3.2")

        try:
            import httpx
            resp = httpx.get(f"{ollama_base}/api/tags", timeout=3)
            if resp.status_code == 200:
                available_models = [m["name"] for m in resp.json().get("models", [])]
                
                # Use configured model if available, else first available model
                if available_models:
                    if ollama_model not in available_models:
                        # Try matching without tag (e.g. "llama3.2" matches "llama3.2:latest")
                        matched = [m for m in available_models if m.startswith(ollama_model)]
                        if matched:
                            ollama_model = matched[0]
                        else:
                            ollama_model = available_models[0]
                            print(f"[LLM ROUTER] Ollama: requested model not found, using {ollama_model}")

                    self.providers.append(ProviderStatus(
                        name="Ollama (Local)",
                        api_key="local",         # Ollama needs no API key
                        model=ollama_model,
                        provider_type="ollama",
                        max_requests_per_minute=999,  # No rate limit for local
                    ))
                    print(f"[LLM ROUTER] ✅ Ollama detected! Model: {ollama_model} "
                          f"(Available: {', '.join(available_models)})")
                else:
                    print(f"[LLM ROUTER] ⚠️ Ollama is running but no models pulled. "
                          f"Run: ollama pull {ollama_model}")
        except Exception:
            print(f"[LLM ROUTER] Ollama not detected at {ollama_base} (offline mode will use heuristics)")

    def get_next_provider(self) -> Optional[ProviderStatus]:
        """
        Round-robin: select the next available provider.
        Skips exhausted or cooling-down providers.
        Returns None if all providers are unavailable.
        """
        with self._lock:
            if not self.providers:
                return None

            n = len(self.providers)
            for _ in range(n):
                provider = self.providers[self._current_index]
                self._current_index = (self._current_index + 1) % n

                if provider.is_available:
                    return provider

            # All providers exhausted — try to find one with shortest cooldown
            return None

    def call_llm(self, system_prompt: str, user_prompt: str,
                 max_tokens: int = 600, temperature: float = 0.3) -> str:
        """
        Route an LLM call to the next available provider using round-robin.
        Automatically retries with the next provider on failure.
        Returns the raw text response.
        """
        attempts = len(self.providers)

        for attempt in range(attempts):
            provider = self.get_next_provider()

            if provider is None:
                print("[LLM ROUTER] All providers exhausted. Waiting for cooldown...")
                time.sleep(5)
                provider = self.get_next_provider()
                if provider is None:
                    raise RuntimeError("All LLM providers are exhausted or unavailable.")

            try:
                print(f"[LLM ROUTER] Using {provider.name} ({provider.model}) "
                      f"[Credits: {provider.credits_remaining}/{provider.max_requests_per_minute}]")

                result = self._dispatch(provider, system_prompt, user_prompt,
                                        max_tokens, temperature)

                # Success — update stats
                with self._lock:
                    provider.requests_made += 1
                    provider.total_requests += 1
                    provider.last_request_time = time.time()

                return result

            except Exception as e:
                print(f"[LLM ROUTER] Error: {provider.name} failed: {e}")
                with self._lock:
                    provider.requests_failed += 1
                    provider.last_failure_time = time.time()
                    provider.cooldown_until = time.time() + 60  # 60s cooldown

                # Try next provider
                continue

        raise RuntimeError("All LLM providers failed after exhausting all attempts.")

    def _dispatch(self, provider: ProviderStatus, system_prompt: str,
                  user_prompt: str, max_tokens: int, temperature: float) -> str:
        """Dispatch the request to the appropriate provider SDK."""

        if provider.provider_type == "groq":
            return self._call_groq(provider, system_prompt, user_prompt,
                                   max_tokens, temperature)
        elif provider.provider_type == "gemini":
            return self._call_gemini(provider, system_prompt, user_prompt,
                                     max_tokens, temperature)
        elif provider.provider_type == "together":
            return self._call_together(provider, system_prompt, user_prompt,
                                       max_tokens, temperature)
        elif provider.provider_type == "cerebras":
            return self._call_cerebras(provider, system_prompt, user_prompt,
                                       max_tokens, temperature)
        elif provider.provider_type == "ollama":
            return self._call_ollama(provider, system_prompt, user_prompt,
                                     max_tokens, temperature)
        else:
            raise ValueError(f"Unknown provider type: {provider.provider_type}")

    # ── Provider-specific implementations ─────────────────────────────────────

    def _call_groq(self, provider, system_prompt, user_prompt,
                   max_tokens, temperature) -> str:
        from groq import Groq
        client = Groq(api_key=provider.api_key)
        response = client.chat.completions.create(
            model=provider.model,
            max_tokens=max_tokens,
            temperature=temperature,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        return response.choices[0].message.content.strip()

    def _call_gemini(self, provider, system_prompt, user_prompt,
                     max_tokens, temperature) -> str:
        from google import genai
        client = genai.Client(api_key=provider.api_key)
        response = client.models.generate_content(
            model=provider.model,
            contents=f"{system_prompt}\n\n{user_prompt}",
            config={
                "max_output_tokens": max_tokens,
                "temperature": temperature,
            },
        )
        return response.text.strip()

    def _call_together(self, provider, system_prompt, user_prompt,
                       max_tokens, temperature) -> str:
        import httpx
        response = httpx.post(
            "https://api.together.xyz/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {provider.api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": provider.model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "max_tokens": max_tokens,
                "temperature": temperature,
            },
            timeout=30,
        )
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"].strip()

    def _call_cerebras(self, provider, system_prompt, user_prompt,
                       max_tokens, temperature) -> str:
        import httpx
        response = httpx.post(
            "https://api.cerebras.ai/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {provider.api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": provider.model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "max_tokens": max_tokens,
                "temperature": temperature,
            },
            timeout=30,
        )
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"].strip()

    def _call_ollama(self, provider, system_prompt, user_prompt,
                     max_tokens, temperature) -> str:
        """Call Ollama's local API (no internet required)."""
        import httpx
        ollama_base = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        response = httpx.post(
            f"{ollama_base}/api/chat",
            json={
                "model": provider.model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "stream": False,
                "options": {
                    "num_predict": max_tokens,
                    "temperature": temperature,
                },
            },
            timeout=120,  # Local models can be slower
        )
        response.raise_for_status()
        return response.json()["message"]["content"].strip()

    # ── Status reporting ──────────────────────────────────────────────────────

    def get_status(self) -> dict:
        """Return the current status of all providers for the dashboard."""
        return {
            "total_providers": len(self.providers),
            "active_providers": sum(1 for p in self.providers if p.is_available),
            "providers": [
                {
                    "name": p.name,
                    "model": p.model,
                    "type": p.provider_type,
                    "available": p.is_available,
                    "credits_remaining": p.credits_remaining,
                    "max_rpm": p.max_requests_per_minute,
                    "requests_made": p.requests_made,
                    "total_requests": p.total_requests,
                    "failures": p.requests_failed,
                    "exhausted": p.is_exhausted,
                    "in_cooldown": time.time() < p.cooldown_until,
                    "is_local": p.provider_type == "ollama",
                }
                for p in self.providers
            ],
        }


# ── Singleton instance ───────────────────────────────────────────────────────
# All agents share the same router instance for coordinated round-robin
_router_instance: Optional[LLMRouter] = None
_router_lock = threading.Lock()


def get_router() -> LLMRouter:
    """Get or create the singleton LLM Router instance."""
    global _router_instance
    if _router_instance is None:
        with _router_lock:
            if _router_instance is None:
                _router_instance = LLMRouter()
    return _router_instance
