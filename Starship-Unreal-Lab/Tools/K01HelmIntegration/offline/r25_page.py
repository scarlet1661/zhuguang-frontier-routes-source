"""Insert or replace the R25 job entry in the shared handoff page."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "Tools/Workflow"))
from shared_markdown import replace_section, insert_before

LAB = Path(__file__).resolve().parents[3]
PAGE = LAB / "Docs/开发交接/当前.md"
LOG = LAB.parent / "Starship-Interior/docs/并行开发.md"

ENTRY = (
    "MAIN1015 · 红隼 R25 材质归族与细节补充。在已验收的 R24 A 上，把 38 个改件重新归入三族真实工艺："
    "舱壁与内衬为暖灰玻璃钢饰面＋深橄榄凹陷＋香槟色压条＋压缩密封条；仪表罩保留仪表族；"
    "操纵件统一为石墨蓝铸漆＋炭黑橡胶＋拉丝镍。风口围框恢复与壁面同族，主屏提手根座与握把改为操纵族，"
    "遮光檐压条由亮铝改为香槟压条。新增门槛踏磨条（4 颗沉头固定，高出原门槛 0.45 mm）与 4 个座轨端挡。"
    "材质重排不改任何已验件的逐点位置/法线/UV；新件与全场景、门扫掠均零相交，行走胶囊最小余量 32.9 cm。"
    "源 Automation/Evidence/K01HelmOffline/R25/K01-R25.blend，对比图 r24-r25-unified.jpg。"
    "回装 native-r25 与普通客户端实拍进行中；桌面仍 R22。"
    "学校 027《舱内设备铭牌与维修记录》已发布并试领；DeepSeek 005 方法题回执已到；Gemini R25 材质合并审计已发送。"
)

LOG_ENTRY = (
    "## MAIN1015 · 红隼 R25 驾驶舱材质归族与细节（隔离）\n\n"
    "在 R24 A 的基础上统一材质族：舱壁、内衬、顶棚、门套与侧壁用暖灰玻璃钢饰面、深橄榄凹陷、"
    "香槟压条和压缩密封条；仪表罩保留仪表族；提手与根座、遮光檐压条并入操纵族。"
    "新增门槛踏磨条与四个座轨端挡。逐点验证材质重排未改几何，新件与门扫掠零相交。"
    "源与证据见 Starship-Unreal-Lab/Automation/Evidence/K01HelmOffline/R25。桌面仍 R22。\n\n"
)

raw = PAGE.read_bytes()
if "MAIN1015 · 红隼 R25".encode() in raw:
    replace_section(PAGE, "MAIN1015 · 红隼 R25", "MAIN1014 · 红隼 R24", ENTRY + "\n\n")
else:
    insert_before(PAGE, "MAIN1014 · 红隼 R24", ENTRY + "\n\n", identity="MAIN1015 · 红隼 R25")

raw = LOG.read_bytes()
if "## MAIN1015 · 红隼 R25".encode() in raw:
    replace_section(LOG, "## MAIN1015 · 红隼 R25", "## MAIN1014 · 红隼驾驶舱 r3", LOG_ENTRY)
else:
    insert_before(LOG, "## MAIN1014 · 红隼驾驶舱 r3", LOG_ENTRY, identity="## MAIN1015 · 红隼 R25")
print("updated")
