"""CPU-only boundary/receipt checks. Synthetic data never serves as game evidence."""
import ast
import copy
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

sys.dont_write_bytecode=True
import capture as c
import bundle


def rejected(fn):
    try:
        fn()
    except (AssertionError, ValueError, FileNotFoundError):
        return
    raise AssertionError('Invalid input was accepted')


def main():
    lab=c.LAB;tools=Path(__file__).resolve().parent
    for name in ('capture.py','bundle.py','check_capture.py'):
        ast.parse((tools/name).read_text('utf-8'))
    checks=[]
    mounted=[Path(c.staged_container_name(n)) for n in ['Exterior406.utoc','Exterior406.ucas','Exterior406_P.pak']]
    assert {p.stem for p in mounted}=={'Exterior406'} and {p.suffix for p in mounted}=={'.pak','.utoc','.ucas'}
    rejected(lambda:c.staged_container_name('Outside.pak'))
    checks.append('mounted pak/utoc/ucas share one stem as required by native PakPlatformFile')
    real=c.baseline()  # Metadata only. No personal data or program launch.
    checks.append('MAIN405 released metadata accepted')
    for field,value in [('version',372),('testOnly',True)]:
        bad=copy.deepcopy(real);bad[field]=value;rejected(lambda:c.baseline(bad))
    bad=copy.deepcopy(real);bad['hashes'][c.EXE.as_posix()]='0'*64
    rejected(lambda:c.baseline(bad))
    bad=copy.deepcopy(real);bad['hashes']['PlayerData/campaign-unreal.json']='0'*64
    rejected(lambda:c.baseline(bad))
    checks.append('old version, test baseline, changed binary and personal-save manifest refused')
    work=(lab/'Automation/Work').resolve()
    assert work.is_relative_to(lab.resolve()) and not work.is_symlink()
    with tempfile.TemporaryDirectory(prefix='Exterior406-capture-check-',dir=work) as folder, patch.object(bundle,'OUT',Path(folder)):
        temp=Path(folder).resolve();assert temp.parent==work
        c.ROOT=temp;c.configure('a'*64)
        c.OUT.mkdir(parents=True)
        c.PROBE.write_bytes(b'synthetic fixture')
        receipt=c.ROOT/'native'/c.DIGEST/'native-assets.json'
        native_files={'Content/Exterior406/Meshes/test.uasset':'b'*64}
        seed=temp/'synthetic-seed.json';seed.write_bytes(b'{}')
        c.BASE_STATIC=temp/'static.json';c.write(c.BASE_STATIC,real)
        p=dict(testOnly=True,baselineVersion=405,captureBudgetPerResolution=3,
               frames=[{'name':n} for n in c.SHOTS[108]],candidateManifestSha256=c.DIGEST,
               fixtureSha256=c.sha(c.PROBE),nativeFiles=native_files,nativeReceiptSha256='c'*64)
        c.write(c.OUT/'comparison.json',p)
        with patch.object(bundle,'identity',return_value={'files':native_files}),patch.object(c,'native_identity',return_value=seed):
            rejected(c.inputs)
            c.write(receipt,{'files':native_files})
            p['nativeReceiptSha256']=c.sha(receipt);c.write(c.OUT/'comparison.json',p)
            good=c.inputs()
            c.PROBE.write_bytes(b'changed fixture');rejected(c.inputs)
            c.PROBE.write_bytes(b'synthetic fixture')
        checks.append('missing native reopen and changed prepared fixture refused before launch')
        c.write(c.OUT/c.INPUT_FILE,good)
        result=temp/'synthetic-result';result.mkdir()
        status=dict(passed=True,sha256='d'*64,height=720,phases=[108],pid=None,nativeWindows=0,
                    osInput=False,personalSaveAccessed=False,candidateManifestSha256=c.DIGEST,
                    inputIdentitySha256=c.sha(c.OUT/c.INPUT_FILE))
        samples=[dict(file=n+'.png',candidate=i>0,exposure={'bias':0},camera='same',rotation='same',fov=46)
                 for i,n in enumerate(c.SHOTS[108])]
        metrics=dict(passed=True,testOnly=True,engineComparison=True,restored=True,productionInstalled=False,samples=samples)
        report=dict(passed=True,phase=108,actualPackagedClient=True,nativeWindow=False,
                    personalSaveAccessed=False,presentationMetrics=metrics)
        images={}
        for sample in samples:
            # Placeholder bytes exercise identity logic, not image decoding or visual quality.
            file=result/sample['file'];file.write_bytes(b'unit-test-only: not an image')
            images[file.name]=c.sha(file)
        c.write(result/'originals.json',images);c.write(result/'status.json',status);c.write(result/'phase-108.json',report)
        assert c.accepted(result,'d'*64,720)
        assert not c.accepted(result,'e'*64,720) and not c.accepted(result,'d'*64,1080)
        status['pid']=123;c.write(result/'status.json',status);assert not c.accepted(result,'d'*64,720)
        status['pid']=None;c.write(result/'status.json',status)
        metrics['restored']=False;c.write(result/'phase-108.json',report);rejected(lambda:c.accepted(result,'d'*64,720))
        metrics['restored']=True;samples[1]['exposure']={'bias':1};c.write(result/'phase-108.json',report)
        rejected(lambda:c.accepted(result,'d'*64,720))
        samples[1]['exposure']={'bias':0};c.write(result/'phase-108.json',report)
        (result/samples[0]['file']).write_bytes(b'changed');rejected(lambda:c.accepted(result,'d'*64,720))
        checks.append('only same-input completed three-frame receipt accepted; stale/incomplete/unrestored/exposure/image changes refused')
        directory=receipt.parent/'bundle';directory.mkdir()
        files={}
        for n in ('Exterior406.utoc','Exterior406.ucas','Exterior406_P.pak'):
            f=directory/n;f.write_bytes(b'synthetic container');files[str(f)]=c.sha(f)
        containers=dict(testOnly=True,installed=False,candidateManifestSha256=c.DIGEST,
                        nativeReceiptSha256=c.sha(receipt),files=files)
        assert len(c.container_files(containers))==3
        bad=copy.deepcopy(containers);first=next(iter(bad['files']));bad['files'][str(temp/Path(first).name)]=bad['files'].pop(first)
        rejected(lambda:c.container_files(bad))
        checks.append('fixed three-container set required; outside path refused before read')
        assert not (c.OUT/'shipping').exists()
        old_folder=c.OUT
        c.configure('a'*64,True)
        assert c.OUT.is_relative_to(temp/'compare-combined') and c.OUT!=old_folder
        rejected(lambda:c.container_files(containers))
        checks.append('combined comparison isolated from eight-part output; old container receipt refused')
    assert not temp.exists()
    result=dict(task='MAIN406',passed=True,checks=checks,syntheticInputsOnly=True,
                engineExecuted=False,gpuVerified=False,installed=False,temporaryFixtureRemoved=True,
                files={n:c.sha(tools/n) for n in ('capture.py','bundle.py','check_capture.py')})
    c.write(lab/'Automation/Evidence/Exterior406/capture-tool-check.json',result)
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
