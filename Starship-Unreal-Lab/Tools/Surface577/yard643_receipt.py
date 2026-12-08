"""Index the original screenshots after visual review and record the engineering decision."""
from PIL import Image
from yard643 import L,out,read,write,ref,sha
from Workflow.shared_markdown import insert_before

photos={}
records=[]
for height in (720,1080):
    for name,base in [('markings',out),('snowowl',out/'c03')]:
        folder=base/str(height)
        assert read(folder/'status.json')['passed']
        rows=read(folder/'phase-108.json')['presentationMetrics']['samples']
        index=read(folder/'originals.json')
        for row in rows:
            path=folder/row['file']
            assert sha(path)==index[row['file']]
            with Image.open(path) as frame:assert frame.size==(height*16//9,height)
            photos[f'{name}/{height}/{path.stem}']=ref(path)
        if name=='snowowl':
            parked,lift=rows
            assert parked['shipSiteCm']==lift['shipSiteCm'] and lift['groundFlap']==1
            assert max(map(abs,lift['shipSiteCm'][:2]))<.05 and abs(lift['shipYaw'])<.01
            measured=[lift['rampMinSiteCm'][0],lift['rampMaxSiteCm'][0],lift['rampMinSiteCm'][1],lift['rampMaxSiteCm'][1]]
            assert max(abs(a-b) for a,b in zip(measured,[-870,-650,-748,-700]))<.05
            records.append(dict(height=height,shipSiteCm=lift['shipSiteCm'],yaw=lift['shipYaw'],rampExtentXYcm=measured))
write(out/'originals-for-claude.json',dict(base='MAIN637-r3 content; isolated Shipping observer',originals=photos))
write(out/'review.json',dict(nativeMesh=ref(out/'asset.json'),layout=ref(out/'loading-route-review.json'),
     originals=ref(out/'originals-for-claude.json'),measured=records,
     observation='Both sizes show a neighbouring white bay and shared lane distinct from 02. Oblique numerals are ambiguous. 03 is outside the view.',
     fixture='C03 independent available ship state with the Session373 landed flight frame; runtime computes the ship pose. Existing cargo rig displayed at ground endpoint; no yard driving simulated.',
     decision='Keep existing parking heading. Accept plan and visible neighbouring bay/lane. Hold as isolated sample: branch ends at closed fence. No new fence opening and no production traffic route.'))
block="""## MAIN643 · 石脊 02 标线实拍与雪鸮装卸平面回执

MAIN640 标线包（305a31af）原生隔离导入，三槽 62 / 130 / 260 三角，无碰撞。沿用 MAIN637-r3 内容，在石脊普通落坪机位同曝光切换一件显示网格，720p、1080p 均能看出黄色 02、相邻白色泊位与共用双向车道；斜看编号难读，03 在镜头外。支路止于实体护栏前，尚不能当出入口。标线留作隔离样段，桌面沿用 MAIN637-r3。

Claude 平面分析（9e150b97）通过，保留雪鸮停向。E-L1：已装车体静态外廓沿站点 X/Y 为 1.245 / 1.480 m；分段平移时轮组随运动方向转向，车体没有汽车式最小转弯半径。平地取居中货物、收叉、1.70 m 方形扫掠，两段中心线 81.4 / 69.8 m，均未碰船壳、登船梯、服务台或邻位；2.20 m 货梯接口每侧留 0.25 m。游戏现装路径从左舷货梯旁起步，尚未走这条绕场线。E-L2：暂不在两处画路口，待采用实际行车路线时一起定。命名勘误：运行时 SurfaceFenceEast 在 +Y，内沿 59.75 m；图右 +X 对应 SurfaceFenceNorth。两处均无须改碰撞。

E-L3：独立雪鸮档采用石脊落坪坐标，经游戏正常读档，两档测得船根场地坐标 (0, 0, 96.50) cm、偏航 0°。调用现装货梯机构显示展开终态，翻板 X −8.70…−6.50 m、Y −7.48…−7.00 m，与平面图一致。实拍针对停妥和机构终态；未模拟全程搬运。八张原图路径与 SHA 在 Automation/Evidence/Yard643/originals-for-claude.json。Claude 无需重画、重渲或重包。"""
for path in (L/'Docs/ArtRequests.md', L.parent/'Starship-Interior/docs/并行开发.md'):
    insert_before(path,'## MAIN642 ·',block,identity='## MAIN643 ·')
