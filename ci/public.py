"""Is this repo ready for other people to read? python ci/public.py

Looks at every commit and every file, prints what to fix, and exits 1 when something has to be fixed first. Words it only
wonders about are listed at the end and don't stop it.
"""

import re
import subprocess
import sys
from pathlib import Path

OURS = ("@ozona.systems", "@users.noreply.github.com", "noreply@github.com")
PERSONAL = re.compile(r"[\w.+-]+@(?:gmail|googlemail|icloud|me|yahoo|hotmail|outlook|proton|protonmail)\.\w+", re.I)
SECRET = re.compile(r"gh[pousr]_\w{30,}|github_pat_\w{30,}|AKIA[0-9A-Z]{16}|sk-ant-[\w-]{20,}|"
                    r"-----BEGIN [A-Z ]*PRIVATE KEY-----")
INSIDE = re.compile(r"\b(?:10\.\d+|192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d+\.\d+\b")
FILES = ("README.md", "LICENSE", "CONTRIBUTING.md", "CHANGELOG.md", ".github/workflows/test.yml")
# Words and turns of phrase that make a page sound written by a machine
STALE = re.compile(r"\b(?:seamless(?:ly)?|effortless(?:ly)?|leverag\w+|robust|powerful|cutting[- ]edge|blazing\w*|"
                   r"delve|elevate|unlock|empower\w*|supercharge\w*|game[- ]chang\w+|comprehensive|streamlin\w+|"
                   r"whether you're|not just|more than just|look no further|say goodbye)\b|—", re.I)


def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True, errors="replace").stdout


def main():
    root = Path(git("rev-parse", "--show-toplevel").strip())
    fix, wonder = [], []
    if git("rev-parse", "--is-shallow-repository").strip() == "true":
        fix.append("only part of the history is here: git fetch --unshallow, then run this again")
    for who in sorted(set(git("log", "--all", "--format=%ae%n%ce").split())):
        if PERSONAL.fullmatch(who):
            fix.append("a commit shows a personal address")
        elif not who.endswith(OURS):
            wonder.append(f"a commit is by {who}")
    for name in FILES:
        if not (root / name).exists():
            fix.append(f"there is no {name}")
    for name in git("-C", str(root), "ls-files").splitlines():
        try:
            text = (root / name).read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for n, line in enumerate(text.splitlines(), 1):
            if SECRET.search(line):
                fix.append(f"{name}:{n} looks like a key or a token")
            if name == "ci/public.py":
                continue
            if PERSONAL.search(line):
                fix.append(f"{name}:{n} has a personal address")
            if INSIDE.search(line):
                wonder.append(f"{name}:{n} has a private network address")
            if name.endswith(".md") and name != "CLAUDE.md":
                if "TODO" in line:
                    fix.append(f"{name}:{n} still says TODO")
                wonder += [f"{name}:{n} says “{m.group(0)}”" for m in STALE.finditer(line)]
    readme = (root / "README.md").read_text(encoding="utf-8") if (root / "README.md").exists() else ""
    if "https://ozona.systems" not in readme:
        fix.append("README.md doesn't say Ozona Systems makes it")
    if "prefers-color-scheme: dark" not in readme:
        fix.append("README.md has no picture for dark pages")
    for line in dict.fromkeys(fix):
        print(f"fix:   {line}")
    for line in dict.fromkeys(wonder):
        print(f"check: {line}")
    print("Not ready yet." if fix else "Ready.")
    return 1 if fix else 0


if __name__ == "__main__":
    sys.exit(main())
