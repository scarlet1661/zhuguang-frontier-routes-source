"""Close the R25 handoff line with the accepted client evidence."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "Tools/Workflow"))
from shared_markdown import atomic_write

PAGE = Path(__file__).resolve().parents[3] / "Docs/开发交接/当前.md"
raw = PAGE.read_bytes()
old = "普通客户端 720p/1080p 已排队实拍；桌面仍 R22。".encode()
new = ("普通客户端隔离验收已通过：同一 EXE 与四个挂载文件，720p 与 1080p 各七张同机位实拍，"
       "逐图 SHA 与回执一致，进舱/入座/离座再入座通过，R22 桌面五文件未变（desktopInstalled=false）。"
       "回执 Automation/Evidence/K01HelmIntegration/native-r25/isolated-shipping.json，"
       "R24→R25 客户端对照 r24-r25-shipping.jpg。桌面仍 R22。").encode()
if new in raw:
    print("already")
elif raw.count(old) == 1:
    atomic_write(PAGE, raw.replace(old, new), expected=raw)
    print("ok")
else:
    raise SystemExit("handoff sentence changed")
