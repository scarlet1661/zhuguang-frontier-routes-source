"""Cold cabinet and dining room: confirm live samples rather than infer a pass from the build."""
from accept1038 import root, base, read, sha, take, bright
import sys,json
from pathlib import Path

def assembly(z):
    p=root/z
    meta=read(p/'changes.json')
    cook=read(p/'cooked.json')
    fit=read(p/'inter-zone.json')
    assert not read(p/'contacts.json') and not fit['contacts']
    assert sha(p/meta['model'])==meta['modelSHA256']==fit['model']
    assert all(sha(p/'pack'/k)==v for k,v in cook['files'].items())
    assert sha(p/'K01-helm.glb')==cook['glb']
    assert not any(r['nonadjacentSelfPairs'] for r in read(p/'bunk-check.json').values())
    sw=read(p/'sweep.json')
    assert len(sw)==5 and sum(r['poses'] for r in sw.values())==440 and not any(r['hits'] for r in sw.values())
    return dict(objects=meta['parts'],triangles=meta['triangleDelta'],sweep=sw,model=meta['modelSHA256'],modules=cook['modules'],installed=False)
def cold():
    c=base+'19B22C21C'
    e=c+'22DE'
    f=e+'F'
    result=assembly(f)
    orig,ka,_,_=take('appliancefit220B',c)
    final,kb,ec,st=take('appliancefit220C',f)
    assert ka==kb and len(kb)==18
    assert take('appliancefit220C',e)[1:3]==(kb,ec)
    for view in ['liner','high','corner']:
        assert [st[view+'-'+x]['coldDeg'] for x in ('back','half','open')]==[0,44,88]
    x,keys,exe,doors=take('appliance20C',f)
    assert exe==ec and len(keys)==24 and keys==take('appliance20C',e)[1]
    for prefix,attr,limit in [('oven','ovenDeg',87),('sink','sinkDeg',88),('upper','upperLDeg',86),('right','upperRDeg',86),('cold','coldDeg',88)]:
        for k,t in [('back',0),('half',.5),('open',1)]:
            assert abs(doors[prefix+'-'+k][attr]-t*limit)<.001
    _,_,_,samples=take('appliancelamp',e)
    byAngle=[[r['coldDeg'],r['coldLamp']] for r in samples.values()]
    assert [a for a,l in byAngle]==[0,3,8,12,16,20,44,88,20,12,3,0]
    for a,l in byAngle:
        t=min(1,max(0,(a-3)/17))
        assert abs(l-.56*t*t*(3-2*t))<.0001
    knobs=take('controls820C',e)[3]
    assert [knobs[x][y] for x,y in [('mode2','modeIndex'),('heat2','heatIndex'),('back0','modeIndex'),('back0','heatIndex')]]==[2,2,0,0]
    result.update(exe=exe,lights=byAngle,lightProbe=e,knobProbe=e,matchedFrames=len(kb)+len(keys),
         reviews={tag:sha(root.parents[1]/'WorkRelay/art-reviews'/('ZG-K01-HAB-1038-'+tag+'.json')) for tag in ['21E','21F']},
         coldWhite=[bright(p,'high-open',(720,330,1230,620)) for p in (orig,final)])
    (root/f/'acceptance1042.json').write_text(json.dumps(result,indent=1))
    print(result['objects'],result['matchedFrames'],[q['whitePixels'] for q in result['coldWhite']])
def dining(zone):
    result=assembly(zone)
    p=root/zone
    d=read(p/'changes.json')['diningLibrary']
    old,ka,_,_=take('tour20C',base+'19B22C21C22DE')
    now,kb,exe,frames=take('tour20D',zone)
    assert ka==kb and len(ka)==18 and {'table','seated','dining','hab-250-starboard'}<=frames.keys()
    assert exe==sha(root/'client1042/WayfarerCandidate-Win64-Shipping.exe')
    assert d['kept']==9874 and d['replaced']==251772 and d['count']==41
    assert d['sourceSHA256']==sha(root/('probe42-M02R2-'+base+'19B22C21C22DE-C02')/'geometry.json')
    spec=read(p/'spec.json')
    assert 'part_00180' in spec['retire']
    result.update(dining=d,matchedFrames=len(kb),exe=exe,reference=str(old.relative_to(root)),current=str(now.relative_to(root)))
    (p/'acceptance1042.json').write_text(json.dumps(result,indent=1))
    print(result['objects'],result['triangles'],result['modules'],len(kb))
if __name__=='__main__':
    if sys.argv[1]=='cold':cold()
    else:dining(sys.argv[1])

