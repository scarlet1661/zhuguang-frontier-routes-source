import hashlib,json,sys
from pathlib import Path
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Pump524';O=E/'normal-r2'
sys.path.insert(0,str(L/'Tools'))
from Workflow import acceptance,shared_markdown as md
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_bytes())
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def review():
    note=read(E/'ordinary-visual-observations.json');identity=read(O/'plan.json')['normalExecutableSHA']
    assert note['passed'] and note['directlyInspected'] and note['sha256']==identity and note['benefitAtNormalDistance']
    images=[]
    for h in (720,1080):
        receipt=O/f'client{h}.json';r=read(receipt);out=Path(r['output']);p=read(out/'phase-108.json')['presentationMetrics']
        assert r['passed'] and r['pid'] is None and not r['testOnly'] and r['sha256']==identity
        assert p['normalEntry'] and p['actualJob'] and p['pausePassed'] and 0<=p['tipErrorCm']<=.5
        for state in ('pump-waiting','pump-contact','pump-retracted'):
            f=out/(state+'.png');assert note['images'][str(f)]==sha(f)
            images.append(dict(path=str(f),sha256=sha(f),height=h,state=state,sourceReceipt=str(receipt)))
    assert len(note['images'])==len(images)==6
    write(O/'visual-review.json',dict(note,images=images));checks={}
    for name,kind in read(O/'acceptance-plan.json')['requiredChecks'].items():
        p=O/(f'client{1080 if name.endswith("1080") else 720}.json' if kind=='client' else 'workflow-tests.json' if name=='workflow-tests' else 'audit-negative.json' if name=='audit-negative' else 'cpu.json')
        assertions=['/passed']
        if kind=='client':assertions.append('/normalEntry')
        if name=='focused-native':assertions+=['/actualPumpJob','/pauseAndTakeover','/singleInstall']
        checks[name]=dict(receipt=str(p),sha256=sha(p),assertions=assertions)
    write(O/'acceptance.json',dict(planSHA256=sha(O/'acceptance-plan.json'),checks=checks,visualReview=str(O/'visual-review.json')))
    write(O/'acceptance-verified.json',acceptance.verify(O,524))
    write(E/'originals-for-claude.json',dict(task='MAIN524',ordinaryClient=True,clientSHA256=identity,images=images,syntheticSave=True,fixedCamera=True,captureTimeHeld=True,noNewAssets=True))
    print('Ordinary pump work pose accepted; release gate passed.')
def desktop():
    prior=L/'Automation/Evidence/Joints522/desktop-installation.json';r=read(prior);identity=read(O/'plan.json')['normalExecutableSHA']
    assert read(O/'installed.json')['installed'] and sha(r['executable'])==identity
    assert all(sha(x['path'])==x['sha256'] for x in r['links'])
    r.update(version=524,executableSha256=identity,programReceipt=str(O/'installed.json'),priorReceipt=str(prior),programUpdated=True,shortcutChanged=False,personalSaveAccessed=False)
    write(E/'desktop-installation.json',r)
    block='''MAIN524 已完成：雪鸮真实冷链更换工单复用现有Bench动作；到泵组停稳、按工单授权伸臂，原4个有效工作秒结束或玩家接管后先收臂再移动。独立合成档原生验证暂停冻结、两种收臂、单次泵芯安装，工具端点误差0.3732cm。普通客户端两档等待/接触/收臂各一张，明确固定观察机位及拍摄时暂停推进，未冒充完整航次实玩；原图/SHA见Pump524/originals-for-claude.json。通过后桌面更新MAIN524，快捷方式与原存档参数不变；Unity、个人档、作者冻结包、模型/灯光/碰撞均未改。首轮脚本将pump_install账本位置误作次数，保留失败并改查真实流水后通过。长期目标继续：本次仅补现有泵组动作，驾驶区照明与右前小缺口及后续阶段尚未完成。Claude当前无需新动画、重渲或重包。'''
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
        raw=p.read_bytes();text=raw.decode('utf-8');marker='## MAIN523 · 驾驶区完整配光布局与泵组动作映射'
        assert text.count(marker)==1 and 'MAIN524 已完成：' not in text
        text=text.replace(marker,block+'\n\n'+marker,1);md.atomic_write(p,md.crlf(text),expected=raw)
    print('Desktop MAIN524 verified; original shortcuts/save parameters retained.')
if __name__=='__main__':{'review':review,'desktop':desktop}[sys.argv[1]]()
