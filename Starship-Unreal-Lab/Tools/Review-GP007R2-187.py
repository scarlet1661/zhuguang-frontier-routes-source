"""Read-only CPU review of the delivered GP007 r2; never executes author generators."""
import os
os.environ.update(OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1')
import sys, importlib.util, json, hashlib, math, traceback
from pathlib import Path
from datetime import datetime
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[1]
s=importlib.util.spec_from_file_location('review187',LAB/'Tools/Review-TransitR4-187.py')
h=importlib.util.module_from_spec(s);s.loader.exec_module(h)
np=h.np;Image=h.Image;R=h.R;sha=h.sha;W=h.W
P=h.ART/'ART-GP-007-interceptor-concept-r2/staging';OLD=h.ART/'ART-GP-007-interceptor-concept/staging'
E=LAB/'Automation/Evidence/TransitR4-20261027'
DIGEST='d36b214d0a778c668c13eabfe4dda477002f2e9ecd4261f2264f120aa4deb6dc'

def border(a,n):
    return int(max(a[:n].max(),a[-n:].max(),a[:,:n].max(),a[:,-n:].max()))

def topmap(tri,owners,frame=None):
    # Same stated 10cm sampling convention, implemented independently in world X/Y.
    if frame is None:
        xmin,xmax=tri[:,:,0].min(),tri[:,:,0].max();ymin,ymax=tri[:,:,1].min(),tri[:,:,1].max()
        frame=(xmin,ymin,int((xmax-xmin)*10),int((ymax-ymin)*10))
    xmin,ymin,rows,cols=frame;xs=xmin+(np.arange(rows)+.5)/10;ys=ymin+(np.arange(cols)+.5)/10
    z=np.full((rows,cols),-np.inf);oid=np.full(z.shape,-1,dtype=np.int32)
    for t,own in zip(tri,owners):
        rr=np.where((xs>=t[:,0].min()-1e-9)&(xs<=t[:,0].max()+1e-9))[0]
        cc=np.where((ys>=t[:,1].min()-1e-9)&(ys<=t[:,1].max()+1e-9))[0]
        if not len(rr) or not len(cc):continue
        x,y=np.meshgrid(xs[rr],ys[cc],indexing='ij');a,b,c=t
        det=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
        if abs(det)<1e-12:continue
        w0=((b[1]-c[1])*(x-c[0])+(c[0]-b[0])*(y-c[1]))/det
        w1=((c[1]-a[1])*(x-c[0])+(a[0]-c[0])*(y-c[1]))/det;w2=1-w0-w1
        zz=w0*a[2]+w1*b[2]+w2*c[2];ix=np.ix_(rr,cc);sub=z[ix];ob=oid[ix]
        hit=(w0>=-1e-9)&(w1>=-1e-9)&(w2>=-1e-9)&(zz>sub)
        sub[hit]=zz[hit];ob[hit]=own;z[ix]=sub;oid[ix]=ob
    r,c=np.nonzero(oid>=0)
    return (xs[r],ys[c],z[r,c],oid[r,c]),frame

def masks(points,candidates):
    x,y,z,owners=points;out={};maxowners={}
    for name,v in candidates.items():
        rad=np.hypot(x,y-v['yM']);seat=rad<=.8;ztop=float(z[seat].max());pivot=ztop+1
        keep=rad>.9;el=np.degrees(np.arctan2(z[keep]-pivot,rad[keep]));bins=(np.degrees(np.arctan2(x[keep],y[keep]-v['yM']))%360//2).astype(int)
        mask=np.full(180,-90.);np.maximum.at(mask,bins,el);j=int(np.argmax(el))
        out[name]=dict(yM=v['yM'],baseTopZM=round(ztop,3),baseUnevenM=round(ztop-float(z[seat].min()),3),pivotZM=round(pivot,3),maxMaskDeg=round(float(mask.max()),1),maxMaskAzimuthDeg=int(bins[j]*2),maskElevationDeg=[round(float(n),1) for n in mask])
        maxowners[name]=int(owners[keep][j])
    return out,maxowners

def main():
    assert not (E/'gp007-r2-review.json').exists()
    before=h.inventory(P,DIGEST);old=h.inventory(OLD,'1758b58224f1bc386185ec3a8a7cc69a5b1d0e55b30c20ab9ec9ddae0e282f14')
    m=R(P/'manifest.json');assert m['conceptOnly'] and not m['installable'] and not m['unrealVerified'] and m['runtimeKeys'] is None and not m['stage4Implemented']
    deps=m['dependencies'];checked={}
    def dep(path,expected):
        assert sha(path)==expected,str(path);checked[str(path.relative_to(h.ROOT))]=expected
    dep(LAB/'Automation/Evidence/ConceptReview186-20261026/review.json',deps['task']['Automation/Evidence/ConceptReview186-20261026/review.json'])
    for n,v in deps['geometry (read-only dump of KestrelExterior.blend by TRANSIT-01 r1 dump_k01.py)'].items():
        if n!='KestrelExterior.blend':dep(h.ART/n,v)
    dep(LAB/'Automation/Evidence/TransitR3-20261026/reference-membership.json',deps['Automation/Evidence/TransitR3-20261026/reference-membership.json'])
    dep(OLD/'data/gp007-spec.json',deps['ART-GP-007 r1 data/gp007-spec.json (turret assumption)'])
    dep(h.PACK/'data/clearance-r4.json',deps['ART-FUT-TRANSIT-01 r4 data/clearance-r4.json (pod candidates)'])
    assert sha(h.PACK/'SHA256SUMS.txt')==deps['packages re-verified (not written)']['ART-FUT-TRANSIT-01 r4']['sha256sumsSha256']
    for n,v in m['localDiff']['icons changed (r1 -> r2)'].items():assert sha(P/n)==v['r2'] and old[n]==v['r1'] and v['r1']!=v['r2']
    for n,v in m['localDiff']['unchangedFromR1 (use the r1 files)'].items():assert old[n]==v and not (P/n).exists()
    for n,v in m['localDiff']['source'].items():assert old[n]==v['r1'] and sha(P/n)==v['r2'] and (v['r1']!=v['r2'])==v['changed']
    # Resolve overlay explicitly; a relative filename absent from r2 is not an installable complete icon pack.
    catalog=R(P/'icons/icons.json');assert len(catalog)==26 and {v['key'] for v in catalog}=={v['key'] for v in R(OLD/'icons/icons.json')}
    audit=R(P/'data/icon-margin-r2.json');icons={};failborder=[];a24={};hostile={'tgt_hostile','tgt_hostile_armed','tgt_retreating','tgt_disabled'}
    for v in catalog:
        key=v['key'];icons[key]={};arrays={}
        for size in [64,48,24]:
            n=f'icons/{size}/{key}.png';path=P/n if (P/n).exists() else OLD/n
            im=Image.open(path);assert im.mode=='RGBA' and im.size==(size,size)
            a=np.array(im)[:,:,3];assert a.max()>0;arrays[size]=a
            measured=dict(edgeRowColMaxAlpha=border(a,1),border2pxMaxAlpha=border(a,2))
            for f,expected in measured.items():assert audit['audit'][key][str(size)][f]==expected,(key,size,f)
            if size!=24:
                assert sha(path)==v['sha256'][str(size)]
                assert audit['audit'][key][str(size)]['sameAsR1']==(sha(path)==old[n])
                if measured['border2pxMaxAlpha']:failborder.append(dict(key=key,size=size,**measured))
                if key in hostile:
                    assert measured['border2pxMaxAlpha']==0
                    pre=np.array(Image.open(P/f'history/icons-hk090-without-border-guard/{size}/{key}.png'))[:,:,3]
                    assert np.array_equal(pre[2:-2,2:-2],a[2:-2,2:-2])
                    assert border(pre,2)==audit['borderGuard'][key]['borderGuardRemovedMaxAlpha'][str(size)]
            icons[key][str(size)]=measured
        a24[key]=arrays[24]
        mip=arrays[48].astype(float)
        for size in [24,12]:
            # The delivered diagnostic rounds to uint8 at EACH mip, not only at the end.
            mip=(mip.reshape(size,2,size,2).astype(float).mean(axis=(1,3))+.5).astype(np.uint8)
            assert int(mip[0].max())<=255
            measured=border(mip,1);assert measured==audit['audit'][key]['mipFrom48'][str(size)]['edgeRowColMaxAlpha'],(key,size,measured)
            icons[key][f'mip{size}']=measured
    assert len({a.tobytes() for a in a24.values()})==26
    assert int(np.abs(a24['tgt_hostile_armed'].astype(int)-a24['tgt_hostile'].astype(int)).sum())==audit['armedVsHostileAlphaDifference']['24']
    print('Package, overlay dependencies and 78 icon images audited',flush=True)
    t=np.load(h.ART/'ART-FUT-TRANSIT-01-concept/work/k01_tris.npz')['tris'].astype(float)
    ob=R(h.ART/'ART-FUT-TRANSIT-01-concept/work/k01.json')['objects'];mem=R(LAB/'Automation/Evidence/TransitR3-20261026/reference-membership.json')['objects']
    active={(v['referenceObject'],v['collection']) for v in mem if v['currentImportedAndBound']}
    owner=np.repeat(np.arange(len(ob)),[v['triangles'] for v in ob]);assert len(owner)==len(t)
    exp=('02 Exterior P2 - export','05 Drives P4a - export');ref=('01 Reference - current ship (do not export)','01b Reference - current exterior (do not export)','01c Reference - corridor sample interior (do not export)')
    selected={'E':np.array([o['collections'][0] in exp for o in ob])[owner], 'currentImportMatched':np.array([(o['name'],o['collections'][0]) in active for o in ob])[owner], 'fullReferenceUnion':np.array([o['collections'][0] in exp+ref for o in ob])[owner]}
    data=R(P/'data/turret-occlusion-r2.json');candidates=R(OLD/'data/gp007-spec.json')['k01Turret']['candidates']
    results={};maps={};frames={};table={}
    for o in ob:
        c=o['collections'][0];a=(o['name'],c) in active;k='included' if a else 'excluded';row=table.setdefault(c,dict(includedObjects=0,includedTriangles=0,excludedObjects=0,excludedTriangles=0))
        row[k+'Objects']+=1;row[k+'Triangles']+=o['triangles']
    for c,v in table.items():assert all(data['membershipByCollection'][c][k]==n for k,n in v.items())
    for key,keep in selected.items():
        assert int(keep.sum())==data['sets'][key]
        maps[key],frames[key]=topmap(t[keep],owner[keep]);measured,maxowners=masks(maps[key],candidates)
        for name,values in measured.items():
            supplied=data['results'][key]['candidates'][name]
            assert all(supplied[k]==v for k,v in values.items()),(key,name)
            assert ob[maxowners[name]]['name']==supplied['maxMaskObject']
        results[key]=measured;print('Independent 10cm world-grid checked: '+key,flush=True)
    # Shared-frame control distinguishes added-object masking from sampling-grid shifts.
    aligned,_=topmap(t[selected['E']],owner[selected['E']],frames['currentImportMatched'])
    aligned_result,_=masks(aligned,candidates);aligned_changes={}
    for name in candidates:
        a=np.array(aligned_result[name]['maskElevationDeg']);b=np.array(results['currentImportMatched'][name]['maskElevationDeg'])
        aligned_changes[name]=[int(i*2) for i in np.flatnonzero(b>a+.05)]
    cl=R(h.PACK/'data/clearance-r4.json')['candidates'];joints={}
    for name,row in data['jointWithTransit'].items():
        tid=name.split(' × ')[0];pod='JC-A1 背脊（r1）' if 'A1' in name else ('JC-A2 低矮背脊整流罩' if 'A2' in name else 'JC-C2 尾部收纳（不加长）')
        box=cl[pod]['boxM'];y=candidates[tid]['yM'];d=math.hypot(max(box['x'][0],0,-box['x'][1]),max(box['y'][0]-y,0,y-box['y'][1]))
        measured=dict(centreToFootprintXYM=round(d,3),ringGapXYM=round(d-.8,3),barrelReachGapXYM=round(d-1.8,3))
        assert all(row[k]==v for k,v in measured.items());joints[name]=measured
    state=R(P/'data/state-independence.json');assert state['runtimeKeys'] is None and not state['stage4Implemented'] and len(state['channels'])==6
    assert h.inventory(P,DIGEST)==before
    W(E/'gp007-r2-review.json',dict(task='MAIN187',time=datetime.now().astimezone().isoformat(),status='CPU review evidence complete; decision pending',package=dict(path=str(P.relative_to(h.ROOT)),sha256Sums=DIGEST,entries=len(before),actualFiles=len(before)+1,sourceUnchanged=True),dependenciesChecked=checked,protectedUnityDependencyRead=False,rollingArtRequestsHash='historical MAIN186 contract; not a static dependency',iconAudit=icons,remainingStrict2pxFailures=failborder,unique24pxAlphaMasks=True,hostileFamily2pxPassed=True,changedFiles=8,unchangedIconFiles=44,referenceSets={k:int(v.sum()) for k,v in selected.items()},independentTopMap=results,sharedGridAddedMaskAzimuths=aligned_changes,jointProjection=joints,stateChannels=6,engineRun=False,gpuUsed=False,artInstalled=False,scope='Source-only concept review. No native mesh, continuous sweep, real firing arc, atlas/TAA or gameplay verification.',viewedBoards=['turret-reference','icon-margin','state-channels'],activeBackgroundTasks=[]))
    print(json.dumps(dict(result='CPU evidence ready',remainingStrict2pxFailures=failborder,sharedGridAddedMaskAzimuths=aligned_changes),ensure_ascii=True),flush=True)

if __name__=='__main__':
    try:main()
    except Exception as error:
        W(E/'gp007-r2-review-failure.json',dict(error=type(error).__name__,reason=str(error),traceback=traceback.format_exc()))
        raise
