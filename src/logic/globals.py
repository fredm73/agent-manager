#globals.py

import traceback
import asyncio
import os
import logging
import json

from typing import Any
import jsonpickle

from logic.view import View

class Globals:
    mutex = asyncio.Semaphore(1)
    app_loop: asyncio.AbstractEventLoop | None = None
    tkinter_root: object | None = None
    stop_looping:bool = False

    @classmethod
    def dumper(cls, obj: Any) -> str:
        """Pretty print any object as a JSON string."""
        serialized = jsonpickle.encode(obj)
        if serialized is None:
            raise ValueError("Object serialization returned no JSON data.")
        ok_dump: str = json.dumps(json.loads(serialized), indent=2)
        return ok_dump
    
    @classmethod
    def init(cls) -> None:
        """Initialize logging and core systems."""

    @classmethod
    def handleExcept(cls, userMsg:str) -> str:
        """Handle and log exceptions"""
        error_details: str = traceback.format_exc()
        msg: str = f'Application *failed*:\n{error_details}'
        if not 'timeout' in userMsg:
            print(msg)
        msg = f'Application stopped: {userMsg}'
        Globals.stop_looping = True
        View.show_status(msg)  #keep going... Callers should stop_run, probably
        return ""
