import pytest
from aiohttp.test_utils import TestServer
from fake_rivian import FakeRivian

from rivable import Cloud, MemoryStore, Truck, cloud, live, truck


@pytest.fixture
async def rivian(monkeypatch):
    r = FakeRivian()
    async with TestServer(r.app()) as s:
        monkeypatch.setattr(cloud, "GATEWAY", str(s.make_url("/graphql")))
        monkeypatch.setattr(live, "URL", str(s.make_url("/live")))
        monkeypatch.setattr(truck, "RETRY_S", (0.01,))
        yield r


@pytest.fixture
async def signed_in(rivian):
    async with Cloud(MemoryStore()) as c:
        assert await c.sign_in("me@example.com", "right")
        yield c


@pytest.fixture
async def the_truck(signed_in):
    return Truck(signed_in, await signed_in.add_key(await signed_in.vehicle()))
