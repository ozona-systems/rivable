"""Writes the tables in docs/coverage.md from the catalog. python -m rivable.coverage docs/coverage.md"""

import sys
from pathlib import Path

from .catalog import COMMANDS, LEFT_OUT, TOPICS

START, END = "<!-- from the catalog: python -m rivable.coverage docs/coverage.md -->", "<!-- end -->"


def tables():
    out = ["## Commands", "", "| Command | Does | Value | Status |", "|---|---|---|---|"]
    out += [f"| `{c.name}` | {c.does} | {c.value or '–'} | {c.status} |" for c in COMMANDS.values()]
    out += ["", "## Readings", "", "| Reading | Says | Status | Rivian's topic |", "|---|---|---|---|"]
    out += [f"| `{t.key}` | {t.says} | {t.status} | `{t.name}` |" for t in TOPICS.values()]
    out += ["", "## In the Rivian app, not in rivable", "", "| What | Status | Why |", "|---|---|---|"]
    out += [f"| {what} | {status} | {why} |" for what, _, status, why in LEFT_OUT]
    return "\n".join(out)


def written(text):
    a, b = text.index(START) + len(START), text.index(END)
    return f"{text[:a]}\n{tables()}\n{text[b:]}"


if __name__ == "__main__":
    p = Path(sys.argv[1])
    p.write_text(written(p.read_text()))
