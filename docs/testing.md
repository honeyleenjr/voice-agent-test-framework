# Testing and Evaluation Report

## 1. Development Environment

Test date: December 20, 2026

- Operating system: Windows 11
- Python: 3.11.0
- Memory: 16 GB RAM
- LiveKit Agents: 1.9.6
- Faster Whisper: 1.2.1
- LLM: Llama 3.2 3B via Ollama
- TTS: Windows System.Speech
- Testing framework: Pytest 9.2.0

## 2. Automated Test Results

| Component | Tests | Passed | Failed |
|---|---:|---:|---:|
| Project scaffold | 2 | 2 | 0 |
| Offline scenario runner | 3 | 3 | 0 |
| LLM provider | 5 | 5 | 0 |
| STT provider | 5 | 5 | 0 |
| TTS provider | 6 | 6 | 0 |
| Total | 21 | 21 | 0 |

Latest regression test execution: 1.36 seconds.
Automated test pass rate: 100%.

Provider unit tests use mocked external operations.
Actual provider execution was verified separately.

## 3. Component Integration Tests

### STT-001: Speech Recognition

Input:
Hello, I would like to schedule an appointment.

Recognized output:
Hello, I would like to schedule an appointment.

Model: Faster Whisper base.en
Device: CPU
Compute type: INT8
Processing time: 1.12 seconds
Word error rate: 0% for this individual sample.

Result: PASS

The input was synthetic speech.
Model initialization time was excluded.
This result does not establish general recognition accuracy.

### LLM-001: Local Model Integration

Model: Llama 3.2 3B
Provider: Ollama local HTTP API

Tested successful generation, empty input handling,
connection failure handling, and empty response handling.

An unsupported factual claim was observed during initial
prompt testing. See debugging.md for investigation.

Result: PASS for basic provider integration.
Behavioral reliability requires further evaluation.

### TTS-001: Speech Synthesis

| Role | Voice | Synthesis time |
|---|---|---:|
| Patient | Microsoft David Desktop | 1.48 seconds |
| Receptionist | Microsoft Zira Desktop | 1.62 seconds |

Average synthesis time: 1.55 seconds.

Both audio files were generated and manually played back.
Both voices were audible and distinguishable.

Result: PASS

Known limitation: Robotic speech quality.
Timing includes PowerShell subprocess startup overhead.

## 4. Security and Configuration Checks

- Private .env excluded from Git: PASS
- Generated audio excluded from Git: PASS
- Generated transcript excluded from Git: PASS
- Local configuration loading: PASS
- Python dependency consistency: PASS

## 5. Pending Evaluation

- Integrated STT, LLM, and TTS pipeline
- LiveKit orchestration
- Multi-turn conversation memory
- Scenario completion and behavioral evaluation
- End-to-end response latency
- At least 10 complete simulated conversations
- Conversation recordings and transcripts

## 6. Evaluation Limitations

Current measurements are preliminary component-level results.
They are not production benchmarks.

No real patients, external medical offices, or external
telephone services were involved in these tests.

Automated test success does not establish complete
end-to-end system reliability.
