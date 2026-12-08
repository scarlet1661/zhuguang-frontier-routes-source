"""Author-only next milestone. No gameplay or installed program mutation."""
import hashlib, json, sys
from pathlib import Path
LAB = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LAB/'Tools'))
from Workflow import shared_markdown as md

def main():
    task = 'MAIN436'
    refs = [
        'Docs/总体策划.md', 'Docs/文案评审/玩家界面文案必读.md',
        'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerEconomy.cpp',
        'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerColdChain.cpp',
        'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerWorkbench298.inl',
        'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerViewTrade.cpp',
    ]
    hashes = {p: hashlib.sha256((LAB/p).read_bytes()).hexdigest() for p in refs}
    contract = {
        'task':task, 'status':'author-proposal-authorized', 'gameplayEnabled':False,
        'purpose':'下一阶段K-01双专长的选择与代价；先用现有船，不增加新船或武器树。',
        'main':'通用货运／冷链运输：复用F2升级控件的完整可点击选择、报价、取消、拒写重试与结果样板。',
        'backup':'同一K-01货舱的两张二维配置示意，标可用货位和拟议设备占用，不制作正式模型。',
        'sourceHashes':hashes,
        'existingOnly':{'capacityFormula':'24 + 4 * holdLevel; level 0..2',
            'failureWarmRateCPerSec':[0.18,0.12,0.08],
            'upgrades':'hold / insulation / reliability are existing independent upgrades, not mutually-exclusive specializations',
            'pricing':'Use current UpgradeQuote for existing examples only; do not use it as an approved new-specialization price.'},
        'directions':[
            {'id':'freight','label':'通用货运','benefit':'可用货位与大宗运输','cost':'冷链容错优势留给冷链方案，精确规则待工程'},
            {'id':'cold_chain','label':'冷链运输','benefit':'故障期间的冷藏容错','cost':'拟议额外设备占用可用货位，精确规则待工程'}],
        'plannedFields':{'profileId':None,'payloadCapacityU':None,'failureWarmRateCPerSec':None,
            'installPartsU':None,'installPriceCR':None,'switchAllowed':None,'compatibility':None},
        'fieldPolicy':'All new values/rules are engineering-pending. null fields are hidden in player pictures; engineering notes carry gaps. Never display guessed prices, returns, fixed balances or a fake successful production transaction.',
        'scope':['existing F2 upgrade layout and typeface; concise comparison in one location',
            'existing cargo/cooling references only; conceptual occupancy must be labelled in author notes',
            'no runtime code, save format, physical mount, hull, collision or cargo route change',
            'no new ship, PBR set, long animation, screenshot copying or repeated frozen export'],
        'deliverable':'Starship-Interior/artifacts/gameplay-art/ART-UI-13-ship-specialization-v1/staging-p0',
        'minimum':['editable HTML and sources','field-mapping.json with source/planned distinction',
            'one local data fixture; repeat/interrupt/retry paths do not double-apply',
            'at most 3 unannotated representative frames per resolution at 720p and 1080p',
            'two small reusable layout SVGs as backup; no blocking main delivery',
            'README with unresolved engineering decisions; SHA256SUMS and manifest'],
        'limits':{'gpu':False,'longRender':False,'maxAttemptsPerVisualIssue':2,'previewFramesTotal':6},
        'acceptance':['one glance identifies selected configuration, benefit, cost and action',
            'no repeated explanatory paragraphs, technical notes or provisional fixed values in player view',
            'unknown price cannot confirm an actual charge; draft click-through is clearly separated from installed gameplay',
            'all original frozen resources remain byte-identical; backup is original editable diagram only'],
        'stop':'主项完成即交；缺正式数值只完成对应布局/接口，不猜数值，不等GPU。两次同方向无收益停止。',
        'cleanup':'仅清本轮已结束可再生临时产物；遵循CleanupScope先Plan后Apply，保留源、交付、必要失败证据和有效回退。',
        'unrealVerified':False,'gpuVerified':False,'installed':False,
    }
    path = LAB/'Docs/ArtContracts/ART-UI-13-ship-specialization-main436.json'
    assert not path.exists(), 'Do not overwrite a released contract'
    path.write_bytes((json.dumps(contract,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
    block = '''## MAIN436 · K-01 双专长选择与配置样板（Codex，2026-11-10，作者任务）

用户要求给Claude安排下一项；已先在聊天交代主要任务与备用。长期主线继续探索→地区恢复→经营→船舶专长；本条不代表MAIN435已经发布。MAIN435普通候选720p经营/补给/三进程恢复已通过，但恢复后原图仍被作业页遮住，已修验收器显式切F1并等待短通知消退，normal-r2增量封包中；原生业务证据复用，旧原图保留，桌面/编辑器仍434。

**给Claude**：按 `Docs/ArtContracts/ART-UI-13-ship-specialization-main436.json` 做K-01“通用货运／冷链运输”可点击样板。复用F2升级页、控件与货舱图，主要交选择→报价→取消/保存失败重试→结果；备用为同一货舱两张二维配置示意。通用侧重可用货位，冷链侧重容错并提出设备占位代价，不能画成全面升级。现装三个升级彼此独立，不能误称已实现互斥专长；新容量、报价、材料、切换和互斥规则为null，玩家图隐藏，工程说明单列。现装容量24+4×holdLevel、隔热0.18/0.12/0.08仅作基线，不是新方案数值批准。

新目录ART-UI-13-ship-specialization-v1/staging-p0；HTML/可编辑源/字段映射/清单，一次交付。各分辨率最多三张代表图，二维备用不拖延主项。无GPU、长片、新船精模或PBR套图；不改船体、碰撞、装卸、正式UI代码、存档、Unity与旧冻结包。主项完成即交，两次无收益停止；结束按作用范围清理可再生临时物。中继阵列无作者返修或重包；N374-01仍随实际UI-11交付合并。

'''
    for p in (LAB/'Docs/ArtRequests.md', LAB.parent/'Starship-Interior/docs/并行开发.md'):
        md.insert_before(p,'## MAIN435 · 寂静中继站持久恢复',block,identity='## MAIN436 · K-01 双专长选择与配置样板')
    inventory=LAB/'Docs/美术资源与优化清单.md'
    before=inventory.read_bytes()
    title=before.split(b'\r\n',1)[0]
    note=md.crlf('\n\nMAIN436当前作者任务：K-01通用货运／冷链运输双专长样板；备用为同船两张二维货舱配置示意。边界见ArtContracts/ART-UI-13-ship-specialization-main436.json。新数值与互斥规则待工程，不把已有独立升级画成已实现的新玩法，不改船体或正式代码。MAIN435阵列包已齐，无需重做。\n')
    md.atomic_write(inventory,title+note+before[len(title):],expected=before)
    print(path)

if __name__=='__main__':main()
