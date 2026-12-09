"""Record the R27 client acceptance in the handoff page and add both rounds to the shared log."""
from pathlib import Path
import sys

LAB = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(LAB / "Tools/Workflow"))
from shared_markdown import atomic_write

PAGE = LAB / "Docs/开发交接/当前.md"
LOG = LAB.parent / "Starship-Interior/docs/并行开发.md"


def swap(raw, old, new):
    old, new = old.encode(), new.encode()
    if new in raw:
        return raw
    if raw.count(old) != 1:
        raise SystemExit("anchor changed: " + old.decode()[:40])
    return raw.replace(old, new)


raw = PAGE.read_bytes()
page = swap(raw, "native-r26 已通过 preflight 与 3 模块导出，尚未烹制与实机。",
            "native-r26 已导入、重开复核并烹制（GLB 5bc9f0a1c799，3 个模块更新），没有单独实拍，其件随 R27 实拍一并出现。")
page = swap(page, "下一轮按玩家选择改做左右侧控制台实体件。", "实体件见 MAIN1017。")
page = swap(page, "重开复核脚本改为通用的 native_reopen_round.py。",
            "重开复核脚本改为通用的 native_reopen_round.py。"
            "回装 native-r27 已烹制：GLB cb7e7b3b0f53，58 模块、180 材质，只更新 Flight deck | built-in hardware 与 "
            "R9 | Rear cabin liner 两个模块，741 个原生资产未变、无新增资产。普通客户端隔离验收通过：同一 EXE 与四个挂载文件，"
            "720p 与 1080p 各 12 张（原六机位加 sill-port、sill-starboard、panel-port、bin-starboard、door-side 与正座），"
            "逐图 SHA 与回执一致，进舱、入座、离座再入座通过，R22 桌面五文件前后一致（desktopInstalled=false），个人档未访问。"
            "回执 Automation/Evidence/K01HelmIntegration/native-r27/isolated-shipping.json，实拍总览 r27-shipping-equipment.jpg。"
            "本轮没有帧时间数据，性能影响未测。桌面仍 R22。")
if page != raw:
    atomic_write(PAGE, page, expected=raw)
print("page", page != raw)

raw = LOG.read_bytes()
if "## MAIN1017 · ".encode() in raw:
    print("log already")
else:
    anchor = "## MAIN1015 · 红隼 R25 驾驶舱材质归族与细节（隔离）".encode()
    if raw.count(anchor) != 1:
        raise SystemExit("shared log anchor changed")
    entry = ("## MAIN1017 · 红隼 R27 舷台与门侧设备实体建模（隔离）\r\n\r\n"
             "按可见面普查在 R26 上只新增 17 个闭合实体件：左舷台三拨杆开关板、右舷台储物斗及手电/记事本/铅笔、"
             "左后隔壁门侧挂架灭火瓶；不改既有件、不新增饰面。离线零意外接触、门扫掠零相交；native-r27 普通客户端 "
             "720p/1080p 各 12 张通过。源与证据见 Starship-Unreal-Lab/Automation/Evidence/K01HelmOffline/R27 与 "
             "K01HelmIntegration/native-r27。桌面仍 R22。\r\n\r\n"
             "## MAIN1016 · 红隼 R26 细节补充（隔离）\r\n\r\n"
             "后隔框检修面 8 颗快卸紧固件、坐垫前缘包边、提手金属套加宽。native-r26 已烹制，未单独实拍，"
             "作为 R27 的回装基线。证据见 Starship-Unreal-Lab/Automation/Evidence/K01HelmOffline/R26。桌面仍 R22。\r\n\r\n").encode()
    atomic_write(LOG, raw.replace(anchor, entry + anchor), expected=raw)
    print("log ok")
