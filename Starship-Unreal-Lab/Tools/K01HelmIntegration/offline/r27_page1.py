"""Insert the R27 offline record at the top of the active handoff entries."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "Tools/Workflow"))
from shared_markdown import atomic_write

PAGE = Path(__file__).resolve().parents[3] / "Docs/开发交接/当前.md"
raw = PAGE.read_bytes()
anchor = "MAIN1016 · 红隼 R26 细节补充（离线）。".encode()
entry = ("MAIN1017 · 红隼 R27 舷台与门侧设备（实体建模）。先用 r27_survey.py 对 11 个机位做“可见采样 × 建模粗细”普查"
         "（R26/survey.json），空面集中在两侧舷台朝驾驶员的素板 Sidewall | folded deck return.001/.006 与后隔壁门侧上方。"
         "在 R26（d450adcbdc86）上新增 17 个闭合实体件、9696 个三角面、不改任何既有件：左舷台带四道护弓的三拨杆开关板"
         "（六角衬套、蝙蝠杆、铭牌、沉头螺钉）；右舷台深拉储物斗（卷边、毡衬、安装耳）内放滚花手电、航线记事本和铅笔；"
         "左后隔壁门侧挂架手提灭火瓶（瓶体、阀体、压力表、喷口、提把与压把、拉环、两道快卸箍、托架）。全部只用已装机的饰面。"
         "两组舷台件沿板后移以让开原有沉头螺柱。r27_check.py：零意外接触，仅与各自安装面搭接，两扇滑门 0/47.5/95 cm 零相交，"
         "行走胶囊最小 150.6 cm。源 Automation/Evidence/K01HelmOffline/R27/K01-R27.blend（b10c61aea376），"
         "同机位对照 r26-r27-equipment.jpg；Drive 副本 K01-R27-b10c61aea376.blend 已核 SHA。"
         "R26 已在 native-r26 完成导入、重开复核与烹制（未单独实拍），作为 native-r27 的基线；"
         "重开复核脚本改为通用的 native_reopen_round.py。").encode()
if entry in raw:
    print("already")
elif raw.count(anchor) == 1:
    atomic_write(PAGE, raw.replace(anchor, entry + b"\r\n\r\n" + anchor), expected=raw)
    print("ok")
else:
    raise SystemExit("anchor moved")
