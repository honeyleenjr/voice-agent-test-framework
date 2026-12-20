# Voice Agent Test Framework

A private, independent project for testing an AI voice agent built with
Python and [LiveKit Agents](https://docs.livekit.io/agents/), using separate,
swappable components for:

- **Speech-to-text (STT)** — turns caller speech into text
- **LLM** — decides what the agent should say/do next
- **Text-to-speech (TTS)** — turns the agent's reply into speech

> **Status: scaffold only.** The folder structure and placeholder modules are
> in place. The full application is not implemented yet, nothing is deployed,
> and nothing connects to external phone numbers.

## Privacy and safety rules

- This repository is **private**. Keep it that way.
- **Never commit API keys, credentials, or tokens.** Real values go in a
  local `.env` file, which is git-ignored. `.env.example` lists the variable
  names only, with empty values.
- **Synthetic patient scenarios only.** Never use real patient names, phone
  numbers, medical records, or any other sensitive personal data in
  scenarios, tests, recordings, or transcripts.
- Recordings and transcripts are **private by default**: the contents of
  `recordings/` and `transcripts/` are git-ignored and must not be shared
  outside this project without explicit approval.

## Folder structure

```
voice-agent-test-framework/
├── src/            # Application code (modular, one concern per file)
│   ├── __init__.py
│   ├── agent.py        # LiveKit agent entry point (placeholder)
│   ├── config.py       # Loads settings from environment variables
│   ├── stt.py          # Speech-to-text component (placeholder)
│   ├── llm.py          # LLM component (placeholder)
│   └── tts.py          # Text-to-speech component (placeholder)
├── scenarios/      # Synthetic patient scenarios for testing (JSON/YAML)
├── tests/          # Automated tests (pytest)
├── recordings/     # Call/session recordings — PRIVATE, git-ignored
├── transcripts/    # Session transcripts — PRIVATE, git-ignored
├── docs/           # Project documentation and notes
├── README.md
├── requirements.txt
├── .env.example    # Template of required environment variables (no values)
└── .gitignore
```

Each component (STT, LLM, TTS) lives in its own module under `src/` so a
provider can be swapped without touching the rest of the system.

## Clone and set up locally

```bash
# 1. Clone the private repository
git clone https://github.com/honeyleenjr/voice-agent-test-framework.git
cd voice-agent-test-framework

# 2. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Create your local environment file (never commit this)
cp .env.example .env
# then edit .env and fill in your own API keys locally

# 5. Run the tests
pytest
```

## Roadmap (not yet implemented)

1. Wire up LiveKit Agents with one STT, one LLM, and one TTS provider.
2. Add synthetic scenarios under `scenarios/` and a scenario runner.
3. Capture recordings/transcripts locally for review (kept private).
4. Add evaluation checks in `tests/` for dialogue quality and safety.
