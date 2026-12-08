"""Record acceptance without modifying immutable author packages."""
import json
from pathlib import Path
from review import LAB, ROOT, PKG, SHA, PREV, PREV_SHA, OUT, read, sha, verify, record, write

def main():
    resources = read(OUT/'resources.json')
    browser = read(OUT/'browser/r4-shots.json')
    independent = read(OUT/'independent/independent.json')
    assert resources['passed'] and browser['passed'] and independent['passed']
    assert browser['checks'] == 104 and len(independent['checks']) == 32
    assert len(verify(PKG,SHA)) == 36 and len(verify(PREV,PREV_SHA)) == 62
    old = LAB/'Automation/Evidence/Session365/followup-sources.json'
    current = read(old)
    current['task'] = 'MAIN366'
    current['sourceReadme'] = str(PKG/'r4-fields.md')
    current['supersedes'] = {'path':str(old),'sha256':sha(old),'reason':'Correct the 720p console classification; old evidence is retained.'}
    current['available'][1] = {'gap':'720轮机员完工后的诊断台（非接手前）',
        'frames':['return-crew-console.png'],'scope':'限功运行、右推进83%·临修、无可执行操作；不得替代接手前或接手后操作台',
        'sha256':'cd491782f54f0c3f99699c63d6b43b45923365bfa6a57098c6b758b4861bbeeb'}
    current['stillMissingShippingViews'] = [
        '720原生接手前诊断台；当前c-console-720为1080缩放',
        '两档c-taken接手后诊断台；当前为声明范围内派生',
        '本航次石脊着陆、交付拒写、卸货过程及归位（自修/派人各自同档）',
        '派人档离港预留工资的当时画面',
        '买包成功后的F2补给页、自修诊断台、首次雇佣页、展开BR-001结算单',
        '买包后/临修后/作业中/交付失败后/派人结算后重进首屏']
    current['engineeringOwner'] = 'Codex；原生缺图不要求Claude重画或重复出包。'
    current['capturePolicy'] = '仅在后续已授权Shipping实测且GPU门禁允许时按同档补拍；本轮没有启动游戏。'
    write(OUT/'followup-sources.json',current)
    index = read(LAB/'Automation/Evidence/Drive364/main364-originals-for-claude.json')
    console = next(i for i in index['images'] if i['mode']=='crewdrive720' and i['file']=='return-crew-console.png')
    assert sha(Path(console['path'])) == console['sha256'] == current['available'][1]['sha256']
    names = ['c-taken-720.png','c-taken-1080.png','c-console-720.png','c-ledger-720.png','c-ledger-1080.png','c-history-720.png','c-history-1080.png']
    write(OUT/'visual-review.json',{'task':'MAIN366','passed':True,'method':'Offline inspection of original images and declared derivatives; no new GPU render',
        'images':[{'path':str(PKG/'player'/n),'sha256':sha(PKG/'player'/n)} for n in names],
        'extraImage':console,'findings':[
            '720/1080账本与流水金额、单位可辨；船员80仅一次，结清工资行无二次金额。',
            '三张声明派生图未见阻断裁切或新增说明段落；接手后动作和隔离状态可辨，但不算Shipping实拍。',
            '上一轮720诊断台工程分类错误属实，作者未误用；新回执改正。'],
        'scope':'审阅7张包内代表图及1张被误标的原图；其余原图沿用MAIN364实际审图与本轮SHA复核。',
        'authorBlockingRepairs':[]})
    prompt = '''先读 ArtRequests MAIN366、《玩家界面文案必读》和 Docs/ArtContracts/ART-UI-11-session-main366-review.json。staging-main364资源与CPU浏览器验收通过，N365-01关闭，无作者阻断返修，保持冻结，不再重复出这一段。先同步一个工程勘误：MAIN365的720诊断台其实是轮机员完工后83%临修、无可执行操作；以Session366/followup-sources.json为准，你这版分类正确，无须改包。

随后推进主要任务：补齐现有流程之前的「启明港首次雇佣轮机员→安排职责→派工/撤回→到岗授权→本人接手或等待完工→续运后工资结算」上手会话。先检索已有等价交付，能复用的直接引用，只做未覆盖的招聘与职责选择入口，不重出已通过的364后半程。只读当前 Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private 下的 WayfarerWorkbench298.inl（Crew299/Work298）、WayfarerEngineer.cpp、WayfarerGameplayEngineer.cpp 及推进抢修命令入口；当前雇佣本身不扣钱，每航程离港预留80 CR，到港结清0，不按80 CR再收招聘费。冷链的授权泵芯/单次额度与推进抢修的授权使用抢修包是两套现有入口，必须分清，不把两种材料或权限混用。

只用现有状态、费用、命令与存档规则；覆盖取消、未保存原位重试、长按/双击只提交一次。缺图写明等待工程，金额没有同档证据就留空，不能用另一测试档补数；已有364主线按SHA引用。未有现装支持的状态列为接口缺口，不制作假按钮。玩家图只留当前决定、代价和状态，资料说明另附；720/1080只补关键决定帧和短可点流程，不做长片或整套重渲，不启用GPU。招聘原生图、接手后诊断台、卸货及重进首屏由Codex补拍，你不用等待或重画。船坞仍只检测/报价预览。先交新增入口与命令/字段映射，再与必要小回填合成一个新目录；保留全部冻结包，不改Unreal、Unity、个人存档、模型或机构，持续记录日志。'''
    receipt_path = LAB/'Docs/ArtContracts/ART-UI-11-session-main366-review.json'
    receipt = {'task':'MAIN366','date':'2026-11-05','package':str(PKG),'packageSha256sums':SHA,
        'authorCommit':'0e5a8b93','status':'资源与CPU浏览器验收通过；N365-01关闭；作者HTML未安装为游戏界面，本轮无新增GPU验收。',
        'files':37,'previousPackageFiles':63,'crossPackageImages':30,'byteIdenticalNewShippingImages':15,'declaredDerivatives':3,
        'states':35,'branchEdgesChecked':resources['branchEdgesChecked'],'authorBrowserReplayed':104,
        'independent':{'run':32,'passed':32,'failed':0,'pageErrors':0},
        'closedIssues':['N365-01: 两条卸货卡数字5与按钮同入口，长按一次且不重付。'],
        'blockingAuthorRepairs':[],'nonblockingAuthorRepairs':[],
        'engineeringCorrections':[{'id':'N366-01','source':str(old),'oldSha256':sha(old),
            'wrong':'720原生接手前诊断台','correct':'720轮机员完工后诊断台，限功运行83%，无可执行操作',
            'image':console['path'],'imageSha256':console['sha256'],'newGuidance':str(OUT/'followup-sources.json'),
            'oldEvidencePreserved':True,'authorChangeNeeded':False}],
        'authorFlags':{'unrealVerified':False,'gpuVerified':False,'installed':False,'modified':False},
        'evidence':{k:str(OUT/v) for k,v in {'resources':'resources.json','browser':'browser/r4-shots.json',
            'independent':'independent/independent.json','visual':'visual-review.json','followup':'followup-sources.json',
            'harnessCorrections':'harness-correction.json','final':'final-check.json'}.items()},
        'verifiedSyntheticSaveFacts':resources['syntheticSaveChecks'],
        'authorBuildChecksNotRerun':[110,135],
        'reason':'作者构建器会写work/包，以独立资源核对和无窗口完整浏览器复测替代；不对冻结包运行构建。',
        'harnessCorrections':'仅验收工具修正：card-only模式没有来源侧栏；退出重进本身计为UI操作。原失败记录保留，改用有侧栏模式和操作增量断言后32项通过，未改作者产品。',
        'versions':{'desktop':364,'editorDLL':333,'distributableZip':300,'desktopUnchanged':True},
        'limits':['浏览器重进为作者状态模型，不是Shipping跨进程读档。','两档派人终档来自不同QA运行：720机器人完工、1080玩家接管；自修2536另存。',
            '本轮未生成新的游戏快照，不以派生/文字卡冒充实拍。','尚缺的原生机位见followup，属于工程补拍而非作者返修。'],
        'scope':{'gameplayChanged':False,'gameBuilt':False,'gpuUsed':False,'osInput':False,'windowsOpened':False,
            'personalSavesAccessed':False,'unityChanged':False,'authorSourcesChanged':False},
        'allowedNext':'无需小返修/重出364；补首次雇佣与职责安排入口，只复用现有功能，后半程按SHA引用364。',
        'claudePrompt':prompt}
    write(receipt_path,receipt)
    record(PKG,SHA,receipt=receipt_path)
    block = '''## MAIN366 · MAIN364会话验收通过，关闭账本键位缺项（Codex，2026-11-05）

staging-main364（31fb2177…440a）37文件与363依赖63文件逐条核对一致，30张跨包引用、15张MAIN364原图及3张声明派生通过SHA/编辑边界核对。35状态、91条分支边不混自修与派人档。作者禁GPU无窗口Edge104项和独立32项通过；N365-01关闭：两张卸货卡数字5和按钮同入口，长按一次不重付。交付拒写/重试、已聚焦按钮长按、双击、历史往返与示意重进通过。作者110/135构建检查未冒称复跑；独立资源与浏览器复测替代写包构建。

两份指定QA终档核对：实收1617、抢修件91、船员80、已实现1446、余额2456；离港预留扣一次，到岗结清0。720轮机员做完，1080玩家接手，自修2536独立保留。审看7张包内代表图及1张分类原图，无作者阻断；其它Shipping原图沿用MAIN364审图与本轮哈希核对，不称全新实机验证。

**工程勘误N366-01** MAIN365的followup-sources.json把720 return-crew-console.png误称接手前，实际为完工后“83%·临修、无可执行操作”。Claude本版判断正确且未误用。旧记录保留，新准确信息见Session366/followup-sources.json；不用改作者冻结包。缺失的接手后/720接手前诊断台、石脊落坪卸货归位、部分重进首屏、雇佣页等仍待Codex补拍，不能用账本或派生代替。

本轮只验作者资源，没有游戏代码/封包变化；桌面与本机可玩仍MAIN364，编辑器DLL MAIN333，分发ZIP MAIN300，已普通环境核对入口。个人档未访问，Unity和作者源/包不动，无GPU、原生窗口、OS输入或Windows提权。测试退出；未复制重复截图或新建大缓存，只保留小型唯一证据及验收工具失败记录（侧栏模式与操作计数已修正）。基线0e5a8b93，既有未提交工作保留，本轮未提交。

回执：Docs/ArtContracts/ART-UI-11-session-main366-review.json；证据Automation/Evidence/Session366；样板继续用作者staging-main364/session.html。下方提示词即本轮小修后主要任务，已完成的364不再循环重制。

**给Claude** ''' + prompt + '\n\n'
    for p in [LAB/'Docs/ArtRequests.md',ROOT/'Starship-Interior/docs/并行开发.md']:
        s = p.read_text(encoding='utf-8-sig')
        start = s.index('## MAIN366 · MAIN364会话候选验收')
        end = s.index('## MAIN365',start)
        p.write_text(s[:start]+block+s[end:],encoding='utf-8')
    write(OUT/'final-check.json',{'task':'MAIN366','passed':True,'packageFiles':len(verify(PKG,SHA))+1,
        'dependencyFiles':len(verify(PREV,PREV_SHA))+1,'browser':104,'independent':32,
        'packageUnchanged':True,'dependencyUnchanged':True,'receipt':str(receipt_path),
        'versionsChecked':True,'newShippingRender':False,'authorBlockingRepairs':[],
        'cleanup':'No duplicate screenshots or new build/cache produced; retain compact unique reports and harness-failure evidence.'})
    print(json.dumps({'passed':True,'receipt':str(receipt_path),'closed':'N365-01','authorRepairs':0},ensure_ascii=False))

if __name__=='__main__':main()
