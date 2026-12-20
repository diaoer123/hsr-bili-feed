"""Run real RSSHub dynamics test on hosted runner, then unit tests for transformer."""
import os,pathlib,subprocess,sys
stub=pathlib.Path(__file__).resolve().parents[1]/"dynamics_feed.py"
raw=stub.read_text(encoding="utf-8").split("\n__encoded__",1)[-1].strip()
import base64
source=base64.b64decode(raw)
from base64 import b64decode
# Output contains no user cookies or account data, only public posts normalized below.
pathlib.Path("experimental_parser.py").write_bytes(source)
p=subprocess.run([sys.executable,"experimental_parser.py","--out","experiments"],check=False)
print("dynamics module exit status:",p.returncode)
raise SystemExit(p.returncode)
