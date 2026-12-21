"""Local language model provider using the Ollama HTTP API."""

import json
import urllib.request
import urllib.error

from .config import get_setting


class OllamaLLM:
    """Generate responses using a locally hosted language model."""

    def __init__(self):
        self.model = get_setting(
            "OLLAMA_MODEL", "llama3.2:3b"
        )
        self.base_url = get_setting(
            "OLLAMA_BASE_URL", "http://127.0.0.1:11434"
        ).rstrip("/")
        self.keep_alive = get_setting(
            "OLLAMA_KEEP_ALIVE", "10m"
        )
        self.timeout = 120

    def generate(
        self,
        prompt: str,
        system_prompt: str = "",
        temperature: float = 0.2,
    ) -> str:
        """Send a prompt to Ollama and return the generated text."""

        if not prompt.strip():
            raise ValueError("Prompt cannot be empty.")

        payload = {
            "model": self.model,
            "prompt": prompt,
            "system": system_prompt,
            "stream": False,
            "keep_alive": self.keep_alive,
            "options": {
                "temperature": temperature
            },
        }

        request = urllib.request.Request(
            f"{self.base_url}/api/generate",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urllib.request.urlopen(
                request, timeout=self.timeout
            ) as response:
                result = json.load(response)

        except (urllib.error.URLError, TimeoutError) as exc:
            raise RuntimeError(
                f"Ollama request failed: {exc}"
            ) from exc

        text = result.get("response", "").strip()

        if not text:
            raise RuntimeError(
                "Ollama returned an empty response."
            )

        return text

