"""What has to be kept between runs, and where. A Store is anything with load() -> Keys | None and save(keys), so a service
can keep them in its own vault instead.
"""

import json
import os
import tempfile
from dataclasses import asdict, dataclass, fields
from pathlib import Path
from typing import Protocol


@dataclass
class Keys:
    """The session with Rivian, and the phone key that signs commands. All of it is secret."""
    csrf: str = ""
    app_session: str = ""
    user_session: str = ""
    private_key: str = ""           # PEM

    def __repr__(self):             # never in a log or a traceback
        return f"Keys(signed_in={bool(self.user_session)}, phone_key={bool(self.private_key)})"

    @classmethod
    def from_dict(cls, d):
        return cls(**{f.name: str((d or {}).get(f.name) or "") for f in fields(cls)})

    def to_dict(self):
        return asdict(self)


class Store(Protocol):
    def load(self) -> Keys | None: ...

    def save(self, keys: Keys) -> None: ...


class MemoryStore:
    def __init__(self, keys=None):
        self.keys = keys

    def load(self):
        return self.keys

    def save(self, keys):
        self.keys = keys


class FileStore:
    """One JSON file only its owner can read. ~/.config/rivable/keys.json unless said, or $RIVABLE_KEYS"""

    def __init__(self, path=None):
        self.path = Path(path or os.environ.get("RIVABLE_KEYS") or Path.home() / ".config" / "rivable" / "keys.json")

    def load(self):
        try:
            return Keys.from_dict(json.loads(self.path.read_text()))
        except FileNotFoundError:
            return None

    def save(self, keys):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=self.path.parent)        # made 0600, then put in place whole
        try:
            with os.fdopen(fd, "w") as f:
                json.dump(keys.to_dict(), f)
            os.replace(tmp, self.path)
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise
