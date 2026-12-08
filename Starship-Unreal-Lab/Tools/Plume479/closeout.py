"""Record completed MAIN479 publication; preserve unrelated shared-log bytes."""
from pathlib import Path
import hashlib
import json
import sys

LAB = Path(__file__).resolve().parents[2]
ART = LAB.parent / 'Starship-Interior'
E = LAB / 'Automation/Evidence/Plume479'
sys.path.insert(0, str(LAB / 'Tools/Workflow'))
from shared_markdown import atomic_write, crlf, replace_section


def read(p):
    return json.loads(Path(p).read_text(encoding='utf-8-sig'))


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def write(p, value):
    Path(p).write_bytes((json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))


def ref(p):
    return {'path': str(p), 'sha256': sha(p)}


def replace_exact(p, old, new):
    raw = p.read_bytes()
    before, after = crlf(old), crlf(new)
    assert raw.count(before) == 1, str(p)
    atomic_write(p, raw.replace(before, after, 1), expected=raw)


build = read(E / 'editor/build-status.json')
status_path = LAB / 'Automation/Evidence/VerifyPlayEntry-20261112-115232-734-status.json'
status = read(status_path)
entry_path = LAB / 'Automation/Evidence/play-entry-final.json'
entry = read(entry_path)
runtime = read(LAB / 'Automation/Evidence/runtime-candidate.json')
assert build['exitCode'] == status['exitCode'] == 0 and entry['passed']
for relative, expected in build['binaries'].items():
    assert sha(LAB / relative) == expected, relative
module = LAB / 'Plugins/WayfarerRuntime/Binaries/Win64/UnrealEditor-WayfarerRuntime.dll'
(E / 'editor-entry-verification.json').write_bytes(entry_path.read_bytes())
write(E / 'editor-installation.json', {
    'task': 'MAIN479', 'version': 479, 'installed': True, 'verified': True,
    'module': ref(module), 'build': str(E / 'editor/build-status.json'),
    'backup': runtime['backup'],
    'entryVerification': str(E / 'editor-entry-verification.json'),
    'entryVerificationStatus': str(status_path), 'sourceHashes': build['sourceHashes'],
    'ordinaryClientSHA256': build['ordinaryClientSHA256'],
    'verificationScope': 'Same-source module, default map load with NullRHI; not graphical editor Play.',
    'personalSaveAccessed': False,
})
accept = read(E / 'normal-r1/acceptance-verified.json')
desktop = read(E / 'desktop-installation.json')
assert accept['passed'] and desktop['version'] == 479
assert accept['exeSHA256'] == build['ordinaryClientSHA256'] == sha(desktop['executable'])
cleanups = [read(E / name) for name in ['cleanup.json', 'cleanup-r1.json']]
assert all(x['completed'] for x in cleanups)
cleaned = int(sum(x['bytes'] for x in cleanups))

review = {
    'task': 'MAIN479', 'package': 'candidate-p10-plume-fit',
    'packageSHA256SUMS': 'c5c52ee898be0deaaa22b8b70ad8097509e28c7c68a6f65105b7d4e8d9c29a18',
    'decision': 'Accepted and installed in ordinary desktop client and same-source editor module.',
    'nativeReview': ref(LAB / 'Docs/ArtContracts/ART-SHIP-C03-plume-fit-main475-review.json'),
    'isolatedReview': ref(LAB / 'Docs/ArtContracts/ART-SHIP-C03-plume-fit-main478-review.json'),
    'ordinaryAcceptance': ref(E / 'normal-r1/acceptance-verified.json'),
    'visualObservations': ref(E / 'visual-observations.json'),
    'originalsForClaude': ref(E / 'originals-for-claude.json'),
    'desktop': ref(E / 'desktop-installation.json'),
    'editor': ref(E / 'editor-installation.json'),
    'integration': {'installed': True, 'version': 479, 'exeSHA256': accept['exeSHA256'],
                    'assetChanges': False, 'newTextureMemory': 0,
                    'ordinaryFlightPending': False,
                    'privateC03CoreEmission': False, 'sharedMaterialChanges': False},
    'scope': ['C03 left/right GP008 origin, direction and output scaling',
              'actual conventional navigation thrust, zero at dock, pause/resume',
              '720p and 1080p ordinary client, two original images per resolution'],
    'limits': ['Internal input bindings and accelerated route advance; not manual piloting.',
               'Existing bottom readout overlaps part of plume tips in rear view.',
               'P7/P8 material packages remain pending; P9 stays archive-only.'],
    'firstOrdinaryCapture': str(E / 'visual-r0-failure.json'),
    'authorRevisionRequired': False, 'authorPackageFlagsUnchanged': True,
    'personalSaveAccessed': False, 'unityChanged': False,
    'cleanupBytes': cleaned,
}
write(LAB / 'Docs/ArtContracts/ART-SHIP-C03-plume-fit-main479-review.json', review)

heading = '## MAIN479 · 雪鸮双尾焰普通客户端接入（Codex，2026-11-12）'
following = '## MAIN478 · 恢复MAIN474普通客户端实拍与发布（Codex，2026-11-12）'
block = heading + '''

已完成并发布 MAIN479 r1：桌面普通客户端 EXE 680194f1…，同源编辑器 DLL bf449091…。P10 双喷口 GP008 接入复用 MAIN475 的 24 项原生与 MAIN478 隔离贴合实拍，只补普通客户端独立档 C 启航、真实常规航行出力、Esc 暂停/恢复，720p/1080p 各两张原图已直接审阅。出力随运行时推进状态，停靠关闭；不改共享核心材质、灯光、碰撞、存档或出力规则，无新增贴图。原图及 SHA：Plume479/originals-for-claude.json；回执：ART-SHIP-C03-plume-fit-main479-review.json。

首轮普通客户端默认轨道镜头未容纳尾焰，画面不予通过，原图和 visual-r0-failure.json 保留。r1 仅在采集脚本调用现有滚轮轴八次拉远并保留真实相机碰撞，未改产品相机、藏墙或改灯。现有底部读数仍遮住部分正后视尾焰尖端，不称完整无遮挡；斜后视可见喷口贴合及尾焰长度。独立档用内部输入绑定与加速推进航程，不称人工驾驶。

普通版按 MAIN394 精简计划验收通过，只替换 7 个程序文件，原快捷方式字节、目标和存档参数不变，PlayerData 未访问。编辑器同源模块安装后，NullRHI VerifyPlayEntry 默认地图/模块加载通过（不是图形 Play）。部署和唯一回退见 Plume479/desktop-installation.json、editor-installation.json；同版完整回执在 normal-r1/acceptance-verified.json。原有 MAIN474 备用冷却保货与常规限速功能随本版保留，未重复货运全流程。独立分发包仍 MAIN300。

按逐文件 SHA 计划清理两套已结束构建的重复 host-before 备份，共 3,918 文件、978,200,466 字节（约 932.88 MiB）；相同保留源、唯一程序/模块回退、失败证据和热缓存保留。个人存档、Unity、冻结作者包未改。各阶段均沿用无用户游戏、连续 20 秒 GPU≤15%、普通权限、无窗口及内部输入门禁。

给 Claude：P10 已完成普通客户端验收并安装，无返修、重渲或重包。请只读引用 Plume479/originals-for-claude.json 和 main479-review 回执，冻结包标记不改。下一步由工程验收现有 P7 外观/P8 舱内材质；P9 继续备用留档、不导入。当前无新增作者资源缺口，不制作重复样板；出现实拍证实的问题再另目录最小返修。N374-01 仍随下一次实际 UI-11 交付合并。

'''
for p in [LAB / 'Docs/ArtRequests.md', ART / 'docs/并行开发.md']:
    replace_section(p, heading, following, block)

readme = LAB / 'README.md'
old = readme.read_text(encoding='utf-8-sig').splitlines()[2]
replace_exact(readme, old,
    '当前入口与版本以 [实际入口](Docs/实际入口.md) 和 [当前版本](Docs/当前版本.md) 为准。桌面和编辑器已同步 MAIN479：雪鸮双喷口尾焰已按实际推进出力接入，720p/1080p 普通客户端航行与暂停恢复通过；保留 MAIN474 备用冷却保货和故障时常规导航限速75%。编辑器通过无图形默认地图加载。证据见 [本轮回执](Docs/ArtContracts/ART-SHIP-C03-plume-fit-main479-review.json)。P7/P8 材质仍待验，P9不安装；下方 MAIN268 等为历史记录。')
plan = LAB / 'Docs/总体策划.md'
old = next(x for x in plan.read_text(encoding='utf-8-sig').splitlines() if x.startswith('**MAIN478当前状态'))
replace_exact(plan, old,
    '**MAIN479当前状态（2026-11-12）**：桌面和编辑器已发布 MAIN479，P10 雪鸮双尾焰通过两档普通客户端航行、实际推进出力与暂停恢复验收并接入。保留 MAIN474 备用冷却保货、故障跨订单保留与维修、故障时常规导航限速75%，量子时长不增加；其已通过的货运与拒写/重进验证不重复。编辑器同源模块及无图形入口通过。短途净收1830CR，不能据此声称短途增收；造船成本/工期仍为试用口径。P7/P8 材质仍待实拍，P9不安装。下列MAIN464–469为各轮历史快照。')
optimization = LAB / 'Docs/美术资源与优化清单.md'
replace_section(optimization, 'MAIN475：P10', 'MAIN473：P9',
    'MAIN479：P10 双喷口映射 c5c52ee8 已完成 CPU/原生、隔离和普通客户端两档实拍，桌面/编辑器已安装 MAIN479；无作者返修、重渲或重包。回执 ART-SHIP-C03-plume-fit-main479-review.json，原图 Plume479/originals-for-claude.json。下一步工程验收现有 P7 外观/P8 舱内材质；P9仅备用。当前没有新的作者资源缺口，冻结包不动。\n\n')
prompt = '''请读 ArtRequests MAIN479 与 ART-SHIP-C03-plume-fit-main479-review.json。P10 已通过 720p/1080p 普通客户端实际出力、暂停恢复和同源编辑器加载，桌面已更新 MAIN479。原图与 SHA 在 Automation/Evidence/Plume479/originals-for-claude.json。
本轮无作者返修，不重渲、不重包、不修改冻结标记。下一步由工程验收已有 P7 外观和 P8 舱内材质；P9 继续备用留档、不导入。暂没有新增制作缺口；只有实拍证实问题才另目录最小修复。N374-01 随下一次实际 UI-11 交付合并，不单独出包。
'''
(E / 'claude-prompt.txt').write_bytes(prompt.encode('utf-8'))
print(json.dumps({'version': 479, 'desktop': True, 'editor': True,
                  'cleanupBytes': cleaned, 'authorRevisionRequired': False}))
