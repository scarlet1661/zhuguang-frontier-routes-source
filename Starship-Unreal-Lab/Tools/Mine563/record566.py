"""Record mine acceptance only after ordinary visuals and desktop installation."""
import hashlib, json, sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];A=L.parent/'Starship-Interior'
E=L/'Automation/Evidence/Mine566';N=L/'Automation/Evidence/Mine563'
sys.path.insert(0,str(L/'Tools'))
from Workflow import shared_markdown as md
def read(p):return json.loads(p.read_bytes())
def ref(p):return dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def main():
    target=L/'Docs/ArtContracts/ART-WORLD-11-belt-mine-worksite-main566-review.json'
    assert not target.exists()
    assert read(E/'normal/installed.json')['installed'] and read(E/'visual-observations.json')['passed']
    assert read(E/'desktop-installation.json')['version']==566
    root=A/'artifacts/gameplay-art/ART-WORLD-11-belt-mine-worksite-v1'
    r=dict(task='MAIN566',authorTask='MAIN563',status='accepted',
        packages=[dict(path=str(root/name),sha256sums=ref(root/name/'SHA256SUMS.txt')['sha256'],authorRework=[])
                  for name in ('candidate-main-p0','candidate-cutface-p0')],
        engineeringVerification=dict(unrealVerified=True,gpuVerified=True,installed=True,authorFlagsUnchanged=True),
        evidence=[ref(N/x) for x in ('main-review.json','cutface-review.json','native-verification.json','cutface-native-verification.json','native-cutface/assets.json')],
        ordinary=ref(E/'normal/acceptance-verified.json'),observations=ref(E/'visual-observations.json'),
        originals=ref(E/'originals-for-claude.json'),desktop=ref(E/'desktop-installation.json'),
        scope=dict(changedInstances=8,privateMeshes=6,privateTextures=6,privateMI=3,addedInstanceTriangles=832,
            originalSolidCount=50,curvedTrianglesUnchanged=264,currentOriginals=12,resolutions=[720,1080]),
        integration=dict(privateAssets='/Game/World428/Finish563',originalQueryCollidersRetained=True,fullPrecisionUV=True),
        rollback=dict(program=str(E/'normal/rollback-564-program'),sourceChanges=str(E/'source-integration.json'),originalAssetsRetained=True),
        protection=dict(personalSaveAccessed=False,unityChanged=False,frozenPackagesChanged=False,
            collisionChanged=False,lightsChanged=False,exposureChanged=False,gameplayChanged=False,osInput=False),
        limits=read(E/'visual-observations.json')['limits']+['Editor binaries and distribution ZIP not rebuilt.'],
        next=dict(stage=4,task='MAIN565',contract=ref(L/'Docs/ArtContracts/ART-WORLD-12-silent-relay-surfaces-main565.json'),
            authorInstruction='Continue existing relay main and deck backup; no mine or north-hub rework/repack.'),longTermGoalComplete=False)
    target.write_bytes((json.dumps(r,ensure_ascii=False,indent=2)+'\n').encode())
    block='''## MAIN566 · 砾环设备与采掘岩壁通过并发布（Codex，2026-11-15）

MAIN563主项4fd1d788与岩壁769627e7通过。六网格/六贴图/三私有MI，设备八百三十二个新增实例三角位于50原实体内，264曲面三角与法线保留；岩壁只改UV/私有材质。原查询碰撞保留、追加八个NoCollision视觉组件；其它地点、灯光曝光、航路/玩法与存档不变。

MAIN566普通客户端进近/北泊位/总览两档前后12张原图已直接审阅；具体收益和限制见Mine566/visual-observations.json。已按程序白名单更新桌面，快捷方式字节与存档参数保持，独立合成档、零OS窗口/输入，测试已退出。原图/SHA见Mine566/originals-for-claude.json；回执ART-WORLD-11-belt-mine-worksite-main566-review.json。作者无返修、重渲或重包，冻结标记不改。

长期目标第1–3阶段完成；Claude继续MAIN565完整中继外观与破损平台备用，后续一趟既有代表航线收口。不重开已验北辰/砾环、经济维修或其它港口。

'''
    for p in (L/'Docs/ArtRequests.md',A/'docs/并行开发.md'):
        md.replace_section(p,'## MAIN566 · 砾环设备与采掘岩壁接入验收','## MAIN565 ·',block)
    p=L/'Docs/美术资源与优化清单.md';raw=p.read_bytes();lines=raw.decode('utf8').splitlines()
    lines[0]='当前阶段：北辰站内MAIN562、北辰外观MAIN564、砾环作业区MAIN566已发布；Claude继续MAIN565中继恢复前后完整外观。'
    at=next(i for i,x in enumerate(lines) if x.startswith('| 3 砾环作业区'))
    lines[at]='| 3 砾环作业区 | 装载门架、输送/破碎、矿料箱及邻近岩面 | MAIN566通过并发布；八实例/六网格/六贴图/三MI，两档三视角同机位对照；保留原查询碰撞和照明 |'
    md.atomic_write(p,md.crlf('\n'.join(lines)+'\n'),expected=raw)
    print('MAIN566 accepted and project records updated.')
if __name__=='__main__':main()
