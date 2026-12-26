"""The docs say what the code does"""
import importlib.util
import re
from pathlib import Path

import pytest
from aiohttp.test_utils import TestClient, TestServer

import rivable
from rivable import COMMANDS, FileStore, coverage
from rivable.decode import READERS

ROOT = Path(__file__).parents[1]
DOCS = [ROOT / "README.md", ROOT / "CONTRIBUTING.md", *sorted((ROOT / "docs").glob("*.md"))]


def test_coverage_is_written_from_the_catalog():
    text = (ROOT / "docs" / "coverage.md").read_text()
    assert coverage.written(text) == text


@pytest.mark.parametrize("doc", DOCS, ids=lambda p: p.name)
def test_links_go_somewhere(doc):
    text = doc.read_text()
    for to in re.findall(r"\]\(([^)#]+)[^)]*\)", text) + re.findall(r'(?:src|srcset|href)="([^"#]+)', text):
        assert to.startswith(("https://", "mailto:")) or (doc.parent / to).exists(), to


def test_pictures_are_drawn_from_the_catalog():
    img = ROOT / "docs" / "img"
    spec = importlib.util.spec_from_file_location("draw", img / "draw.py")
    draw = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(draw)
    for name, picture in draw.pictures().items():
        assert (img / name).read_text(encoding="utf-8") == picture, f"{name} is out of date: python docs/img/draw.py"


@pytest.mark.parametrize("doc", DOCS, ids=lambda p: p.name)
def test_what_the_docs_use_exists(doc):
    text = doc.read_text()
    for name in re.findall(r'\.(?:do|can)\("(\w+)"', text) + re.findall(r"rivable do (\w+)", text):
        assert name in COMMANDS
    for names in re.findall(r'\.read\(([^)]*)\)', text) + re.findall(r"topics=\[([^\]]*)\]", text):
        assert all(n in READERS for n in re.findall(r'"(\w+)"', names))
    for names in re.findall(r"from rivable import ([\w, ]+)", text):
        assert all(hasattr(rivable, n.strip()) for n in names.split(","))


async def test_the_example_service(rivian, signed_in, tmp_path, monkeypatch):
    await signed_in.add_key(await signed_in.vehicle())
    monkeypatch.setenv("RIVABLE_KEYS", str(tmp_path / "keys.json"))
    FileStore().save(signed_in.keys)
    spec = importlib.util.spec_from_file_location("service", ROOT / "examples" / "service.py")
    service = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(service)
    async with TestClient(TestServer(service.make_app())) as c:
        assert (await (await c.get("/state")).json())["vehicle"] == "Truck"
        assert await (await c.post("/do/charge_limit", json={"value": 80})).json() == {"done": True, "why": ""}
        assert (await c.post("/do/charge_limit", json={"value": 20})).status == 400
        assert (await c.post("/do/unlock")).status == 403 and (await c.post("/do/nope")).status == 404
    assert len(rivian.sent) == 1
