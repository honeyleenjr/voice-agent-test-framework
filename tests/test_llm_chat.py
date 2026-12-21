"""Automated tests for the Ollama conversational API."""

import io
import json
import urllib.error
from unittest.mock import patch

import pytest

from src.llm import OllamaLLM


MESSAGES = [
    {"role": "system", "content": "You are a simulated receptionist."},
    {"role": "user", "content": "I need a routine checkup."},
    {"role": "assistant", "content": "Morning or afternoon?"},
    {"role": "user", "content": "Morning, please."},
]


def test_successful_chat():
    response = io.BytesIO(
        b'{"message": {"role": "assistant", "content": "Morning checkup."}}'
    )

    with patch(
        "src.llm.urllib.request.urlopen",
        return_value=response
    ):
        result = OllamaLLM().chat(MESSAGES)

    assert result == "Morning checkup."


def test_chat_request_payload(monkeypatch):
    monkeypatch.setenv("OLLAMA_KEEP_ALIVE", "10m")

    llm = OllamaLLM()

    response = io.BytesIO(
        b'{"message": {"content": "Understood."}}'
    )

    with patch(
        "src.llm.urllib.request.urlopen",
        return_value=response
    ) as mock_urlopen:
        llm.chat(MESSAGES, temperature=0.2)

    request = mock_urlopen.call_args.args[0]
    payload = json.loads(request.data.decode("utf-8"))

    assert request.full_url == f"{llm.base_url}/api/chat"
    assert payload["model"] == llm.model
    assert payload["messages"] == MESSAGES
    assert payload["stream"] is False
    assert payload["keep_alive"] == "10m"
    assert payload["options"]["temperature"] == 0.2


def test_empty_history():
    with pytest.raises(ValueError, match="Conversation history"):
        OllamaLLM().chat([])


def test_invalid_message():
    with pytest.raises(ValueError, match="Invalid conversation message"):
        OllamaLLM().chat(["invalid message"])


def test_invalid_role():
    messages = [{"role": "unknown", "content": "Hello"}]

    with pytest.raises(ValueError, match="Invalid conversation role"):
        OllamaLLM().chat(messages)


def test_empty_message_content():
    messages = [{"role": "user", "content": "   "}]

    with pytest.raises(ValueError, match="Message content"):
        OllamaLLM().chat(messages)


def test_chat_connection_failure():
    with patch(
        "src.llm.urllib.request.urlopen",
        side_effect=urllib.error.URLError("Connection refused")
    ):
        with pytest.raises(RuntimeError, match="Ollama chat request failed"):
            OllamaLLM().chat(MESSAGES)


def test_chat_invalid_json():
    response = io.BytesIO(b"Invalid JSON")

    with patch(
        "src.llm.urllib.request.urlopen",
        return_value=response
    ):
        with pytest.raises(RuntimeError, match="invalid JSON"):
            OllamaLLM().chat(MESSAGES)


def test_chat_invalid_response_structure():
    response = io.BytesIO(b'{"unexpected": "response"}')

    with patch(
        "src.llm.urllib.request.urlopen",
        return_value=response
    ):
        with pytest.raises(RuntimeError, match="Invalid Ollama chat response"):
            OllamaLLM().chat(MESSAGES)


def test_empty_chat_response():
    response = io.BytesIO(
        b'{"message": {"content": ""}}'
    )

    with patch(
        "src.llm.urllib.request.urlopen",
        return_value=response
    ):
        with pytest.raises(RuntimeError, match="empty chat response"):
            OllamaLLM().chat(MESSAGES)
