"""Record read-only P27 acceptance and a guarded, unapplied P26/P27 binding plan."""
import copy, hashlib, json, sys
from pathlib import Path

L = Path(__file__).resolve().parents[2]
A = L.parent / 'Starship-Interior'
SHIP = A / 'artifacts/gameplay-art/ART-SHIP-C03-playable-v1'
P = SHIP / 'candidate-p27-side-liner'
E = L / 'Automation/Evidence/Liner528'
sys.dont_write_bytecode = True
sys.path.insert(0, str(L / 'Tools'))
sys.path.insert(0, str(L / 'Tools/Workflow'))
from Workflow import shared_markdown as md, handoff

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p): return json.loads(Path(p).read_bytes())
def write(p, value):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes((json.dumps(value, ensure_ascii=False, indent=2)+'\n').encode('utf-8'))

def main():
    cpu = read(E/'cpu-review.json')
    assert cpu['passed']
    engine = Path('C:/Program Files/Epic Games/UE_5.8/Engine')
    missing = [str(engine/x) for x in ('Binaries/Win64/UnrealEditor-Cmd.exe', 'Build/BatchFiles/RunUAT.bat') if not (engine/x).is_file()]
    assert missing, 'Review the changed environment rather than reusing the blocked receipt'
    assert not (E/'native/create-safety.json').exists() and (E/'native/create.log').stat().st_size == 0
    write(E/'native/launch-failure.json', dict(started=False, error='CreateProcess WinError 2', missing=missing,
        observation='Registered UE5.8 location has Engine/Source, Shaders, Saved, but no Binaries. Cause not established.',
        attempts=1, noProcessStarted=True, alternative='Checked registered installation and user build registry; no alternate engine located.',
        resume='Restore the registered engine binaries/build tools, or supply the valid existing UE5.8 installation path. Do not repeat the launch until then.'))

    binding=L/'Content/Vessels/C03/bindings.json'
    assert sha(binding)=='b02b891cc3f8088cf47062a42cf10138c1bb91fc67f2dda3e01760e0e40bf1f2'
    before=read(binding); after=copy.deepcopy(before)
    paths={
      'SM_C03_ForwardLiner':'/Game/Wayfarer/Inspection527/C03ForwardLiner/Meshes/SM_C03_ForwardLiner.SM_C03_ForwardLiner',
      'SM_C03_StarboardLiner':'/Game/Wayfarer/Inspection527/C03StarboardLiner/Meshes/SM_C03_StarboardLiner.SM_C03_StarboardLiner'}
    assert not any(r['id'] in paths for r in before['scene']['meshes'])
    for ident, path in paths.items(): after['scene']['meshes'].append(dict(id=ident,path=path))
    check=copy.deepcopy(after); check['scene']['meshes']=[r for r in check['scene']['meshes'] if r['id'] not in paths]
    assert check==before
    write(E/'prepared/bindings.json', after)
    write(E/'integration-plan.json', dict(applied=False, baseline=dict(path=str(binding),sha256=sha(binding)),
      proposed=dict(path=str(E/'prepared/bindings.json'),sha256=sha(E/'prepared/bindings.json')),
      add=list(paths), oldSceneRowsIdentical=True, newTriangles=194, newTextures=0, newMaterials=0, collision='NoCollision',
      material='/Game/Wayfarer/Inspection517/C03Cockpit/Materials/MI_C03_Cockpit517_mat_0028',
      nativeReuse=str(L/'Automation/Evidence/Route527/p26-native/assets.json'),
      pending=['P27 native import and reopen; confirm actual triangles, normals, UV and material',
               'Combined ordinary client stairs, approach, seated at 720/1080; compare with Cabin526 originals',
               'Confirm opaque cavity closure without new glass/screen occlusion or visible seam, then desktop release'],
      rollback='Remove only the two added scene rows; all prior rows/assets remain unchanged.',
      noRepeat=['P26 native geometry', 'MAIN526 lighting calibration', 'unrelated gameplay/transactions'],
      desktopVersion=526, personalSaveAccessed=False))

    review=L/'Docs/ArtContracts/ART-SHIP-C03-side-liner-main528-review.json'
    write(review,dict(task='MAIN528',package=str(P),packageSha256sums=cpu['packageSHA256SUMS'],
      status='CPU acceptance passed; native import could not start because the registered Unreal binaries are absent. No GPU or installation acceptance.',
      allowedNext='P27 requires no author repair/repack. Preserve P24/P26/P27. Continue the bounded MAIN528 quantum boundary diagnosis and independent C03 framing calculation.',
      blockingAuthorRepairs=[],engineeringBlocker=str(E/'native/launch-failure.json'),
      cpu=dict(report=str(E/'cpu-review.json'),sha256=sha(E/'cpu-review.json'),
          visual='Directly inspected the two supplied CPU images: the right-front bright triangle closes. These are not game screenshots.',
          limits='Intersection helper reused from reviewed P24; five-view ray results are author sample evidence, not continuous visibility proof.'),
      installed=False,unrealVerified=False,gpuVerified=False,
      plan=str(E/'integration-plan.json'),remaining='One sampled mullion-front ray in each seated +/-30 view is outside scope; not a new P27 regression.',
      backupReview='Depth/HUD steps are possible boundaries, not a proven cause of V527-01. Native shader readback contains legacy Cockpit ellipse code; runtime never sets Cockpit. Keep source/asset/runtime evidence separate.'))
    handoff.record(P,cpu['packageSHA256SUMS'],receipt=review)

    root=A/'artifacts/gameplay-art/ART-FLIGHT-03-quantum-boundary-v1'
    refs=[L/'Automation/Evidence/Route527/originals-for-claude.json',L/'Automation/Evidence/Route527/visual-review.json',
          L/'Automation/Evidence/Route527/terminal/shipping/1080/phase-108.json',L/'Automation/Evidence/Route527/fx-inspection/materials.json',
          P/'backup/glass-quantum-map.json',L/'Content/Vessels/C03/bindings.json']
    S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
    refs += [S/'Private'/n for n in ('WayfarerFlightVisuals.cpp','WayfarerClientHUD.cpp','WayfarerCharacter.cpp')]
    refs += [S/'Public/WayfarerCharacter.h']
    contract=L/'Docs/ArtContracts/ART-FLIGHT-03-quantum-boundary-main528.json'
    write(contract,dict(task='MAIN528',authorWorkAuthorized=True,
      main=dict(goal='Match observed hard boundaries to source mesh projection and known masking. Diagnose before proposing edits.',
        source=str(root/'source-p0'),output=str(root/'candidate-p0'),newAssets=0,unrealWrites=False,
        deliver=['one-page ranked evidence with unverified inputs explicit','reproducible CPU projection script',
                 'boundary coordinates, axis conversion, original SHA and projection errors in JSON','at most two annotated analysis images'],
        compare=['mesh ends/seams and vertex-color fade','screen-aligned HUD masks','opaque depth clipping'],
        limits='Actual runtime transforms, HUD rectangles and depth values are not recorded in Route527. Do not invent them or claim cause without matching evidence.',
        stop='At most two justified attempts. On missing data deliver minimum native fields to capture; no speculative model/material repair or long renders.'),
      backup=dict(goal='Minimal C03 exterior framing recommendation using three measured cameras and current actual hull envelope',
        preserve=['FOV','player drag/orbit controls','collision arm','K01 defaults','vessel silhouette'],
        deliver='One recommended camera distance or target-center adjustment, projected bounds at the three recorded views and limitations; no runtime changes.'),
      sources=[dict(path=str(p),sha256=sha(p)) for p in refs],
      frozen=['all prior author packages','Unreal assets/code','Unity','saves'],flags=dict(installed=False,unrealVerified=False,gpuVerified=False)))
    frame=read(refs[2])['presentationMetrics']
    write(E/'route527-camera-inputs.json', dict(source=str(refs[2]),sha256=sha(refs[2]),
       images=[{k:r[k] for k in ('file','camera','rotation','fov','time','phase','quantumPhase')} for r in frame['samples']],
       notRecorded=['actual effect actor transform','runtime FlightEffectMasks rectangles','scene depth buffer']))

    block='''## MAIN528 · P26/P27舱内封闭验收与航行边界定位（Codex，2026-11-14）

P27 4b13fe18已交，31文件逐SHA核对、38三角/30顶点/双UV/法线绕序通过；复用P24已审三角相交算法对本件与P26/P24/Interior/Hull/玻璃重算，穿插和共面均0。两张CPU前后图已直接看：右前亮三角消失，仅代表CPU预览。无作者阻断返修、不重渲重包。回执side-liner-main528-review；P26此前原生156三角证据复用，拟两件合并普通两档楼梯/走近/坐姿验收。

原生导入本轮未能启动：已登记C:/Program Files/Epic Games/UE_5.8/Engine缺Binaries及RunUAT，CreateProcess错误2，零UE进程，create.log为空。已查安装登记和用户Builds注册，无可用替代；已向用户问新路径。未安装/下载/关闭程序，不重复启动。恢复条件是有效UE5.8安装；局部环境阻塞，长期目标保持active。接入差异已备在Liner528/prepared/bindings.json，只追加两行、旧绑定逐字段不变，未应用生产，桌面仍MAIN526。个人档未访问、Unity及冻结包不改。

已先在聊天给Claude完整提示词：MAIN528主项ART-FLIGHT-03，用Route527原生量子外视图、相机与实际材质读回做CPU边界投影诊断，比较网格边/HUD/深度三类解释；缺运行时字段则列最少补拍数据，不猜根因。备用只算C03三张现有外视的最小距离/观察中心修正，保持FOV、手动轨道、碰撞收臂及K01。零新资产、零工程改动、最多两张分析图/两次尝试。契约quantum-boundary-main528锁来源SHA。源代码模板不等于已安装材质，旧Cockpit椭圆代码与运行时参数须分开判断。

'''
    for p in (L/'Docs/ArtRequests.md',A/'docs/并行开发.md'):
        md.insert_before(p,'## MAIN527 · 现装雪鸮航线视觉基线',block,identity='## MAIN528 · P26/P27舱内封闭验收与航行边界定位')
    p=L/'Docs/美术资源与优化清单.md';raw=p.read_bytes();s=raw.decode('utf-8')
    s=s.replace('P26已通过CPU与隔离原生、GPU待验；其范围外右前缺口已派独立P27侧内衬，待候选',
                'P26已通过CPU与隔离原生；P27已交且CPU通过。两件合并原生/实拍待引擎恢复：当前UE5.8 Binaries缺失，未安装')
    start=s.index('下一动作：');end=s.index('\r\n\r\nMAIN517：',start)
    s=s[:start]+'下一动作：恢复有效UE5.8安装后只补P27原生导入/重开，与P26合并两档楼梯、走近、坐姿实拍，通过才更新桌面；已通过的灯光与几何不重验。引擎缺口已记Liner528/native/launch-failure.json并向用户询问，当前桌面MAIN526保持。Claude按MAIN528继续真实量子硬边的CPU定位，备用C03外视最小构图建议，无新资产或长渲染。'+s[end:]
    md.atomic_write(p,md.crlf(s),expected=raw)
    print('P27 CPU receipt + unapplied integration plan + MAIN528 author contract recorded.')

if __name__=='__main__': main()
