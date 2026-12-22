from tkinter import ttk
import tkinter as tk
import math
from functools import partial

from logic.appSettings import (
    AppSettings,
    MAX_SPEECH_SILENCE_SECONDS,
    MAX_FONT_SIZE,
    MIN_SPEECH_SILENCE_SECONDS,
    MIN_FONT_SIZE,
)
from logic.view import View


class ParmsPage(ttk.Frame):

    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(parent)

        # Larger font for the page header.
        self.label = ttk.Label(
            self, text="Parameters:", font="TkHeadingFont"
        )
        self.label.pack(pady=10)

        # Logging options, grouped together under a "Logging" label frame.
        self.logging_frame = ttk.LabelFrame(self, text="Logging")
        self.logging_frame.pack(pady=10, fill="x", padx=10)

        self.log_agents_var = tk.BooleanVar(value=False)
        self.log_logic_var = tk.BooleanVar(value=False)

        self.log_agents_check = ttk.Checkbutton(
            self.logging_frame,
            text="Log Agents",
            variable=self.log_agents_var,
        )
        self.log_agents_check.pack(pady=5, anchor="w", padx=10)

        self.log_logic_check = ttk.Checkbutton(
            self.logging_frame,
            text="Log Logic",
            variable=self.log_logic_var,
        )
        self.log_logic_check.pack(pady=5, anchor="w", padx=10)

        self.display_frame = ttk.LabelFrame(self, text="Display")
        self.display_frame.pack(pady=10, fill="x", padx=10)

        self.font_size_var = tk.StringVar(
            value=str(AppSettings.get_font_size())
        )
        self.font_size_label = ttk.Label(
            self.display_frame,
            text=f"Font size ({MIN_FONT_SIZE}-{MAX_FONT_SIZE}):",
        )
        self.font_size_label.pack(side="left", padx=(10, 5), pady=5)
        self.font_size_spinbox = ttk.Spinbox(
            self.display_frame,
            from_=MIN_FONT_SIZE,
            to=MAX_FONT_SIZE,
            textvariable=self.font_size_var,
            width=5,
        )
        self.font_size_spinbox.pack(side="left", padx=(0, 10), pady=5)
        self.font_size_note = ttk.Label(
            self.display_frame,
            text="Applies after restarting the app.",
        )
        self.font_size_note.pack(side="left", padx=(0, 10), pady=5)

        self.llm_frame = ttk.LabelFrame(self, text="Language model")
        self.llm_frame.pack(pady=10, fill="x", padx=10)

        self.llm_provider_var = tk.StringVar(
            value=AppSettings.get_llm_provider()
        )
        self.llm_model_var = tk.StringVar(value=AppSettings.get_llm_model())

        self.llm_provider_label = ttk.Label(self.llm_frame, text="Provider:")
        self.llm_provider_label.pack(side="left", padx=(10, 5), pady=5)
        self.llm_provider_entry = ttk.Entry(
            self.llm_frame,
            textvariable=self.llm_provider_var,
            width=20,
        )
        self.llm_provider_entry.pack(side="left", padx=(0, 15), pady=5)

        self.llm_model_label = ttk.Label(self.llm_frame, text="Model:")
        self.llm_model_label.pack(side="left", padx=(0, 5), pady=5)
        self.llm_model_entry = ttk.Entry(
            self.llm_frame,
            textvariable=self.llm_model_var,
            width=32,
        )
        self.llm_model_entry.pack(side="left", padx=(0, 10), pady=5)

        self.speech_frame = ttk.LabelFrame(self, text="Speech")
        self.speech_frame.pack(pady=10, fill="x", padx=10)

        self.speech_input_var = tk.BooleanVar(value=False)
        self.speech_output_var = tk.BooleanVar(value=False)
        self.speech_auto_var = tk.BooleanVar(
            value=AppSettings.get_speech_auto()
        )
        self.speech_silence_seconds_var = tk.StringVar(
            value=str(AppSettings.get_speech_silence_seconds())
        )
        self.speak_collaboration_var = tk.BooleanVar(
            value=AppSettings.get_speak_collaboration()
        )
        self.wake_phrase_var = tk.StringVar(value="agent manager") #signals next speech is a prompt to agent
        self.execute_phrase_var = tk.StringVar(value="go ahead") #signals end of user input; ok to send to agent
        self.cancel_phrase_var = tk.StringVar(value="ignore input") #ignore prev. input; listen for wake phrase

        self.speech_input_frame = ttk.LabelFrame(
            self.speech_frame,
            text="Speech Input (Chat mode only)",
        )
        self.speech_input_frame.pack(
            pady=(5, 3), anchor="w", padx=10, fill="x"
        )
        self.speech_input_check = ttk.Checkbutton(
            self.speech_input_frame,
            text="Enable speech input after the first text prompt is submitted",
            variable=self.speech_input_var,
            command=self.on_speech_input_toggle,
        )
        self.speech_input_check.pack(pady=5, anchor="w", padx=10)

        self.speech_auto_check = ttk.Checkbutton(
            self.speech_input_frame,
            text="Auto-submit after silence",
            variable=self.speech_auto_var,
            command=self.refresh_speech_controls,
        )
        self.speech_auto_check.pack(pady=5, anchor="w", padx=10)

        self.speech_silence_frame = ttk.Frame(self.speech_input_frame)
        self.speech_silence_frame.pack(pady=3, anchor="w", padx=10, fill="x")
        self.speech_silence_label = ttk.Label(
            self.speech_silence_frame,
            text=(
                f"Silence delay ({MIN_SPEECH_SILENCE_SECONDS:g}-"
                f"{MAX_SPEECH_SILENCE_SECONDS:g} sec):"
            ),
        )
        self.speech_silence_label.pack(side="left")
        self.speech_silence_spinbox = ttk.Spinbox(
            self.speech_silence_frame,
            from_=MIN_SPEECH_SILENCE_SECONDS,
            to=MAX_SPEECH_SILENCE_SECONDS,
            increment=0.5,
            textvariable=self.speech_silence_seconds_var,
            width=6,
        )
        self.speech_silence_spinbox.pack(side="left", padx=(5, 0))

        self.phrase_frame = ttk.LabelFrame(
            self.speech_input_frame,
            text="Phrase controls (Chat mode only)",
        )
        self.phrase_frame.pack(pady=5, anchor="w", padx=10, fill="x")

        self.wake_phrase_frame = ttk.Frame(self.phrase_frame)
        self.wake_phrase_frame.pack(pady=5, anchor="w", padx=10, fill="x")
        self.wake_phrase_label = ttk.Label(
            self.wake_phrase_frame,
            text="Wake phrase:",
        )
        self.wake_phrase_label.pack(side="left")
        self.wake_phrase_entry = ttk.Entry(
            self.wake_phrase_frame, textvariable=self.wake_phrase_var, width=30
        )
        self.wake_phrase_entry.pack(side="left", padx=(5, 0))

        self.execute_phrase_frame = ttk.Frame(self.phrase_frame)
        self.execute_phrase_frame.pack(pady=5, anchor="w", padx=10, fill="x")
        self.execute_phrase_label = ttk.Label(
            self.execute_phrase_frame,
            text="Execute phrase:",
        )
        self.execute_phrase_label.pack(side="left")
        self.execute_phrase_entry = ttk.Entry(
            self.execute_phrase_frame,
            textvariable=self.execute_phrase_var,
            width=30,
        )
        self.execute_phrase_entry.pack(side="left", padx=(5, 0))

        self.cancel_phrase_frame = ttk.Frame(self.phrase_frame)
        self.cancel_phrase_frame.pack(pady=5, anchor="w", padx=10, fill="x")
        self.cancel_phrase_label = ttk.Label(
            self.cancel_phrase_frame,
            text="Cancel phrase:",
        )
        self.cancel_phrase_label.pack(side="left")
        self.cancel_phrase_entry = ttk.Entry(
            self.cancel_phrase_frame,
            textvariable=self.cancel_phrase_var,
            width=30,
        )
        self.cancel_phrase_entry.pack(side="left", padx=(5, 0))

        self.speech_output_frame = ttk.LabelFrame(
            self.speech_frame,
            text="Speech Output",
        )
        self.speech_output_frame.pack(
            pady=(3, 5), anchor="w", padx=10, fill="x"
        )
        self.speech_output_check = ttk.Checkbutton(
            self.speech_output_frame,
            text="Speak Chat responses (Chat mode only)",
            variable=self.speech_output_var,
            command=self.on_speech_output_toggle,
        )
        self.speech_output_check.pack(pady=5, anchor="w", padx=10)
        self.speak_collaboration_check = ttk.Checkbutton(
            self.speech_output_frame,
            text="Speak collaboration contributions (requires Speech Output)",
            variable=self.speak_collaboration_var,
            command=self.on_speak_collaboration_toggle,
        )
        self.speak_collaboration_check.pack(pady=5, anchor="w", padx=10)

        setattr(View, "log_agents", staticmethod(partial(self.log_agents_var.get)))
        setattr(View, "log_logic", staticmethod(partial(self.log_logic_var.get)))

        # Speech View callbacks, mirroring log_agents/log_logic above.
        # Phrases are returned already stripped/lower-cased since Whisper's
        # output is lower-cased, and matching should be case-insensitive by
        # construction rather than by accident on the consuming side.
        View.get_speech_input = staticmethod(self.speech_input_var.get)
        View.get_speech_output = staticmethod(self.speech_output_var.get)
        View.get_speech_auto = staticmethod(self.speech_auto_var.get)
        View.get_speech_silence_seconds = staticmethod(
            self._get_live_speech_silence_seconds
        )
        View.get_speak_collaboration = staticmethod(
            self.speak_collaboration_var.get
        )
        View.get_wake_phrase = staticmethod(
            lambda: self.wake_phrase_var.get().strip().lower()
        )
        View.get_execute_phrase = staticmethod(
            lambda: self.execute_phrase_var.get().strip().lower()
        )
        View.get_cancel_phrase = staticmethod(
            lambda: self.cancel_phrase_var.get().strip().lower()
        )
        View.refresh_speech_controls = self.refresh_speech_controls
        self.refresh_speech_controls()

    def _get_live_speech_silence_seconds(self) -> float:
        try:
            value = float(self.speech_silence_seconds_var.get())
        except (TypeError, ValueError):
            return AppSettings.get_speech_silence_seconds()
        if (
            math.isfinite(value)
            and MIN_SPEECH_SILENCE_SECONDS <= value <= MAX_SPEECH_SILENCE_SECONDS
        ):
            return value
        return AppSettings.get_speech_silence_seconds()

    def on_leave(self) -> None:
        """Persist settings when the Parameters tab is left."""
        warnings: list[str] = []
        try:
            font_size = int(self.font_size_var.get())
            if not MIN_FONT_SIZE <= font_size <= MAX_FONT_SIZE:
                raise ValueError(
                    f"must be from {MIN_FONT_SIZE} to {MAX_FONT_SIZE}"
                )
        except ValueError as exc:
            font_size = AppSettings.get_font_size()
            warnings.append(f"font size ({exc})")

        try:
            silence_seconds = float(self.speech_silence_seconds_var.get())
            if (
                not math.isfinite(silence_seconds)
                or not MIN_SPEECH_SILENCE_SECONDS
                <= silence_seconds
                <= MAX_SPEECH_SILENCE_SECONDS
            ):
                raise ValueError(
                    f"must be from {MIN_SPEECH_SILENCE_SECONDS:g} to "
                    f"{MAX_SPEECH_SILENCE_SECONDS:g}"
                )
        except ValueError as exc:
            silence_seconds = AppSettings.get_speech_silence_seconds()
            warnings.append(f"silence delay ({exc})")

        try:
            AppSettings.save_settings(
                font_size=font_size,
                llm_provider=self.llm_provider_var.get(),
                llm_model=self.llm_model_var.get(),
                speech_auto=self.speech_auto_var.get(),
                speech_silence_seconds=silence_seconds,
                speak_collaboration=self.speak_collaboration_var.get(),
            )
        except (OSError, ValueError) as exc:
            View.show_status(f"Could not save settings: {exc}")
        else:
            if warnings:
                View.show_status(
                    "Saved valid settings; kept previous values for invalid "
                    + ", ".join(warnings)
                    + "."
                )
            else:
                View.show_status(
                    "Settings saved. Font size applies after restarting the app."
                )

    def refresh_speech_controls(self) -> None:
        auto = self.speech_auto_var.get()
        self.speech_silence_spinbox.configure(
            state="normal" if auto else "disabled"
        )
        phrase_state = "disabled" if auto else "normal"
        for widget in (
            self.wake_phrase_entry,
            self.execute_phrase_entry,
            self.cancel_phrase_entry,
        ):
            widget.configure(state=phrase_state)
        self.speak_collaboration_check.configure(
            state=(
                "normal"
                if self.speech_output_var.get()
                else "disabled"
            )
        )

    def on_speech_input_toggle(self) -> None:
        """
        Triggered when the user toggles the "Speech Input" checkbox.
        Checked: start the background SpeechController task; it captures audio
        only when Chat is ready for speech input.
        Unchecked: stop it -- no mic activity should occur while this is off.
        Both hooks just create/cancel a lightweight asyncio.Task, so this can
        be called directly (no tk_to_async needed); any actual long-running
        work (model loading, recording) happens later, inside that task.
        """
        if self.speech_input_var.get():
            View.start_speech_listening()
        else:
            View.stop_speech_listening()

    def on_speech_output_toggle(self) -> None:
        """Stop current playback immediately when speech output is disabled."""
        if not self.speech_output_var.get():
            View.stop_speaking()
        self.refresh_speech_controls()

    def on_speak_collaboration_toggle(self) -> None:
        """Stop current playback when collaboration speech is disabled."""
        if not self.speak_collaboration_var.get():
            View.stop_speaking()
