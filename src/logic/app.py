# app.py
from logic.application import ApplicationController
from logic.tools import Tools
from logic.view import View
from logic.speechController import SpeechController

class App:
    """
    boss class to collect info and init for this appication; only one instance
    """
    def __init__(self) -> None:
        self.controller = ApplicationController()
        
    async def initialize(self) -> None:
        """Initialize the app and start the conversation."""
        Tools.initialize()
        self.controller.initialize()
        await SpeechController.initialize()
        # No mic activity starts here: speech_input defaults to False on the
        # Parms page, and listening only begins once the user checks that
        # box (ParmsPage.on_speech_input_toggle -> View.start_speech_listening).

        msg:str = "Ready for prompt input."
        View.show_status(msg)
