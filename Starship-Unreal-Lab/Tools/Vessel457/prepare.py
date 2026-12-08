"""Build port-local input from installed collision assets; never regenerate ports."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=LAB/'Automation/Evidence/Vessel457';E.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha
from Workflow.shared_markdown import insert_before
from Workflow.plan import create
S=LAB/'SourceData/RuntimeWorld';m=read(S/'import-manifest.json');b=read(S/'bindings.json');nodes={x['id']:x for x in b['nodes']};bindings={x['actor']:x for x in b['actors']}
ports=[]
for h in b['hangars']:
    root=next(x for x in b['nodes'] if x['source']==h['root']);rm=root['world'];origin=[rm[11]*100,rm[3]*100,rm[7]*100]
    rows=[]
    for x in m['colliders']:
        if not x['sourceId'].startswith('world/'+h['port']+'/'):continue
        bound=bindings[x['id']];shift=[0.,0.,0.];n=nodes[bound['node']]
        if n['source'] in h['leaves']:shift[1]=-1420. if h['leaves'].index(n['source'])%2==0 else 1420.
        name=Path(x['fbx']).stem+'_'+x['id'];file=LAB/'Content/Wayfarer/Runtime/World/Meshes'/(name+'.uasset');assert file.exists()
        rows.append(dict(id=x['id'],asset='/Game/Wayfarer/Runtime/World/Meshes/'+name,assetFile=str(file),sha256=sha(file),
            position=[x['origin'][i]-origin[i] for i in range(3)],boundsMin=[x['boundsMin'][i]-origin[i] for i in range(3)],boundsMax=[x['boundsMax'][i]-origin[i] for i in range(3)],
            openDelta=shift,source=x['sourceId'],blocksPawn=bound['blocksPawn'],trigger=x['trigger']))
    ports.append(dict(id=h['port'],kind='hangar',contacts=rows,doorLeaves=len(h['leaves']),doorContacts=sum(any(r['openDelta']) for r in rows)))
# These are the runtime collision boxes in WayfarerSurfacePort / OuterPorts.
# Fit consumes the actual port floor. Test both endpoints of the existing
# ConfigureSurfaceHull admission interval; do not invent a fixed C03 floor.
outer=read(LAB/'Content/World428/Data/assembly.json')
for id in ['agri_surface','mine_surface','outer_hub','belt_mine','silent_relay']:
    rows=[]
    for x in outer['pieces']:
        if x['site']!=id:continue
        file=LAB/'Content'/(x['asset'].removeprefix('/Game/')+'.uasset');assert file.exists()
        rows.append(dict(id=x['id'],asset=x['asset'],assetFile=str(file),sha256=sha(file),position=x['locationUeCm'],
            xAxis=x['xAxisUe'],zAxis=x['zAxisUe'],scale=x['scale'],forcedLod=x['forcedLod'],boundsMin=x['boundsUeCm'][0],boundsMax=x['boundsUeCm'][1]))
    ports.append(dict(id=id,kind='pad',surface=id.endswith('_surface'),contacts=rows,floorCases=[-185.,-165.]))
write(E/'ports.json',dict(ports=ports,source={str(p):sha(p) for p in [S/'bindings.json',S/'import-manifest.json',
    LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerSurfacePort.cpp',LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerOuterPorts.cpp',
    LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerOuterArt.cpp',LAB/'Content/World428/Data/assembly.json']},
    scope='Installed meshes for three shared hangars and 105 outer-region contacts, plus runtime pad/fence/service boxes. Pad floor tested at both admitted bounds [-185,-165]; production supplies measured floor. No port edits.'))
block='''## MAIN457 · 雪鸮港口停泊基准与净空（Codex，2026-11-11，进行中）

上轮实际增量为机器人四工位通行/归位和8支承件原生检查；滑架一件返修由Claude按MAIN456继续，source-p2-lift-support-r1正在制作，不重复派工。工程本轮先做不依赖新滑架的港口停泊：保持现装港口地面，用C03实际部署包络/地面基准求船体偏移，验证三个机库门口和五个港坪的原生防撞、门梯/货梯展开空间，已有舱内/货运不重跑。Tools/Vessel457隔离候选；未接正式换船、存档或发布。无GPU/窗口/输入，保留个人档、Unity和冻结资源。

'''
for p in [LAB/'Docs/ArtRequests.md',LAB.parent/'Starship-Interior/docs/并行开发.md']:
    insert_before(p,'## MAIN456 · 雪鸮机器人停放与船型路径',block,identity='## MAIN457 · 雪鸮港口停泊基准与净空')
write(E/'test-plan.json',create([p.relative_to(LAB).as_posix() for p in T.rglob('*') if p.is_file()],task='MAIN457',test_only=True,impacts=('navigation',),scope_review='Isolated C03 port-local berth and collision only; actual new collision queries plus closed-door/uncorrected-height controls. No publishing or user saves.'))
print('Prepared',len(ports),'ports with',sum(len(x.get('contacts',[])) for x in ports),'installed contacts')
