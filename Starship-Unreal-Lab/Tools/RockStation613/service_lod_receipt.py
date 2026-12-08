"""Read the native camera audit and compare the packaged tank against both measured LODs."""
from pathlib import Path
import numpy as np
from PIL import Image
from release618 import desktop_capture,normal,out,previous,probe,table,only_lod,lab
from Workflow.builds import digest,load,write
from Workflow import acceptance,plan
from Session370 import capture as runner
from north_drift import xyz


def compare_frames():
    photos=[]
    regions={}
    for h in (720,1080):
        receipt=normal/f'client{h}.json'
        client=load(receipt); actual=Path(client['output'])
        assert client['passed'] and client['baseVersion']==618 and client['height']==h
        before=previous/f'terminal/shipping/{h}'
        trial=probe/f'mounted-{h}'
        direct=runner.read(actual/'phase-108.json')['presentationMetrics']
        desktop_capture.metrics(direct)
        baseline=runner.read(before/'phase-108.json')['presentationMetrics']
        chosen=runner.read(trial/'phase-108.json')['presentationMetrics']
        for s,old,test in zip(direct['samples'],baseline['samples'],chosen['samples'],strict=True):
            for pair in (old,test):
                for k in ('file','fov','siteRoot','exposure'):assert s[k]==pair[k]
                assert np.allclose(xyz(s['siteCameraCm']),xyz(pair['siteCameraCm']),atol=.02,rtol=0)
                assert np.allclose(xyz(s['rotation']),xyz(pair['rotation']),atol=.001,rtol=0)
            file=actual/s['file'];sha=digest(file)
            assert sha==load(actual/'originals.json')[s['file']]
            photos.append(dict(height=h,state=file.stem,path=str(file),sha256=sha,sourceReceipt=str(receipt)))
        # Fixed at the original tank in the released berth capture. Only score
        # pixels where its two independently observed LODs genuinely differ.
        box=tuple(round(v*h/720) for v in (654,160,725,236))
        arrays=[np.asarray(Image.open(f/'berth-wide.png').convert('RGB').crop(box),dtype=float) for f in (before,trial,actual)]
        low,high,now=arrays
        mask=np.abs(low-high).max(2)>12
        err_low=float(np.abs(now-low)[mask].mean())
        err_high=float(np.abs(now-high)[mask].mean())
        assert mask.sum()>0 and err_high<err_low/3,(h,err_low,err_high)
        regions[h]=dict(rect=box,pixels=int(mask.sum()),meanAbsRGBvsLOD2=err_low,meanAbsRGBvsLOD0=err_high,
                        referenceLow=digest(before/'berth-wide.png'),referenceHigh=digest(trial/'berth-wide.png'))
    write(out/'ordinary-comparison.json',dict(regions=regions,images=photos))
    return photos


def verify():
    images=compare_frames()
    p=load(normal/'acceptance-plan.json')
    source=plan.source_hashes()
    assert p['sourceHashes']==source==load(previous/'normal/static.json')['sourceHashes']
    only_lod(load(previous/'assembly-candidate.json'),load(table))
    packed=load(normal/'packaged-world/review.json')
    assert packed['passed'] and digest(table)==packed['actual']['sha256']
    proof=load(probe/'verified-comparison.json')
    for ref,level in zip(proof['actualComponents'],[3,1],strict=True):
        f=Path(ref['file'])
        sample=next(s for s in runner.read(f)['presentationMetrics']['samples'] if s['file']=='mine-berth.png')
        row=next(r for r in sample['outer']['pieces'] if r['id']=='belt_mine/reuse00')
        assert row['visible'] and row['lod']==level and digest(f)==ref['sha256']
    lods=load(probe/'native-lods.json')
    assert digest(lab/'Content/World428/Reuse/SM_W02_Relay_ServiceModule.uasset')==lods['meshSHA']
    assert [r['triangles'] for r in lods['lods']]==[1372,956,300]
    write(normal/'cpu.json',dict(passed=True,sourceHashes=source,onlyExistingLOD=True,mesh=lods,componentReadback=proof['actualComponents']))
    assert runner.campaign_flags(618)==['-WayfarerCavern615']
    write(normal/'workflow-tests.json',dict(passed=True,inputHashes=p['inputs'],ordinaryDispatch=True,extractedAssemblyMatched=True))
    checks={}
    for key,file,flags in [('workflow-tests','workflow-tests',['ordinaryDispatch','extractedAssemblyMatched']),('focused-native','cpu',['onlyExistingLOD']),
                           ('affected-client-720','client720',['passed']),('affected-client-1080','client1080',['passed']),('normal-entry','client720',['normalEntry'])]:
        receipt=normal/(file+'.json')
        checks[key]=dict(receipt=str(receipt),sha256=digest(receipt),assertions=['/'+f for f in flags])
    decision=load(out/'visual-decision.json')
    assert decision['accepted'] and decision['reviewedImages']=={r['path']:r['sha256'] for r in images}
    write(normal/'visual-review.json',dict(passed=True,sha256=load(normal/'plan.json')['normalExecutableSHA'],
        images=images,judgement=decision['judgement']))
    write(normal/'acceptance.json',dict(planSHA256=digest(normal/'acceptance-plan.json'),checks=checks,visualReview=str(normal/'visual-review.json')))
    write(normal/'acceptance-verified.json',acceptance.verify(normal,618))


if __name__=='__main__':
    import sys
    {'compare':compare_frames,'verify':verify}[sys.argv[1]]()
