"""Encode the author's linear numeric palette as sRGB in an engineering copy."""
import hashlib, importlib.util, json, os, sys
from pathlib import Path
import numpy as np
from PIL import Image
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Meadow545';H=L/'Automation/Work/Release382Assets'
sys.dont_write_bytecode=True;sys.path.insert(0,str(L/'Tools'))
from Workflow.resource_budget import reserve
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def main():
    assert not (E/'encoding.json').exists(),'Keep evidence; do not repeat correction'
    source=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-07-meadow-identity-v1/candidate-current-surfaces-p0/textures/T_W07_FreightCore_BC.png'
    inputs=read(L/'Automation/Evidence/Meadow540/inputs.json')
    assert sha(source)==next(x['sha256'] for x in inputs['textures'] if x['param']=='BaseColor')
    original=np.asarray(Image.open(source).convert('RGB'));linear=original.astype(np.float64)/255
    encoded=np.where(linear<=.0031308,12.92*linear,1.055*np.power(linear,1/2.4)-.055)
    encoded=np.round(encoded*255).astype(np.uint8)
    decoded=encoded/255.;decoded=np.where(decoded<=.04045,decoded/12.92,np.power((decoded+.055)/1.055,2.4))
    error=np.abs(decoded-linear);assert float(error.max())<.003
    target=E/'input/T_W07_FreightCore_BC.png';target.parent.mkdir(parents=True,exist_ok=True);Image.fromarray(encoded).save(target)
    write(E/'encoding.json',dict(passed=True,source=str(source),sourceSHA=sha(source),output=str(target),outputSHA=sha(target),formula='linear numeric byte -> standard IEC sRGB encoded byte; native sRGB decoding remains enabled',maximumLinearError=float(error.max()),originalMedian= np.median(original.reshape(-1,3),axis=0).tolist(),encodedMedian=np.median(encoded.reshape(-1,3),axis=0).tolist(),size=[1024,1024],frozenPackageChanged=False,geometryChanged=False))
    record=read(L/'Automation/Evidence/Meadow540/native/assets.json');assets=record['assets']
    name='Content/Wayfarer/Meadow540/Textures/T_W07_FreightCore_BC.uasset'
    assert all(sha(H/n)==h for n,h in assets.items())
    back=E/'before'/name;back.parent.mkdir(parents=True,exist_ok=True);back.write_bytes((H/name).read_bytes())
    spec=importlib.util.spec_from_file_location('native545',L/'Tools/World279/native.py');g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g);g.idle(H)
    for phase in ('create','reload'):
        env=dict(os.environ,WF545_LAB=str(L),WF545_PHASE=phase,WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
        args=[str(g.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(H/'HostProject.uproject'),'-run=pythonscript','-script='+str(Path(__file__).with_name('native_texture.py')),*g.FLAGS]
        with reserve('texture',timeout=60):code=g.hidden(args,H,env,phase,E/'native')
        assert code==0 and read(E/'native'/f'{phase}.json')['passed'],phase
    assert all(sha(H/n)==h for n,h in assets.items() if n!=name)
    assert sha(L/name)==assets[name] and sha(source)==read(E/'encoding.json')['sourceSHA']
    assets=dict(assets);assets[name]=sha(H/name)
    write(E/'native/assets.json',dict(record,assets=assets,encodingCorrected=True,previousEvidence='Meadow540/native/assets.json',changedAsset=name,rollback=str(back)))
    print('One BC texture corrected and reopened; eight other assets unchanged.')
if __name__=='__main__':main()
