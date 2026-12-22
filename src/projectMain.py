#projectMain.py

import asyncio
import sys
import os
from pathlib import Path
import tkinter as tk
from tkinter import messagebox


#structure is proj/src/logic and proj/src/gui. This projectMain.py is at proj/projectMain.py
#Ensure src folder on sys.path before local imports
#all imports explicitly logic.foo or gui.foo and logic and gui are under proj/src
#and no imports directly under proj folder.

SRC_FOLDER:Path = Path(__file__).resolve().parent  #proj/src
print(SRC_FOLDER)
if str(SRC_FOLDER) not in sys.path:
    sys.path.insert(0, str(SRC_FOLDER))

from logic.app import App
from gui.tkinterApp import TkinterApp
from logic.appSettings import AppSettings
from logic.speechController import SpeechController

#suppress annoying print output from certain packages
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
os.environ["PYDANTIC_AI_NO_BANNER"] = "1"

async def main():
    """Run the main event loop for the agent manager application."""
    settings_warning = AppSettings.load_settings()
    font_size = AppSettings.get_font_size()

    # 1. Initialize application
    app = App()

    # 2. Initialize App as a tkinter app (Ensure it doesn't call .mainloop() internally)
    root = TkinterApp(app=app, font_size=font_size)

    # Keep Tk responsive while asynchronous startup (including voice discovery)
    # is in progress, and show the startup status in the main window.
    initialize_task: asyncio.Task[None] | None = None
    try:
        root.update()
        if settings_warning is not None:
            messagebox.showwarning(
                "Application settings",
                settings_warning,
                parent=root,
            )
        initialize_task = asyncio.create_task(app.initialize())
        while True:
            root.update()
            if initialize_task.done():
                try:
                    await initialize_task
                except Exception as exc:
                    messagebox.showerror(
                        "Startup error",
                        f"Could not finish starting the application:\n{exc}",
                        parent=root,
                    )
                    return
                break
            await asyncio.sleep(0.01)

        # 3. The Unified Loop (all on one thread)
        while True:
            root.update()
            await asyncio.sleep(0.01)

    except tk.TclError:
        # Window was closed: only  kind way to stop the application
        print("Application exiting...")
        SpeechController.stop_listening()
        SpeechController.stop_speaking()
        app.controller.stop_run("application closing.")
        if initialize_task is not None and not initialize_task.done():
            initialize_task.cancel()
            try:
                await initialize_task
            except asyncio.CancelledError:
                pass

if __name__ == "__main__":
    asyncio.run(main())    #start the async and tkinter loops (on one thread). 
    #Two threads very complicated and prone to malfunctions.
