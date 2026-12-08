"""Record the user-directed mother-rock scope; no game or author-package edits."""
import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
E = L / 'Automation/Evidence/Foundation574'
A = L.parent / 'Starship-Interior'
W = A / 'artifacts/gameplay-art/ART-WORLD-14-belt-environment-v1'
P = L / 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
sys.path.insert(0, str(L / 'Tools'))
from Workflow import shared_markdown as md

def read(p): return json.loads(p.read_bytes())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def ref(p): return dict(path=str(p), sha256=sha(p))
def write(p, data):
    p.parent.mkdir(parents=True, exist_ok=True)
    assert not p.exists(), str(p)
    p.write_bytes((json.dumps(data, ensure_ascii=False, indent=2) + '\n').encode())

def main():
    E.mkdir(parents=True, exist_ok=True)
    old = L / 'Automation/Evidence/Environment571'
    source = P / 'WayfarerOuterPorts.cpp'
    text = source.read_text('utf8')
    assert 'SetBoxExtent(FVector(7000,6000,25))' in text
    assert 'SetRelativeLocation(FVector(0,0,-190))' in text
    assert 'Visual(Pad,FVector::ZeroVector,FVector(14000,12000,50),2)' in text
    runtime = dict(id='belt_mine/runtime-pad', frame='site-local UE cm',
                   boundsCm=[[-7000,-6000,-215],[7000,6000,-165]],
                   source=ref(source), actualAsset='/Engine/BasicShapes/Cube',
                   collision='existing UBoxComponent, extent (7000,6000,25), centre (0,0,-190); unchanged',
                   meaning='运行时泊位板，不在World428 assembly.json的105行内。')
    write(E/'runtime-pad.json', runtime)
    shots = []
    for height in (720,1080):
        receipt = old/f'terminal-r2/shipping/{height}/phase-108.json'
        q = read(receipt)['presentationMetrics']
        for s in q['samples']:
            if not s['after']: continue
            shots.append(dict(height=height, image=ref(receipt.parent/s['file']), receipt=ref(receipt),
                **{k:s[k] for k in ('camera','rotation','fov','siteRoot','siteCameraCm','phase','external','seated','orbitManuallyTurned')}))
    write(E/'actual-views.json', dict(task='MAIN574', ordinaryBaseline='MAIN571', cameras=shots,
        warning='现有外视是玩家正常轨道转向工作区，不是默认追尾。不得把旧-X arrival称为实际+X航路；近泊位遮挡严重时补正常可达机位，不能靠特设仰视作为唯一收益证据。'))
    sources = [old/n for n in ('existing-scene.json','protection.json','route-and-frame.json','references.json','originals-for-claude.json')]
    sources += [L/'Content/World428/Data/assembly.json',L/'Content/World428/Data/environment571.json',
                E/'runtime-pad.json', E/'actual-views.json']
    materials = ['/Game/World428/Finish568/MI_W13_RockMass', '/Game/World428/Finish563/MI_W11_CutFace', '/Game/World428/Finish563/MI_W11_MineFrame']
    contract = dict(task='MAIN574', parentGoal='MAIN571', status='author-ready; visible foundation redesign',
        request='用户指出整片平台依旧悬浮；应建在大型母岩上或成为可信空间站。砾环本轮选大型母岩采掘基地。',
        priority='MAIN572停止独立发布；MAIN573已开工时先保留并完成当前可交付步骤，再做本项；星图需求不取消。',
        output=dict(root=str(W), source='source-foundation-p0', candidate='candidate-foundation-p0'),
        sources=[ref(p) for p in sources],
        main=dict(target='同一块不规则大型母岩承载北侧采掘/装载、中央泊位和南侧储运台；切削台地不是漂浮薄片。',
            geometry='一套连贯母岩主体，可拆为最多3个闭合块方便导入；不是把现有岩球等比放大，也不是给平台贴一块规则长方体底座。',
            designEnvelopeMetres=dict(min=[-300,-220,-250],max=[300,330,90]),
            envelopeStatus='制作搜索范围，不是必须填满的包围盒，也不是已经完成的碰撞批准。目标横向约400–600m、明显百米级厚度；由实际机位决定轮廓。',
            composition=['下部是有厚度、不规则破裂面的完整母岩，进近时先读出基地依托。',
                '北部现装切岩面、母岩005/006/007可成为连贯上部露头；连接处只允许列明的岩-岩埋接，无表面共面闪烁。',
                '南北平台下必须有实际岩面/短基座落点，中央泊位由两侧基座接到同一母岩。不能只有两条细梁跨空。',
                '岩面台地有可辨人工切削与未开采岩壳边缘；不重复雕螺栓或增加无关设备。'],
            constraints=['只新增母岩和必要基座；现装飞船、泊位板、平台工作面、货物/搬运车/机构、航标、设备变换不动。',
                '原进近盒X±500m/Y±45m/Z[-5,35]m与泊位盒X±70m/Y±60m/Z[-1.85,35]m保持净空。',
                '进近盒下方的母岩顶部建议Z≤-5.5m；靠两侧平台的岩台可升至实际平台底面，但必须在保护盒之外。',
                '新增连接不准穿入或盖住路面；允许的岩-岩埋接、岩-基座端点接合逐对列出，不把它们泛化为任意相交豁免。',
                '保留现有61块中远景岩群和星系坐标，不再用增加散石数量替代母岩主体。',
                '不修改太阳、曝光、灯光、玩家相机来制造收益。'],
            budget=dict(meshesMax=3, lod0TrianglesMax=16000, newTextures=0, slotsPerMeshMax=2),
            collision='交母岩封闭体与碰撞建议；工程在隔离环境决定新件query。原碰撞不动，NoCollision不能当作避让证明。'),
        materials=[dict(asset=m, source=ref(L/('Content/'+m.removeprefix('/Game/')+'.uasset'))) for m in materials],
        backup=dict(target='平台/泊位—母岩的少量短基座与锚固接点，同一整体方案内完成',
            source=ref(W/'candidate-connectors-p1/SHA256SUMS.txt'),
            scope='优先复用MAIN572冻结连接件，仅在新母岩方案确实需要且正常视距可见时用。无需重包；给出复用行和SHA。缺件才新增，最多4实例/2000三角，复用MineFrame。',
            deliver='接点/受保护部位/有意接合表及最小替换索引；不做独立装饰精模。'),
        acceptance=['正常+X进近和正常外视必须读成建在岩体上的基地，不能只在特殊仰视下读得出。',
            '同机位保留原太阳/曝光/飞船和相机；CPU最多三组720前后对照，其中至少一组沿实际+X航线。',
            '近泊位若船体遮挡下部，补平台边缘正常可达视角；不把被遮挡视角宣称明显改善。',
            '完整网格与保护体、货运接口的几何关系必须检查；几何相交名单区分有意岩体埋接与设备/通行穿插。',
            '原生位置/法线/槽位、重开、真实航路与整船净空、720/1080普通实拍由工程负责。'],
        delivery=['可编辑源、FBX、装配/材质/复用表、保护与接点检查、必要回退、SHA清单',
            '整体低模候选先交，不等待新贴图或细件精修；首次构图与接点充分后才考虑正式细化'],
        stop=dict(attemptsMax=2, cpuPairs720Max=3, noLongRender=True,
            condition='正常机位仍像悬浮薄板或必须破坏功能净空才成立时停，交具体冲突，不继续堆细节。'),
        protected=['个人档不访问','Unity备用','所有冻结作者包','游戏规则/存档格式','既有已验资产和同源证据'],
        installed=False, unrealVerified=False, gpuVerified=False)
    write(L/'Docs/ArtContracts/ART-WORLD-14-mother-rock-main574.json', contract)
    native = read(L/'Automation/Evidence/Connections574/native-verification.json')
    write(L/'Docs/ArtContracts/ART-WORLD-14-belt-connections-main574-review.json', dict(
        task='MAIN574', source=ref(W/'candidate-connectors-p1/SHA256SUMS.txt'),
        cpu=ref(L/'Automation/Evidence/Connections574/candidate-cpu.json'),
        native=ref(L/'Automation/Evidence/Connections574/native-verification.json'),
        result='isolated import passed; held from installation by user-directed composition redesign',
        explanation='MAIN572按原契约完成，非作者制作缺陷。细梁无法单独解决悬空平板的整体问题；保留作母岩方案复用来源。',
        maximumNativePositionErrorCm=max(p['positionErrorCm'] for r in native['readbacks'] for p in r['parts']),
        originalAssetChanges=0, gameplayChanges=0, installed=False, unrealVerified=True, gpuVerified=False,
        nextContract='ART-WORLD-14-mother-rock-main574.json'))
    block='''## MAIN574 · 砾环改为大型母岩上的采掘基地，停止细梁单独发布（用户纠正，2026-11-15）

用户指出仍是平面悬在太空；本轮方向改为整体大型母岩、切削台地与平台落点，不再靠周围碎石或细梁替代主体。原MAIN571目标继续，已装岩带只是局部增量；桌面MAIN571保持，整体合理化尚未完成。

MAIN572候选9042bb1a已核29文件，四网格隔离导入/重开与逐三角位置/法线/UV/槽位通过，最大位置误差0.00055cm；无GPU验收、未安装，无作者返修。隔离资产保留复用，不继续这八件的独立封包或实拍。回执ART-WORLD-14-belt-connections-main574-review.json。

已先在聊天给Claude完整提示词。主项按ART-WORLD-14-mother-rock-main574.json在source-foundation-p0/candidate-foundation-p0新目录交整体灰模；母岩最多3网格/16000三角，复用RockMass/CutFace，不新出贴图。允许改变新环境轮廓，飞船、实际泊位板、平台工作面、装卸/航路/原碰撞/灯光保留。运行时泊位板实际140×120m、Z[-2.15,-1.65]m，已补入Foundation574/runtime-pad.json；不能再漏掉装配表外的这一实体。

独立备用为平台/泊位到母岩的必要短基座接点，优先复用MAIN572，最多4新增实例/2000三角。有意岩-岩埋接与设备穿插分开；保护盒不变，新母岩不可用无碰撞掩盖净空。正常+X进近/正常外视必须读成岩上基地，不能只挑仰视；最多三组720 CPU对照/两次尝试，无整体收益停止。CPU图不作实机通过，工程后续按新候选只验新增风险。

MAIN573星图目录已开工，先保留并完成当前可交付步骤再接本项；星图确认目标后启航、任务快速定位的需求继续。无需重做MAIN572或已通过表面，所有冻结包/个人档/Unity保持；本轮未更新桌面。

'''
    for p in (L/'Docs/ArtRequests.md', A/'docs/并行开发.md'):
        md.insert_before(p, '## MAIN573 · 星图选港与委托快速导航（用户提出，Codex派工，2026-11-15）', block,
                         identity='## MAIN574 · 砾环改为大型母岩上的采掘基地')
    p=L/'Docs/美术资源与优化清单.md'
    md.insert_before(p, p.read_text('utf8').splitlines()[0],
        'MAIN574用户纠正：砾环仍像悬浮薄板，整体目标未完成。主项改为大型母岩＋切削台地灰模，备用少量基座接点；详见母岩main574契约。MAIN572隔离原生通过但停止独立发布，留作复用；MAIN571已装岩带保持。MAIN573星图保留当前工作后接本项。此条覆盖下方“仅待MAIN572最小连接”的旧计划。',
        identity='MAIN574用户纠正：砾环仍像悬浮薄板')
    prompt='''先读 ArtRequests MAIN574 和 ART-WORLD-14-mother-rock-main574.json。用户否定了只补碎石/细梁的方向；砾环要成为建在大型母岩上的采掘基地。主项是在新source-foundation-p0/candidate-foundation-p0制作连贯母岩、切削台地整体灰模，实际托住两侧作业区，中央泊位有基座落到同一岩体。复用既有RockMass/CutFace/MineFrame，不出新贴图。允许新环境轮廓变化，保留飞船、工作面、泊位高度和货运/航路/原碰撞；运行时泊位板已补进Foundation574/runtime-pad.json，不能漏建。原进近/泊位保护盒保持，母岩下部与侧向接点按契约。

备用：必要短基座/锚固接点，优先复用MAIN572，不重做、不强行全装；意图接合与设备穿插逐对分开。交可编辑灰模、FBX、装配/材质/接点/保护检查、回退和SHA，最多三组720CPU同机位对照，实际+X进近和正常外视必须一眼读成岩上基地，不能只靠特设仰视、改曝光或微观细节。两次有依据尝试，无整体收益就停。工程负责原生与普通720/1080验收，作者标记false。MAIN573已开工，保留并完成当前可交付步骤后接本项，星图需求不取消。冻结包、工程、存档和Unity不改。'''
    (E/'claude-prompt.txt').write_bytes(prompt.encode())
    print('MAIN574 mother-rock contract and user-directed hold registered; game/assets untouched.')

if __name__ == '__main__': main()
