"""Lock the already-authorized mining stage while the north exterior is verified."""
import hashlib,importlib.util,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];G=L.parent;A=G/'Starship-Interior';sys.path.insert(0,str(L/'Tools'))
from Workflow import shared_markdown as md
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ref(p):return dict(path=str(p),sha256=sha(p))
def write(p,v):p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def main():
    target=L/'Docs/ArtContracts/ART-WORLD-11-belt-mine-worksite-main563.json';assert not target.exists()
    old=read(L/'Docs/ArtContracts/ART-WORLD-10-outer-hub-exterior-main561.json')
    report=L/'Automation/Evidence/Station559/outer-reuse-review.json';r=read(report);assert r['passed']
    P=A/'artifacts/gameplay-art/ART-WORLD-04-outer-belt-v1/staging-p0'
    spec=importlib.util.spec_from_file_location('minesource',Path(__file__).with_name('review.py'));helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
    mainids={f'belt_mine/{i:03d}' for i in (0,1,2,3,10,11,12)};backupids={'belt_mine/004'};parts=[]
    for row in r['sites']['belt_mine']:
        if row['id'] not in mainids|backupids:continue
        src=Path(row['source']['path']);assert sha(src)==row['source']['sha256'] and sha(Path(row['native']['path']))==row['native']['sha256']
        q=helper.unpack(src);parts.append(dict(id=row['id'],source=row['source'],installed=row['native'],activeAsset=row['activeAsset'],assembly=row['originalAssembly'],
            triangles=len(q['tris']),slots=q['names'],uvLayers=[helper.k.value(x.one('Name').props[0]).decode() for x in q['g'].find('LayerElementUV')],
            boundsRawFbxCm=[q['vertices'].min(0).tolist(),q['vertices'].max(0).tolist()],
            nativeRule='Imported mesh (raw.x,-raw.y,raw.z), then runtime +90 yaw once -> piece local (raw.y,raw.x,raw.z). Apply original instance axes/scale/location once.',
            group='main' if row['id'] in mainids else 'backup',scope='inside each original closed solid' if row['id'] in mainids else 'UV/material only; preserve all geometry and normals'))
    assert len(parts)==8 and len({x['source']['path'] for x in parts if x['group']=='main'})==5
    views=[x for x in read(P/'data/export.json')['frames'] if x['site']=='belt_mine'];assert len(views)==2
    contract=dict(task='MAIN563',status='author制作；MAIN561工程验收并行',scope=dict(main=sorted(mainids),backup=sorted(backupids),parts=parts),
        goal='Make loading, processing and ore storage readable as a complete mining worksite at ordinary approach/berth distance without changing silhouette or gameplay.',
        limits=dict(main=dict(newPBRsets=1,maxTexture=2048,maxPrivateMI=4,maxNetAddedTriangles=6000,maxCPUBeforeAfterPairs=2),
            backup=dict(geometryChange=False,preferExistingRockTextures=True,newTextureSets=1,maxTexture=1024,maxPrivateMI=1,maxCPUBeforeAfterPairs=1),attemptsPerItem=2),
        referenceViews=dict(source=ref(P/'data/export.json'),views=views,note='CPU references, not native proof. One normal berth detail view may replace raised overview; identify camera.'),
        reuse=old['reuse'],currentAssembly=ref(L/'Content/World428/Data/assembly.json'),
        runtimeSources=[ref(L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerOuterArt.cpp')],
        required=['Preserve original solids, pivots, slots/order, UV channel count, source bounds and instance poses.',
            'Focus wear/material/limited inset structure at transfer interfaces; broad calm paint, dark supports, restrained ore dust. No moving machinery, text or new UI.',
            'Preserve glass/lamp-face/shared materials, all other rocks/modules/buoys, lights/exposure, ship, pad, routes, collision, saves and Unity.',
            'Current original query colliders remain; only private visual overrides on belt_mine after the original scene has been built.',
            'Source and current installed SHA are locked per row. Reused assets referenced by path/SHA, not copied.',
            'Deliver editable source, frozen minimal candidate, bindings/rollback, original-solid geometry evidence, minimal same-view CPU pairs.',
            'MAIN561 main and decks are frozen; no rerender/repack unless a specific native/visual defect is reported.'],
        integrationDestination='/Game/World428/Finish563/',authorDirectory='Starship-Interior/artifacts/gameplay-art/ART-WORLD-11-belt-mine-worksite-v1',
        stop='At most two justified attempts per item; no normal-distance benefit -> stop, do not add arbitrary details or long render.')
    write(target,contract)
    prompt='''MAIN563：砾环采掘作业区完整设备组。先读本契约、ArtRequests最新MAIN、文案必读及美术清单。
主项belt_mine/000–003、010–012，7实例5网格：装载门架、输送机、破碎机、井架、三只矿料箱。保留轮廓/位置/承载面/净空，仅原实体内细化；重点是壳体、接头、磨耗面、矿尘，形成输送—处理—储存的功能层次。最多一套2048 PBR、4私有MI、净增6000三角，先复用，不堆螺丝、不加运转/文字/交互。
独立备用004开采岩壁：零几何，仅UV/私有材质；优先复用岩面贴图，确需新制最多1024一套PBR/1MI。其它岩体地形不动。
来源/现装SHA/槽位/装配/取景已锁定。WORLD11新目录独立交主项和备用，逐实例绑定与回退、可编辑源、原实体包含证明。主项最多两组720p CPU对照，备用一组；每项最多两次，有收益才交，无收益停止，不渲长片。
保留玻璃灯面/共享材质、船体/泊位/航路/装卸/碰撞/灯光曝光/玩法/存档/Unity与所有冻结包。MAIN561两包不重做；仅工程证实的问题另目录小修。作者三个标记false。
'''
    target.with_name(target.stem+'-prompt.txt').write_bytes(prompt.encode())
    block='''## MAIN563 · 砾环采掘作业区完整样段派工（Codex，2026-11-15）

MAIN561北辰主项ee14d23c与平台47421269均已交齐并通过原始FBX增量检查；隔离原生/普通画面仍在工程进行，不重复出包。已先在聊天给Claude完整提示词，转长期目标第3阶段制作。

主项belt_mine/000–003、010–012：7实例5网格，装载/输送/破碎/井架/矿料箱，原实体内有限细化，≤2048一套PBR/4私有MI/+6000三角。独立备用004岩壁只UV/材质、零几何，优先复用，最多1024一套PBR/1MI。契约ART-WORLD-11-belt-mine-worksite-main563.json锁源/原生SHA/装配/槽/原取景。主两组备用一组720p CPU对照、各两次有依据尝试，无收益停止。

轮廓、布局、其它岩体、船体、泊位/航路/装卸、原碰撞、玻璃灯面、共享材质、灯光曝光、玩法/存档/Unity与冻结包保持。Claude占用WORLD11新目录；Codex继续Tools/Outer561定向接入/实拍，桌面已验MAIN562保持。此为下一阶段派工，不宣称北辰外观或长期目标已经完成。
'''
    for p in (L/'Docs/ArtRequests.md',A/'docs/并行开发.md'):md.insert_before(p,'## MAIN562 · 北辰站内墙地与导向通过并发布',block,identity='## MAIN563 · 砾环采掘作业区完整样段派工')
    p=L/'Docs/美术资源与优化清单.md';raw=p.read_bytes();s=raw.decode('utf8')
    s=s.replace(s.split('\r\n')[0],'当前阶段：北辰站内MAIN562已发布；MAIN561外观主项和平台均交齐、工程原生与实拍中；Claude按MAIN563制作砾环设备组及岩壁备用。',1)
    s=s.replace('MAIN561已按实际装配锁定8实例6网格，备用2平台；Claude开始制作','MAIN561主项ee14d23c/平台47421269交齐，CPU增量通过，工程原生与实拍中',1)
    s=s.replace('已授权阶段；保留布局/轮廓，不新增运转玩法','MAIN563已锁7实例5设备主项及004岩壁备用；Claude制作，不新增运转玩法',1)
    md.atomic_write(p,md.crlf(s),expected=raw)
    print('MAIN563 contract',sha(target))
if __name__=='__main__':main()
