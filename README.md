# Agent Manager

Agent Manager is a desktop application for working with AI agents through a
Tkinter interface.

## What it does

- **Chat:** have a multi-turn conversation with an AI agent.
- **Planning:** create and review a dependency-ordered plan, run its agents (in parallel when there are no intra-batch dependencies),
  and conclude with an optional user chat with the results.
- **Collaboration:** run multiple agents in sequence, sharing a transcript. Continue for *n* cycles, or until a designated critic marks the task `solved`/`blocked` or `max_cycles` is reached.
  Then continue chatting with that context.

The interface also provides provider/model configuration, font-size settings,
logging, and optional speech controls. You can customize behavior with Markdown
files in:

- `src/chatSetup/` — Chat-mode assistant setup options
- `src/prompts/` — reusable prompt drafts
- `src/skills/` — shared agent skills (loaded via `get_skill`)

Adjustable per-agent and web usage limits live in `src/logic/llm_limits.py`.
Runs append outputs to `plan.md`, `assistant_responses.md`, and
`collaboration_transcript.txt` in the working directory.

See the [User's Guide](src/usersGuide.md) for detailed instructions on using the
app.

## Installation

1. Install Python 3 (3.10 or newer) with Tkinter available. On Windows, ensure
   Tcl/Tk and the `py` launcher or `Add python.exe to PATH` are selected in the
   installer. On macOS or Linux systems where the command is `python3`, use that
   command instead of `python` below.
2. *(Optional, for speech/audio features)* Install FFmpeg for your operating
   system and architecture. The executable is not distributed in this repository.
   Download FFmpeg from [ffmpeg.org](https://www.ffmpeg.org/) and make it
   available on your `PATH` (`ffmpeg.exe` on Windows; `ffmpeg` on macOS and
   Linux).
3. Create a virtual environment named `venv` in the repository root and install
   the Python packages:

   On Windows, double-click `windowsBatFiles\makeEnvFromRequirements.bat` in
   File Explorer, or run it from a terminal in the repository root:

   ```bat
   windowsBatFiles\makeEnvFromRequirements.bat
   ```

   *(If you prefer to create the Windows environment manually instead of using
   the batch file, run `python -m venv venv` followed by
   `venv\Scripts\python -m pip install -r requirements.txt`.)*

   On macOS or Linux:

   ```text
   python -m venv venv
   venv/bin/python -m pip install -r requirements.txt
   ```

   `requirements.txt` is a pinned package snapshot from the maintainer's
   environment. Some packages or optional speech features may need additional
   operating-system libraries or compatible versions. Enabling speech input
   downloads/loads the `faster-whisper` `small` CPU model on first use; speech
   output uses Edge-TTS and requires an internet connection.

## Run

Set an API key for a supported model provider in your environment:
`GEMINI_API_KEY`, `OPENAI_API_KEY`, or `ANTHROPIC_API_KEY`. Then, from the
repository root with the virtual environment active, start the application:

```text
python -m src.projectMain
```

On Windows, you can also double-click `windowsBatFiles\runApp.bat` in File
Explorer, or run `windowsBatFiles\runApp.bat` from a terminal.

Preferences (font size, provider/model, and persisted speech settings) are read
from and saved to `src/app_settings.json` automatically when you leave the
**Parms** tab. Provider API keys should be kept in environment variables, not in
that file.

## Testing

Run the unit test suite from the repository root with your virtual environment's
Python:

On macOS or Linux:

```text
PYTHONPATH=src venv/bin/python -m unittest discover -s tests -v
```

On Windows (PowerShell):

```powershell
$env:PYTHONPATH = "src"; venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Feedback

Please report bugs or suggestions using the repository's issue tracker.
