# speechController.py
"""
Voice front-end for the app.

Replaces the old captureSpeech.py prototype, which was dead code (App.__init__
signature mismatch), blocked the shared Tk/asyncio thread (sd.wait() called
directly inside an async def), loaded the Whisper model at import time, and
had no gate on a speech_input-style flag.

Chat-only input supports wake/execute/cancel phrases or automatic submission
after a configurable period of detected silence. Auto mode submits recognized
speech, speaks the reply when enabled, and resumes listening.

Runs as a single asyncio.Task, started/stopped via View.start_speech_listening
/ View.stop_speech_listening (wired from ParmsPage's "speech_input" checkbox).
No microphone activity happens until that checkbox is turned on. Every
blocking recording and transcription call is wrapped in asyncio.to_thread;
Edge-TTS uses async network I/O and audio playback is polled asynchronously
so the shared Tk/asyncio thread is not stalled. Capture remains paused until
Chat is ready for speech input.
Speech output uses Edge-TTS neural voices and requires an internet connection.
"""

import asyncio
import os
import threading
import time
import typing
from collections import deque
from functools import partial
from io import BytesIO
from enum import Enum, auto

import edge_tts
import numpy as np
import sounddevice as sd
from faster_whisper import WhisperModel
from edge_tts.typing import Voice

from logic.view import View


class SpeechState(Enum):
    IDLE = auto()
    LISTENING_FOR_WAKE = auto()
    RECORDING_COMMAND = auto()
    LISTENING_FOR_CHAT = auto()
    RECORDING_CHAT_COMMAND = auto()
    PROCESSING = auto()
    SPEAKING = auto()


class SpeechController:
    SAMPLE_RATE: int = 16000
    CHUNK_DURATION: float = 2.0  # seconds per audio chunk
    AUTO_CHUNK_DURATION: float = 0.25
    SPEECH_RMS_THRESHOLD: float = 0.005
    AUTO_PRE_ROLL_CHUNKS: int = 2
    # Brief pause after speaking before the mic resumes, so the tail of the
    # app's own TTS playback isn't picked up as the next utterance.
    COOLDOWN_SECONDS: float = 0.3
    PREFERRED_VOICE: str = "en-US-AriaNeural"
    female_voices: list[str] = []
    male_voices: list[str] = []

    # Class-level so start/stop can be driven from plain View lambdas
    # without the rest of the app needing to hold an instance reference.
    _instance: "SpeechController | None" = None
    _task: asyncio.Task | None = None
    _model: typing.Any = None  # whisper model, lazily loaded off-thread
    _audio_lock: asyncio.Lock | None = None
    _mic_lock: threading.Lock = threading.Lock()
    _stop_requested: bool = False
    _stop_voice_test: bool = False
    _is_speaking: bool = False

    def __init__(self) -> None:
        self.state: SpeechState = SpeechState.IDLE
        self.buffer: list[str] = []
        self._audio_buffer: list[np.ndarray] = []
        self._pre_roll: deque[np.ndarray] = deque(
            maxlen=self.AUTO_PRE_ROLL_CHUNKS
        )
        self._last_speech_at: float | None = None
        self._auto_mode: bool | None = None
        self._cancelled: bool = False

    # ------------------------------------------------------------------
    # wiring
    # ------------------------------------------------------------------

    @classmethod
    async def initialize(cls) -> None:
        """
        Register the View hooks this class owns. Called once at app
        startup (see app.py). Does NOT start listening -- speech_input
        defaults to False, so the mic stays off until the user checks the
        box on the Parms page.
        """
        cls.female_voices = []
        cls.male_voices = []
        try:
            voices: list[Voice] = await asyncio.wait_for(
                edge_tts.list_voices(),
                timeout=15.0,
            )
            english_voices = [
                voice
                for voice in voices
                if voice.get("Locale", "").casefold().startswith("en-")
            ]
            cls.female_voices = sorted(
                voice["ShortName"]
                for voice in english_voices
                if voice.get("Gender") == "Female"
            )
            cls.male_voices = sorted(
                voice["ShortName"]
                for voice in english_voices
                if voice.get("Gender") == "Male"
            )
            if not cls.female_voices and not cls.male_voices:
                View.show_status(
                    "Speech output unavailable: Edge-TTS returned no English voices."
                )
        except Exception as exc:
            View.show_status(
                f"Speech output unavailable (could not load voices): {exc}"
            )

        setattr(
            View,
            "start_speech_listening",
            staticmethod(partial(cls.start_listening)),
        )
        setattr(
            View,
            "stop_speech_listening",
            staticmethod(partial(cls.stop_listening)),
        )
        setattr(
            View,
            "is_speech_active",
            staticmethod(partial(
                lambda: cls._is_speaking
                or (
                    cls._instance is not None
                    and cls._instance.state
                    in (SpeechState.PROCESSING, SpeechState.SPEAKING)
                )
            )),
        )
        setattr(
            View, "is_speaking", staticmethod(partial(lambda: cls._is_speaking))
        )
        setattr(
            View, "stop_speaking", staticmethod(partial(cls.stop_speaking))
        )

        setattr(View, "speak", staticmethod(partial(cls._speak)))

    @classmethod
    def start_listening(cls) -> None:
        """Start the background listening task, if not already running."""
        if cls._task is not None and not cls._task.done():
            return
        controller = cls()
        cls._instance = controller
        cls._task = asyncio.create_task(controller._run())

    @classmethod
    def stop_listening(cls) -> None:
        """Cancel the background listening task, if running."""
        if cls._instance is not None:
            cls._instance._cancelled = True
        if cls._task is not None and not cls._task.done():
            cls._task.cancel()
        cls._task = None
        if cls._instance is not None:
            cls._instance.state = SpeechState.IDLE
        View.show_status("Speech input stopped.")

    # ------------------------------------------------------------------
    # lazy model setup
    # ------------------------------------------------------------------

    @classmethod
    async def _ensure_model(cls) -> None:
        if cls._model is None:
            View.show_status("Loading speech recognition model...")
            # Use int8 for speed and CPU compatibility
            cls._model = await asyncio.to_thread(
                WhisperModel,
                "small",
                device="cpu",
                compute_type="int8",
            )

    @classmethod
    async def test_voices(cls) -> None:
        """Speak a sample with every available US English neural voice."""
        cls._stop_voice_test = False
        try:
            voices = await asyncio.wait_for(edge_tts.list_voices(), timeout=15.0)
        except Exception as exc:
            View.show_status(f"Voice test failed: {exc}")
            return
        us_voices = [
            voice
            for voice in voices
            if voice.get("Locale", "").casefold() == "en-us"
        ]
        if not us_voices:
            View.show_status("Voice test failed: Edge-TTS returned no US English voices.")
            return

        for index, voice in enumerate(us_voices):
            if cls._stop_voice_test:
                break
            voice_name = voice["ShortName"]
            print(voice.get("Name") or voice_name)
            try:
                await cls._speak(
                    f"this is {voice_name} speaking: Now is the Time for All Good Men "
                    "to Come to the Aid of the Party",
                    voice=voice_name,
                    respect_output_setting=False,
                )
            except Exception as exc:
                View.show_status(f"Voice test stopped after error: {exc}")
                break
            if cls._stop_voice_test:
                break
            if index + 1 < len(us_voices):
                await asyncio.sleep(0.5)

    @classmethod
    async def _speak(
        cls,
        text: str,
        voice: str | None = None,
        *,
        respect_output_setting: bool = True,
    ) -> None:
        """
        Synthesize and play speech without writing audio to disk.
        """
        if not text or not cls._output_is_allowed(respect_output_setting):
            return
        os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
        import pygame

        if cls._audio_lock is None:
            cls._audio_lock = asyncio.Lock()

        async with cls._audio_lock:
            if not cls._output_is_allowed(respect_output_setting):
                return
            cls._stop_requested = False
            cls._is_speaking = True
            View.speech_state_changed()
            try:
                communicator = edge_tts.Communicate(
                    text,
                    voice or cls.PREFERRED_VOICE,
                )
                audio = bytearray()
                async for chunk in communicator.stream():
                    if cls._stop_requested or not cls._output_is_allowed(
                        respect_output_setting
                    ):
                        return
                    if chunk["type"] == "audio":
                        audio_data = chunk.get("data")
                        if audio_data is not None:
                            audio.extend(audio_data)

                if not audio:
                    raise RuntimeError("Edge-TTS returned no audio data.")
                if cls._stop_requested:
                    return

                if pygame.mixer.get_init() is None:
                    await asyncio.to_thread(pygame.mixer.init)
                audio_stream = BytesIO(audio)
                await asyncio.to_thread(
                    pygame.mixer.music.load,
                    audio_stream,
                    "mp3",
                )
                if cls._stop_requested:
                    return

                pygame.mixer.music.play()
                while pygame.mixer.music.get_busy():
                    if cls._stop_requested or not cls._output_is_allowed(
                        respect_output_setting
                    ):
                        pygame.mixer.music.stop()
                        break
                    await asyncio.sleep(0.05)
            finally:
                if (
                    pygame.mixer.get_init() is not None
                    and pygame.mixer.music.get_busy()
                ):
                    pygame.mixer.music.stop()
                if cls._is_speaking:
                    cls._is_speaking = False
                    View.speech_state_changed()

    @staticmethod
    def _output_is_allowed(respect_output_setting: bool) -> bool:
        return not respect_output_setting or (
            View.get_speech_output() and View.speech_output_allowed()
        )

    @classmethod
    def stop_speaking(cls) -> None:
        """Stop the current TTS utterance, if one is active."""
        cls._stop_voice_test = True
        if not cls._is_speaking:
            return
        import pygame

        cls._stop_requested = True
        if pygame.mixer.get_init() is not None:
            pygame.mixer.music.stop()

    # ------------------------------------------------------------------
    # audio capture / transcription
    # ------------------------------------------------------------------

    async def _record_chunk(
        self,
        duration: float | None = None,
    ) -> np.ndarray:
        """Record one audio chunk off-thread."""
        duration = duration or SpeechController.CHUNK_DURATION

        def _do_record() -> np.ndarray:
            with SpeechController._mic_lock:
                if self._cancelled:
                    return np.empty((0, 1), dtype="float32")
                audio = sd.rec(
                    int(duration * SpeechController.SAMPLE_RATE),
                    samplerate=SpeechController.SAMPLE_RATE,
                    channels=1,
                    dtype="float32",
                )
                sd.wait()
                return audio

        return await asyncio.to_thread(_do_record)

    async def _transcribe(self, audio_chunk: np.ndarray) -> str:
        """Transcribe one audio chunk to lowercase text, off-thread."""

        def _do_transcribe() -> str:
            # faster-whisper natively accepts the numpy array
            audio_data = audio_chunk.flatten().astype(np.float32)
            segments, _ = SpeechController._model.transcribe(
                audio_data,
                language="en",
                condition_on_previous_text=False,
            )
            return "".join(segment.text for segment in segments).strip().lower()

        return await asyncio.to_thread(_do_transcribe)

    # ------------------------------------------------------------------
    # state machine
    # ------------------------------------------------------------------

    async def _run(self) -> None:
        """Main loop. Cancelled by stop_listening()."""
        try:
            waiting_for_chat = False
            while View.get_speech_input():
                if not View.speech_input_allowed():
                    if self.state is not SpeechState.IDLE:
                        self._reset_capture()
                        self.state = SpeechState.IDLE
                    if not waiting_for_chat:
                        View.show_status(
                            "Waiting for Chat to be ready for speech input."
                        )
                        waiting_for_chat = True
                    await asyncio.sleep(0.1)
                    continue

                waiting_for_chat = False
                auto_mode = View.get_speech_auto()
                entering_chat = self.state is SpeechState.IDLE
                if auto_mode != self._auto_mode or entering_chat:
                    self._reset_capture()
                    self._auto_mode = auto_mode
                    self.state = (
                        SpeechState.LISTENING_FOR_CHAT
                        if auto_mode
                        else SpeechState.LISTENING_FOR_WAKE
                    )
                    View.show_status(
                        "Listening for speech..."
                        if auto_mode
                        else "Listening for wake phrase..."
                    )
                    if entering_chat:
                        await asyncio.sleep(self.COOLDOWN_SECONDS)

                if self.state in (SpeechState.PROCESSING, SpeechState.SPEAKING):
                    await asyncio.sleep(0.1)
                    continue

                try:
                    await self._ensure_model()
                except Exception as exc:
                    View.show_status(
                        f"Speech recognition model failed to load: {exc}"
                    )
                    return
                if auto_mode:
                    chunk = await self._record_chunk(
                        self.AUTO_CHUNK_DURATION
                    )
                    if chunk.size == 0:
                        continue
                    await self._handle_auto_chunk(chunk)
                else:
                    chunk = await self._record_chunk()
                    if chunk.size == 0:
                        continue
                    text = await self._transcribe(chunk)
                    if not text:
                        continue

                    if self.state == SpeechState.LISTENING_FOR_WAKE:
                        await self._handle_wake_chunk(text)
                    elif self.state == SpeechState.RECORDING_COMMAND:
                        await self._handle_command_chunk(text)
        except asyncio.CancelledError:
            pass
        finally:
            self._reset_capture()
            self.state = SpeechState.IDLE

    def _reset_capture(self) -> None:
        self.buffer = []
        self._audio_buffer = []
        self._pre_roll.clear()
        self._last_speech_at = None

    async def _handle_auto_chunk(self, chunk: np.ndarray) -> None:
        rms = float(np.sqrt(np.mean(np.square(chunk, dtype=np.float64))))
        speech_detected = rms >= self.SPEECH_RMS_THRESHOLD

        if self.state is not SpeechState.RECORDING_CHAT_COMMAND:
            if not speech_detected:
                self._pre_roll.append(chunk)
                return
            self._audio_buffer = list(self._pre_roll)
            self._pre_roll.clear()
            self.state = SpeechState.RECORDING_CHAT_COMMAND
            View.show_status(
                "Speech detected -- pause to submit your prompt."
            )

        self._audio_buffer.append(chunk)
        if speech_detected:
            self._last_speech_at = time.monotonic()
            return

        if (
            self._last_speech_at is not None
            and time.monotonic() - self._last_speech_at
            >= View.get_speech_silence_seconds()
        ):
            audio = np.concatenate(self._audio_buffer, axis=0)
            self._audio_buffer = []
            self._pre_roll.clear()
            self._last_speech_at = None
            self.state = SpeechState.LISTENING_FOR_CHAT
            transcript = await self._transcribe(audio)
            await self._execute(transcript)

    async def _handle_wake_chunk(self, text: str) -> None:
        wake_phrase: str = View.get_wake_phrase()
        if not wake_phrase or wake_phrase not in text:
            return

        View.show_status("Wake phrase heard -- listening for your request...")
        self.buffer = []
        self.state = SpeechState.RECORDING_COMMAND

        # A phrase and real content can land in the same 2-second chunk
        # (e.g. "...agent manager update the report"). Strip the wake
        # phrase out and treat whatever's left as the start of the command,
        # rather than discarding it.
        remainder: str = text.replace(wake_phrase, "", 1).strip()
        if remainder:
            await self._handle_command_chunk(remainder)

    async def _handle_command_chunk(self, text: str) -> None:
        cancel_phrase: str = View.get_cancel_phrase()
        execute_phrase: str = View.get_execute_phrase()

        if cancel_phrase and cancel_phrase in text:
            self.buffer = []
            View.show_status("Cancelled -- listening for wake phrase...")
            self.state = SpeechState.LISTENING_FOR_WAKE
            return

        if execute_phrase and execute_phrase in text:
            # Keep any real content that preceded the execute phrase in
            # this same chunk; drop the phrase itself. This causes the LLM to 
            #process the user's speech, and we wait for the next wake-word to happen
            leading: str = text.split(execute_phrase, 1)[0].strip()
            if leading:
                self.buffer.append(leading)
            await self._execute()
            return

        self.buffer.append(text)

    async def _execute(self, transcript: str | None = None) -> None:
        """Submit captured text, speak the reply, and resume listening."""
        self.state = SpeechState.PROCESSING
        final_text = (
            transcript.strip()
            if transcript is not None
            else " ".join(part for part in self.buffer if part).strip()
        )
        self.buffer = []

        if not final_text:
            View.show_status("No speech recognized -- listening for speech...")
            self.state = (
                SpeechState.LISTENING_FOR_CHAT
                if View.get_speech_auto()
                else SpeechState.LISTENING_FOR_WAKE
            )
            return

        View.set_prompt(final_text)
        View.show_user_prompt(final_text)
        View.show_status("Processing voice request...")

        try:
            reply: str = await View.submit_prompt_and_await_reply(final_text)
        except Exception as ex:
            reply = f"ERROR: voice request failed: {ex}"
            View.show_status(reply)

        if View.get_speech_output() and reply:
            self.state = SpeechState.SPEAKING
            try:
                await View.speak(reply)
                await asyncio.sleep(SpeechController.COOLDOWN_SECONDS)
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                View.show_status(f"Speech output failed: {exc}")

        if View.get_speech_input():
            self.state = (
                SpeechState.LISTENING_FOR_CHAT
                if View.get_speech_auto()
                else SpeechState.LISTENING_FOR_WAKE
            )
            View.show_status(
                "Listening for speech..."
                if View.get_speech_auto()
                else "Listening for wake phrase..."
            )
        else:
            self.state = SpeechState.IDLE
