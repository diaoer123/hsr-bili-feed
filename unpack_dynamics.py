import pathlib
root=pathlib.Path(__file__).resolve().parent
raw=bytes.fromhex("".join((root/"dynamics-payload-hex.txt").read_text(encoding="ascii").split()))
assert raw.startswith(b'"""Test pipeline:') and b'DEFAULT_SOURCE=' in raw
(root/"dynamics_feed.py").write_bytes(raw)
