"""Record MAIN385 originals individually inspected by Codex; never infer visual pass from assertions."""
import hashlib,json,sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];OUT=LAB/'Automation/Evidence/Review385'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
mode=sys.argv[1];assert mode in ('terminal','flight')
digest=read(OUT/'normal/plan.json')['normalExecutableSHA'];images=[]
for h in (720,1080):
    if mode=='terminal':
        root=OUT/f'terminal-r2/shipping/{h}';r=read(root/'status.json');p=read(root/'phase-111.json')
        assert p['passed'] and p['presentationMetrics']['normalSessionUnchanged']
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
    observations=['两档均已逐张审阅9个实际玩家视口。出发、受损、接近、暂停和进入接应时，船体位于画面下方，接应方向保持在前方，未见本次相机改变引起的船体裁切。',
        '暂停保持原机位；检修台与备件柜使用各自原视角，退出后回到新追尾。柜体、诊断屏和现有材质正常出现。',
        '近界时左右两灯均可见；进入后左灯仍被旧HUD遮挡。UI-12紧凑HUD及三灯候选未接入，本轮仅通过相机子项，不宣布完整接应呈现通过。']
    limits=['普通Shipping独立合成档，以脚本推进演练并固定时刻取玩家视口；不是人工连续驾驶手感验收。',
        '工位/柜体视图的接应中心若gateFront=false，gateX/gateY无效，不用于验收；相机航行样本才核对投影。',
        '首次安全门禁中止证据保留在terminal；本记录只对应用户明确续验后的terminal-r2。']
    write(OUT/'originals-for-claude.json',dict(task='MAIN385',source='ordinary Shipping client',executableSHA=digest,images=images,
        reuse='按原路径与SHA引用；只更新UI-12背景和遮挡验证，不重复已完成交互或出长片。'))
    name='visual-review.json'
else:
    observations=['两档量子驾驶座、近港驾驶座与船外共6张定向审阅，未见本次演练相机修改影响正常航行视角、窗柱、仪表和量子显示。']
    limits=['普通Shipping独立档自动航行的玩家视口；仅列出的6张定向画面，不称全航路/人工手感/性能基准通过。']
    name='flight-visual-review.json'
write(OUT/'normal'/name,dict(task='MAIN385',passed=True,sha256=digest,images=images,
    inspectedBy='Codex reviewed each listed native original',observations=observations,scope=limits,
    authorRepairs=[],personalSaveAccessed=False))
print(json.dumps(dict(mode=mode,images=len(images),sha256=digest)))
