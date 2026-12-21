from __future__ import annotations

#view.py

import typing
import asyncio
from tkinter import messagebox

class View:
    """
    Static utility class to bridge the logic layer and the GUI layer.
    This class acts as a central registry for GUI update functions,
    allowing the logic layer to trigger UI updates without direct
    dependencies on specific Tkinter implementations.
    Raises:
        TypeError: _description_
    """
    # following class methods are set in various page classes
    # (PromptPage, ParmsPage, LogPage) to update/fetch data in the GUI;
    # They are assigned to lambda functions that call the appropriate methods
    # in those page classes. The View class itself does not implement these methods,
    # it just defines them as callables that can be set by the pages.
    # They are used by the logic layer to update/access the GUI without 
    # needing to know about the specific page implementations.
    # If a method is called from the async loop, it should use
    # gui.bridge.async_to_tk to access the GUI loop.
    def __new__(cls, *args, **kwargs):
        raise TypeError("This class cannot be instantiated")
    
    show_status: typing.ClassVar[typing.Callable[[str], None]]
    show_active_agents: typing.ClassVar[
        typing.Callable[[list[str]], None]
    ] = lambda _agent_names: None
    show_log_item: typing.ClassVar[typing.Callable[[str, str], None]]
    clear_log: typing.ClassVar[typing.Callable[[], None]]
    show_agent_output: typing.ClassVar[typing.Callable[[str], None]]
    get_prompt: typing.ClassVar[typing.Callable[[], str]]
    set_prompt: typing.ClassVar[typing.Callable[[str], None]]
    set_application_type: typing.ClassVar[typing.Callable[[str], None]]
    get_application_type: typing.ClassVar[typing.Callable[[], str]]
    mode_state_changed: typing.ClassVar[typing.Callable[[], None]]
    get_chat_setup: typing.ClassVar[typing.Callable[[], str]]
    show_plan: typing.ClassVar[typing.Callable[[str], None]]
    log_agents: typing.ClassVar[typing.Callable[[], bool]]
    log_logic: typing.ClassVar[typing.Callable[[], bool]]
    run_agents: typing.ClassVar[
        typing.Callable[[], typing.Awaitable[str | None]]
    ]
    clear_prompt_actions: typing.ClassVar[typing.Callable[[], None]]
    stop_run: typing.ClassVar[typing.Callable[[str], None]]
    @staticmethod
    def auto_msg2() -> str:
        return "please wait"
    # speak: async -- speaks text aloud via TTS. Assigned by SpeechController.
    # Await directly from async code; from GUI-context code use
    # tk_to_async(View.speak, text).
    speak: typing.ClassVar[typing.Callable[[str], typing.Awaitable[None]]]

    # -- mode-specific UI support --
    # get_auto_accept_plan: returns whether the "auto accept plan" checkbox
    # on the prompt page is checked. When True, a freshly built plan is run
    # immediately instead of waiting for the user to click "run plan".
    get_auto_accept_plan: typing.ClassVar[typing.Callable[[], bool]]
    # show_running: put the GUI into the "agents are executing" state.
    # Used both when the user clicks "run plan" and when a plan auto-runs.
    @staticmethod
    def show_running() -> None:
        raise RuntimeError("View.show_running has not been initialized")
    # show_chat_response: display one turn of the active chat
    # (appends to the output area rather than clearing it, so the whole
    # conversation stays visible).
    show_chat_response: typing.ClassVar[typing.Callable[[str], None]]
    show_user_prompt: typing.ClassVar[typing.Callable[[str], None]]
    show_chat_handoff: typing.ClassVar[typing.Callable[[], None]]
    show_transcript_entry: typing.ClassVar[
        typing.Callable[[int, str, str], None]
    ]
    show_collaboration_capstone: typing.ClassVar[
        typing.Callable[[str, str], None]
    ]
    show_user_question: typing.ClassVar[typing.Callable[
        [str, str, typing.Callable[[str], None]], None
    ]]
    clear_user_question: typing.ClassVar[staticmethod[[], None]]
    agents_are_running:bool = False
    is_speech_active: typing.ClassVar[typing.Callable[[], bool]] = staticmethod(
        lambda: False
    )


    # -- speech input/output support --
    # Getters assigned by ParmsPage, mirroring log_agents/log_logic, so the
    # logic layer (SpeechController) can read the current speech settings
    # without knowing about ParmsPage. Phrase getters return their value
    # already stripped and lower-cased, matching Whisper's lower-cased output.
    get_speech_input: typing.ClassVar[
        staticmethod[[], bool]
    ]
    get_speech_output: typing.ClassVar[
        staticmethod[[], bool]
    ] = staticmethod(lambda: False)
    get_speech_auto: typing.ClassVar[
        staticmethod[[], bool]
    ] = staticmethod(lambda: False)
    get_speech_silence_seconds: typing.ClassVar[
        staticmethod[[], float]
    ] = staticmethod(lambda: 5.0)
    get_speak_collaboration: typing.ClassVar[
        staticmethod[[], bool]
    ] = staticmethod(lambda: False)
    speech_input_allowed: typing.ClassVar[
        staticmethod[[], bool]
    ] = staticmethod(lambda: False)
    speech_output_allowed: typing.ClassVar[
        staticmethod[[], bool]
    ] = staticmethod(lambda: False)
    get_wake_phrase: typing.ClassVar[
        staticmethod[[], str]
    ]
    get_execute_phrase: typing.ClassVar[
        staticmethod[[], str]
    ]
    get_cancel_phrase: typing.ClassVar[
        staticmethod[[], str]
    ]

    # start_speech_listening / stop_speech_listening: assigned by
    # SpeechController.initialize(). Called from ParmsPage's "speech_input"
    # checkbox callback to start/cancel the background listening task,
    # without ParmsPage needing to know anything about asyncio tasks.
    @staticmethod
    def start_speech_listening() -> None:
        pass

    @staticmethod
    def stop_speech_listening() -> None:
        pass

    @staticmethod
    def stop_speaking() -> None:
        pass

    @staticmethod
    def is_speaking() -> bool:
        return False
    
    @staticmethod
    def refresh_speech_controls() -> None:
        pass

    speech_state_changed: typing.ClassVar[
        staticmethod[[], None]
    ]

    # submit_prompt_and_await_reply: application controller entry point for
    # voice submissions. It runs the selected profile and returns the reply
    # when one is available.
    submit_prompt_and_await_reply: typing.ClassVar[
        typing.Callable[..., typing.Awaitable[str]]
    ]

    @classmethod
    def askyesno(cls, title: str, message: str) -> bool:
        """Asks the user a yes/no question."""
        return messagebox.askyesno(title, message)
    
    @classmethod
    def askokcancel(cls, title: str, message: str) -> bool:
        """Asks the user an ok/cancel question."""
        return messagebox.askokcancel(title, message)
    
    @classmethod
    async def animate_status(cls, message1:str) -> None:
        """Show animated dots in status bar until canceled."""
        msg:int = 0
        go_msg:str
        while True:
            if msg == 0:
                go_msg = message1
                msg = 1
            else:
                go_msg = View.auto_msg2()
                msg = 0

            View.show_status(go_msg + "...")
            await asyncio.sleep(0.5)
