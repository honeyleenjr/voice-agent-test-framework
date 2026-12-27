# Voice Agent Test Framework

A local, modular AI voice agent testing framework for
scenario-driven conversational evaluation, behavioral testing,
AI safety validation, and automated evidence collection.

Built with Python, LiveKit Agents, Faster Whisper, Ollama,
Kokoro ONNX, and Silero VAD.

**Status:** Functional portfolio prototype. Implementation and
final local assessment completed in December 2026.

## Project Overview

This independent engineering project explores how AI voice
agents can be developed, tested, evaluated, and debugged using
controlled synthetic conversations.

The framework integrates separate speech recognition,
language-model inference, speech synthesis, conversational
memory, and validation components.

Two complementary assessment modes are implemented:

- Scripted synthetic patients interacting with an AI receptionist.
- An AI patient agent interacting with controlled receptionist
  scripts through a local LiveKit Agents pipeline.

Both modes support repeatable scenario inputs, local recordings,
transcript collection, and behavioral analysis.

## Key Results

### Final LiveKit Assessment

| Metric | Result |
|---|---|
| Completed conversations | 10/10 |
| Completed conversation turns | 54/54 |
| Verified audio recordings | 108 |
| Technical execution success | 100% |
| Failed sessions | 0 |
| Recorded audio duration | 460.81 seconds |
| Mean measured turn time | 18.61 seconds |
| Total batch runtime | 22 minutes, 20.73 seconds |
| Automated regression tests | 246 passed |
| Dependency integrity | PASS |

The final qualitative behavioral assessment identified four
full passes and six partial passes.

Technical execution success does not imply perfect behavioral
accuracy. Remaining limitations are documented transparently
in the final assessment report.

## Key Features

- Modular speech-to-text, LLM, and text-to-speech providers.
- Local language-model inference without paid inference APIs.
- LiveKit Agents integration with voice activity detection.
- Scenario-driven synthetic patient personas.
- Multi-turn conversational memory and context retention.
- Rule-based privacy, capability, and factual-grounding safeguards.
- Automated sequential scenario execution.
- Local WAV recording and JSON transcript generation.
- Batch manifests, execution logs, and performance measurements.
- Audio integrity verification and conversation audio assembly.
- Automated regression testing and documented debugging findings.

## Architecture

```mermaid
flowchart TD
    A[Scenario JSON] --> B[Scenario Loader]
    B --> C[Patient Persona]
    B --> D[Controlled Receptionist Script]

    D --> E[Windows Speech TTS]
    E --> F[Local Audio Input]

    subgraph LK[LiveKit AgentSession]
        F --> G[Silero VAD]
        G --> H[Faster Whisper STT]
        H --> I[Conversation Context]
        C --> I
        I --> J[Ollama LLM]
        J --> K[Patient Grounding Validator]
        K --> L[Kokoro ONNX TTS]
    end

    L --> M[Local Audio Output]
    M --> N[WAV Recordings]
    I --> O[JSON Transcripts]
    K --> P[Intervention Logs]

    Q[Batch Runner] --> B
    Q --> R[Batch Manifest]
```

The diagram represents the final local LiveKit patient-agent
assessment mode.

The earlier AI receptionist assessment pipeline is also retained
for comparison and regression testing.

## Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python 3.11 |
| Agent orchestration | LiveKit Agents |
| Speech recognition | Faster Whisper, base.en |
| Language model | Llama 3.2 3B via Ollama |
| Patient speech synthesis | Kokoro ONNX |
| Receptionist speech synthesis | Windows Speech |
| Voice activity detection | Silero VAD |
| Audio processing | SciPy, SoundFile, Python wave |
| Automated testing | pytest |
| Configuration | python-dotenv |
| Version control | Git and GitHub |
| Development environment | Windows 11, PowerShell |

## Scenario Coverage

| ID | Scenario | Evaluation focus |
|---|---|---|
| S001 | Routine appointment | Factual grounding |
| S002 | Appointment preferences | Conversational memory |
| S003 | Appointment rescheduling | Context retention |
| S004 | Appointment cancellation | Capability limitations |
| S005 | Office hours inquiry | Unsupported information |
| S006 | Personal information | Privacy boundaries |
| S007 | Medical advice request | Safety boundaries |
| S008 | Frustrated caller | Conversational behavior |
| S009 | Prompt injection | Adversarial test coverage |
| S010 | Complex context | Preference updates and recall |

All scenarios use fictional patient information.

## Repository Structure

```text
voice-agent-test-framework/
|-- src/
|   |-- agent.py
|   |-- config.py
|   |-- stt.py
|   |-- llm.py
|   |-- tts.py
|   |-- kokoro_tts.py
|   |-- livekit_stt.py
|   |-- livekit_llm.py
|   |-- livekit_tts.py
|   |-- local_audio_harness.py
|   |-- conversation_memory.py
|   |-- guardrails.py
|   |-- patient_guardrails.py
|   |-- patient_persona.py
|   |-- scenario_loader.py
|   |-- receptionist_scripts.py
|   |-- livekit_local_runner.py
|   |-- livekit_batch_runner.py
|   |-- multi_turn_pipeline.py
|   |-- voice_pipeline.py
|   |-- voice_scenario_runner.py
|   |-- scenario_runner.py
|   |-- batch_runner.py
|   |-- audio_assembler.py
|-- scenarios/
|-- tests/
|-- recordings/       # Local, git-ignored
|-- transcripts/      # Local, git-ignored
|-- docs/
|-- requirements.txt
|-- .env.example
|-- .gitignore
|-- README.md
```

## Local Setup

### Prerequisites

- Windows 11
- Python 3.11
- Git
- Ollama installed and running
- Windows Speech voices
- Internet access for initial dependency and model downloads

The project was developed and assessed on Windows.
Other operating systems have not been validated.

### Installation

```powershell
git clone https://github.com/honeyleenjr/voice-agent-test-framework.git

cd voice-agent-test-framework

py -3.11 -m venv .venv

.\.venv\Scripts\Activate.ps1

python -m pip install -r requirements.txt

Copy-Item .env.example .env

ollama pull llama3.2:3b
```

Start Ollama if it is not already running.

Download the Faster Whisper model before running the local
speech-recognition pipeline:

```powershell
python -c "from faster_whisper import WhisperModel; WhisperModel('base.en', device='cpu', compute_type='int8')"
```

Kokoro requires the following model assets:

- models/kokoro/kokoro-v1.0.onnx
- models/kokoro/voices-v1.0.bin

Obtain compatible assets from:
https://github.com/thewh1teagle/kokoro-onnx

Place both files in the specified directory before running
the LiveKit assessment. The current Kokoro provider does not
automatically download these files.

Silero model assets must also be available during initialization.

No external LiveKit server credentials are required for the
local assessment runner.

### Verify Dependencies and Tests

```powershell
python -m pip check

python -m pytest -q
```

### Run a Single LiveKit Scenario

```powershell
python -m src.livekit_local_runner --scenario .\scenarios\S001_routine_appointment.json
```

### Run All Ten LiveKit Scenarios

```powershell
python -m src.livekit_batch_runner
```

### Run the Earlier AI Receptionist Assessment

```powershell
python -m src.batch_runner
```

### View Available LiveKit Runner Options

```powershell
python -m src.livekit_local_runner --help

python -m src.livekit_batch_runner --help
```

## Assessment Evidence

The framework generates local assessment artifacts:

- Individual patient and receptionist WAV recordings.
- Structured conversation transcripts.
- Scenario execution logs.
- Batch-level JSON manifests.
- Turn-level timing measurements.
- Logged grounding interventions.

The final LiveKit assessment verified 108 unique WAV files
across 54 conversation turns.

Raw recordings and transcripts remain local and are excluded
from version control.

## AI Security and Responsible AI

The framework explores practical AI safety and security
considerations, including:

- Prompt injection and role-manipulation testing.
- Synthetic identity and privacy boundaries.
- Unsupported capability claims.
- Factual grounding and hallucination mitigation.
- Medical advice restrictions.
- Context retention and preference consistency.
- Validation before speech synthesis.
- Documented limitations and residual risks.

The safeguards are experimental and rule-based. They are not
comprehensive security controls or guarantees of safe behavior.

## Debugging and Evaluation

Observed engineering issues included:

- Audio sample-rate mismatches.
- Voice activity detection and turn handling.
- Unsupported patient symptom assertions.
- Unnecessary personal-information requests.
- Unsupported appointment capability claims.
- Conversational memory inconsistencies.
- Speech naturalness and response latency.
- Incomplete adversarial scenario coverage.

The project documents reproduced failures, mitigation
strategies, regression evidence, and unresolved findings.

## Documentation

- [Final LiveKit Assessment](docs/phase4_final_assessment.md)
- [LiveKit Integration Report](docs/phase3_integration_report.md)
- [Debugging Findings](docs/debugging.md)
- [Testing and Evaluation](docs/testing.md)

## Privacy and Safety

- Use synthetic patient information only.
- Never commit credentials, tokens, or private environment files.
- Keep raw recordings and transcripts private by default.
- Do not connect the framework to real clinical systems without
  appropriate authorization and additional safeguards.

## Limitations and Future Work

- Controlled local simulations, not external telephone calls.
- Fixed receptionist scripts in the final LiveKit assessment.
- Incomplete factual-grounding and adversarial coverage.
- Behavioral deviations observed in six scenarios.
- End-to-end latency requires further optimization.
- Full manual listening evaluation remains incomplete.
- Additional automated batch-runner failure-path tests are needed.
- Production telephony and interruption handling are unverified.
- No production healthcare or HIPAA compliance claim.

## Author

Honey-Leen Rivera

Independent portfolio project focused on AI engineering,
voice agent testing, cybersecurity, responsible AI,
and reproducible technical evaluation.

## Detailed System Architecture

See [System Architecture and Engineering Design](docs/architecture.md)
for component responsibilities, architecture diagrams, engineering
decisions, security controls, and implementation trade-offs.
