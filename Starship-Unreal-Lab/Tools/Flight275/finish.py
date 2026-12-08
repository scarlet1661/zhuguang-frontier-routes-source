from pathlib import Path
import json,hashlib,sys
LAB=Path(__file__).resolve().parents[2]
OUT=LAB/'Automation/Evidence/Flight275-20261031'
def read(p):return json.loads(p.read_text('utf-8-sig'))
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2),'utf-8')
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def main():
    s=read(OUT/'run.json');assert s['passed'] and s['state']=='completed' and s['pid'] is None and s['productionUnchanged']
    e=Path(s['evidence']);r=read(e/'flight275-native.json');journey=r['journey']
    assert r['passed'] and all(c['pass'] for c in r['checks']) and journey['passed']
    safety={n:read(e/(n+'-safety.json')) for n in ('build','integration')}
    assert all(x['normalToken'] and x['windows']==0 and x['endpoints']==0 and x['samples']>0 for x in safety.values())
    before=read(e/'production-before.json');assert all(sha(LAB/p)==h for p,h in before.items())
    result=dict(task='MAIN275',status='combined-startup-native-cpu-passed-shipping-pending',nativeEvidence=str(e),
        checks=len(r['checks'])+len(journey['checks']),reopens=journey['reopens'],trips=journey['trips'],
        cameraFrames=journey['cameraFrames'],movingFrames=journey['movingFrames'],forwardFacingFrames=journey['forwardFrames'],
        config={'section':'WayfarerFlightExperience','ContinuousRoutes':False,'ChaseCamera':False},
        engineering=['统一读取启动配置；新航程和玩家相机从同一路径接入，不依赖测试直接改开关。',
          '已保存rules2不自动改为rules3；关闭新开关也不会丢弃已有rules3航程。',
          '重复绑定保持玩家手动轨道角，既有按键和一键导航不变。'],
        verification='实际地图与真实保存实现，连续模拟与相机数值检查；非GPU、非人工操作或自然时长完整实玩。',
        pending=['同源Shipping正常帧推进：离港、量子全段、手动接管、返回航路、当地进近及退出重开。',
                 '1080p/720p前方参照与视角切换、相机避障、HUD和量子效果遮挡；通过后启用正常配置并更新可玩版。',
                 'WORLD01天体分层仍需接实际渲染；本轮没有完成星系视觉。',
                 'MAIN274矿港材质19度完整场景GPU验收仍待进行。'],
        deferredReason='Strata计算占满GPU；未停止用户程序',
        gpuVerified=False,installed=False,desktopUpdated=False,playableUpdated=False,personalSaveAccessed=False,
        unityChanged=False,authorSourcesChanged=False,safety=safety,
        source={p:h for p,h in before.items() if '/Source/' in p})
    if (OUT/'cleanup.json').exists():result['cleanup']=read(OUT/'cleanup.json')
    write(OUT/'review.json',result)
    write(LAB/'Docs/ArtContracts/flight-experience-main275.json',{k:v for k,v in result.items() if k not in ('source','safety')})
    print(json.dumps({k:result[k] for k in ('status','checks','reopens','cameraFrames','movingFrames','forwardFacingFrames')},ensure_ascii=False))
def delivered():
    result=read(OUT/'review.json')
    installed=read(OUT/'playable/installed.json')
    static=read(OUT/'playable/static.json')
    normal=read(OUT/'shipping/visual-review.json')
    final=read(OUT/'playable/visual-review.json')
    assert installed['installed'] and installed['version']==275
    assert static['passed'] and not static['testOnly']
    assert normal['passedForContinuousFlightPreview'] and normal['normalTime'] and final['passed']
    assert not installed['personalSaveAccessed'] and not installed['desktopUpdated'] and not installed['editorUpdated']
    target=Path(installed['target']).resolve()
    assert target== (LAB/'Builds/Wayfarer-Playable-273/Windows').resolve()
    # Only the fixed program whitelist is read; never enumerate personal profiles.
    assert len(installed['hashes'])==installed['files']==32
    for rel,digest in installed['hashes'].items():
        p=(target/rel).resolve()
        assert p.is_relative_to(target) and not any(x.lower() in ('playerdata','saved') for x in Path(rel).parts)
        assert sha(p)==digest
    for rel in ('shipping/shipping-1080.json','shipping/shipping-720.json','playable/flight1080.json'):
        state=read(OUT/rel)
        assert state['passed'] and state['pid'] is None
    native_cleanup=read(OUT/'cleanup.json')
    shipping_cleanup=read(OUT/'shipping-cleanup.json')
    total=native_cleanup['bytes']+shipping_cleanup['removedBytes']
    result.update(status='playable-275-delivered-continuous-flight-verified-world-presentation-incomplete',
        gpuVerified=True,installed=True,playableUpdated=True,editorUpdated=False,
        fullWorldPresentationComplete=False,humanHandlingVerified=False,
        config={'section':'WayfarerFlightExperience','playable275':{'ContinuousRoutes':True,'ChaseCamera':True},
                'editorProject':{'ContinuousRoutes':False,'ChaseCamera':False}},
        delivery={'version':275,'launcher':installed['launcher'],'target':str(target),
                  'programFilesVerified':32,'rollback':installed['rollback'],
                  'receipt':str(OUT/'playable/installed.json'),'desktopVersion':'259-r3','editorModuleVersion':238},
        verification='CPU真实地图与合成存档；同源隔离Shipping在1080p/720p按正常帧时间完成离港、量子、接管/返回、二进程恢复、进近和交付。正常试玩EXE另过28/29加速画面回归并定向审图。无OS输入；非真人手动驾驶验收。',
        shippingEvidence={'normalTime':str(OUT/'shipping/visual-review.json'),'normalExecutable':str(OUT/'playable/visual-review.json')},
        pending=['WORLD01天体层与近中远参照尚未接入正常渲染，驾驶舱前方仍偏空，完整太空运动感未完成。',
                 '当地低速进近仍保留船体观察镜头；任意航向、所有镜头姿态及人工手动操控体验未覆盖。',
                 'MAIN274矿港材质19度完整场景GPU验收仍待进行。',
                 '编辑器Play模块238与桌面快捷方式259-r3未更新；本轮交付仅正常试玩275。'],
        cleanup={'native':native_cleanup,'shipping':shipping_cleanup,'bytes':total,'GiB':round(total/(1024**3),3)})
    result.pop('deferredReason',None)
    write(OUT/'review.json',result)
    write(LAB/'Docs/ArtContracts/flight-experience-main275.json',{k:v for k,v in result.items() if k not in ('source','safety')})
    print(json.dumps({'status':result['status'],'programFiles':32,'cleanupGiB':result['cleanup']['GiB'],'launcher':installed['launcher']},ensure_ascii=False))
if __name__=='__main__':
    if sys.argv[1:]==['--delivered']:delivered()
    elif not sys.argv[1:]:main()
    else:raise SystemExit('Expected no args or --delivered')
