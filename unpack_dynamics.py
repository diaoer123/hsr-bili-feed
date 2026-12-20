"""One-time restore of exact LF bytes for hosted experiment, never called by production."""
import pathlib
root=pathlib.Path(__file__).resolve().parents[1]
raw=bytes.fromhex("".join((root/"diagnostics"/"dynamics-payload-hex.txt").read_text(encoding="ascii").split()))
assert raw.startswith(b'"""Test pipeline:') and b'DEFAULT_SOURCE=' in raw
(root/"dynamics_feed.py").write_bytes(raw)
