"""Record the R28 client acceptance, refresh the storage line and add R28 to the shared log."""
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
page = swap(raw, "源 Automation/Evidence/K01HelmOffline/R28/K01-R28.blend（2e4ebe12b33f）。",
            "源 Automation/Evidence/K01HelmOffline/R28/K01-R28.blend（2e4ebe12b33f），Drive 副本 K01-R28-2e4ebe12b33f.blend 已核 SHA。"
            "回装 native-r28（基线 native-r27）已烹制：GLB 5419893d9fd1，只更新 Cabin | lining, side services and window header "
            "一个模块，742 个原生资产未变、无新增；原生清单里现有 8 个槽口与 8 个孔底。普通客户端隔离验收通过：720p 与 1080p 各 15 张"
            "（R27 的 12 个机位加 fastener、cushion-front、joint），逐图 SHA 与回执一致，进舱、入座、离座再入座通过，"
            "R22 桌面五文件前后一致，个人档未访问。回执 Automation/Evidence/K01HelmIntegration/native-r28/isolated-shipping.json。"
            "实机近景 fastener.png 里槽口与孔底可见；cushion-front.png 里包边仍分辨不出。native-r28 是当前累计候选"
            "（R25＋R26＋R27＋R28），桌面仍 R22，发布需玩家确认。下一轮候选：灭火瓶放大并下移、铭牌刻字（等学校 027）、"
            "右舷托台下方立面、外侧紧固件移位；后两项与灭火瓶改形都要从 native-r25 重建累计轮次。")
page = swap(page, "本机没有 git/gh 可执行文件，源码改由 Tools/Workflow/publish_sources_api.py 经 GitHub REST 推送并回读校验："
                  "main 7c86f391d5b2，15417 个文件、69 个变更、2 个已移动文档删除，回执 Automation/Evidence/SourcePublish/github-main.json。"
                  "R23–R26 的 .blend 均以",
            "本机没有 git/gh 可执行文件，源码改由 Tools/Workflow/publish_sources_api.py 经 GitHub REST 推送并回读校验，"
            "最近一次推送的 main 与文件数以回执 Automation/Evidence/SourcePublish/github-main.json 为准。"
            "R23–R28 的 .blend 均以")
if page != raw:
    atomic_write(PAGE, page, expected=raw)
print("page", page != raw)

raw = LOG.read_bytes()
if "## MAIN1018 · ".encode() in raw:
    print("log already")
else:
    anchor = "## MAIN1017 · 红隼 R27 舷台与门侧设备实体建模（隔离）".encode()
    if raw.count(anchor) != 1:
        raise SystemExit("shared log anchor changed")
    entry = ("## MAIN1018 · 红隼 R28 紧固件修补（隔离）\r\n\r\n"
             "只读审查查出 R26 的 8 个紧固件槽口漏列变更清单、未进游戏。R28 只增件补入槽口与孔底，自检改为逐件精确搭接规则"
             "并加清单完整性检查。native-r28 普通客户端 720p/1080p 各 15 张通过，是当前累计候选。已知遗留：外侧 4 颗紧固件"
             "距板边 1 cm、坐垫包边不可辨。证据见 Starship-Unreal-Lab/Automation/Evidence/K01HelmOffline/R28 与 "
             "K01HelmIntegration/native-r28。桌面仍 R22。\r\n\r\n").encode()
    atomic_write(LOG, raw.replace(anchor, entry + anchor), expected=raw)
    print("log ok")
