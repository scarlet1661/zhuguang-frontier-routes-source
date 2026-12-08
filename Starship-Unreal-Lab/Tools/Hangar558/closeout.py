"""Record the already accepted and installed MAIN558; never edits author packs."""
import hashlib
import json
import sys
from pathlib import Path

L = Path(__file__).resolve().parents[2]
A = L.parent / 'Starship-Interior'
E = L / 'Automation/Evidence/Hangar558'
sys.dont_write_bytecode = True
sys.path.insert(0, str(L / 'Tools'))
from Workflow import shared_markdown as md


def read(path):
    return json.loads(path.read_bytes())


def ref(path):
    return dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest())


installed = read(E / 'normal/installed.json')
accepted = read(E / 'normal/acceptance-verified.json')
desktop = read(E / 'desktop-installation.json')
assert installed['installed'] and accepted['passed'] and desktop['version'] == 558
assert desktop['executableSha256'] == accepted['exeSHA256']
assert not desktop['personalSaveAccessed'] and not desktop['shortcutChanged']

wall = read(L / 'Automation/Evidence/Hangar556/wall-review.json')
floor = read(L / 'Automation/Evidence/Hangar556/floor-review.json')
assert wall['passed'] and floor['passed']
parts = wall['parts'] + floor['parts']
receipt = L / 'Docs/ArtContracts/ART-WORLD-08-haven-hangar-main558-review.json'
result = dict(
    task='MAIN558', authorTask='MAIN556', status='complete',
    packages=[dict(path=x['package'], sha256sums=x['packageSHA256'],
                   fileCount=x['fileCount'], decision='accepted', authorRework=[]) for x in (wall, floor)],
    contract=ref(L / 'Docs/ArtContracts/ART-WORLD-08-haven-hangar-main556.json'),
    engineeringVerification=dict(unrealVerified=True, gpuVerified=True, installed=True,
                                 authorPackageFlagsUnchanged=True),
    evidence=[ref(L / 'Automation/Evidence/Hangar556' / p) for p in
              ('wall-review.json', 'floor-review.json', 'native-wall-r2/assets.json', 'native-floor/assets.json')],
    ordinary=ref(E / 'normal/acceptance-verified.json'),
    observations=ref(E / 'visual-observations.json'),
    originals=ref(E / 'originals-for-claude.json'),
    desktop=ref(E / 'desktop-installation.json'),
    scope=dict(wallParts=18, floorParts=2, newTriangles=128, privateTextures=5,
               privateMaterials=2, estimatedTextureMiBWithMips=12.0,
               cameras=['whole-ship-wall', 'warehouse-entry', 'ground-surface'],
               resolutions=[720, 1080], beforeAfterOriginals=12),
    integration=[dict(id=p['id'], original=p['baseline'], originalSHA256=p['baselineSHA'],
                      candidate=p['candidate']) for p in parts],
    rollback=dict(program=installed['rollback'],
                  assets='Original assets retained. Remove the 20-ID Haven visual override in WayfarerWorld.cpp to reuse them.'),
    outcome=['Warehouse lower protection band, header and frames have clearer separation at normal viewing distance.',
             'Floor dense repeating fine texture replaced by restrained 3m slab divisions; original yellow lines remain.'],
    limits=['Static paired views, not an uncapped FPS benchmark or a motion-shimmer test.',
            'Editor build and distributed zip not updated by this release.'],
    protection=dict(personalSaveAccessed=False, unityChanged=False, frozenPackagesChanged=False,
                    lightingChanged=False, collisionChanged=False, gameplayChanged=False, osInput=False),
    engineeringCorrections=['Native check replaced unsupported Python Vector.size with explicit component length; partial import reused.',
                            'First observer compile rejected weak-pointer boolean use; corrected to IsValid(), failed evidence retained; final ordinary build passed.'],
    authorNext='This authorized main and backup stage is closed. No rework, rerender or repack; await a new bounded task.'
)
receipt.write_bytes((json.dumps(result, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))

block = '''## MAIN558 · 启明港内墙与地坪通过并发布（Codex，2026-11-15）

MAIN556主项candidate-wall-p0（ce9d4503，46文件）与独立备用candidate-floor-p0（fe2b89fc，28文件）均通过并已安装。18件内墙净增128三角且位于原盒体内，2件地坪仅UV0变化；20网格、5贴图、2私有MI已隔离导入及重开。只给启明既有visual换私有路径，共享原资产、碰撞、门洞、装卸空间、灯光与曝光不变。

普通MAIN558客户端782cca02在720/1080各三个同机位前后对照，共12张原图已直接审阅：仓库下部抗撞带、墙板与门框层次清楚；地面密集重复细纹改为克制的3m板块，原黄线、船影保持。未见本批新增露缝、遮挡或贴图渗色。此为静态视距验收，不称无上限帧率或运动闪烁基准；同身份已过玩法/船体证据复用，无无关复测。独立合成档、10FPS限帧，零OS窗口/输入。

桌面与本机可玩版已从MAIN555更新MAIN558；快捷方式字节、原存档参数保持，程序白名单回退为Hangar558/normal/rollback-555-program。个人档未访问、Unity与冻结包未改。编辑器和分发ZIP不属本轮发布。原生检查Vector.size及首轮观察器弱指针编译错误均已修正，失败证据保留，未作作者返修。

收口回执：Docs/ArtContracts/ART-WORLD-08-haven-hangar-main558-review.json；12张普通原图及SHA：Automation/Evidence/Hangar558/originals-for-claude.json；桌面回执：同目录desktop-installation.json。MAIN556主备项完成、原等待阻塞已解除；作者无需返修、重渲或重包，冻结包标记不改。没有追加凑量任务，下一制作阶段等待新的明确范围。工具和视觉接入已收口。

'''
for path in (L / 'Docs/ArtRequests.md', A / 'docs/并行开发.md'):
    md.replace_section(path, '## MAIN558 ·', '## MAIN557 ·', block)

checklist = L / 'Docs/美术资源与优化清单.md'
old = checklist.read_bytes()
text = old.decode('utf-8').replace('\r\n', '\n')
start, sep, rest = text.partition('\n')
assert start.startswith('当前阶段：MAIN556两包已交齐；MAIN558')
text = '当前阶段：MAIN556内墙与地坪主备项均通过；MAIN558普通720/1080同机位12张原图已审阅，桌面已更新。作者无需返修、重渲或重包，本阶段收口。\n' + rest
text = text.replace('## 下一阶段 · MAIN556 启明港机库环境（用户确认，2026-11-15）',
                    '## 已完成 · MAIN556 启明港机库环境（MAIN558发布，2026-11-15）', 1)
oldline = '- 进度：candidate-wall-p0 ce9d4503 / candidate-floor-p0 fe2b89fc已交齐，18件内墙+2件地坪共净增128三角；20件、5贴图、2私有MI已隔离导入重开。MAIN558只做三个机位两档共12张原图；本轮未通过实拍前桌面555保持，MAIN518与MAIN555证据复用。'
assert text.count(oldline) == 1
text = text.replace(oldline, '- 进度：candidate-wall-p0 ce9d4503 / candidate-floor-p0 fe2b89fc已通过；18件内墙+2件地坪共净增128三角，20网格/5贴图/2私有MI隔离导入重开通过。MAIN558普通两档三机位12张前后原图确认墙面层次与地坪收益，已定向安装并更新桌面。原存档参数、Unity与冻结包保持；回执ART-WORLD-08-haven-hangar-main558-review.json，MAIN518/555未变证据复用。', 1)
md.atomic_write(checklist, md.crlf(text), expected=old)

prompt = '''MAIN556 主项内墙 candidate-wall-p0（ce9d4503）与备用地坪 candidate-floor-p0（fe2b89fc）均已通过 MAIN558 原生与普通客户端720p/1080p验收，并更新桌面。
请读 Starship-Unreal-Lab/Docs/ArtContracts/ART-WORLD-08-haven-hangar-main558-review.json；12张实拍路径与SHA见 Starship-Unreal-Lab/Automation/Evidence/Hangar558/originals-for-claude.json。
结论：正常视距下墙板/抗撞带/门框层次更清楚，地面密集重复细纹减少；本阶段无作者阻断项。无需返修、重渲、重包或补图，冻结包及其作者标记保持不动。
本轮主项和备用项收口，先等待下一阶段明确范围，不重复打磨已通过内容。
'''
(E / 'claude-closeout-prompt.txt').write_bytes(prompt.encode('utf-8'))
print('MAIN558 closeout and Claude handoff recorded; shared Markdown preserved as canonical CRLF.')
