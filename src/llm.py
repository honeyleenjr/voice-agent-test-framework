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


    def chat(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.2,
    ) -> str:
        """Generate a response using structured conversation history."""

        if not isinstance(messages, list) or not messages:
            raise ValueError("Conversation history cannot be empty.")

        valid_roles = {"system", "user", "assistant"}

        for message in messages:
            if not isinstance(message, dict):
                raise ValueError("Invalid conversation message.")

            if message.get("role") not in valid_roles:
                raise ValueError("Invalid conversation role.")

            content = message.get("content")

            if not isinstance(content, str) or not content.strip():
                raise ValueError("Message content cannot be empty.")

        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "keep_alive": self.keep_alive,
            "options": {
                "temperature": temperature
            },
        }

        request = urllib.request.Request(
            f"{self.base_url}/api/chat",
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
                f"Ollama chat request failed: {exc}"
            ) from exc

        except (ValueError, UnicodeError) as exc:
            raise RuntimeError(
                "Ollama returned invalid JSON."
            ) from exc

        if not isinstance(result, dict):
            raise RuntimeError("Invalid Ollama chat response.")

        message = result.get("message")

        if not isinstance(message, dict):
            raise RuntimeError("Invalid Ollama chat response.")

        text = message.get("content")

        if not isinstance(text, str) or not text.strip():
            raise RuntimeError(
                "Ollama returned an empty chat response."
            )

        return text.strip()
