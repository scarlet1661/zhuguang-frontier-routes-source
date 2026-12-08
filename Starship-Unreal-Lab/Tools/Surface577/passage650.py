"""Check the MAIN648 proposal against installed geometry and existing player cameras."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from diagnose import L, read, ref, write


out = L / 'Automation/Evidence/Passage650'
family = L.parent / 'Starship-Interior/artifacts/gameplay-art/ART-WORLD-10-outer-hub-exterior-v1'
pkg = family / 'proposal-east-dock-passage-p0'


def axis_hits(triangles, labels, origin, axis):
    axes = [i for i in range(3) if i != axis]
    a, b, c = triangles.transpose(1, 0, 2)
    ab, ac, delta = b[:, axes]-a[:, axes], c[:, axes]-a[:, axes], np.array(origin)[axes]-a[:, axes]
    def cross(x, y):
        return x[:,0]*y[:,1] - x[:,1]*y[:,0]
    det = cross(ab, ac)
    det[np.abs(det)<1e-10] = np.nan
    u, v = cross(delta, ac)/det, cross(ab, delta)/det
    valid = (u>=-1e-7)&(v>=-1e-7)&(u+v<=1.0000001)
    h = a[:,axis] + u*(b[:,axis]-a[:,axis]) + v*(c[:,axis]-a[:,axis])
    return sorted({(str(i),round(float(z),4)) for i,z in zip(labels[valid],h[valid])})


def main():
    out.mkdir(parents=True,exist_ok=True)
    handoff=read(family/'handoff-main648-east-dock-passage.json')
    sums=pkg/'SHA256SUMS.txt'
    assert ref(sums)['sha256']==handoff['deliver']['sha256sums']
    files={sums}
    for line in sums.read_text(encoding='utf-8-sig').splitlines():
        sha,name=line.split(maxsplit=1)
        f=(pkg/name).resolve()
        assert f.is_relative_to(pkg) and f not in files and ref(f)['sha256']==sha
        files.add(f)
    assert files=={f for f in pkg.rglob('*') if f.is_file()} and len(files)==handoff['deliver']['files']
    proposal=read(pkg/'data/passage-proposal.json')
    route=np.asarray(proposal['routeSiteM'])
    evidence=out.parent
    original=read(evidence/'BinBridge637/ends/bundle/assembly.json')
    current=read(L/'Content/World428/Data/assembly.json')
    assert current['pieces'][:-1]==original['pieces'] and current['pieces'][-1]['id']=='outer_hub/tank647/feet'
    scene=evidence/'Tank647/geometry/scene.npz'
    with np.load(scene) as d:
        mask=np.char.startswith(d['b_inst'],'outer_hub/')
        tri=d['b_tris'][mask]/100
        ids=d['b_inst'][mask]
    foot=read(evidence/'Tank647/feet/geometry.json')
    vertices=np.asarray(foot['points'])
    t=np.concatenate((tri,vertices[np.asarray(foot['faces'])]))
    tags=np.concatenate((ids,np.repeat('outer_hub/tank647/feet',len(foot['faces']))))
    deck='outer_hub/008'
    # Test the exact tube endpoint too. The author explicitly seeded an interior deck cell.
    anchor=np.array([113.,133.])
    start=np.asarray(read(pkg/'data/walk.json')['start'])
    controls=[anchor,start,*route]
    samples=[]
    for a,b in zip(controls,controls[1:]):
        length=np.linalg.norm(b-a)
        if length>0:
            samples.extend(np.linspace(a,b,max(1,int(np.ceil(length/.25))),endpoint=False))
    samples.append(route[-1])
    uncovered=[]
    for xy in samples:
        hits=axis_hits(t,tags,[*xy,-2.05],2)
        assert (deck,-2.05) in hits, (xy,hits)
        uncovered.append(not any(z>.15 for _,z in hits))
    shell='outer_hub/005'
    cross_sections={}
    for y in (73.02,74.,74.98):
        for z in (-1.62,-.45,.82):
            hits=axis_hits(t,tags,[0,y,z],0)
            walls=[x for name,x in hits if name==shell and x>0]
            assert 2.5 in walls and 2.8 in walls, (y,z,walls)
            cross_sections[f'{y}/{z}']=walls
    station=read(L/'Content/Station434/Data/assembly.json')
    floor=next(x for x in station['contacts'] if x['id']=='W05_000')
    shift=read(evidence/'Station434/native/20261110-182604-788321/walk.json')['metrics']['station']['floorShiftCm']
    bounds=np.asarray([floor['min'],floor['max']])/100
    inner_x=float(bounds[1,0])
    assert abs(inner_x-2.4)<.0001
    geometry_height=(bounds[1,2]+shift/100+2.05)*100
    delta=vertices.max(0)[0]-min(x[0] for x in samples)
    observed=[]
    cams=read(evidence/'Hub645/views-for-claude.json')
    for row in cams['photos']:
        toward=np.r_[anchor*100,-205]-row['eyeInSiteCm']
        forward=toward@row['frontInSite']
        right=toward@row['rightInSite']
        up=toward@row['upInSite']
        w,h=row['size'];scale=(w*.5)/np.tan(np.deg2rad(row['fov']/2))
        x=w*.5+scale*right/forward;y=h*.5-scale*up/forward
        # Static two-sided triangle test from the player camera to the proposed station end.
        origin=np.asarray(row['eyeInSiteCm'])/100
        a,b,c=t.transpose(1,0,2)
        e1,e2=b-a,c-a
        hits=[]
        for height in (0.1,1.6,2.5,4.0):
            ray=np.r_[anchor,-2.05+height]-origin
            p=np.cross(ray,e2)
            det=(e1*p).sum(1)
            det[np.abs(det)<1e-10]=np.nan
            u=((origin-a)*p).sum(1)/det
            q=np.cross(origin-a,e1)
            v=(q@ray)/det
            depth=(q*e2).sum(1)/det
            good=(u>=0)&(v>=0)&(u+v<=1)&(depth>1e-6)&(depth<.99999)
            hits.append(dict(heightM=height,firstStationMesh=str(tags[np.argmin(np.where(good,depth,np.inf))]) if good.any() else None))
        observed.append(dict(frame=row['file'],rangeM=row['rangeM'],seat=row['seated'],physicalRays=hits,
                        anchorInFrustum=bool(forward>0 and 0<=x<w and 0<=y<h),
                        pixel=[round(float(x),1),round(float(y),1)],source=row['original']))
    report=dict(package=ref(sums),manifestEntries=len(files)-1,scene=ref(scene),
        assembly=ref(L/'Content/World428/Data/assembly.json'),routeSamples=len(samples),
        deckSupportAtAllSamples=True,skyWithoutOverheadSamples=sum(uncovered),
        capsuleSweepPerformed=False,anchorToWalkSeedM=float(np.linalg.norm(start-anchor)),
        minimumEastWestSeparationFromNewTankFeetM=float(-delta),
        eastWallXRays=cross_sections,innerFloorEastEdgeM=inner_x,
        minimumThresholdDepthBeyondWallInnerFaceCm=round((2.5-inner_x)*100,2),
        measuredFloorRootShiftCm=shift,deckToInteriorFloorRiseCm=round(geometry_height,2),
        tubeSpanPlanM=float(np.hypot(7,4)),tubeAxisFromEastDeg=float(np.degrees(np.arctan2(4,7))),
        nominalShipPortHeightKnown=False,playerCameraChecks=observed)
    write(out/'review.json',report)
    # Two local sections, in true proportions, to make the threshold and offset inspectable.
    im=Image.new('RGB',(960,360),'#17212a')
    d=ImageDraw.Draw(im)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',18)
    def label(x,y,s,color='#d9e3e8'):d.text((x,y),s,font=font,fill=color)
    label(24,13,'北辰东侧接驳 · 平面与门槛复核');label(25,59,'假设船侧气闸向北错开 4 m')
    a=(117,245);b=(341,117)
    d.line((a,(b[0],a[1]),b),fill='#718597',width=2);d.line((a,b),fill='#ffb76d',width=5)
    for pt in [a,b]:d.ellipse((pt[0]-5,pt[1]-5,pt[0]+5,pt[1]+5),fill='white')
    label(45,254,'站端 (113, 133)');label(284,85,'船侧 (120, 137)');label(193,245,'7 m');label(143,149,'8.06 m')
    label(485,59,'方案 A · 连接廊东侧门槛剖面')
    d.rectangle((510,203,665,232),fill='#81939d');d.rectangle((669,120,681,270),fill='#c48257')
    d.rectangle((510,220,914,258),fill='#576d7d')
    d.line((665,202,669,202),fill='#ffd574',width=2)
    label(505,272,'内地板东缘 x 2.40 m');label(505,302,'墙 x 2.50–2.80 m，门槛须跨过 10 cm 缝')
    label(705,170,'外甲板 −2.05 m')
    im.save(out/'dock-and-threshold.png')
    print({k:report[k] for k in ('manifestEntries','routeSamples','skyWithoutOverheadSamples','deckToInteriorFloorRiseCm','minimumThresholdDepthBeyondWallInnerFaceCm','minimumEastWestSeparationFromNewTankFeetM')})
    print([(r['frame'],r['anchorInFrustum']) for r in observed])


if __name__=='__main__':
    main()
