
import tkinter as tk
from tkinter import ttk

from logic.view import View

class LogPage(ttk.Frame):

    def __init__(self, parent: tk.Misc) -> None:
        """
        Initialize LogPage with a tk.Text widget and vertical scrollbar for log display.
        Assigns View.update_log to append new log entries.
        """
        super().__init__(parent)
        self.label = ttk.Label(self, text="Log Output:")
        self.label.pack(pady=10)
        frame = ttk.Frame(self)
        frame.pack(fill="both", expand=True)
        self.text_widget = tk.Text(frame, wrap="word", height=20, width=80, state="normal")
        self.scrollbar = ttk.Scrollbar(frame, orient="vertical", command=self.text_widget.yview)
        self.text_widget.configure(yscrollcommand=self.scrollbar.set)
        self.text_widget.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")
        setattr(
            View,
            "show_log_item",
            lambda event, log_text: self.append_log(event, log_text),
        )
        setattr(View, "clear_log", lambda: self.text_widget.delete("1.0", "end"))

    def update_log(self, event:str, log_text: str) -> None:
        """
        Replace log text with the provided string.
        """
        self.text_widget.delete("1.0", tk.END)
        self.text_widget.insert(tk.END, f"{event.ljust(10)}\t{log_text}")

    def append_log(self, event:str, log_text: str) -> None:
        """
        Append a new log entry with a newline.
        """
        self.text_widget.insert(tk.END, f"{event.ljust(10)}\t{log_text}\n")
        self.text_widget.see(tk.END)
