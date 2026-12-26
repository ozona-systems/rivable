"""A small service on top of rivable: one vehicle's state and commands over HTTP. For your own machine:
it has no sign-in.

    rivable login && rivable setup
    python examples/service.py
    curl localhost:8765/state
    curl -X POST localhost:8765/do/charge_limit -d '{"value": 80}'
"""

from aiohttp import web

from rivable import COMMANDS, Cloud, FileStore, Hub, RivableError

HUB = web.AppKey("hub", Hub)


async def state(request):
    hub = request.app[HUB]
    return web.json_response({"vehicle": hub.vehicle.name, "signed_out": hub.signed_out, "state": hub.state})


async def do(request):
    name = request.match_info["name"]
    if name not in COMMANDS:
        raise web.HTTPNotFound(text=f"no command called {name}")
    if COMMANDS[name].opens:
        raise web.HTTPForbidden(text="this example doesn't unlock or open anything")
    value = (await request.json()).get("value") if request.can_read_body else None
    try:
        out = await request.app[HUB].do(name, value)
    except (RivableError, ValueError) as e:
        return web.json_response({"done": False, "why": str(e)}, status=400)
    return web.json_response({"done": out.done, "why": out.why})


async def vehicle(app):
    async with Cloud(FileStore()) as cloud, Hub(cloud, await cloud.vehicle()) as hub:
        app[HUB] = hub
        yield


def make_app():
    app = web.Application()
    app.cleanup_ctx.append(vehicle)
    app.add_routes([web.get("/state", state), web.post("/do/{name}", do)])
    return app


if __name__ == "__main__":
    web.run_app(make_app(), host="127.0.0.1", port=8765)
