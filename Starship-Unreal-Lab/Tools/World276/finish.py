from pathlib import Path
import json
LAB=Path(__file__).resolve().parents[2];OUT=LAB/'Automation/Evidence/World276-20261031'
def read(p):return json.loads(p.read_text('utf-8-sig'))
s=read(OUT/'run.json');assert s['passed'] and s['productionUnchanged'] and s['packageUnchanged'] and s['pid'] is None
e=Path(s['evidence']);r=read(e/'world276-native.json');p=read(e/'projection-check.json')
assert r['passed'] and p['passed']
review=dict(task='MAIN276',status='native-and-shader-cpu-passed-gpu-pending',evidence=str(e),
    changes=['新增相机相对的天体渲染组件，真实系统坐标先双精度相减。','复用WORLD01的三天体地图、云层与夜光；一次计算太阳/天体前后归属。','仅候选WorldReferences开关启用，背景无碰撞、阴影、导航和存档写入。'],
    runtimeChecks=len(r['checks'])+len(r['journey']['checks']),reopens=r['journey']['reopens'],trips=r['journey']['trips'],
    projection=p,shaderCooked=True,cookedMaterialSha256=s['cookedMaterialSha256'],
    gpuVerified=False,installed=False,playableUpdated=False,desktopUpdated=False,editorModuleUpdated=False,
    personalSaveAccessed=False,unityChanged=False,authorPackageUnchanged=True,
    pending=['Shipping 1080p/720p实际连续航行：自由观察/转向/进出量子/重开，星体方向、视径、亮度、LOD/亚像素闪烁。',
             '地表到高空衔接及大气/现有太阳方向；当前背景深度100km不等于物理体积渲染。',
             '船体、玻璃、HUD遮挡与性能；尚无本轮实际游戏截图。',
             '通过后才安装正常启动资产并更新可玩EXE；目前仍为275。'],
    blockedReason='GPU持续约99–100%，遵守用户使用保护，未启动GPU验收。')
if (OUT/'cleanup.json').exists():review['cleanup']=read(OUT/'cleanup.json')
for path in (OUT/'review.json',LAB/'Docs/ArtContracts/world-reference-main276.json'):path.write_text(json.dumps(review,ensure_ascii=False,indent=2),'utf-8')
print(json.dumps({k:review[k] for k in ('status','runtimeChecks','reopens')},ensure_ascii=False))
