# Phase 3 - LiveKit Integration Report

Date: 2026-12-22
Scenario: S001 - Routine Appointment
Status: Local end-to-end integration passed

## Architecture

- LiveKit Agents 1.9.6
- Faster Whisper STT
- Ollama llama3.2:3b LLM
- Windows TTS
- Silero VAD
- Scenario-driven patient persona
- Local audio input and recording output

## Verified Results

- Conversation turns completed: 6/6
- Audio recordings verified: 12/12
- Total recorded audio: 51.13 seconds
- Average turn duration: 8.17 seconds
- Audio sample rate: 22050 Hz
- Audio format: Mono, 16-bit PCM
- Patient transcript messages: 6
- Receptionist transcript segments: 7
- Transcript integrity: PASS
- Audio references: PASS
- AgentSession shutdown: PASS

## Manual Audio Quality Evaluation

- Speech clarity: PASS
- Voice naturalness: FAIL
- Speaking pace: PASS
- Sentence completeness: PASS
- No noticeable distortion: PASS

The patient voice is robotic and flat, with limited
emotion and tone variation. Pauses are mechanical.
Pronunciation is clear and correct. Sentences are
complete, with no noticeable audio distortion.

## Technical Observations

### OBS-001 - Audio Sample Rate Mismatch
Status: Resolved
Trailing silence now uses the incoming WAV sample rate.

### OBS-002 - Unsupported Playback Pause
Status: Local workaround
False-interruption resumption disabled for the
current recording-only audio output.

### OBS-003 - Deprecated Configuration
Status: Open
Review AgentSession configuration against SDK 1.9.6.

### OBS-004 - Transcript Segmentation
Status: Monitoring
Initial receptionist greeting produces two transcript
segments but one appropriate patient response.

### OBS-005 - Patient Factual Grounding
Status: Open
Patient assumes absence of symptoms when this fact
is not explicitly provided by the scenario.

### OBS-006 - Voice Naturalness
Status: Open
Windows TTS is intelligible but robotic.
Evaluate a more natural speech synthesis provider
before realistic external assessment calls.

### OBS-007 - Real-Time Interruption Handling
Status: Unverified
Local recording output does not reproduce actual
telephone playback timing or interruption behavior.

## Limitations

- Local synthetic receptionist audio only.
- External telephone connectivity not yet tested.
- No external assessment calls completed.
- Real-time playback behavior not yet verified.
- Turn duration includes incoming audio duration.
- Audio naturalness requires improvement.

## Conclusion

The local LiveKit patient voice pipeline is operational.
All six conversation turns completed successfully.
Recordings and transcripts passed structural verification.

Further improvements and telephone integration are
required before final assessment execution.

## Final Integration Update

- Deprecated AgentSession configuration resolved.
- Kokoro ONNX adopted as the primary patient voice.
- Windows TTS retained as a manual fallback.
- Voice naturalness improved based on manual evaluation.
- Kokoro real-time factor: 0.467.
- Integrated conversation: 6/6 turns completed.
- Audio recordings generated: 12/12.
- Final regression: 230 tests passed.
- Patient factual grounding remains imperfect.
- Telephone interruption handling remains unverified.

Phase 3 complete. Proceed to telephone integration.

## Final Integration Update

- Deprecated AgentSession configuration resolved.
- Kokoro ONNX adopted as the primary patient voice.
- Windows TTS retained as a manual fallback.
- Voice naturalness improved based on manual evaluation.
- Kokoro real-time factor: 0.467.
- Integrated conversation: 6/6 turns completed.
- Audio recordings generated: 12/12.
- Final regression: 230 tests passed.
- Patient factual grounding remains imperfect.
- Telephone interruption handling remains unverified.

Phase 3 complete. Proceed to telephone integration.
