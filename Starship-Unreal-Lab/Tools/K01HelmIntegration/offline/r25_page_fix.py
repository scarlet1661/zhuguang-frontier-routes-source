"""Fix the R25 handoff line: literal parens and the exact object counts."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "Tools/Workflow"))
from shared_markdown import atomic_write

PAGE = Path(__file__).resolve().parents[3] / "Docs/开发交接/当前.md"
raw = PAGE.read_bytes()
fixed = raw.replace(b"K01-R25.blend\\uff0857741a30e5dc\\uff09", "K01-R25.blend（57741a30e5dc）".encode())
fixed = fixed.replace("把 38 个改件重新归入三族真实工艺".encode(), "把 36 个改件重新归入三族真实工艺".encode())
if fixed == raw:
    raise SystemExit("nothing changed")
atomic_write(PAGE, fixed, expected=raw)
print("ok")
