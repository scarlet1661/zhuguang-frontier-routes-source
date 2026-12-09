"""Add the cumulative R29 round to the handoff page and the shared log; mark R26-R28 as superseded."""
from pathlib import Path
import sys

LAB = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(LAB / "Tools/Workflow"))
from shared_markdown import atomic_write

PAGE = LAB / "Docs/开发交接/当前.md"
LOG = LAB.parent / "Starship-Interior/docs/并行开发.md"

raw = PAGE.read_bytes()
anchor = "MAIN1018 · 红隼 R28 紧固件修补（只增件）。".encode()
entry = ("MAIN1019 · 红隼 R29 累计细节轮次（当前候选，取代 R26–R28）。玩家同意后从已验 R25（57741a30e5dc）重建，"
         "使已装件可以改：8 颗检修面紧固件做成带孔底与槽口的单个闭合件，外侧四颗内移到 y=192（离板边 5.5 cm）；两只提手金属套"
         "加宽（只改材质槽，带 slots 前后记录，几何摘要不变）；左舷台开关板与右舷台储物斗同 R27，手电抬离斗底；灭火瓶放大 1.25 倍"
         "（瓶径 10.5 cm）并改挂后隔壁抽屉下方压型板；新增右舷托台下方急救箱（两段式箱体、凸起十字、搭扣、束带）与应急斧"
         "（绝缘柄、锻造斧头、两只弹簧夹，让开板上三道百叶槽）；去掉实机看不出的坐垫包边。共 29 个新增闭合件加 2 处改材质，"
         "16672 个三角面，不新增饰面。r29_check.py 逐件精确搭接规则与清单完整性检查通过：零违规接触，滑门 0/47.5/95 cm 零相交，"
         "进舱直线胶囊表面余量最小 72.6 cm；只测三角面相交，不测包含、悬空、入座操作范围与烹制碰撞。"
         "源 Automation/Evidence/K01HelmOffline/R29/K01-R29.blend（bb26be4ae453），离线对照 r25-r29-equipment.jpg，"
         "Drive 副本 K01-R29-bb26be4ae453.blend 已核 SHA。回装 native-r29（基线 native-r25）已烹制：GLB 3eae7091c2d9，"
         "58 模块、180 材质，更新 5 个模块，738 个原生资产未变、无新增。普通客户端隔离验收通过：720p 与 1080p 各 15 张，"
         "逐图 SHA 与回执一致，回执含脚本哈希，进舱、入座、离座再入座通过，R22 桌面五文件前后一致，个人档未访问。"
         "回执 Automation/Evidence/K01HelmIntegration/native-r29/isolated-shipping.json，实拍总览 r29-shipping-equipment.jpg。"
         "未测：帧时间。未做：铭牌刻字（等学校 027）。桌面仍 R22，发布需玩家确认。"
         "派工：Gemini ZG-K01-R29-NATIVE-ROUND-PERF（回装流程收敛、性能静态证据与实测方案、被替代轮次磁盘清单）已送达；"
         "个人 Max ZG-K01-R30-WINDSCREEN-DECK-DETAIL（风挡区与甲板实体细节，基线 R29）已开工。native-r26/27/28 已被取代，"
         "大件待 Gemini 的磁盘清单交付后清理。个人 Max 的 ZG-TL26-CART-SERVICE-CREW-PERFORMANCE 已交齐（清单 332 项无误），"
         "按作者预览看过：方向可接受，上锁帧右腕后折与遮挡、左上臂挡手、预览眼位偏低三处待返修，握板改挂提议待定，尚未进客户端。").encode()
if "MAIN1019 · ".encode() not in raw:
    if raw.count(anchor) != 1:
        raise SystemExit("anchor moved")
    page = raw.replace(anchor, entry + b"\r\n\r\n" + anchor)
    for old in ("MAIN1018 · 红隼 R28 紧固件修补（只增件）。", "MAIN1017 · 红隼 R27 舷台与门侧设备（实体建模）。",
                "MAIN1016 · 红隼 R26 细节补充（已烹制，未单独实拍）。"):
        if page.count(old.encode()) != 1:
            raise SystemExit("heading moved: " + old)
        page = page.replace(old.encode(), (old[:-1] + "〔已被 MAIN1019 的 R29 取代，留作过程记录〕。").encode())
    atomic_write(PAGE, page, expected=raw)
    print("page ok")
else:
    print("page already")

raw = LOG.read_bytes()
if "## MAIN1019 · ".encode() in raw:
    print("log already")
else:
    anchor = "## MAIN1018 · 红隼 R28 紧固件修补（隔离）".encode()
    if raw.count(anchor) != 1:
        raise SystemExit("shared log anchor changed")
    entry = ("## MAIN1019 · 红隼 R29 累计细节轮次（隔离，当前候选）\r\n\r\n"
             "从已验 R25 重建并取代 R26–R28：紧固件改闭合件并内移、提手套加宽、舷台开关板与储物斗、放大并下移的灭火瓶、"
             "右舷托台下方急救箱与应急斧，共 29 个新增件加 2 处改材质。native-r29 普通客户端 720p/1080p 各 15 张通过。"
             "铭牌刻字等学校 027，帧时间未测。证据见 Starship-Unreal-Lab/Automation/Evidence/K01HelmOffline/R29 与 "
             "K01HelmIntegration/native-r29。桌面仍 R22。\r\n\r\n").encode()
    atomic_write(LOG, raw.replace(anchor, entry + anchor), expected=raw)
    print("log ok")
