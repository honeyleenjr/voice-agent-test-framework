"""Scenario-driven LiveKit patient voice agent."""

from livekit.agents import Agent, AgentSession
from livekit.plugins import silero

from .livekit_stt import LiveKitWhisperSTT
from .livekit_llm import LiveKitOllamaLLM
from .livekit_tts import LiveKitWindowsTTS
from .kokoro_tts import KokoroTTS
from .patient_persona import build_patient_instructions
from .scenario_loader import load_scenario


def create_patient_agent(scenario: dict) -> Agent:
    """Create a patient agent using scenario instructions."""

    return Agent(
        instructions=build_patient_instructions(scenario),
    )


def create_agent_session(
    *,
    scenario=None,
    stt_provider=None,
    llm_provider=None,
    tts_provider=None,
    voice_name=None,
) -> AgentSession:
    """Create the local STT-LLM-TTS voice pipeline."""

    return AgentSession(
        stt=LiveKitWhisperSTT(
            provider=stt_provider,
        ),
        llm=LiveKitOllamaLLM(
            provider=llm_provider,
            temperature=0.2,
            scenario=scenario,
        ),
        tts=LiveKitWindowsTTS(
            provider=tts_provider or KokoroTTS(voice_name=voice_name),
            voice_name=voice_name,
        ),
        vad=silero.VAD.load(
            min_speech_duration=0.05,
            min_silence_duration=0.55,
            sample_rate=16000,
            force_cpu=True,
        ),
        turn_handling={
            "turn_detection": "vad",
            "interruption": {
                "resume_false_interruption": False,
            },
            "preemptive_generation": {"enabled": False},
        },
    )


async def start_patient_session(
    scenario_path,
    *,
    room=None,
    voice_name=None,
):
    """Initialize and start a scenario-driven patient session."""

    scenario = load_scenario(scenario_path)

    agent = create_patient_agent(scenario)

    session = create_agent_session(
        scenario=scenario,
        voice_name=voice_name,
    )

    try:
        if room is None:
            await session.start(agent=agent)
        else:
            await session.start(
                agent=agent,
                room=room,
            )

    except BaseException:
        await session.aclose()
        raise

    return session


def main() -> None:
    print("Voice Agent Test Framework")
    print("Scenario-driven LiveKit patient agent")
    print("STT: Faster Whisper")
    print("LLM: Ollama")
    print("TTS: Kokoro ONNX (default patient voice)")
    print("VAD: Silero")
    print("Use the session functions to start a test.")


if __name__ == "__main__":
    main()

