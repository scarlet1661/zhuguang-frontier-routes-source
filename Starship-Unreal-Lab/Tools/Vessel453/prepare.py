"""Make an engineering collision description from frozen P0, no author writes."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];ROOT=LAB.parent;HERE=Path(__file__).parent;E=LAB/'Automation/Evidence/Vessel453'
P=ROOT/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/staging-p0'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha
from Workflow.shared_markdown import insert_before
assert read(LAB/'Automation/Evidence/Vessel452/native/assets.json')['passed']
d=read(P/'data/layout.json');c=read(P/'data/collision-proposal.json');m=read(P/'data/mechanisms.json')
models=read(P/'manifest.json')['fbx'];moving={p:q['id'] for q in m['mechanisms'] for p in q['movingParts']}
# P0's wall_boxes(set()) exports closed slices despite the keepOpen contract.
# Cut only the three declared exterior apertures; moving panels supply closure.
hull=[];cuts=[]
for original in c['hull']:
    fragments=[original]
    for opening in c['keepOpen']:
        if opening.get('side') not in ('port','starboard'):continue
        if not original['name'].startswith('hull_wall_'+opening['side']+'_'):continue
        remaining=[]
        for b in fragments:
            lo,hi=b['min'],b['max'];x0=max(lo[0],opening['x'][0]);x1=min(hi[0],opening['x'][1]);z0=max(lo[2],opening['z'][0]);z1=min(hi[2],opening['z'][1])
            if x0>=x1 or z0>=z1:remaining.append(b);continue
            cuts.append(dict(box=b['name'],opening=opening['name'],cutX=[x0,x1],cutZ=[z0,z1]))
            regions=[([lo[0],lo[1],lo[2]],[x0,hi[1],hi[2]]),([x1,lo[1],lo[2]],hi),
                     ([x0,lo[1],lo[2]],[x1,hi[1],z0]),([x0,lo[1],z1],[x1,hi[1],hi[2]])]
            for k,(a,b0) in enumerate(regions):
                if all(a[j]<b0[j] for j in range(3)):remaining.append(dict(name=b['name']+f'_aperture{k}',min=a,max=b0))
        fragments=remaining
    hull.extend(fragments)
write(E/'collision-adaptation.json',dict(reason='Native boarding blocked by hull_wall_starboard_26; static proposals include closed hull slices. Apply source keepOpen apertures in engineering layer, keep author files and visible geometry unchanged.',cuts=cuts,sourceBoxes=len(c['hull']),outputBoxes=len(hull)))
convex=[]
for piece in d['pieces']:
    if piece['file']=='SM_C03_Deck' or piece['file'] in moving:
        assert piece['convex'],piece['name']
        convex.append(dict(id=piece['name'],part=piece['file'] if piece['file'] in moving else '',vertices=piece['V']))
liner=next(p for p in d['pieces'] if p.get('inward'))
triangles=[]
for f in liner['F']:
    for i in range(1,len(f)-1):triangles.extend([f[0],f[i],f[i+1]])
# Source stair solids are used as authored; no invisible ramp across seven steps.
# The exterior boarding ramp is the actual moving planar greybox at 38 degrees.
scene=dict(schema='vessel-interior/1',vessel='snowowl_c03',sourceSha256sums=sha(P/'SHA256SUMS.txt'),
    meshes=[dict(id=n,path='/Game/Wayfarer/Inspection452/C03P0/'+n) for n in models],
    boxes=hull+c['interior'],convex=convex,liner=dict(vertices=liner['V'],triangles=triangles),
    mechanisms=m['mechanisms'],markers=read(P/'data/markers.json')['markers'])
write(E/'scene.json',scene)
routes=[
 dict(id='boarding',points=[[160,800,-260],[160,740,-250],[160,600,-140],[160,445,-25],[160,345,-30],[160,200,-30]]),
 dict(id='pilot',points=[[160,200,-30],[350,0,-30],[440,0,-30],[665,0,100],[740,-72,100],[830,-72,100]]),
 dict(id='robot_home',points=[[160,200,-30],[230,0,-30],[230,-290,-30]]),
 dict(id='parts_store',points=[[160,200,-30],[160,0,-30],[60,-290,-30]]),
 dict(id='repair_cooling_a',points=[[160,200,-30],[0,197,-30],[-100,197,-30],[-330,220,-30]]),
 dict(id='repair_cooling_b',points=[[160,200,-30],[0,197,-30],[-100,197,-30],[-850,220,-30]]),
 dict(id='repair_drive_left',points=[[160,200,-30],[0,197,-30],[-1100,197,-30],[-1190,197,-30],[-1190,0,-30],[-1340,-215,-30]]),
 dict(id='repair_drive_right',points=[[160,200,-30],[0,197,-30],[-1100,197,-30],[-1190,197,-30],[-1340,215,-30]]),
 dict(id='port_transfer_aisle',points=[[160,200,-30],[160,0,-30],[0,-285,-30],[-100,-285,-30],[-760,-285,-22]])]
for i in range(4):routes.append(dict(id=f'cold_{i+1}_service',points=[[160,200,-30],[0,197,-30],[-100,197,-30],[-200-260*i,199,-30]]))
write(E/'routes.json',dict(routes=routes,scope='Explicit prototype walk routes through authored openings; actual CharacterMovement drives each route, no teleport between points.'))
block='''## MAIN453 · 雪鸮舱内碰撞与真实行走验证（Codex，2026-11-11，进行中）

上轮MAIN452完成16分件原生导入，属实际增量，身份/材质/UV不重验。作者机构修正仍按MAIN452，范围未变，不重复派工。本轮复用原生资产与P0分件，Tools/Vessel453在隔离宿主建立船型场景：静态舱壁、真实甲板/七阶、内衬顶面、随机构变换的凸体、21挂点；门和梯按显式轴心矩阵求姿态。正式Source/Content、存档和Unity不动。

用原生CharacterMovement按现装r32/半高89、跨阶30cm/坡度48°验证登船入口、驾驶座和工位，不以2D寻路代替真实碰撞。机器人本轮仅核同尺寸通路，轮胎贴地与K01写死的导航范围须后续船型化，不冒称已完整接机器人。起落架收纳/货梯8cm接驳仍等作者新件，不能放行整船或发布。只测新增几何，不重跑已验交易、存档或旧UI；CPU无窗口、无GPU/OS输入，原生证据随后补。

'''
for p in (LAB/'Docs/ArtRequests.md',ROOT/'Starship-Interior/docs/并行开发.md'):
    insert_before(p,'## MAIN452 · 雪鸮灰模接收与机构收口',block,identity='## MAIN453 · 雪鸮舱内碰撞与真实行走验证')
print(dict(convex=len(convex),wallBoxes=len(scene['boxes']),linerTriangles=len(triangles)//3,routes=len(routes)))
