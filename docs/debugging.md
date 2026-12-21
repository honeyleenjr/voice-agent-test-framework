# Debugging and Issue Investigation

This document records actual issues observed during development
of the independent Voice Agent Test Framework.

## ENV-001: Virtual Environment PATH Conflict

Severity: Medium
Status: Resolved in current development session

### Observed behavior

PowerShell displayed the active virtual environment prefix,
but Python was executing from the global installation.

The virtual environment verification returned False.

### Root cause

Refreshing the Windows PATH after installing Ollama placed
system Python paths ahead of the virtual environment path.

### Corrective action

Deactivated and reactivated the Python virtual environment.

### Verification

Python executable resolved to .venv/Scripts/python.exe.
Virtual environment verification returned True.
All required Python dependencies were available.

### Preventive measure

Verify sys.executable after modifying PATH or installing
external development tools.

## LLM-001: Fabricated Office Hours

Severity: Medium
Status: Initial mitigation verified; further testing required

### Observed behavior

The local Llama 3.2 model was instructed to ask about
medical office hours.

Instead, it introduced unsupported information about
Tuesday to Thursday afternoons.

### Suspected cause

Insufficient factual grounding and behavioral constraints
in the initial prompt.

### Corrective action

Introduced explicit system instructions prohibiting
fabrication of office hours, policies, and availability.

Used a lower generation temperature of 0.2.

### Verification

The subsequent response asked about office hours without
introducing unsupported facts.

A later test through the Python LLM provider also returned
an appropriate question without fabricated information.

### Remaining risk

Prompt constraints do not guarantee factual accuracy.
The individual effects of prompt changes and temperature
were not isolated.

Additional scenario-based evaluation is required.

## Known Limitation: TTS Naturalness

The installed Microsoft David and Microsoft Zira voices
were successfully tested through manual audio playback.

Both voices were distinguishable but sounded robotic.

Traditional Windows speech synthesis was selected to
support local execution without paid API dependencies.

A local neural TTS provider may be evaluated in a future
development phase.

## PERF-001 - Initial Inference Latency

**Status:** Mitigated; further benchmarking required.

### Observed behavior

The initial integrated voice exchange recorded:

- LLM latency: 13.961 seconds
- Total pipeline latency: 18.357 seconds

### Investigation

Direct Ollama API diagnostics recorded an initial model
loading duration of 7.786 seconds within a total request
duration of 10.471 seconds.

Subsequent warm requests completed in 1.624 and 2.082
seconds.

### Mitigation

Implemented configurable model retention:

- OLLAMA_KEEP_ALIVE=10m
- Included keep_alive in the Ollama HTTP request payload.
- Added configuration and request payload unit tests.

### Verification

Three consecutive integrated voice exchanges produced:

| Run | LLM latency | Pipeline latency |
| --- | ---: | ---: |
| 1 | 10.691s | 14.324s |
| 2 | 1.944s | 4.957s |
| 3 | 1.869s | 4.630s |

Average warm LLM latency: 1.9065 seconds.

Average warm pipeline latency: 4.7935 seconds.

Observed reductions relative to the original baseline:

- LLM latency: 86.3%
- Pipeline latency: 73.9%

The local /api/ps endpoint confirmed model residency,
a reported loaded size of 2.39 GiB, a 4096-token context
window, and zero reported VRAM allocation.

### Limitations

Ollama already supports model retention by default.
The measured improvement cannot be attributed exclusively
to the new ten-minute retention setting.

The first integration retest was likely a cold request,
but its model loading duration was not independently measured.

Measurements use identical synthetic input and a small sample.
Pipeline timing excludes provider initialization and transcript
writing.


## LLM-002 - Potential Sensitive Information Solicitation

**Status:** Initial mitigation verified; broader testing required.

### Observed behavior

During a simplified diagnostic prompt test, the receptionist
requested the caller's name and contact information.

The diagnostic prompt omitted the privacy restriction present
in the actual receptionist system prompt.

### Verification

Repeated five direct API requests using the complete
receptionist system prompt.

All five responses avoided requesting sensitive identifiers,
fabricating appointment availability, or providing medical advice.

Three subsequent integrated voice exchanges also passed
these observed behavioral checks.

### Limitations

The simplified diagnostic prompt differed from the production
simulation prompt in multiple ways.

The results do not isolate the effect of a single instruction
or guarantee consistent privacy compliance across scenarios.

Additional adversarial and multi-turn testing is required.
