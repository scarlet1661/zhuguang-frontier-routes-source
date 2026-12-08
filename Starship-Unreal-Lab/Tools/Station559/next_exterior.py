"""Lock current north exterior ownership for the next already authorized art stage."""
import hashlib,importlib.util,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];G=L.parent;A=G/'Starship-Interior';E=L/'Automation/Evidence/Station559'
sys.path.insert(0,str(L/'Tools'))
from Workflow import shared_markdown as md
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def ref(p):return dict(path=str(p),sha256=sha(p))
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def main():
    target=L/'Docs/ArtContracts/ART-WORLD-10-outer-hub-exterior-main561.json';assert not target.exists()
    r=read(E/'outer-reuse-review.json');assert r['passed']
    P=A/'artifacts/gameplay-art/ART-WORLD-04-outer-belt-v1/staging-p0';p0=read(P/'data/assembly.json')['sites']['outer_hub']
    window=A/'artifacts/gameplay-art/ART-WORLD-05-station-interior-v1/candidate-window-p1/fbx/SM_W04_Hub_Terminal.fbx'
    reader=A/'artifacts/gameplay-art/ART-WORLD-09-outer-hub-interior-v1/candidate-main-p0/source/k6_fbxio.py'
    sp=importlib.util.spec_from_file_location('w10read',reader);k=importlib.util.module_from_spec(sp);sp.loader.exec_module(k)
    mainids={f'outer_hub/{i:03d}' for i in (2,3,4,5,6,9,10,11)};backupids={'outer_hub/007','outer_hub/008'};parts=[]
    for row in r['sites']['outer_hub']:
        if row['id'] not in mainids|backupids:continue
        src=window if row['id']=='outer_hub/006' else Path(row['source']['path'])
        assert sha(Path(row['native']['path']))==row['native']['sha256']
        if row['id']!='outer_hub/006':assert sha(src)==row['source']['sha256']
        d=k.read(src);o=next(n for n in d['top'] if n.name=='Objects');g=o.one('Geometry')
        verts=k.value(g.one('Vertices').props[0]).reshape(-1,3);ix=k.value(g.one('PolygonVertexIndex').props[0]);assert len(ix)%3==0
        slots=[k.value(x.props[1]).split(b'\0')[0].decode() for x in o.find('Material')]
        meta=next(x for x in p0['pieces'] if x['piece']==src.stem)
        parts.append(dict(id=row['id'],source=ref(src),installed=row['native'],activeAsset=row['activeAsset'],assembly=row['originalAssembly'],
                          triangles=len(ix)//3,slots=slots,uvLayers=[k.value(x.one('Name').props[0]).decode() for x in g.find('LayerElementUV')],
                          boundsRawFbxCm=[verts.min(0).tolist(),verts.max(0).tolist()],axisWitnesses=meta['axisWitnesses'],
                          scope='UV/material only; unchanged geometry, openings and normals' if row['id'] in backupids|{'outer_hub/006'} else 'detail inside each original solid; preserve outer silhouette',
                          preserveSlots=[x for x in slots if 'Glass' in x],group='main' if row['id'] in mainids else 'backup'))
    assert len(parts)==10 and len({x['source']['path'] for x in parts if x['group']=='main'})==6
    views=[x for x in read(P/'data/export.json')['frames'] if x['site']=='outer_hub']
    contract=dict(task='MAIN561',status='author制作；工程MAIN560普通客户端验收并行',goal='Outer-region route stage2: recognizable north-hub service, supply and structure at normal approach/berth distance.',
      scope=dict(main=sorted(mainids),backup=sorted(backupids),parts=parts),
      limits=dict(main=dict(newPBRsets=1,maxTexture=2048,maxPrivateMI=4,maxNetAddedTriangles=6000,maxCPUBeforeAfterPairs=2),
                  backup=dict(geometryChange=False,newTextureSets=1,maxTexture=1024,channels=['BC','ORM'],maxPrivateMI=2,maxCPUBeforeAfterPairs=1),attemptsPerItem=2),
      referenceViews=dict(source=ref(P/'data/export.json'),views=views,note='Frozen CPU framing only, not native proof; native camera uses actual site root. One normal berth detail view may replace raised overview if needed; identify it explicitly.'),
      reuse=[ref(A/'artifacts/gameplay-art/ART-WORLD-04-outer-belt-v1/candidate-material-p1/SHA256SUMS.txt'),ref(E/'outer-reuse-review.json'),ref(E/'outer-reuse-preview-notes.json')],
      runtimeSources=[ref(L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'/n) for n in ('WayfarerOuterArt.cpp','WayfarerStationInterior.cpp')],
      currentAssembly=ref(L/'Content/World428/Data/assembly.json'),currentWindowAssembly=ref(L/'Content/Station434/Data/assembly-before559.json'),
      required=['One complete functional cluster, preserve broad calm surfaces; concentrate detail on joints and service interfaces.',
        'Actual 006 source is Station434 window shell. World428 table still names old solid shell: never replace from that stale source.',
        'Old material candidate Tint is sRGB, decode explicitly; metallic values are constants because the old ORM B channel is zero.',
        'Preserve installed glass/lamp materials. Old opaque DarkPanel suggestion is not authorized for glass.',
        'Native meshes include query collision. Engineering keeps original collider separate if visual geometry changes.',
        'Engineering applies north-only visual overrides after industrial cloning and after station-window shell assignment.',
        'No modified shared materials, changes to lights/exposure/sun, ship, station interior, doors, collision, routes, saves or Unity.',
        'No copied reused package files; map by original path/SHA. All author flags stay false.',
        'Each new vertex/triangle lies within its original component solid, not merely overall AABB; preserve nodes/pivots/slots/UV layer count.',
        'Deliver source, candidate, per-instance material/asset map, rollback identities, geometry proof, minimal same-view CPU pairs; no long render.'],
      integrationDestination='/Game/World428/Finish561/',authorDirectory='Starship-Interior/artifacts/gameplay-art/ART-WORLD-10-outer-hub-exterior-v1',
      stop='After two justified attempts or clear lack of normal-distance benefit, stop and report. Do not enlarge scope or force installation.')
    write(target,contract)
    prompt='''MAIN561：北辰进近与泊位外观升级。先读本契约、ArtRequests最新MAIN、玩家界面文案必读与美术清单。
主项outer_hub/002、003、004、005、006、009–011，8实例6网格：补给臂/塔/主脊/连接廊/服务楼/货物储存模块。形成完整功能区，保留轮廓和布局；仅原实体内细化，006只UV/材质且必须用现装观察窗源。最多一套2048 PBR、4私有MI、净增6000三角，先复用WORLD04，玻璃灯面共享槽不改。
独立备用007/008两块平台：零几何，承载面/净空不变，优先共图集，最多1024 BC/ORM和2MI。不要新增规则文字、按键或箭头。
来源/原生SHA/装配/槽/轴向/旧CPU取景已锁入契约。WORLD10新目录交可编辑源、最小候选、逐实例绑定与回退。主项最多两组720p CPU前后图，备用最多一组；最多两次有依据尝试，无收益停止。主项交齐直接做备用，不等GPU。MAIN559两包不改、不重出；灯光/曝光/碰撞/玩法/存档/Unity与所有冻结包不动。原碰撞由工程保留，三个验证标记false。
'''
    target.with_name(target.stem+'-prompt.txt').write_bytes(prompt.encode())
    block='''## MAIN561 · 北辰进近与泊位完整样段派工（Codex，2026-11-15）

MAIN559站内与导向两包交齐，CPU/隔离原生通过，MAIN560普通封包实拍进行中；不重做站内。已先在聊天给Claude完整提示词：主项002/003/004/005/006/009–011共8实例6网格，补给臂—服务楼—主结构—货物储存区；≤2048一套PBR/4MI/净增6000三角，仅原实体内细化，006观察窗外壳只UV/材质。备用007/008两块平台UV/材质、零几何，优先复用，≤1024 BC/ORM/2MI。每项两次有依据尝试，最多主项两组/备用一组720p CPU对照，不渲长片。

契约ART-WORLD-10-outer-hub-exterior-main561.json逐件锁现装SHA、正确观察窗源、装配、槽、轴向与旧取景；旧WORLD04材质只作复用起点，sRGB Tint/常量金属度需按契约处理。北辰私有替换在工业港克隆与站内换壳之后，保留原查询碰撞。站内、玻璃灯面、其它模块、航标、太阳灯光、轮廓、航路、玩法/个人档/Unity与冻结包不变。Claude占用WORLD10新源/候选；Codex继续MAIN560验收并保留桌面558直到通过，不把新派工当作当前发布完成。
'''
    for p in (L/'Docs/ArtRequests.md',A/'docs/并行开发.md'):md.insert_before(p,'## MAIN560 ·',block,identity='## MAIN561 · 北辰进近与泊位完整样段派工')
    p=L/'Docs/美术资源与优化清单.md';raw=p.read_bytes();s=raw.decode('utf8')
    old=s.split('\r\n',1)[0];s=s.replace(old,'当前阶段：MAIN559北辰站内/导向候选已通过CPU与隔离原生，MAIN560普通客户端实拍待完成；Claude按MAIN561继续北辰进近/泊位主项和两平台备用。桌面保持已验MAIN558。',1)
    s=s.replace('源件/现装身份通过；MAIN559契约已就绪，等待作者候选','MAIN559主项/导向交齐，CPU与隔离原生通过；MAIN560普通实拍/发布进行中',1)
    s=s.replace('已授权阶段；第一批后按实际装配锁件，不先复制全站','MAIN561已按实际装配锁定8实例6网格，备用2平台；Claude开始制作',1)
    md.atomic_write(p,md.crlf(s),expected=raw)
    print('MAIN561 source-locked contract:',sha(target))
if __name__=='__main__':main()
