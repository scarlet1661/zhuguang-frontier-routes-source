"""Insert the R26 offline record and the discarded R27 experiments into the handoff page."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "Tools/Workflow"))
from shared_markdown import atomic_write

PAGE = Path(__file__).resolve().parents[3] / "Docs/开发交接/当前.md"
raw = PAGE.read_bytes()
anchor = "MAIN1015 · 红隼 R25 材质归族与细节补充。".encode()
entry = ("MAIN1016 · 红隼 R26 细节补充（离线）。在 R25 A 上新增 8 颗后隔框检修面沉头快卸紧固件（每颗自带槽口子件，"
         "按同组搭接白名单核过）、坐垫前缘缝线包边（补 Tailored cover cm 厘米 UV 层，导出器才认）、两只提手金属套加宽（仅材质）。"
         "共 11 条变更、零新增外部接触、两扇滑门扫掠零相交、行走胶囊最小 104.65 cm。源 "
         "Automation/Evidence/K01HelmOffline/R26/K01-R26.blend（d450adcbdc86），离线 6 机位对照 r25-r26-detail.jpg；"
         "Drive 副本 K01-R26-d450adcbdc86.blend。native-r26 已通过 preflight 与 3 模块导出，尚未烹制与实机。"
         "R27 两次试做均未采用：风口锁环在近景出现折面并被原有杯口挡住，顶棚模压筋在实拍中过暗；两者已撤，"
         "下一轮按玩家选择改做左右侧控制台实体件。").encode()
if entry in raw:
    print("already")
elif raw.count(anchor) == 1:
    atomic_write(PAGE, raw.replace(anchor, entry + b"\n\n" + anchor), expected=raw)
    print("ok")
else:
    raise SystemExit("anchor moved")
