"""Append the client review outcome to the R25 handoff line."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "Tools/Workflow"))
from shared_markdown import atomic_write

PAGE = Path(__file__).resolve().parents[3] / "Docs/开发交接/当前.md"
raw = PAGE.read_bytes()
anchor = "R24→R25 客户端对照 r24-r25-shipping.jpg。桌面仍 R22。".encode()
extra = ("个人 Max 客户端终审：正座提手可辨、未融进暗区；风口围框已同族；耳机鼠尾草色不必改。"
         "他指出的右门侧深色大面经同像素测量确认是既有阴影（R22 客户端 25,32,34／R24 7,9,8／R25 16,18,16，"
         "同点离线 75,79,77），该面是暖灰饰面的 R24 后隔壁内衬，不是材质错绑；门槛踏磨条需低机位才可见，"
         "已补离线近景 renders-57741a30e5dc/sill.png。桌面仍 R22。").encode()
new = anchor.replace("桌面仍 R22。".encode(), extra)
if new in raw:
    print("already")
elif raw.count(anchor) == 1:
    atomic_write(PAGE, raw.replace(anchor, new), expected=raw)
    print("ok")
else:
    raise SystemExit("anchor changed")
