"""Record the cooked R25 identity on the handoff page (idempotent)."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "Tools/Workflow"))
from shared_markdown import atomic_write

PAGE = Path(__file__).resolve().parents[3] / "Docs/开发交接/当前.md"
raw = PAGE.read_bytes()
old = "回装 native-r25 与普通客户端实拍进行中；桌面仍 R22。".encode()
new = ("回装 native-r25 已烹制并通过重开复核：源 57741a30e5dc，GLB 667fd6cef3e3，58 模块、180 材质，"
       "737 个原生资产未变、6 个模块更新。普通客户端 720p/1080p 已排队实拍；桌面仍 R22。").encode()
if new in raw:
    print("already")
elif raw.count(old) == 1:
    atomic_write(PAGE, raw.replace(old, new), expected=raw)
    print("ok")
else:
    raise SystemExit("handoff sentence changed")
