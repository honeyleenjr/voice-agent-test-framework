"""Session-based conversation memory for local AI agents."""


class ConversationMemory:
    """Maintain bounded conversation history for one agent."""

    def __init__(
        self,
        system_prompt: str,
        max_turns: int = 10,
    ):
        if not isinstance(system_prompt, str) or not system_prompt.strip():
            raise ValueError("System prompt cannot be empty.")

        if type(max_turns) is not int or max_turns < 1:
            raise ValueError("Max turns must be a positive integer.")

        self.system_prompt = system_prompt.strip()
        self.max_turns = max_turns
        self._messages = []

    def add_user(self, content: str) -> None:
        """Store an incoming message."""
        self._add_message("user", content)

    def add_assistant(self, content: str) -> None:
        """Store an agent response."""
        self._add_message("assistant", content)

    def _add_message(self, role: str, content: str) -> None:
        if not isinstance(content, str) or not content.strip():
            raise ValueError("Message content cannot be empty.")

        expected_role = (
            "user"
            if not self._messages
            or self._messages[-1]["role"] == "assistant"
            else "assistant"
        )

        if role != expected_role:
            raise ValueError(
                f"Expected {expected_role} message, received {role}."
            )

        self._messages.append({
            "role": role,
            "content": content.strip(),
        })

        while len(self._messages) > self.max_turns * 2:
            del self._messages[:2]

    def get_messages(self) -> list[dict[str, str]]:
        """Return a copy of the context supplied to the LLM."""
        return [
            {
                "role": "system",
                "content": self.system_prompt,
            },
            *[message.copy() for message in self._messages],
        ]

    def reset(self) -> None:
        """Clear conversation history but preserve instructions."""
        self._messages.clear()

    @property
    def message_count(self) -> int:
        """Return the number of stored conversational messages."""
        return len(self._messages)
