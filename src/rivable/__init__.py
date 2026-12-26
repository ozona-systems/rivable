"""rivable — talk to your own Rivian over the Parallax signed-command layer.

Build and sign a command, send it through your authenticated Rivian session, and read the truck's own answer. See
docs/PROTOCOL.md for the full command and state surface.
"""

from .protocol import (
    ANSWERS,
    COMMANDS,
    PROGRESS,
    QUERY,
    SEND,
    STATE,
    answer,
    envelope,
    fields,
    limit,
    parked,
    signed,
)
from .signing import new_phone_key, shared_key

__version__ = "0.1.0"
__all__ = [
    "shared_key", "new_phone_key",
    "signed", "envelope", "limit", "answer", "parked", "fields",
    "COMMANDS", "ANSWERS", "PROGRESS", "SEND", "STATE", "QUERY",
    "__version__",
]
