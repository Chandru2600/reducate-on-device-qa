"""Local GGUF language model wrapper using llama-cpp-python (CPU-only, no network calls)."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List

from src.config import (
    LLM_MAX_TOKENS,
    LLM_MODEL_PATH,
    LLM_N_CTX,
    LLM_N_THREADS,
    LLM_TEMPERATURE,
)


class LocalLLM:
    """Thin wrapper around llama_cpp.Llama for deterministic local Q&A."""

    def __init__(
        self,
        model_path: Path = LLM_MODEL_PATH,
        n_ctx: int = LLM_N_CTX,
        n_threads: int = LLM_N_THREADS,
        temperature: float = LLM_TEMPERATURE,
        max_tokens: int = LLM_MAX_TOKENS,
    ) -> None:
        self.model_path = Path(model_path)
        if not self.model_path.exists():
            raise FileNotFoundError(
                f"Local GGUF model not found at {self.model_path}. "
                "See README.md for download instructions."
            )
        self.n_ctx = n_ctx
        self.n_threads = n_threads
        self.temperature = temperature
        self.max_tokens = max_tokens

        from llama_cpp import Llama

        self._llama = Llama(
            model_path=str(self.model_path),
            n_ctx=n_ctx,
            n_threads=n_threads,
            n_gpu_layers=0,
            verbose=False,
        )

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> Dict[str, object]:
        """Run local chat completion and return text plus token usage."""
        messages: List[Dict[str, str]] = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        response = self._llama.create_chat_completion(
            messages=messages,
            temperature=self.temperature if temperature is None else temperature,
            max_tokens=self.max_tokens if max_tokens is None else max_tokens,
            top_p=0.9,
            repeat_penalty=1.08,
        )
        content = response["choices"][0]["message"]["content"].strip()
        usage = response.get("usage", {})
        return {
            "text": content,
            "prompt_tokens": int(usage.get("prompt_tokens", 0)),
            "completion_tokens": int(usage.get("completion_tokens", 0)),
            "total_tokens": int(usage.get("total_tokens", 0)),
        }
