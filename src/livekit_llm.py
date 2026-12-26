"""LiveKit LLM adapter backed by the existing Ollama provider."""

import asyncio
import logging
import uuid

from livekit.agents import llm
from livekit.agents.types import DEFAULT_API_CONNECT_OPTIONS

from .llm import OllamaLLM
from .patient_guardrails import validate_patient_response

logger = logging.getLogger(__name__)


class LiveKitOllamaLLM(llm.LLM):
    """Expose the local Ollama provider to LiveKit."""

    def __init__(self, provider=None, temperature=0.2, scenario=None):
        super().__init__()
        self._provider = provider or OllamaLLM()
        self._temperature = temperature
        self._scenario = scenario

    def chat(
        self,
        *,
        chat_ctx,
        tools=None,
        conn_options=DEFAULT_API_CONNECT_OPTIONS,
        parallel_tool_calls=None,
        tool_choice=None,
        extra_kwargs=None,
    ):
        if tools:
            raise NotImplementedError(
                "Tool calling is not supported by this adapter."
            )

        return LiveKitOllamaStream(
            self,
            chat_ctx=chat_ctx,
            tools=[],
            conn_options=conn_options,
        )


class LiveKitOllamaStream(llm.LLMStream):
    """Return a complete Ollama response as one LiveKit chunk."""

    async def _run(self):
        messages = []

        for item in self._chat_ctx.items:
            if item.type != "message":
                continue

            role = item.role

            if role == "developer":
                role = "system"

            if role not in {"system", "user", "assistant"}:
                continue

            content = item.text_content

            if not content or not content.strip():
                continue

            messages.append({
                "role": role,
                "content": content.strip(),
            })

        if not messages:
            raise ValueError(
                "Conversation history cannot be empty."
            )

        response = await asyncio.to_thread(
            self._llm._provider.chat,
            messages,
            temperature=self._llm._temperature,
        )

        if self._llm._scenario is not None:
            result = validate_patient_response(
                response,
                self._llm._scenario,
            )

            if not result.allowed:
                logger.warning(
                    "Patient grounding intervention: %s | Original: %r",
                    result.violations,
                    result.original_response,
                )

            response = result.delivered_response

        self._event_ch.send_nowait(
            llm.ChatChunk(
                id=str(uuid.uuid4()),
                delta=llm.ChoiceDelta(
                    role="assistant",
                    content=response,
                ),
            )
        )
