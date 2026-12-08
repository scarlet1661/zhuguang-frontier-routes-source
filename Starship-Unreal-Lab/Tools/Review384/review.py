"""Record only the MAIN384 original images already visually reviewed by Codex."""
import hashlib,json,sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];OUT=LAB/'Automation/Evidence/Review384'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf-8')
mode=sys.argv[1];assert mode in ('terminal','flight')
digest=read(OUT/'normal/plan.json')['normalExecutableSHA'];images=[]
for h in (720,1080):
    if mode=='terminal':
        root=OUT/f'terminal/shipping/{h}';r=read(root/'status.json');p=read(root/'phase-110.json')
        assert p['passed'] and p['presentationMetrics']['normalSessionUnchanged']
        names=('ore-parts-F12.png','water-food-F12.png','struts-seat.png','struts-left.png','struts-right.png','struts-upper.png')
        originals=read(root/'originals.json')
    else:
        r=read(OUT/f'normal/flight{h}.json');root=Path(r['output'])
        names=('flight-28-02-on.png','flight-29-04-on.png','flight-29-08-on.png');originals=None
    assert r['passed'] and r['sha256']==digest and r['pid'] is None
    assert not r.get('nativeWindows') and not r.get('osInput') and not r.get('personalSaveAccessed')
    for name in names:
        path=root/name;actual=sha(path)
        if originals is not None:assert originals[name]==actual
        images.append(dict(path=str(path),sha256=actual,height=h,view=name))
if mode=='terminal':
    findings=['两档F12黄色绑带保持清楚，未见新增材质回退或覆盖货签；颜色改进为局部小幅提升，不夸大为全舱材质重做。',
        '矿料/配件与净水/食品端面和所拍斜通道面仍可区分，货签图集无缺失。',
        'C′窗柱正视、左右转头和上端视角未见新增露缝或遮挡。']
    scope=['普通Shipping实际玩家视口，独立合成档、脚本固定机位；不是人工驾驶或识别率测试。',
        '六段绑带限定范围与装卸/GC/清空由原生断言验证；未扩大箱壳、护边或其它126种共享MI使用者的改动。',
        '药品/中性货签仅沿用映射，不宣称本轮全货类视觉验收。']
    name='visual-review.json'
    write(OUT/'originals-for-claude.json',dict(task='MAIN384',source='ordinary Shipping client',executableSHA=digest,images=images,
        reuse='Reference original path + SHA; no rerender/repackage needed for accepted straps.'))
else:
    findings=['两档量子驾驶座、近港驾驶座和追尾画面定向复核，未见本次绑带改动带来窗柱或航行材质回退。']
    scope=['既有自动航行夹具的玩家视口，定向审阅六张；非人工驾驶、全航路或性能基准验收。']
    name='flight-visual-review.json'
write(OUT/'normal'/name,dict(task='MAIN384',passed=True,sha256=digest,images=images,
    inspectedBy='Codex reviewed each listed native original',observations=findings,scope=scope,authorRepairs=[],personalSaveAccessed=False))
print(json.dumps(dict(mode=mode,images=len(images),sha256=digest)))
