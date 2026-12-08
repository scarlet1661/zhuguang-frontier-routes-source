"""Record completed ordinary exterior acceptance without changing frozen deliveries."""
import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
A = L.parent / 'Starship-Interior'
E = L / 'Automation/Evidence/Outer564'
N = L / 'Automation/Evidence/Outer561'
sys.path.insert(0, str(L / 'Tools'))
from Workflow import shared_markdown as md


def read(p):
    return json.loads(p.read_bytes())


def ref(p):
    return dict(path=str(p), sha256=hashlib.sha256(p.read_bytes()).hexdigest())


def main():
    target = L / 'Docs/ArtContracts/ART-WORLD-10-outer-hub-exterior-main564-review.json'
    assert not target.exists()
    assert read(E / 'normal/installed.json')['installed']
    assert read(E / 'visual-observations.json')['passed']
    assert read(E / 'desktop-installation.json')['version'] == 564
    packages = A / 'artifacts/gameplay-art/ART-WORLD-10-outer-hub-exterior-v1'
    result = dict(task='MAIN564', authorTask='MAIN561', status='accepted',
        packages=[dict(path=str(packages / name), sha256sums=ref(packages / name / 'SHA256SUMS.txt')['sha256'], authorRework=[])
                  for name in ('candidate-main-p0', 'candidate-decks-p0')],
        engineeringVerification=dict(unrealVerified=True, gpuVerified=True, installed=True, authorFlagsUnchanged=True),
        evidence=[ref(N / x) for x in ('main-review.json', 'decks-review.json', 'native-verification.json', 'native-precision/assets.json')],
        ordinary=ref(E / 'normal/acceptance-verified.json'), observations=ref(E / 'visual-observations.json'),
        originals=ref(E / 'originals-for-claude.json'), desktop=ref(E / 'desktop-installation.json'),
        scope=dict(changedInstances=10, privateMeshes=8, privateTextures=5, privateMI=3,
                   addedInstanceTriangles=496, originalSolidCount=27, currentOriginals=12, resolutions=[720, 1080]),
        integration=dict(privateAssets='/Game/World428/Finish561', originalQueryCollidersRetained=True,
                         afterIndustrialCloneAndWindow=True, towerAndTerminalFullPrecisionUV=True),
        rollback=dict(program=str(E / 'normal/rollback-562-program'), sourceChanges=str(E / 'source-integration.json'), originalAssetsRetained=True),
        protection=dict(personalSaveAccessed=False, unityChanged=False, frozenPackagesChanged=False,
                        collisionChanged=False, lightsChanged=False, exposureChanged=False, gameplayChanged=False, osInput=False),
        limits=read(E / 'visual-observations.json')['limits'] + ['Editor binaries and distribution ZIP not rebuilt.'],
        next=dict(stage=3, task='MAIN563', contract=ref(L / 'Docs/ArtContracts/ART-WORLD-11-belt-mine-worksite-main563.json'),
                  authorInstruction='Continue the existing mining equipment main stage and rock-face backup. No north-hub rework or repack.'),
        longTermGoalComplete=False)
    target.write_bytes((json.dumps(result, ensure_ascii=False, indent=2) + '\n').encode())
    block = '''## MAIN564 · 北辰进近与泊位通过并发布（Codex，2026-11-15）

MAIN561主项ee14d23c/平台47421269通过独立原始FBX与隔离导入/重开：8网格、5贴图、3私有MI，十实例净增496三角；四改件位于27原实体内，塔/现装观察窗/两平台几何不变。工程仅给塔/服务楼启用全精度UV，原失败与修正依据保留，作者无返修或重包。

普通MAIN564 e7a185b8在720/1080三机位前后共12张原图已直接审阅：泊位墙板、护墙基座、连廊与货物门框层次明显；全景平台分块可辨；远进近改善较克制。不宣称旧大模块、球罐、全部角度或运动闪烁已精修。原查询碰撞保留并隐藏，仅追加NoCollision视觉；工业港、站内、玻璃开口、灯光曝光、原装配及玩法不变。独立合成档、10FPS、零OS窗口/输入。

已按程序白名单更新桌面与本机可玩版MAIN564；快捷方式字节及原存档参数一致，个人档未访问，Unity/冻结包未改，测试均已退出。回执ART-WORLD-10-outer-hub-exterior-main564-review.json；原图与SHA见Automation/Evidence/Outer564/originals-for-claude.json；回退normal/installed.json。长期目标第1/2阶段完成，其余active。Claude继续既有MAIN563砾环7实例5设备与004岩壁备用，不重复北辰或已过玩法。

'''
    for p in (L / 'Docs/ArtRequests.md', A / 'docs/并行开发.md'):
        md.replace_section(p, '## MAIN564 · 北辰进近与泊位外观接入验收', '## MAIN563 · 砾环采掘作业区完整样段派工', block)
    p = L / 'Docs/美术资源与优化清单.md'
    raw = p.read_bytes()
    s = raw.decode('utf8').replace(raw.decode('utf8').split('\r\n')[0],
        '当前阶段：北辰站内MAIN562与进近/泊位MAIN564已发布；Claude按MAIN563制作砾环设备组及岩壁备用。', 1)
    s = s.replace('MAIN561主项ee14d23c/平台47421269交齐，CPU增量通过，工程原生与实拍中',
        'MAIN564通过并发布；8网格/5贴图/3MI，十实例+496三角；普通两档12图确认泊位层次与平台分块，原查询碰撞保留', 1)
    md.atomic_write(p, md.crlf(s), expected=raw)
    print('MAIN564 review and existing project records updated.')


if __name__ == '__main__':
    main()
