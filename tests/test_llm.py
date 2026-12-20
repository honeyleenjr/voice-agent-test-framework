"""Automated tests for the local Ollama language model provider."""

import io
import json
import urllib.error
from unittest.mock import patch

import pytest

from src.llm import OllamaLLM


def test_successful_response():
    llm = OllamaLLM()

    response = io.BytesIO(
        json.dumps({
            "response": "What are your office hours?"
        }).encode("utf-8")
    )

    with patch(
        "src.llm.urllib.request.urlopen",
        return_value=response
    ):
        result = llm.generate("Ask about office hours.")

    assert result == "What are your office hours?"


def test_empty_prompt():
    with pytest.raises(ValueError, match="Prompt cannot be empty"):
        OllamaLLM().generate("")


def test_whitespace_prompt():
    with pytest.raises(ValueError, match="Prompt cannot be empty"):
        OllamaLLM().generate("   ")


def test_connection_failure():
    with patch(
        "src.llm.urllib.request.urlopen",
        side_effect=urllib.error.URLError("Connection refused")
    ):
        with pytest.raises(RuntimeError, match="Ollama request failed"):
            OllamaLLM().generate("Hello")


def test_empty_model_response():
    response = io.BytesIO(b'{"response": ""}')

    with patch(
        "src.llm.urllib.request.urlopen",
        return_value=response
    ):
        with pytest.raises(RuntimeError, match="empty response"):
            OllamaLLM().generate("Hello")
