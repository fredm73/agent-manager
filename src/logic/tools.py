# tools.py
from __future__ import annotations
import inspect
import asyncio
import json
import trafilatura
import yaml
from trafilatura.settings import use_config

from pathlib import Path
from typing import Annotated, Any

from pydantic_ai import Tool
from pydantic import BaseModel, Field, field_validator
from ddgs import DDGS
from ddgs.exceptions import DDGSException

from logic.logger import Logger
from logic.view import View
from logic.globals import Globals
from logic.llm_limits import MAX_FETCHED_PAGE_CHARACTERS

SKILLS_DIR = Path(__file__).resolve().parents[1] / "skills"


class SearchResult(BaseModel):
    """A single result returned by the search engine."""

    title: str = Field(description="Page title of the result.")
    url: str = Field(description="Canonical URL of the result page.")
    snippet: str = Field(description="Descriptive excerpt from the result page.")

    @field_validator("title", "snippet", mode="before")
    @classmethod
    def _default_empty(cls, v: object) -> str:
        return str(v) if v else "(not available)"


class WebSearchResponse(BaseModel):
    """Structured response produced by search_web."""

    query: str = Field(description="The original search query.")
    results: list[SearchResult] = Field(
        description="Ordered list of search results, best-match first."
    )
    total_results: int = Field(description="Number of results actually returned.")

    def to_text(self) -> str:
        if not self.results:
            return f"No web results found for: '{self.query}'."
        lines: list[str] = [f"Web search results for '{self.query}':\n"]
        for i, r in enumerate(self.results, start=1):
            lines += [f"[{i}] {r.title}", f"    URL: {r.url}", f"    {r.snippet}", ""]
        return "\n".join(lines)


class Tools:
    """A collection of tools for agents to use."""

    tool_strings: str = ''             # "name -- docstring" lines joined by \n
    tool_dict: dict[str, Tool[Any]] = {}    # tool name → pydantic Tool
    printer_lock:asyncio.Lock = asyncio.Lock()
    speak_lock:asyncio.Lock = asyncio.Lock()
    ask_user_lock:asyncio.Lock = asyncio.Lock()
    skill_usages: dict[str, str] = {}
    skill_texts: dict[str, str] = {}
    skill_set:str = ""
    skill_docstring: str = ""

    @classmethod
    def initialize(cls) -> tuple[str, dict[str, Tool[Any]]]:
        """
        Populate tool_strings (name -- docstring) and tool_dict (name → Tool),
        with get_skill's generated description based on the available skills.
        """
        #Note: this is called by the app in app.py at startup.
        cls.set_skills()
        cls.tool_dict.clear()
        tool_list: list[str] = []
        for attr_name, underlying in vars(cls).items():
            if isinstance(underlying, Tool):
                docstring = underlying.description or inspect.getdoc(underlying.function)
                docstring = docstring or inspect.getdoc(underlying) or "no documentation"
                tool_list.append(f"{attr_name} -- {docstring.strip()}\n")
                cls.tool_dict[attr_name] = underlying

        cls.tool_strings = "\n".join(tool_list)
        return (cls.tool_strings, cls.tool_dict) #used to give Capstone agent complete list of tools

    @classmethod
    def get_tools(cls) -> list[Tool[Any]]:
        tools: list[Tool[Any]] = []
        for attr in dir(cls):
            tool = getattr(cls, attr)
            if isinstance(tool, Tool):
                tools.append(tool)
        return tools
    
    @classmethod
    def set_skills(cls) -> None:
        if not SKILLS_DIR.is_dir():
            raise FileNotFoundError(f"Skills directory does not exist: {SKILLS_DIR}")

        skill_usages: dict[str, str] = {}
        skill_texts: dict[str, str] = {}
        for skill_file in sorted(SKILLS_DIR.rglob("*.md")):
            lines = skill_file.read_text(encoding="utf-8").splitlines()
            if not lines or lines[0].strip() != "---":
                raise ValueError(
                    f"Skill file '{skill_file}' must start with YAML front matter."
                )

            try:
                front_matter_end = next(
                    index
                    for index, line in enumerate(lines[1:], start=1)
                    if line.strip() == "---"
                )
            except StopIteration as exc:
                raise ValueError(
                    f"Skill file '{skill_file}' has no closing front matter delimiter."
                ) from exc

            try:
                metadata = yaml.safe_load("\n".join(lines[1:front_matter_end]))
            except yaml.YAMLError as exc:
                raise ValueError(
                    f"Invalid YAML front matter in skill file '{skill_file}': {exc}"
                ) from exc

            if not isinstance(metadata, dict):
                raise ValueError(
                    f"Skill file '{skill_file}' must have a YAML mapping in its front matter."
                )

            usage = metadata.get("usage")
            if not isinstance(usage, str):
                raise ValueError(
                    f"Skill file '{skill_file}' must contain a string 'usage' field."
                )
            text = "\n".join(lines[front_matter_end + 1:]).strip("\n")
            if not text.strip():
                raise ValueError(
                    f"Skill file '{skill_file}' must contain Markdown text after its front matter."
                )

            skill_name = skill_file.stem
            if skill_name in skill_usages:
                raise ValueError(
                    f"Duplicate skill keyword '{skill_name}' in '{skill_file}'."
                )
            skill_usages[skill_name] = usage
            skill_texts[skill_name] = text

        skill_set = json.dumps(skill_usages, ensure_ascii=False, indent=2)
        tool = cls.get_skill
        base_description = inspect.getdoc(tool.function) or ""
        cls.skill_docstring = (
            f"{base_description}\n\n"
            "Available skill keywords and usage (JSON object):\n"
            f"{skill_set}"
        )
        tool.description = cls.skill_docstring
        cls.skill_usages = skill_usages
        cls.skill_texts = skill_texts
        cls.skill_set = skill_set

    @Tool
    @staticmethod
    async def get_skill(
        name_of_skill: Annotated[
            str,
            Field(
                description="Skill keyword listed in the available skill usages."
            ),
        ],
    ) -> str:
        """Return the text content for one skill.

        Pass name_of_skill as the skill keyword listed in the available skill usages.
        """
        text = Tools.skill_texts.get(name_of_skill)
        if text is None:
            available = ", ".join(sorted(Tools.skill_texts)) or "(none)"
            return f"ERROR: Unknown skill '{name_of_skill}'. Available skills: {available}"
        return text
    
    
    @Tool
    @staticmethod
    async def search_web(
        query: Annotated[
            str,
            Field(
                description=(
                    "Natural-language or keyword search query. Be specific and "
                    "include key terms. For current events add a year or the word "
                    "'latest' to anchor the search in time."
                ),
                min_length=2,
                max_length=400,
            ),
        ],
        max_results: Annotated[
            int,
            Field(description="Maximum number of results to return (1–10).", ge=1, le=10),
        ] = 5,
        region: Annotated[
            str,
            Field(
                description=(
                    "Region code, e.g. 'us-en', 'uk-en', 'wt-wt' for worldwide."
                ),
                pattern=r"^([a-z]{2}-[a-z]{2}|wt-wt)$",
            ),
        ] = "us-en",
    ) -> str:
        """
        Search the internet for up-to-date facts and general knowledge.
        Use whenever you need information that may have changed since 2024,
        requires real-world verification, or benefits from multiple sources.
        Pair with fetch_url when depth is required. If a search returns an
        ERROR, try one more focused query before reporting that search is
        unavailable.
        """
        def _sync_search() -> list[dict[str, Any]]:
            errors: list[str] = []
            for backend in ("auto", "google,brave,mojeek,startpage"):
                try:
                    with DDGS(timeout=5) as ddgs:
                        results = ddgs.text(
                            query,
                            region=region,
                            max_results=max_results,
                            backend=backend,
                        )
                except DDGSException as exc:
                    errors.append(f"{backend}: {exc}")
                    continue
                if results:
                    return results
                errors.append(f"{backend}: no results")
    
            raise DDGSException("All search backends failed: " + " | ".join(errors))
    
        try:
            raw: list[dict[str, str]] = await asyncio.to_thread(_sync_search)
        except Exception as exc:
            return f"ERROR: Web search failed: {type(exc).__name__}: {exc}"
    
        results = [
            SearchResult(
                title=item.get("title", ""),
                url=item.get("href", ""),
                snippet=item.get("body", ""),
            )
            for item in raw
        ]
        return WebSearchResponse(query=query, results=results, total_results=len(results)).to_text()
    
    
    @Tool
    @staticmethod
    async def fetch_url(url: str, retries: int = 3) -> str:
        """
        Fetch readable, extracted text of a URL and return it as a string.
        If an error occurs, returns "ERROR: " followed by the reason.
        Args:
            url: the URL to fetch.
            retries: number of retries if the initial fetch fails.
        """
        url = url.strip()
        if not url.lower().startswith(("http://", "https://")):
            url = f"https://{url.lstrip('/')}"
    
        downloaded = None
        for _ in range(retries):
            downloaded = await asyncio.to_thread(trafilatura.fetch_url, url)
            if downloaded:
                break
        if not downloaded:
            return f"ERROR: No content available at {url}"
    
        config = use_config()
        config.set("DEFAULT", "EXTRACTION_TIMEOUT", "0")
        content = trafilatura.extract(
            downloaded,
            include_formatting=False,
            include_links=True,
            config=config,
        )
        if not content:
            return f"ERROR: Could not extract readable content from {url}"
        if len(content) > MAX_FETCHED_PAGE_CHARACTERS:
            content = (
                content[:MAX_FETCHED_PAGE_CHARACTERS]
                + "\n\n[Page text truncated to the configured character limit.]"
            )
        return content
    
    
    @Tool
    @staticmethod
    async def print_to_console(toPrint: str) -> None:
        """
        Print a string to the console.
        Args:
            toPrint: String to print.
        """
        def tool_print():
            print("\n-----------printer tool--------------\n")
            print(toPrint)
    
        async with Tools.printer_lock: #avoid interleaving prints (with another agent printing)
            try:
                await asyncio.to_thread(tool_print)
            finally:
                pass
        return None
    
    
    @Tool
    @staticmethod
    async def speak(text_to_speak: str) -> str:
        """
        Speak the provided text aloud using Edge-TTS.
        Args:
            text_to_speak: Text to be spoken aloud.
        Returns:
            Status string; starts with 'ERROR' if unsuccessful.
        """
        try:
            await View.speak(text_to_speak)
        except Exception as e:
            return f"ERROR: failed to speak text: {e}"
        return ""
    
    
    @Tool
    @staticmethod
    async def ask_user(agent_name: str, question: str) -> str:
        """
        Ask the user a question and return their input.
        Args:
            agent_name: Name of the agent asking the user a question.
            question: Question to ask the user.
        Returns:
            User's answer as a string.
        """
        loop = asyncio.get_running_loop()
        async with Tools.ask_user_lock:
            response: asyncio.Future[str] = loop.create_future()
    
            def on_submit(answer: str) -> None:
                def set_response() -> None:
                    if not response.done():
                        response.set_result(answer)
    
                loop.call_soon_threadsafe(set_response)
    
            View.show_user_question(agent_name, question, on_submit)
            try:
                try:
                    await View.speak(f"{agent_name}: {question}")
                except Exception as ex:
                    View.show_status(f"Speech output failed: {ex}")
                return await response
            finally:
                View.clear_user_question()
    
    
    @Tool
    @staticmethod
    async def write_file(
        filename: str,
        content: str,
        append: Annotated[
            bool,
            Field(description="Append to the file instead of replacing its contents."),
        ] = False,
    ) -> str:
        """
        Write text content to a file, replacing its contents by default.
        Args:
            filename: Name or path of file to write. Can be relative or absolute.
            content: Text content to write.
            append: If true, append content instead of replacing the file.
        Returns:
            Empty string on success; error message on failure.
        """
        if not filename or not content:
            msg: str = "Error: Invalid input. Must contain both 'filename' and 'content'"
            View.stop_run(msg)
            return msg
    
        def do_write(filename: str, content: str, append: bool) -> str:
            try:
                mode = "a" if append else "w"
                with open(filename, mode, encoding="utf-8") as file:
                    file.write(content)
                return ""
            except OSError as e:
                msg: str = f"Error: System failed to write file. {e}"
                View.stop_run(msg)
                return msg
            except Exception as e:
                msg: str = f"Error: An unexpected error occurred. {e}"
                View.stop_run(msg)
                return msg
    
        error = await asyncio.to_thread(do_write, filename, content, append)
        if error:
            return error
        return f"file {filename} written successfully."
    
    
    @Tool
    @staticmethod
    async def read_file(filename: str) -> str:
        """
        Read the contents of a file and return as a string.
        Args:
            filename: Name or path of file to read. Will search recursively to match filename
        Returns:
            File contents as a string, or error message starting with 'ERROR'.
        """
        if not filename:
            return Globals.handleExcept("ERROR: Invalid input. must contain the filename")
    
        path = Path(filename)
        target = path if path.is_file() else None
    
        if target is None:
            folder = Path(__file__).parent.parent.absolute()
            matches = list(folder.rglob(path.name))
            target = matches[0] if matches else None
    
        if target is None:
            return Globals.handleExcept(
                f"ERROR: File '{filename}' not found in current or parent directories."
            )
    
        def doRead(filename):
            msg: str
            try:
                with open(target, "r", encoding="utf-8") as f:
                    return f.read()  # use asyncio version of read
            except FileNotFoundError:
                msg = f"ERROR: File '{filename}' not found."
                View.stop_run(msg)
                return msg
            except OSError as e:
                msg = f"ERROR: System failed to read file. {e}"
                View.stop_run(msg)
                return msg
            except Exception as e:
                msg = f"ERROR: An unexpected error occurred. {e}"
                View.stop_run(msg)
                return msg
    
        return await asyncio.to_thread(doRead, filename)
    
    
    @Tool
    @staticmethod
    async def run_python(filename: str) -> str:
        """
        Execute a Python file with user confirmation.
        Args:
            filename: Python file to execute.
        Returns:
            Output or error message.
        """
        # this is very unsafe: how to make it safer and still useful?
        msg: str
        if not filename:
            msg = "ERROR: No filename provided."
            View.stop_run(msg)
            return msg
    
        print(f"ATTENTION: A request has been made to execute the file: {filename}.")
        user_input: bool = View.askyesno("Run a python file", f"run this file {filename}?")
        if not user_input:
            msg = "ERROR: file was NOT executed because user declined execution"
            View.stop_run(msg)
            return msg
    
        timeout: int = 60
        try:
            proc = await asyncio.create_subprocess_exec(
                "python",
                filename,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
        except Exception as e:
            msg = f"ERROR: Failed to start process: {str(e)}"
            View.stop_run(msg)
            return msg
    
        try:
            stdout, stderr = await asyncio.wait_for(
                proc.communicate(), timeout=timeout
            )
        except asyncio.TimeoutError:
            try:
                proc.kill()
            except:
                pass
            msg = f"ERROR: Tools.run_python *failed*: Operation timed out after {timeout} seconds"
            View.stop_run(msg)
            return msg
        except Exception as ex:
            try:
                proc.kill()
            except:
                pass
            msg = f"ERROR: Tools.run_python *failed*: {ex}"
            View.stop_run(msg)
            return msg
    
        if proc.returncode == 0:
            print(f"{filename} executed successfully")
            msg = f"{stdout.decode()}"
            return msg
    
        msg = f"ERROR: Script {filename} exited with code {proc.returncode}"
        if stderr:
            msg += f"\nstderr: {stderr.decode()}"
        View.stop_run(msg)
        return msg
