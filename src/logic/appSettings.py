"""Application settings stored in the project folder."""

import json
import math
from pathlib import Path
from typing import ClassVar

DEFAULT_FONT_SIZE = 12
MIN_FONT_SIZE = 6
MAX_FONT_SIZE = 48
DEFAULT_LLM_PROVIDER = "google"
DEFAULT_LLM_MODEL = "gemini-4-hydrogen"
DEFAULT_SPEECH_AUTO = False
DEFAULT_SPEECH_SILENCE_SECONDS = 5.0
MIN_SPEECH_SILENCE_SECONDS = 1.0
MAX_SPEECH_SILENCE_SECONDS = 30.0
DEFAULT_SPEAK_COLLABORATION = False
SETTINGS_FILE = Path(__file__).resolve().parents[1] / "app_settings.json"

DEFAULT_SETTINGS: dict[str, object] = {
    "font_size": DEFAULT_FONT_SIZE,
    "llm_provider": DEFAULT_LLM_PROVIDER,
    "llm_model": DEFAULT_LLM_MODEL,
    "speech_auto": DEFAULT_SPEECH_AUTO,
    "speech_silence_seconds": DEFAULT_SPEECH_SILENCE_SECONDS,
    "speak_collaboration": DEFAULT_SPEAK_COLLABORATION,
}


class AppSettings:
    """Loads and saves the application's settings as a shared in-memory cache."""

    settings: ClassVar[dict[str, object]] = DEFAULT_SETTINGS.copy()
    settings_file: ClassVar[Path] = SETTINGS_FILE

    @classmethod
    def load_settings(cls, settings_file: Path = SETTINGS_FILE) -> str | None:
        """Load settings once at startup, filling missing values from defaults."""
        loaded = DEFAULT_SETTINGS.copy()
        warning: str | None = None

        if settings_file.exists():
            read_failed = False
            file_settings: object = None
            try:
                file_settings = json.loads(
                    settings_file.read_text(encoding="utf-8")
                )
            except (OSError, UnicodeError, json.JSONDecodeError) as exc:
                read_failed = True
                warning = (
                    f"Could not read settings file '{settings_file}': {exc}. "
                    "Using default settings for this run."
                )

            if not read_failed:
                if not isinstance(file_settings, dict):
                    warning = (
                        f"Settings file '{settings_file}' must contain a JSON "
                        "object. Using default settings for this run."
                    )
                else:
                    loaded.update(file_settings)
                    warnings: list[str] = []
                    font_size = loaded.get("font_size")
                    if (
                        type(font_size) is not int
                        or not MIN_FONT_SIZE <= font_size <= MAX_FONT_SIZE
                    ):
                        loaded["font_size"] = DEFAULT_FONT_SIZE
                        warnings.append(
                            f"'font_size' in '{settings_file}' must be an "
                            f"integer from {MIN_FONT_SIZE} to {MAX_FONT_SIZE}."
                        )

                    for key, default in (
                        ("llm_provider", DEFAULT_LLM_PROVIDER),
                        ("llm_model", DEFAULT_LLM_MODEL),
                    ):
                        value = loaded.get(key)
                        if not isinstance(value, str) or not value.strip():
                            loaded[key] = default
                            warnings.append(
                                f"'{key}' in '{settings_file}' must be a "
                                "non-empty string."
                            )
                        else:
                            loaded[key] = value.strip()

                    for key in ("speech_auto", "speak_collaboration"):
                        if type(loaded.get(key)) is not bool:
                            loaded[key] = DEFAULT_SETTINGS[key]
                            warnings.append(
                                f"'{key}' in '{settings_file}' must be a boolean."
                            )

                    silence_seconds = loaded.get("speech_silence_seconds")
                    if (
                        type(silence_seconds) not in (int, float)
                        or not math.isfinite(silence_seconds)
                        or not MIN_SPEECH_SILENCE_SECONDS
                        <= silence_seconds
                        <= MAX_SPEECH_SILENCE_SECONDS
                    ):
                        loaded["speech_silence_seconds"] = (
                            DEFAULT_SPEECH_SILENCE_SECONDS
                        )
                        warnings.append(
                            f"'speech_silence_seconds' in '{settings_file}' "
                            f"must be a number from {MIN_SPEECH_SILENCE_SECONDS:g} "
                            f"to {MAX_SPEECH_SILENCE_SECONDS:g}."
                        )

                    if warnings:
                        warning = (
                            "Invalid application settings: "
                            + " ".join(warnings)
                            + " Using defaults for invalid values."
                        )
        else:
            try:
                settings_file.write_text(
                    json.dumps(DEFAULT_SETTINGS, indent=2) + "\n",
                    encoding="utf-8",
                )
            except OSError as exc:
                warning = (
                    f"Could not create settings file '{settings_file}': {exc}. "
                    "Using default settings for this run."
                )

        cls.settings = loaded
        cls.settings_file = settings_file
        return warning

    @classmethod
    def get_font_size(cls) -> int:
        value = cls.settings.get("font_size", DEFAULT_FONT_SIZE)
        return value if type(value) is int else DEFAULT_FONT_SIZE

    @classmethod
    def get_llm_provider(cls) -> str:
        value = cls.settings.get("llm_provider", DEFAULT_LLM_PROVIDER)
        return value if isinstance(value, str) else DEFAULT_LLM_PROVIDER

    @classmethod
    def get_llm_model(cls) -> str:
        value = cls.settings.get("llm_model", DEFAULT_LLM_MODEL)
        return value if isinstance(value, str) else DEFAULT_LLM_MODEL

    @classmethod
    def get_speech_auto(cls) -> bool:
        value = cls.settings.get("speech_auto", DEFAULT_SPEECH_AUTO)
        return value if type(value) is bool else DEFAULT_SPEECH_AUTO

    @classmethod
    def get_speech_silence_seconds(cls) -> float:
        value = cls.settings.get(
            "speech_silence_seconds",
            DEFAULT_SPEECH_SILENCE_SECONDS,
        )
        if (
            type(value) in (int, float)
            and math.isfinite(value)
            and MIN_SPEECH_SILENCE_SECONDS <= value <= MAX_SPEECH_SILENCE_SECONDS
        ):
            return float(value)
        return DEFAULT_SPEECH_SILENCE_SECONDS

    @classmethod
    def get_speak_collaboration(cls) -> bool:
        value = cls.settings.get(
            "speak_collaboration",
            DEFAULT_SPEAK_COLLABORATION,
        )
        return value if type(value) is bool else DEFAULT_SPEAK_COLLABORATION

    @classmethod
    def save_settings(
        cls,
        *,
        font_size: int,
        llm_provider: str,
        llm_model: str,
        speech_auto: bool | None = None,
        speech_silence_seconds: float | None = None,
        speak_collaboration: bool | None = None,
    ) -> None:
        """Persist editable settings and refresh the cache after the write."""
        llm_provider = llm_provider.strip()
        llm_model = llm_model.strip()
        if (
            type(font_size) is not int
            or not MIN_FONT_SIZE <= font_size <= MAX_FONT_SIZE
        ):
            raise ValueError(
                f"Font size must be an integer from {MIN_FONT_SIZE} to "
                f"{MAX_FONT_SIZE}."
            )
        if not llm_provider or not llm_model:
            raise ValueError("LLM provider and model must both be non-empty.")

        updated = cls.settings.copy()
        updated["font_size"] = font_size
        updated["llm_provider"] = llm_provider
        updated["llm_model"] = llm_model
        if speech_auto is not None:
            if type(speech_auto) is not bool:
                raise ValueError("Automatic speech submission must be a boolean.")
            updated["speech_auto"] = speech_auto
        if speech_silence_seconds is not None:
            if (
                type(speech_silence_seconds) not in (int, float)
                or not math.isfinite(speech_silence_seconds)
                or not MIN_SPEECH_SILENCE_SECONDS
                <= speech_silence_seconds
                <= MAX_SPEECH_SILENCE_SECONDS
            ):
                raise ValueError(
                    "Speech silence delay must be a number from "
                    f"{MIN_SPEECH_SILENCE_SECONDS:g} to "
                    f"{MAX_SPEECH_SILENCE_SECONDS:g} seconds."
                )
            updated["speech_silence_seconds"] = float(speech_silence_seconds)
        if speak_collaboration is not None:
            if type(speak_collaboration) is not bool:
                raise ValueError("Speak collaboration must be a boolean.")
            updated["speak_collaboration"] = speak_collaboration

        try:
            cls.settings_file.write_text(
                json.dumps(updated, indent=2) + "\n",
                encoding="utf-8",
            )
        except OSError as exc:
            raise OSError(
                f"Could not write settings file '{cls.settings_file}': {exc}"
            ) from exc

        cls.settings = updated

    @classmethod
    def save_llm_settings(cls, provider: str, model: str) -> None:
        """Compatibility wrapper for callers saving only LLM settings."""
        cls.save_settings(
            font_size=cls.get_font_size(),
            llm_provider=provider,
            llm_model=model,
        )

    @classmethod
    def load_font_size(
        cls,
        settings_file: Path = SETTINGS_FILE,
    ) -> tuple[int, str | None]:
        """Compatibility wrapper for callers that only need the font size."""
        warning = cls.load_settings(settings_file)
        return cls.get_font_size(), warning


def load_font_size(
    settings_file: Path = SETTINGS_FILE,
) -> tuple[int, str | None]:
    """Compatibility function for existing settings consumers."""
    return AppSettings.load_font_size(settings_file)
