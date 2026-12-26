# rivable — read this first

A Python client for the Rivian **Parallax** signed-command layer — your own vehicle, your own enrolled key.

## Rules
1. **Build from the protocol, never decompiled app source.** `docs/PROTOCOL.md` is the reference.
2. **Tests for everything.** `python -m pytest -q` passes before a push.
3. **Typed commit subjects**: `feat:` · `fix:` · `docs:` · `test:` · `chore:` · `refactor:` · `perf:` · `ci:`
4. **Docs are short and plain.**

## Layout
| | |
|---|---|
| `src/rivable/protocol.py` | the wire format: build a command, decode the truck's answer and readings |
| `src/rivable/signing.py` | the enrolled-key signing (ECDH → HKDF → HMAC) |
| `docs/PROTOCOL.md` | the full command and state surface |
| `tests/` | the suite |
