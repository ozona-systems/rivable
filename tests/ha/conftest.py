import sys
from pathlib import Path

import pytest

import custom_components

ROOT = Path(__file__).parents[2]
sys.path.insert(0, str(ROOT / "tests"))
custom_components.__path__ = [str(ROOT / "custom_components")]        # the test kit loads an empty one of its own first


@pytest.fixture(autouse=True)
def ours(enable_custom_integrations):
    return


@pytest.fixture
async def rivian(hass, socket_enabled, monkeypatch):
    from aiohttp.test_utils import TestServer
    from fake_rivian import FakeRivian

    from rivable import cloud, live, truck
    r = FakeRivian()
    async with TestServer(r.app()) as s:
        monkeypatch.setattr(cloud, "GATEWAY", str(s.make_url("/graphql")))
        monkeypatch.setattr(live, "URL", str(s.make_url("/live")))
        monkeypatch.setattr(truck, "RETRY_S", (0.01,))
        yield r
