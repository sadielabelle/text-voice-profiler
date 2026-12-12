#!/usr/bin/env python3
"""Extract one sender's messages from CSV, JSON, or WhatsApp text exports."""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path
from typing import Any


SENDER_FIELDS = ("sender", "author", "name", "from", "user")
TEXT_FIELDS = ("text", "message", "content", "body")
MEDIA_PLACEHOLDERS = re.compile(
    r"^(?:<attached:.*>|\[(?:image|video|audio|sticker|file|media).*?\]|"
    r"<media omitted>)$",
    re.IGNORECASE,
)
WHATSAPP_LINE = re.compile(
    r"^\[?(?P<timestamp>\d{1,4}[/-]\d{1,2}[/-]\d{1,4},?\s+"
    r"\d{1,2}:\d{2}(?::\d{2})?(?:\s*[AP]M)?)\]?\s+-\s+"
    r"(?P<sender>[^:]+):\s?(?P<text>.*)$",
    re.IGNORECASE,
)


def field_value(item: dict[str, Any], names: tuple[str, ...]) -> Any:
    lowered = {str(key).lower(): value for key, value in item.items()}
    for name in names:
        if name in lowered:
            return lowered[name]
    return None


def normalize_message(item: Any) -> dict[str, str] | None:
    if not isinstance(item, dict):
        return None
    sender = field_value(item, SENDER_FIELDS)
    text = field_value(item, TEXT_FIELDS)
    if isinstance(sender, dict):
        sender = sender.get("name") or sender.get("username") or sender.get("id")
    if sender is None or text is None:
        return None
    return {"sender": str(sender), "text": str(text).strip()}


def read_json(path: Path) -> list[dict[str, str]]:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if isinstance(data, dict):
        data = data.get("messages", data.get("data", []))
    if not isinstance(data, list):
        raise ValueError("JSON must contain a list of messages or a 'messages' list.")
    return [message for item in data if (message := normalize_message(item))]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as file:
        return [
            message
            for item in csv.DictReader(file)
            if (message := normalize_message(item))
        ]


def read_text(path: Path) -> list[dict[str, str]]:
    messages = []
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        match = WHATSAPP_LINE.match(line)
        if match:
            messages.append(
                {"sender": match["sender"].strip(), "text": match["text"].strip()}
            )
    return messages


def read_messages(path: Path) -> list[dict[str, str]]:
    suffix = path.suffix.lower()
    if suffix == ".json":
        return read_json(path)
    if suffix == ".csv":
        return read_csv(path)
    if suffix in {".txt", ".text"}:
        return read_text(path)
    raise ValueError("Input must be a .csv, .json, or WhatsApp-style .txt file.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="Path to the exported chat archive")
    parser.add_argument("--target", required=True, help="Exact sender name to isolate")
    parser.add_argument("--output", type=Path, help="Write JSON to this path instead of stdout")
    args = parser.parse_args()

    try:
        messages = read_messages(args.archive)
    except (OSError, UnicodeError, json.JSONDecodeError, csv.Error, ValueError) as error:
        parser.error(str(error))

    target_messages = [
        message
        for message in messages
        if message["sender"].casefold() == args.target.casefold()
        and message["text"]
        and not MEDIA_PLACEHOLDERS.fullmatch(message["text"])
    ]
    word_counts = [len(message["text"].split()) for message in target_messages]
    result = {
        "target": args.target,
        "total_messages": len(target_messages),
        "average_words_per_message": (
            round(sum(word_counts) / len(word_counts), 2) if word_counts else 0
        ),
        "messages": target_messages,
    }

    output = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_text(output, encoding="utf-8")
    else:
        sys.stdout.write(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
