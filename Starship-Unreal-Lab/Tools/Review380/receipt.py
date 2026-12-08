"""Record inspected native originals, without changing author or production assets."""
import importlib.util,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
s=importlib.util.spec_from_file_location('cargo380_receipt',Path(__file__).with_name('capture.py'));c=importlib.util.module_from_spec(s);s.loader.exec_module(c)
OUT=c.OUT;root=c.LAB.parent
compiled=c.read(OUT/'shipping-r2/build.json');images=[]
for height in [720,1080]:
 folder=OUT/f'shipping-mips/{height}';assert c.accepted(folder,compiled['sha'],height)
 rows=c.read(folder/'phase-108.json')['presentationMetrics']['samples']
 for name in ['ore-parts-F12','water-food-F12']:
  p=folder/(name+'.png');row=next(r for r in rows if r['file']==p.name);assert row['sameF12']
  images.append(dict(path=str(p),sha256=c.sha(p),height=height,pair=name,cameraLocal=row['cameraLocal'],rotation=row['rotation'],fov=row['fov'],syntheticCargoLayout=True,actualShipping=True))
c.write(OUT/'originals-for-claude.json',dict(task='MAIN380/381',scope='F12 original screenshots; isolated synthetic cargo layout, not installed production',exeSHA256=compiled['sha'],images=images))
frozen=c.read(OUT/'frozen.json');pkg=root/'Starship-Interior/artifacts/gameplay-art/ART-GP-002-cargo-labels/staging'
assert all(c.sha(pkg/n)==h for n,h in frozen.items())
assert c.read(OUT/'shipping-r2/cpu/status.json')['passed']
receipt=dict(task='MAIN380/381',resource='NEED-06 / GP002',resourceAccepted=True,isolatedNativeVerified=True,isolatedGpuVerified=True,installed=False,authorFrozenFlagsUnchanged=True,
 sourcePackage=str(pkg),sourceSumsSHA256=c.sha(pkg/'SHA256SUMS.txt'),exeSHA256=compiled['sha'],testOnly=True,
 evidence=dict(originals=str(OUT/'originals-for-claude.json'),native=str(OUT/'native/reload.json'),lifecycle=str(OUT/'shipping-r2/cpu/phase-108.json'),residency=str(OUT/'mips/texture.json')),
 observations=['720p/1080p同一F12位置可见矿料、配件、净水与食品的端面和斜通道面；本方目视能够区分对应轮廓与名称。','端面受局部光照影响比斜面暗，但保持轮廓；没有改灯光、曝光、图集或材质自发光。','本方最初接入的图集流送精度不足导致模糊；只将此共享图集设为NeverStream后，同EXE同机位恢复清晰，全部mip保留。','第一次水/食品摆放使食品被立柱挡住；已改独立测试货位，同机位补拍，未调整箱体或挂点。'],
 limitations=['独立合成货物布局及固定观察者机位；不是普通档的完整游玩或玩家辨认率测量。','药品与中性只验证映射和装卸，不声称本轮完成其视觉辨认验收。','仅隔离接入；正式生产安装与发布需另行处理，桌面仍MAIN378。'],
 integration=dict(owner='Codex',authorNewFilesRequired=[],reuse=['fbx/SM_CargoLabel_P2.fbx','fbx/SM_CargoLabel_P3.fbx','textures/T_CargoLabel_Atlas_BC.png','data/uv-table.json'],engineRequirements=['按原挂点、尺寸、单槽与运行时名称/数量定向接入','MI_CargoLabel_Graphic共用，BaseColor sRGB/BC1，原mip和过滤不变','此2048共享图集NeverStream=true；BC1完整mip约2.67MiB，不按箱体复制贴图','NoCollision、不投影；随每箱父节点移动，装卸和回收生命周期沿用已验路径'],rollback='移除本方实体货签适配及新资产引用；作者原件和原箱体保留'),
 authorRepairItems=[],nextAuthor='无需重画或重包。按originals-for-claude.json只读复用本轮原图及SHA；有新的正常视距证据再提出具体两图标返修。')
c.write(c.LAB/'Docs/ArtContracts/ART-NEED-06-labels-main380-review.json',receipt)
print('Four original F12 images indexed; isolated NEED-06 accepted, production not installed')
