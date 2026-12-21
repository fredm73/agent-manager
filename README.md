# Agent Manager

Agent Manager is a desktop application for working with AI agents through a
Tkinter interface.

## What it does

- **Chat:** have a multi-turn conversation with an AI agent.
- **Planning:** create and review a dependency-ordered plan, run its agents,
  and continue chatting with the results.
- **Collaboration:** run multiple agents in sequence, sharing a transcript,
  then continue chatting with that context.

The interface also provides model selection, logging, and optional speech
controls. See the [User's Guide](src/usersGuide.md) for detailed instructions
on using the app.

## Installation

1. Install Python 3 with Tkinter available. On systems where the command is
   `python3`, use that command instead of `python` below.
2. Install FFmpeg for the target operating system and architecture. The
   executable is not included in this repository. Download FFmpeg from
   [ffmpeg.org](https://www.ffmpeg.org/) and make the executable available on
   your `PATH` (`ffmpeg.exe` on Windows; `ffmpeg` on macOS and Linux).
3. Create a virtual environment and install the Python packages:

   ```text
   python -m venv .venv
   ```

   On Windows:

   ```text
   .venv\Scripts\python -m pip install -r requirements.txt
   ```

   On macOS or Linux:

   ```text
   .venv/bin/python -m pip install -r requirements.txt
   ```

   `requirements.txt` is a pinned package snapshot from the maintainer's
   environment. Some packages or optional speech features may need additional
   operating-system libraries or compatible versions.

## Run

Set an API key for a supported model provider in your environment:
`GEMINI_API_KEY`, `OPENAI_API_KEY`, or `ANTHROPIC_API_KEY`. Then, from the
repository root with the virtual environment active, start the application:

```text
python -m src.projectMain
```

The application reads and saves preferences in `src/app_settings.json`.
Provider API keys should be kept in environment variables, not in that file.
