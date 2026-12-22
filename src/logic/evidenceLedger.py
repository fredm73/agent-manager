"""Research evidence collected from collaboration participants."""

import json
import re
from collections.abc import Iterable
from dataclasses import dataclass


MAX_EVIDENCE_LEDGER_CHARACTERS = 8_000
MAX_EVIDENCE_ENTRY_TEXT_CHARACTERS = 2_000
RESEARCH_TOOL_NAMES = frozenset({"search_web", "fetch_url"})


@dataclass(frozen=True, slots=True)
class EvidenceLedgerEntry:
    round_number: int
    tool_name: str
    url: str
    text: str


class EvidenceLedger:
    """Captures, bounds, and formats participants' research evidence."""

    def __init__(self) -> None:
        self.entries: dict[str, list[EvidenceLedgerEntry]] = {}
        self.omitted_participants: set[str] = set()

    def reset(self, participant_names: Iterable[str] = ()) -> None:
        self.entries = {name: [] for name in participant_names}
        self.omitted_participants = set()

    def capture(
        self,
        participant_name: str,
        result: object,
        round_number: int,
    ) -> None:
        new_messages = getattr(result, "new_messages", None)
        if not callable(new_messages):
            return

        messages = new_messages()
        if not isinstance(messages, Iterable):
            return

        calls: dict[str, tuple[str, dict[str, object]]] = {}
        returns: dict[str, str] = {}
        for message in messages:
            for part in getattr(message, "parts", ()):
                part_kind = getattr(part, "part_kind", None)
                tool_call_id = getattr(part, "tool_call_id", None)
                if not isinstance(tool_call_id, str):
                    continue
                if part_kind == "tool-call":
                    tool_name = getattr(part, "tool_name", None)
                    if (
                        not isinstance(tool_name, str)
                        or tool_name not in RESEARCH_TOOL_NAMES
                    ):
                        continue
                    arguments = self._parse_tool_arguments(
                        getattr(part, "args", None)
                    )
                    calls[tool_call_id] = (tool_name, arguments)
                elif part_kind == "tool-return":
                    content = getattr(part, "content", None)
                    outcome = getattr(part, "outcome", "success")
                    if outcome == "success" and isinstance(content, str):
                        returns[tool_call_id] = content

        for tool_call_id, content in returns.items():
            call = calls.get(tool_call_id)
            if call is None or content.lstrip().upper().startswith("ERROR:"):
                continue
            tool_name, arguments = call
            for entry in self._build_entries(
                tool_name,
                arguments,
                content,
                round_number,
            ):
                self._append(participant_name, entry)

    @staticmethod
    def _parse_tool_arguments(arguments: object) -> dict[str, object]:
        if isinstance(arguments, str):
            try:
                arguments = json.loads(arguments)
            except json.JSONDecodeError:
                return {}
        if not isinstance(arguments, dict):
            return {}
        return arguments

    @staticmethod
    def _build_entries(
        tool_name: str,
        arguments: dict[str, object],
        content: str,
        round_number: int,
    ) -> list[EvidenceLedgerEntry]:
        if tool_name == "fetch_url":
            url = arguments.get("url")
            if not isinstance(url, str) or not url.strip() or not content.strip():
                return []
            return [
                EvidenceLedgerEntry(
                    round_number=round_number,
                    tool_name=tool_name,
                    url=url.strip(),
                    text=content.strip(),
                )
            ]

        if tool_name != "search_web":
            return []

        query = arguments.get("query")
        query_text = query.strip() if isinstance(query, str) else ""
        result_pattern = re.compile(
            r"(?ms)^\[(\d+)\][ \t]+([^\r\n]+)\r?\n"
            r"[ \t]*URL:[ \t]*(\S+)[ \t]*\r?\n"
            r"(.*?)(?=^\[\d+\][ \t]|\Z)"
        )
        entries: list[EvidenceLedgerEntry] = []
        for match in result_pattern.finditer(content):
            title, url, snippet = (
                match.group(2).strip(),
                match.group(3).strip(),
                match.group(4).strip(),
            )
            if not url.lower().startswith(("http://", "https://")):
                continue
            text = f"Search result for {query_text!r}\n{title}"
            if snippet:
                text += f"\n{snippet}"
            entries.append(
                EvidenceLedgerEntry(
                    round_number=round_number,
                    tool_name=tool_name,
                    url=url,
                    text=text,
                )
            )
        return entries

    def _append(self, participant_name: str, entry: EvidenceLedgerEntry) -> None:
        ledger = self.entries.setdefault(participant_name, [])
        text = entry.text
        if len(text) > MAX_EVIDENCE_ENTRY_TEXT_CHARACTERS:
            marker = "\n[Tool output truncated to fit the evidence ledger.]"
            if MAX_EVIDENCE_ENTRY_TEXT_CHARACTERS <= len(marker):
                text = marker[:MAX_EVIDENCE_ENTRY_TEXT_CHARACTERS]
            else:
                text = (
                    text[: MAX_EVIDENCE_ENTRY_TEXT_CHARACTERS - len(marker)]
                    + marker
                )
            entry = EvidenceLedgerEntry(
                round_number=entry.round_number,
                tool_name=entry.tool_name,
                url=entry.url,
                text=text,
            )

        existing_index = next(
            (index for index, item in enumerate(ledger) if item.url == entry.url),
            None,
        )
        if existing_index is not None:
            existing = ledger[existing_index]
            if existing.tool_name == "fetch_url" and entry.tool_name == "search_web":
                return
            if (
                existing.tool_name == entry.tool_name
                and len(existing.text) >= len(entry.text)
            ):
                return
            ledger.pop(existing_index)

        ledger.append(entry)
        while ledger and self._ledger_size(ledger) > MAX_EVIDENCE_LEDGER_CHARACTERS:
            ledger.pop(0)
            self.omitted_participants.add(participant_name)

        if entry not in ledger:
            self.omitted_participants.add(participant_name)

    @staticmethod
    def _format_entry(entry: EvidenceLedgerEntry) -> str:
        return (
            f"Round {entry.round_number} | {entry.tool_name} | {entry.url}\n"
            f"{entry.text}"
        )

    @classmethod
    def _ledger_size(cls, entries: list[EvidenceLedgerEntry]) -> int:
        return sum(len(cls._format_entry(entry)) + 2 for entry in entries)

    def ledger_size(self, participant_name: str) -> int:
        return self._ledger_size(self.entries.get(participant_name, []))

    def format_participant_ledger(self, participant_name: str) -> str:
        entries = self.entries.get(participant_name, [])
        parts = [self._format_entry(entry) for entry in entries]
        if participant_name in self.omitted_participants:
            parts.insert(
                0,
                "Some older research results were omitted to stay within the "
                "evidence-ledger size limit.",
            )
        return "\n\n".join(parts)

    def format_handoff_archive(
        self,
        participants: Iterable[tuple[str, str]],
        max_characters: int,
    ) -> str:
        if max_characters <= 0:
            return ""

        evidence_by_url: dict[
            str,
            tuple[EvidenceLedgerEntry, dict[str, set[int]]],
        ] = {}
        for participant_name, display_name in participants:
            for entry in self.entries.get(participant_name, []):
                existing = evidence_by_url.get(entry.url)
                if existing is None:
                    evidence_by_url[entry.url] = (
                        entry,
                        {display_name: {entry.round_number}},
                    )
                    continue

                selected_entry, found_by = existing
                found_by.setdefault(display_name, set()).add(entry.round_number)
                if self._entry_priority(entry) > self._entry_priority(
                    selected_entry
                ):
                    evidence_by_url[entry.url] = (entry, found_by)

        if not evidence_by_url:
            return ""

        records = list(evidence_by_url.values())
        formatted_entries: list[str] = []
        omitted_count = 0
        for index, (entry, found_by) in enumerate(records):
            attribution = "; ".join(
                f"{name} ({'round' if len(rounds) == 1 else 'rounds'} "
                f"{', '.join(map(str, sorted(rounds)))})"
                for name, rounds in found_by.items()
            )
            text = (
                f"Found by: {attribution}\n"
                f"{self._format_entry(entry)}"
            )
            candidate = "\n\n".join([*formatted_entries, text])
            if len(candidate) > max_characters:
                omitted_count = len(records) - index
                break
            formatted_entries.append(text)

        while omitted_count:
            omission_note = (
                f"[{omitted_count} evidence source(s) omitted to fit the "
                "chat handoff context limit.]"
            )
            candidate = "\n\n".join([*formatted_entries, omission_note])
            if len(candidate) <= max_characters:
                return candidate
            if not formatted_entries:
                return omission_note[:max_characters]
            formatted_entries.pop()
            omitted_count += 1

        return "\n\n".join(formatted_entries)

    @staticmethod
    def _entry_priority(entry: EvidenceLedgerEntry) -> tuple[int, int]:
        return (entry.tool_name == "fetch_url", len(entry.text))
