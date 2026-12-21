#promptPage.py

import asyncio
import tkinter as tk
from tkinter import ttk
import typing
from functools import partial

from logic.view import View
from logic.prompts import Prompts
from logic.application import (
    ApplicationController,
    ApplicationPhase,
    ApplicationType,
)
from gui.bridge import tk_to_async


class PromptPage(ttk.Frame):
    """
    Main input page for selecting an application type, configuring its agents,
    and interacting with the active execution mode.
    """

    def __init__(
        self,
        parent: object,
        controller: ApplicationController,
    ) -> None:
        """
        Initialize the PromptPage UI.
        Args:
            parent: The parent widget.
            app: The app instance to interact with for handling prompts and running agents.
        """
        super().__init__(parent)
        self.controller = controller

        # True while Planning is waiting for manual plan approval.
        self.plan_pending: bool = False
        self.pending_user_response: typing.Callable[[str], None] | None = None
        self.awaiting_chat_text_prompt: bool = False

        self.grid_rowconfigure(0, weight=0)  # Application and Chat setup row, fixed
        self.grid_rowconfigure(1, weight=1)  # Input row, expands (1/4)
        self.grid_rowconfigure(2, weight=0)  # Button row, fixed
        self.grid_rowconfigure(3, weight=3)  # Output row, expands (3/4)
        self.grid_columnconfigure(0, weight=1)

        # Prompt input area (1/4 height)
        label_frame = ttk.Frame(self)
        label_frame.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 0))
        label_frame.grid_columnconfigure(0, weight=1)

        self.label: ttk.Label = ttk.Label(label_frame, text="Enter your prompt:")
        self.label.grid(row=0, column=0, sticky="w")

        # Application type selects the shared startup profile and its executor.
        application_type_label = ttk.Label(label_frame, text="Application type:")
        application_type_label.grid(row=0, column=1, sticky="e", padx=(10, 4))

        self.application_type_var: tk.StringVar = tk.StringVar(
            value=controller.application_type.value
        )
        self.application_type_combo: ttk.Combobox = ttk.Combobox(
            label_frame,
            textvariable=self.application_type_var,
            values=[item.value for item in ApplicationType],
            state="readonly",
            width=14,
        )
        self.application_type_combo.grid(row=0, column=2, sticky="e")
        self.application_type_combo.bind(
            "<<ComboboxSelected>>", self.on_application_type_changed
        )

        chat_setup_label = ttk.Label(label_frame, text="Chat setup:")
        chat_setup_label.grid(row=0, column=3, sticky="e", padx=(10, 4))

        self.chat_setup_var: tk.StringVar = tk.StringVar(
            value=Prompts.DEFAULT_CHAT_SETUP
        )
        self.chat_setup_combo: ttk.Combobox = ttk.Combobox(
            label_frame,
            textvariable=self.chat_setup_var,
            values=(),
            state="readonly",
            width=20,
        )
        self.chat_setup_combo.grid(row=0, column=4, sticky="e")
        self._chat_setup_options_loaded = False

        # Auto-accept checkbox: when checked, a freshly built plan is never
        # shown for manual review -- it runs immediately, as if the user had
        # clicked "run plan" themselves.
        self.auto_accept_var: tk.BooleanVar = tk.BooleanVar(value=False)
        self.auto_accept_check: ttk.Checkbutton = ttk.Checkbutton(
            label_frame,
            text="auto accept plan",
            variable=self.auto_accept_var,
            command=self.on_auto_accept_toggle,
        )
        self.auto_accept_check.grid(row=0, column=5, sticky="e", padx=(10, 0))

        prompt_input_frame = ttk.Frame(self)
        prompt_input_frame.grid(
            row=1, column=0, sticky="nsew", padx=10, pady=(0, 0)
        )
        prompt_input_frame.grid_rowconfigure(0, weight=1)
        prompt_input_frame.grid_columnconfigure(0, weight=1)
        self.prompt_input: tk.Text = tk.Text(
            prompt_input_frame, wrap="word"
        )
        self.prompt_input.grid(row=0, column=0, sticky="nsew")
        self.prompt_input.bind(
            "<FocusIn>", lambda e: self.prompt_input.mark_set("insert", "1.0")
        )
        prompt_input_scroll = ttk.Scrollbar(
            prompt_input_frame, orient="vertical", command=self.prompt_input.yview
        )
        prompt_input_scroll.grid(row=0, column=1, sticky="ns")
        self.prompt_input.config(yscrollcommand=prompt_input_scroll.set)

        # Button area (fixed size, not expanding)
        button_frame = ttk.Frame(self)
        button_frame.grid(row=2, column=0, sticky="ew", padx=10, pady=(0, 10))
        button_frame.grid_columnconfigure(0, weight=0)
        button_frame.grid_columnconfigure(1, weight=0)
        button_frame.grid_columnconfigure(2, weight=0)
        button_frame.grid_columnconfigure(3, weight=0)
        button_frame.grid_columnconfigure(4, weight=1)

        self.submit_btn: ttk.Button = ttk.Button(
            button_frame, text="submit prompt", command=self.on_submit, width=14
        )
        self.submit_btn.grid(row=0, column=0, padx=5)

        self.run_btn: ttk.Button = ttk.Button(
            button_frame, text="run plan", command=self.on_run, width=12
        )
        self.run_btn.grid(row=0, column=1, padx=5)
        # Nothing to run until a plan has been created.
        self.run_btn.config(state="disabled")

        self.stop_btn = ttk.Button(
            button_frame,
            text="end run",
            command=self.on_stop_run,
            width=18,
        )
        self.stop_btn.grid(row=0, column=2, padx=5)
        self.stop_btn.config(state="disabled")

        self.end_speech_btn = ttk.Button(
            button_frame,
            text="end speech",
            command=self.on_end_speech,
            width=14,
        )
        self.end_speech_btn.grid(row=0, column=3, padx=5)
        self.end_speech_btn.config(state="disabled")

        self.test_btn: ttk.Button = ttk.Button(
            button_frame, text="Test", command=self.on_test, width=12
        )
        self.test_btn.grid(row=0, column=4, padx=5, sticky="e")

        # Output area (3/4 height)
        self.grid_rowconfigure(3, weight=3)
        agent_output_frame = ttk.Frame(self)
        agent_output_frame.grid(
            row=3, column=0, sticky="nsew", padx=10, pady=(0, 10)
        )
        agent_output_frame.grid_rowconfigure(0, weight=1)
        agent_output_frame.grid_columnconfigure(0, weight=1)
        self.agent_output: tk.Text = tk.Text(
            agent_output_frame,
            state="disabled",
            takefocus=True,
            wrap="word",
        )
        self.agent_output.bind("<Control-c>", self.copy_agent_output)
        self.agent_output.grid(row=0, column=0, sticky="nsew")
        agent_output_scroll = ttk.Scrollbar(
            agent_output_frame, orient="vertical", command=self.agent_output.yview
        )
        agent_output_scroll.grid(row=0, column=1, sticky="ns")
        self.agent_output.config(yscrollcommand=agent_output_scroll.set)

        # set up the View callbacks for this page:
        View.get_prompt = lambda: self.prompt_input.get("1.0", "end").strip()
        View.set_prompt = lambda text: self.show_prompt(text)
        View.get_application_type = lambda: self.application_type_var.get()
        View.set_application_type = self.set_application_type
        View.get_chat_setup = lambda: self.chat_setup_var.get()
        View.get_auto_accept_plan = lambda: self.auto_accept_var.get()
        View.show_plan = lambda output: self.show_plan(output)
        View.show_agent_output = lambda output: self.show_agent_output(output)
        View.show_chat_response = lambda output: self.show_chat_response(output)
        View.show_user_prompt = self.show_user_prompt
        View.show_chat_handoff = self.show_chat_handoff
        View.show_transcript_entry = self.show_transcript_entry
        View.show_collaboration_capstone = self.show_collaboration_capstone
        setattr(View, "show_running", staticmethod(partial(self.show_running)))
        View.speech_state_changed = staticmethod(self.refresh_mode_controls)
        View.mode_state_changed = self.refresh_mode_controls
        View.clear_prompt_actions = lambda: self.clear_prompt_actions()
        View.show_user_question = self.show_user_question
        View.clear_user_question = staticmethod(self.clear_user_question)
        self.update_mode_controls()

    def refresh_mode_controls(self) -> None:
        self.update_stop_button_state()
        self.update_mode_controls()
        View.refresh_speech_controls()
        if (
            self.controller.phase is ApplicationPhase.CHAT
            and not View.agents_are_running
        ):
            self.submit_btn.config(state="normal")

    def on_application_type_changed(self, _event: object = None) -> None:
        self.controller.select_application_type(self.application_type_var.get())
        self.update_mode_controls()

    def set_application_type(self, value: str) -> None:
        self.application_type_var.set(value)
        self.update_mode_controls()

    def update_mode_controls(self) -> None:
        is_planning = (
            self.controller.application_type is ApplicationType.PLANNING
        )
        is_chat = self.controller.application_type is ApplicationType.CHAT
        session_active = (
            self.controller.phase
            in {
                ApplicationPhase.STARTING,
                ApplicationPhase.PLAN_REVIEW,
                ApplicationPhase.RUNNING,
                ApplicationPhase.CHAT,
                ApplicationPhase.STOPPING,
            }
        )
        profile_state = "disabled" if session_active else "readonly"
        self.application_type_combo.configure(state=profile_state)
        if is_chat and not self._chat_setup_options_loaded:
            self.chat_setup_combo.configure(
                values=Prompts.get_chat_setup_options()
            )
            self._chat_setup_options_loaded = True
        self.chat_setup_combo.configure(
            state="readonly" if is_chat and not session_active else "disabled"
        )
        self.auto_accept_check.configure(
            state="normal" if is_planning and not session_active else "disabled"
        )
        if not is_planning:
            self.run_btn.configure(text="run plan", state="disabled")
        elif self.plan_pending and not self.auto_accept_var.get():
            self.run_btn.configure(state="normal")
        else:
            self.run_btn.configure(state="disabled")

    def on_run(self) -> None:
        """
        Triggered when the user clicks the run button.
        Approves and executes the pending plan.
        """
        if View.agents_are_running:
            View.show_status("Agents are already running: stop or wait for them to finish.")
            return
        self.show_running()
        _ = tk_to_async(View.run_agents)

    def on_stop_run(self) -> None:
        has_session = (
            View.agents_are_running
            or self.controller.phase
            in {
                ApplicationPhase.STARTING,
                ApplicationPhase.PLAN_REVIEW,
                ApplicationPhase.RUNNING,
                ApplicationPhase.CHAT,
                ApplicationPhase.STOPPING,
            }
            or self.plan_pending
        )
        if not has_session:
            View.show_status("No agents are running -- ready for new prompt.")
            return

        ok = View.askokcancel(
            "Confirm Stop",
            "This will stop the current run or conversation and clear its data.",
        )
        if not ok:
            return
        View.stop_speaking()
        View.stop_run("stopped by user.")
        self.pending_user_response = None
        self.clear_prompt_actions()

    def on_end_speech(self) -> None:
        if not View.is_speaking():
            return
        View.stop_speaking()
        View.show_status("Speech stopped.")

    def on_auto_accept_toggle(self) -> None:
        """
        Triggered when the user toggles the "auto accept plan" checkbox.
        Checked: a freshly built plan runs immediately, so there's nothing
        to manually accept -- disable "run plan".
        Unchecked: restore "run plan" to whatever state actually reflects
        whether a plan is currently pending review.
        """
        self.update_mode_controls()

    def clear_prompt_actions(self) -> None:
        """
        Make GUI as if the prompt was not processed,
        but leave prompt input intact.
        """
        self.update_agent_output("", replace=True)
        self.submit_btn.config(state="normal")
        self.run_btn.config(state="disabled")
        self.stop_btn.config(state="disabled")
        self.plan_pending = False
        self.awaiting_chat_text_prompt = False
        self.label.config(text="Enter your prompt:")
        self.update_stop_button_state()
        self.update_mode_controls()

    def update_agent_output(
        self, text: str, *, replace: bool = False, scroll: bool = False
    ) -> None:
        self.agent_output.configure(state="normal")
        try:
            if replace:
                self.agent_output.delete("1.0", "end")
            self.agent_output.insert("end", text)
            if scroll:
                self.agent_output.see("end")
        finally:
            self.agent_output.configure(state="disabled")

    def copy_agent_output(self, _event: object) -> str:
        selection = self.agent_output.tag_ranges("sel")
        if selection:
            text = self.agent_output.get(selection[0], selection[1])
            self.agent_output.clipboard_clear()
            self.agent_output.clipboard_append(text)
        return "break"

    def show_prompt(self, text:str):
        self.prompt_input.delete("1.0", "end")
        self.prompt_input.insert("end", text)

    def show_plan(self, text: str) -> None:
        self.update_agent_output(text, replace=True)
        self.submit_btn.config(state="disabled")
        self.plan_pending = True
        # A plan now exists: let the user review it, then click "run plan"
        # -- unless auto-accept is on, in which case the logic layer never
        # calls show_plan at all. This check is just defensive.
        self.run_btn.config(state="disabled" if self.auto_accept_var.get() else "normal")
        self.stop_btn.config(state="disabled")
        self.update_stop_button_state()
        self.update_mode_controls()


    def show_agent_output(self, text: str) -> None:
        """Replace the output area with a startup, execution, or final result."""
        self.update_agent_output(text, replace=True)
        self.submit_btn.config(state="normal")
        self.run_btn.config(state="disabled")
        self.stop_btn.config(state="disabled")
        self.update_stop_button_state()

        self.plan_pending = False
        self.prompt_input.focus_set()
        self.update_mode_controls()

    def show_user_question(
        self,
        agent_name: str,
        question: str,
        on_submit: typing.Callable[[str], None],
    ) -> None:
        """Display an agent question and route the next prompt submission to it."""
        self.pending_user_response = on_submit
        self.update_agent_output(f"\n{agent_name}:\n{question}\n\n", scroll=True)
        self.prompt_input.delete("1.0", "end")
        self.prompt_input.focus_set()
        self.submit_btn.config(state="normal")
        self.run_btn.config(state="disabled")
        self.update_stop_button_state()
        View.show_status("Waiting for user input in the Prompt tab.")

    def clear_user_question(self) -> None:
        """Clear a pending answer target when the waiting tool exits."""
        self.pending_user_response = None
        if View.agents_are_running:
            self.submit_btn.config(state="disabled")

    def update_stop_button_state(self) -> None:
        can_stop = (
            View.agents_are_running
            or self.controller.phase
            in {
                ApplicationPhase.STARTING,
                ApplicationPhase.PLAN_REVIEW,
                ApplicationPhase.RUNNING,
                ApplicationPhase.CHAT,
            }
            or self.plan_pending
        )
        self.stop_btn.config(state="normal" if can_stop else "disabled")
        is_chat_run = (
            self.controller.application_type is ApplicationType.CHAT
            and self.controller.phase
            in {
                ApplicationPhase.STARTING,
                ApplicationPhase.RUNNING,
                ApplicationPhase.CHAT,
            }
        )
        self.stop_btn.config(text="end run" if is_chat_run else "stop run")
        self.end_speech_btn.config(
            state="normal" if View.is_speaking() else "disabled"
        )

    def show_running(self) -> None:
        """
        Put the GUI into the "agents are executing" state. Used both when
        the user clicks "run plan" and when a plan is auto-accepted.
        """
        View.agents_are_running = True
        self.submit_btn.config(state="disabled")
        self.run_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        View.show_status("Running agents...")
        self.plan_pending = False

        self.update_stop_button_state()
        self.update_mode_controls()

    def show_chat_response(self, text: str) -> None:
        """
        Append the active chat agent's reply and prepare for the next turn.
        """
        self.update_agent_output(f"\nAssistant: {text}\n", scroll=True)
        self.submit_btn.config(state="normal")
        self.run_btn.config(state="disabled")
        self.prompt_input.delete("1.0", "end")
        self.prompt_input.focus_set()
        self.awaiting_chat_text_prompt = False
        self.label.config(text="Enter your prompt:")
        self.update_stop_button_state()
        self.update_mode_controls()

    def show_user_prompt(self, text: str) -> None:
        """Append a submitted user prompt to the conversation output."""
        self.update_agent_output(f"\nUser: {text}\n", scroll=True)

    def show_chat_handoff(self) -> None:
        """Append a visible divider when a mode hands the session to chat."""
        self.update_agent_output(
            "\n\n---------- Entering Chat Mode ----------\n\n",
            scroll=True,
        )
        self.awaiting_chat_text_prompt = True
        self.label.config(
            text="Enter the first Chat prompt using text, then click submit prompt:"
        )

    def show_transcript_entry(
        self,
        round_number: int,
        agent_name: str,
        contribution: str,
    ) -> None:
        """Append one named participant contribution to the output area."""
        self.update_agent_output(
            f"\nRound {round_number} — {agent_name}:\n{contribution}\n",
            scroll=True,
        )

    def show_collaboration_capstone(self, agent_name: str, text: str) -> None:
        """Display a Capstone result without adding it to the transcript."""
        self.update_agent_output(
            f"\nCapstone--{agent_name} report:\n{text}\n",
            scroll=True,
        )

    def on_submit(self) -> None:
        """
        Send a startup or conversation prompt to the selected application.
        """
        prompt_text = self.prompt_input.get("1.0", "end").strip()
        if self.pending_user_response is not None:
            on_submit = self.pending_user_response
            self.pending_user_response = None
            self.show_user_prompt(prompt_text or "(no response)")
            self.prompt_input.delete("1.0", "end")
            self.submit_btn.config(state="disabled")
            View.show_status("Answer submitted. Agent is continuing...")
            on_submit(prompt_text)
            return

        if View.agents_are_running:
            View.show_status("Agents are already running: stop or wait for them to finish.")
            return

        if not prompt_text:
            View.show_status("Please enter a prompt.")
            return

        # Disable immediately to prevent double-submission while planning/chat runs.
        self.submit_btn.config(state="disabled")
        self.run_btn.config(state="disabled")
        if self.awaiting_chat_text_prompt:
            self.awaiting_chat_text_prompt = False
            self.label.config(text="Enter your prompt:")

        if (
            self.controller.application_type is ApplicationType.CHAT
            or self.controller.phase is ApplicationPhase.CHAT
        ):
            self.show_user_prompt(prompt_text)
        elif self.controller.application_type is ApplicationType.COLLABORATION:
            self.update_agent_output("Starting collaboration...\n", replace=True)
        else:
            self.update_agent_output(
                "Prompt was submitted. Please wait...\n", replace=True
            )
        _: asyncio.Task = tk_to_async(
            self.controller.submit_prompt,
            prompt_text,
        )

    def on_test(self) -> None:
        """
        Play a speech sample with each installed voice.
        """
        from logic.speechController import SpeechController

        _: asyncio.Task = tk_to_async(SpeechController.test_voices)
