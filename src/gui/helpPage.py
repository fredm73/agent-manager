
import webbrowser
import tkinter as tk
from tkinter import ttk

class HelpPage(ttk.Frame):
    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(parent)
           
        self.label = ttk.Label(self, text="Help:")
        self.label.pack(pady=10)
        self.help_text = ttk.Label(self, text="Instructions go here.")
        self.help_text.pack(pady=10)
        self.manual_btn = ttk.Button(self, text="Show Manual", command=self.show_manual)
        self.manual_btn.pack(pady=5)
        self.video_btn = ttk.Button(self, text="Show Video", command=self.show_video)
        self.video_btn.pack(pady=5)
        self.version_btn = ttk.Button(self, text="Show Version", command=self.show_version)
        self.version_btn.pack(pady=5)

    def show_manual(self) -> None:
        webbrowser.open('https://docs.google.com/document/d/1iO91Ske16oKBPc9CsHBQHg5EFDfxuXYn/edit?usp=sharing&ouid=110445945149848481295&rtpof=true&sd=true')

    def show_video(self) -> None:
        webbrowser.open('https://www.youtube.com/watch?v=0Ve_b4yt4vQ')

    def show_version(self) -> None:
        webbrowser.open('https://sites.google.com/view/fredm/home')
