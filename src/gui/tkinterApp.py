# tkinterApp.py
""""""

from logic.view import View
from logic.app import App
from logic.globals import Globals

import tkinter as tk
from tkinter import ttk
from tkinter import font as tkfont
from gui.promptPage import PromptPage
from gui.parmsPage import ParmsPage
from gui.logPage import LogPage
from gui.helpPage import HelpPage

class TkinterApp(tk.Tk):
    """Main Tkinter application window for the  Project."""
    def __init__(self, app: App, font_size: int = 12) -> None:
        super().__init__()
        for font_name in tkfont.names(root=self):
            tkfont.nametofont(font_name, root=self).configure(size=font_size)

        self.app = app
        Globals.tkinter_root = self

        self.title("Agent Manager V1.1")
        self.geometry("1400x1100")

        # Reserve the status bar before the expanding content takes the space.
        self.status_frame = ttk.Frame(self)
        self.status_frame.pack(side="bottom", fill="x", padx=(5, 0), pady=(5, 5))
        self.status_label = ttk.Label(
            self.status_frame,
            text="Starting app, please wait...",
            anchor="w",
            relief="sunken",
        )
        self.status_label.pack(side="left", fill="x", expand=True)
        self.active_agent_label = ttk.Label(
            self.status_frame,
            text="",
            anchor="e",
            relief="sunken",
            width=36,
        )
        self.minsize(1, self.status_label.winfo_reqheight() + 10)

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True)

        # create page widgets but only store them in the pages mapping to
        # reduce the number of instance attributes
        self.pages = {
            "PromptPage": PromptPage(self.notebook, self.app.controller),
            "ParmsPage": ParmsPage(self.notebook),
            "LogPage": LogPage(self.notebook),
            "HelpPage": HelpPage(self.notebook),
        }
        self.create_pages()
        self.notebook.bind("<<NotebookTabChanged>>", self._on_tab_changed)
        self.notebook.select(0)  # Default to Prompt tab
        self._selected_tab = self.notebook.select()

    def create_pages(self):
        View.show_status = self._show_status
        View.show_active_agents = self._show_active_agents
        
        # add pages to the notebook
        self.notebook.add(self.pages["PromptPage"], text="Prompt")
        self.notebook.add(self.pages["ParmsPage"], text="Parms")
        self.notebook.add(self.pages["LogPage"], text="Log")
        self.notebook.add(self.pages["HelpPage"], text="Help")

    def _show_status(self, msg: str) -> None:
        self.status_label.config(text=msg)

    def _show_active_agents(self, agent_names: list[str]) -> None:
        if not agent_names:
            self.active_agent_label.pack_forget()
            return

        prefix = "Agent: " if len(agent_names) == 1 else "Agents: "
        text = prefix + ", ".join(agent_names)
        max_characters = 36
        if len(text) > max_characters:
            text = text[: max_characters - 3] + "..."
        self.active_agent_label.config(text=text)
        if not self.active_agent_label.winfo_manager():
            self.active_agent_label.pack(side="right", padx=(5, 0))

    def _on_tab_changed(self, _event: tk.Event) -> None:
        selected_tab = self.notebook.select()
        if (
            self._selected_tab == str(self.pages["ParmsPage"])
            and selected_tab != self._selected_tab
        ):
            self.pages["ParmsPage"].on_leave()
        self._selected_tab = selected_tab

    def show_page(self, page_name):
        idx = list(self.pages.keys()).index(page_name)
        self.notebook.select(idx)
