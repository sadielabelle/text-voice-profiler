# Text Voice Profiler

A skill for analyzing an exported chat archive and producing an evidence-backed
profile of one participant's communication style.

## Contents

- `SKILL.md` — the profiling workflow and output requirements.
- `scripts/parse_chat.py` — a small helper for isolating a sender from CSV,
  JSON, or WhatsApp-style text exports.

## Parser

```sh
python scripts/parse_chat.py archive.csv --target "Alex"
```

The parser writes JSON to standard output. Use `--output result.json` to save
it to a file. It supports CSV columns commonly named `sender`, `author`, or
`name` and `text`, `message`, or `content`; JSON message lists with equivalent
fields; and WhatsApp-style text lines.
