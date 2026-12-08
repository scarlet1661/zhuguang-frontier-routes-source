"""Record only MAIN386 native originals individually inspected by Codex."""
import hashlib,json,sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];OUT=LAB/'Automation/Evidence/Review386'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
mode=sys.argv[1];assert mode in ('terminal','flight')
digest=read(OUT/'normal/plan.json')['normalExecutableSHA'];images=[]
for h in (720,1080):
    if mode=='terminal':
        root=OUT/f'terminal/shipping/{h}';r=read(root/'status.json');p=read(root/'phase-111.json')
        assert p['passed'] and p['presentationMetrics']['normalSessionUnchanged'] and p['presentationMetrics']['pulsePassed']
        names=tuple('practice-'+x+'.png' for x in ('depart','damaged','approach','paused','near','arrived','console','locker','return'))
        originals=read(root/'originals.json')
    else:
        r=read(OUT/f'normal/flight{h}.json');root=Path(r['output'])
        names=('flight-28-02-on.png','flight-29-04-on.png','flight-29-08-on.png');originals=None
    assert r['passed'] and r['sha256']==digest and r['pid'] is None
    assert not any(r.get(k,False) for k in ('nativeWindows','osInput','personalSaveAccessed'))
    for name in names:
        path=root/name;actual=sha(path)
        if originals is not None:assert originals[name]==actual
        images.append(dict(path=str(path),sha256=actual,height=h,view=name))
if mode=='terminal':
    observations=['两档各9张原生玩家视口逐张审阅。受损和接近时，左右及顶三盏白灯在船前方组成可辨三角；近界三座浮标可见，亮点未形成遮挡场景的大光晕。',
        '暂停画面保留三灯；实际帧时间2.5秒采样同时确认灯材质同步明灭。进入巡逻区后可见右灯保持亮，顶灯已自然移出视野。',
        '检修台与嵌入备件柜使用原有视角，退出后回到追尾；诊断屏左右状态可辨。',
        '进入时左灯仍被旧大HUD遮挡；UI-12尚未接入，完整接应界面仍待组合验收。本次仅通过三灯表现子项。']
    limits=['普通Shipping独立档，主要航迹以脚本推进、固定时刻取玩家视口；另有实际帧时间亮灭采样，不称人工连续驾驶。',
        '错过降亮、退出恢复普通航标由原生CPU状态与材质检查验证，本轮未额外拍完整错过航迹。']
    write(OUT/'originals-for-claude.json',dict(task='MAIN386',source='ordinary Shipping client',executableSHA=digest,images=images,
        reuse='按原路径与SHA引用；用于UI-12三灯遮挡复核，不重做已完成交互或长片。'))
    name='visual-review.json'
else:
    observations=['两档量子驾驶座、近港驾驶座、船外共6张原图定向审阅：现有仪表、窗柱与量子显示未见本次改动引入的异常；普通港口仍是青绿/琥珀航标，没有混入白色顶灯。']
    limits=['普通Shipping独立档自动航行，定向6图；不称全路线人工手感或性能基准验收。']
    name='flight-visual-review.json'
write(OUT/'normal'/name,dict(task='MAIN386',passed=True,sha256=digest,images=images,
    inspectedBy='Codex reviewed each listed native original',observations=observations,scope=limits,
    authorRepairs=[],personalSaveAccessed=False))
print(json.dumps(dict(mode=mode,images=len(images),sha256=digest)))
