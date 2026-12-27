# System Architecture and Engineering Design

## 1. Purpose

The Voice Agent Test Framework is an independent, local
engineering prototype for evaluating conversational AI agents
through controlled synthetic voice interactions.

Its design emphasizes modularity, reproducibility, privacy,
behavioral evaluation, and observable failure handling.

## 2. Design Objectives

- Separate speech recognition, language inference, and synthesis.
- Support local execution without paid inference APIs.
- Enable repeatable scenario-driven assessments.
- Preserve conversation context across multiple turns.
- Validate selected unsafe or unsupported model responses.
- Capture technical evidence for debugging and evaluation.
- Avoid real patient information and external clinical systems.

## 3. System Architecture

### 3.1 Final LiveKit Patient Agent

```mermaid
flowchart TD
    A[Scenario Dataset] --> B[Scenario Loader]
    B --> C[Patient Persona Builder]
    B --> D[Receptionist Script]

    E[Batch Orchestrator] --> F[Local Scenario Runner]
    F --> D
    D --> G[Windows Speech TTS]
    G --> H[Receptionist WAV]
    H --> I[Local Audio Input]

    subgraph LiveKit[LiveKit AgentSession]
        I --> J[Silero VAD]
        J --> K[Faster Whisper STT]
        K --> L[Conversation Context]
        C --> L
        L --> M[Ollama LLM]
        M --> N[Patient Grounding Validator]
        N --> O[Kokoro ONNX TTS]
    end

    O --> P[Local Audio Output]
    P --> Q[Patient WAV]
    N --> R[Intervention Logs]

    K --> S[Transcript Events]
    N --> S

    F --> T[Session Transcript]
    S --> T
    H --> T
    Q --> T

    E --> U[Batch Manifest]
    T --> U
    R --> V[Assessment Review]
    U --> V
```

The local runner supplies synthesized receptionist audio to
the LiveKit session. The patient agent interprets the audio,
maintains conversational context, generates a response, and
produces speech.

The receptionist is controlled by a predefined script rather
than an independently deployed conversational service.

### 3.2 Earlier AI Receptionist Pipeline

```mermaid
flowchart TD
    A[Scripted Patient Messages] --> B[Windows Patient TTS]
    B --> C[Patient WAV]
    C --> D[Faster Whisper STT]
    D --> E[Conversation Memory]
    E --> F[Ollama LLM]
    F --> G[Receptionist Guardrails]
    G --> H[Windows Receptionist TTS]
    H --> I[Receptionist WAV]
    G --> E
    C --> J[Session Evidence]
    I --> J
    G --> J
    J --> K[Transcript and Metrics]
    J --> L[Audio Assembly]
```

The earlier pipeline reverses the assessment roles: patient
messages are scripted, while the receptionist generates
dynamic responses.

Both implementations are retained to demonstrate the
development progression and support regression testing.

## 4. Component Responsibilities

| Component | Responsibility |
|---|---|
| config.py | Centralized environment configuration |
| scenario_loader.py | Scenario schema and dataset validation |
| patient_persona.py | Scenario-grounded patient instructions |
| receptionist_scripts.py | Controlled receptionist dialogue |
| stt.py | Local speech recognition |
| llm.py | Ollama inference and conversational API |
| tts.py | Windows Speech synthesis |
| kokoro_tts.py | Neural speech synthesis |
| livekit_stt.py | LiveKit speech recognition adapter |
| livekit_llm.py | LiveKit language-model adapter |
| livekit_tts.py | LiveKit speech synthesis adapter |
| agent.py | Agent and session construction |
| local_audio_harness.py | Local audio input and output |
| conversation_memory.py | Legacy conversation history management |
| guardrails.py | Receptionist response validation |
| patient_guardrails.py | Patient factual-grounding validation |
| livekit_local_runner.py | Multi-turn LiveKit scenario execution |
| livekit_batch_runner.py | Sequential LiveKit batch orchestration |
| multi_turn_pipeline.py | Earlier multi-turn receptionist pipeline |
| voice_pipeline.py | Earlier single-exchange voice pipeline |
| voice_scenario_runner.py | Legacy voice scenario execution |
| scenario_runner.py | Initial offline scenario simulation |
| batch_runner.py | Earlier automated batch execution |
| audio_assembler.py | Legacy conversation audio reconstruction |

## 5. Engineering Decisions and Trade-offs

### 5.1 Modular Providers

Speech recognition, language inference, and speech synthesis
are implemented as separate components.

Benefits:
- Independent component testing.
- Easier provider substitution.
- More focused debugging.
- Reduced coupling between inference and orchestration.

Trade-off:
Additional adapters and audio-format compatibility
requirements increase integration complexity.

### 5.2 Local Inference

Ollama provides local Llama 3.2 3B inference. Faster Whisper
runs locally using CPU-based int8 computation.

Benefits:
- No paid inference API dependency.
- Greater control over synthetic assessment data.
- Repeatable local experimentation.

Trade-off:
Local hardware capacity affects inference latency and model
selection. The small language model can produce unsupported
assumptions and inconsistent conversational behavior.

### 5.3 LiveKit Agents

LiveKit provides agent-session orchestration, conversation
context, voice activity detection integration, and component
interfaces.

The local audio harness allows assessment without connecting
to an external LiveKit server or telephone service.

Trade-off:
The local recording-oriented harness does not establish
production telephony or real-time interruption performance.

### 5.4 Neural Speech Synthesis

Windows Speech was used during early development. Kokoro ONNX
was later introduced as the default LiveKit patient voice to
improve perceived speech naturalness.

Kokoro output at 24 kHz is resampled to 22,050 Hz when needed.
The provider writes 16-bit PCM WAV audio.

Trade-off:
Neural synthesis requires additional model assets, memory,
processing time, and audio-format handling.

### 5.5 Controlled Scenario Execution

The final assessment uses predefined receptionist scripts and
scenario-specific patient instructions.

Benefits:
- Repeatable assessment inputs.
- Easier comparison between development iterations.
- Reduced dependence on external services.

Trade-off:
Fixed scripts cannot reproduce every unpredictable behavior
of a real conversational counterpart. Some intended patient
test actions were omitted by the language model.

### 5.6 Sequential Batch Execution

Each LiveKit scenario runs in a separate subprocess.

Benefits:
- Process-level isolation between scenario executions.
- Independent scenario logs.
- Reduced concurrent resource contention.
- Continued processing after individual scenario failures.

Trade-off:
Repeated initialization increases total runtime.
Automatic resume and comprehensive failure-path testing
remain future improvements.

## 6. Conversation Context and Memory

The earlier receptionist pipeline maintains bounded conversation
history using a dedicated memory component.

The final LiveKit implementation uses AgentSession conversation
context and scenario-derived patient instructions.

Context retention was evaluated through appointment preferences,
rescheduling requests, and preference updates.

Successful recall was observed, but conversational consistency
is not guaranteed across all possible inputs.

## 7. AI Safety and Security Architecture

```mermaid
flowchart TD
    A[Validated Synthetic Scenario] --> B[Role and Fact Constraints]
    B --> C[LLM Response]
    C --> D{Rule-Based Validator}
    D -->|Allowed| E[Original Response]
    D -->|Blocked| F[Controlled Fallback]
    E --> G[Speech Synthesis]
    F --> G
    D --> H[Intervention Evidence]
    G --> I[Local Recording]
    H --> J[Behavioral Review]
    I --> J
```

The earlier receptionist validator addresses selected privacy
and unsupported capability patterns.

The final patient validator includes a targeted factual-
grounding rule for unsupported symptom assertions in S001.

Validation occurs before speech synthesis.

These controls are experimental and deliberately limited.
They are not comprehensive protection against hallucination,
prompt injection, privacy violations, or unsafe medical advice.

## 8. Evidence and Observability

The framework captures:

- Scenario identifiers and execution status.
- Planned and completed conversation turns.
- Local patient and receptionist WAV recordings.
- Structured JSON conversation transcripts.
- Turn-level elapsed time.
- Batch-level execution manifests.
- Scenario execution logs.
- Selected validation interventions.

The legacy pipeline additionally records component-level
timings and structured guardrail decisions.

The final LiveKit pipeline logs selected grounding
interventions and measures overall turn elapsed time.
It does not provide complete component-level latency
attribution.

## 9. Data Handling and Privacy

All assessment scenarios use fictional information.

Local environment files, generated recordings, transcripts,
and downloaded model assets are intended to remain outside
version control.

No real patient records, external telephone calls, or clinical
system integrations are required.

Environment configuration is loaded without overriding
existing operating-system environment variables.

This prototype does not establish HIPAA compliance or
production healthcare security readiness.

## 10. Validation Results

Final LiveKit assessment, December 26, 2026:

| Metric | Result |
|---|---|
| Scenarios completed | 10/10 |
| Conversation turns completed | 54/54 |
| Verified WAV files | 108 |
| Failed sessions | 0 |
| Total recorded audio | 460.81 seconds |
| Mean measured turn time | 18.61 seconds |
| Total batch runtime | 1340.73 seconds |
| Observed grounding interventions | 1 |
| Qualitative full passes | 4 |
| Qualitative partial passes | 6 |
| Regression tests at final assessment | 246 passed |

Technical execution success and behavioral quality are
evaluated separately.

See phase4_final_assessment.md for the assessment rubric,
scenario-level findings, and residual limitations.

## 11. Known Limitations

- Fixed receptionist scripts limit conversational variability.
- Rule-based validation has incomplete coverage.
- The model can introduce unsupported contextual assumptions.
- Some adversarial test intentions were not exercised.
- Full manual listening and word error rate evaluation are
  incomplete.
- Final LiveKit latency lacks component-level attribution.
- Legacy audio assembly does not directly support the final
  LiveKit transcript schema.
- Production telephony and interruption handling are unverified.
- Fresh-machine installation has not been independently tested.

## 12. Future Improvements

- Expand scenario-grounded response validation.
- Improve adversarial test-intention coverage.
- Add structured intervention records to LiveKit transcripts.
- Introduce component-level performance instrumentation.
- Add automated batch-runner failure-path tests.
- Improve conversational naturalness and closing behavior.
- Extend audio assembly to the LiveKit transcript format.
- Introduce broader, independently controlled evaluation
  scenarios.

## 13. Conclusion

The framework demonstrates an end-to-end local voice AI
engineering workflow, including modular provider integration,
scenario-driven execution, conversational evaluation,
experimental safety controls, regression testing, and
documented technical findings.

It is a functional portfolio prototype rather than a
production clinical or telephone service.
