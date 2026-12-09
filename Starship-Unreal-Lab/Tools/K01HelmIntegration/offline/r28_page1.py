"""Correct the R26/R27 handoff wording after the read-only review and add the R28 repair entry."""
from pathlib import Path
import sys

LAB = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(LAB / "Tools/Workflow"))
from shared_markdown import atomic_write

PAGE = LAB / "Docs/开发交接/当前.md"


def swap(raw, old, new):
    old, new = old.encode(), new.encode()
    if new in raw:
        return raw
    if raw.count(old) != 1:
        raise SystemExit("anchor changed: " + old.decode()[:40])
    return raw.replace(old, new)


raw = PAGE.read_bytes()
page = swap(raw, "MAIN1016 · 红隼 R26 细节补充（离线）。", "MAIN1016 · 红隼 R26 细节补充（已烹制，未单独实拍）。")
page = swap(page, "（每颗自带槽口子件，按同组搭接白名单核过）",
            "（槽口子件当时漏列变更清单，没有随 R26/R27 进游戏，客户端里头部中心是约 5.6 mm 的孔；R28 已补，见 MAIN1018）")
page = swap(page, "没有单独实拍，其件随 R27 实拍一并出现。",
            "没有单独实拍；R27 实拍里紧固件与提手套只在远景可见，坐垫包边未入镜。")
page = swap(page, "行走胶囊最小 150.6 cm。源 Automation/Evidence/K01HelmOffline/R27/K01-R27.blend",
            "新件到进舱直线（y=0）胶囊轴线采样点最近 150.6 cm，扣除半径 32 cm 后表面余量约 118.6 cm；"
            "只测三角面相交，不测包含、悬空与烹制碰撞。源 Automation/Evidence/K01HelmOffline/R27/K01-R27.blend")
page = swap(page, "本轮没有帧时间数据，性能影响未测。桌面仍 R22。",
            "本轮没有帧时间数据，性能影响未测。个人 Max 已审实机图（ZG-ART-K01-R27-CLIENT）：三组件读作实体，"
            "储物斗在正座最成立，琥珀环不突兀；他指出灭火瓶偏小偏高、铭牌空白、右舷托台下方立面显空，"
            "开关板“超出安装板”经尺寸核对不成立（板高 14 cm、开关板 8.4 cm 居中）。"
            "只读审查确认 R27 结论成立，并查出 R26 槽口漏列、自检白名单偏宽等问题，处理见 MAIN1018。桌面仍 R22。")
anchor = "MAIN1017 · 红隼 R27 舷台与门侧设备（实体建模）。".encode()
entry = ("MAIN1018 · 红隼 R28 紧固件修补（只增件）。把 8 个已存在却漏列的 R26 槽口子件写进变更清单，并给每颗紧固件的"
         "驱动孔加一个闭合孔底，共 16 条新增、不改任何已装件。r28_check.py 改为逐件精确搭接规则（R27 只有四个安装件可碰各自"
         "安装面，螺柱不再放行），逐对记录同组搭接，新增“R26–R28 集合内可渲染件必须全部在原生清单或本轮清单里”的完整性检查，"
         "并对 17 个 R27 件复核；check.json 的 scope 写明不测包含、悬空与穿入深度。已知遗留：R26 的 4 颗外侧紧固件距内衬板边仅 "
         "1 cm，槽口条碰到板边翻边，只增件轮次无法移动，需在从 R25 原生基线重建的轮次里改；坐垫前缘包边与坐垫同材质，"
         "近景也几乎看不出；手电底缘陷入斗底约 1.2 mm。r28_native.py 恢复“改件必须有 slots 记录”的强断言并在回执写入脚本哈希。"
         "源 Automation/Evidence/K01HelmOffline/R28/K01-R28.blend（2e4ebe12b33f）。").encode()
if "MAIN1018 · ".encode() not in page:
    if page.count(anchor) != 1:
        raise SystemExit("R27 entry moved")
    page = page.replace(anchor, entry + b"\r\n\r\n" + anchor)
if page != raw:
    atomic_write(PAGE, page, expected=raw)
print("page", page != raw)
