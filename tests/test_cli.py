import json

import pytest

from rivable import Cloud, FileStore, cli


async def go(cloud, *argv):
    return await cli.run(cli.parser().parse_args(argv), cloud)


@pytest.fixture
async def disk(rivian, tmp_path, monkeypatch):
    monkeypatch.setattr(cli.getpass, "getpass", lambda _: "right")
    monkeypatch.setattr("builtins.input", lambda _: "me@example.com")
    return lambda: Cloud(FileStore(tmp_path / "keys.json"))


async def test_from_signing_in_to_signing_out(rivian, disk, capsys):
    await go(disk(), "login")
    await go(disk(), "setup", "--no-pair")
    await go(disk(), "vehicles")
    assert "Truck  2022 R1T  key added, not paired" in capsys.readouterr().out
    rivian.paired.add("identity-0")
    await go(disk(), "setup")
    assert "already paired" in capsys.readouterr().out
    assert await go(disk(), "do", "defrost_on") == 0
    assert "Done." in capsys.readouterr().out
    await go(disk(), "logout")
    assert not rivian.phones and disk().keys.user_session == ""


async def test_opening_something_takes_a_yes(rivian, disk):
    await go(disk(), "login")
    await go(disk(), "setup", "--no-pair")
    with pytest.raises(ValueError, match="--yes"):
        await go(disk(), "do", "unlock")
    assert rivian.sent == []
    assert await go(disk(), "do", "unlock", "--yes") == 0


async def test_status(rivian, disk, capsys):
    await go(disk(), "login")
    rivian.said = {"charging.session.soc_slider": "CFU="}
    capsys.readouterr()
    await go(disk(), "status", "charge_limit")
    assert json.loads(capsys.readouterr().out) == {"charge_limit": {"percent": 85}}


def test_commands_needs_no_account(capsys):
    cli.main(["commands"])
    assert "charge_limit" in capsys.readouterr().out
