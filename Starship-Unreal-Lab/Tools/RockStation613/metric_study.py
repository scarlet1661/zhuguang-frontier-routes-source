"""Render the original approach with physically scaled detail on the same isolated geometry."""
import os
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
import playable_study as g
from Workflow.resource_budget import reserve

out=g.study/'metric-surface'
out.mkdir(exist_ok=True)

def prepare():
    if not (out/'asset.json').exists():
        g.guard.idle(g.host)
        script=Path(__file__).with_name('metric_material.py')
        args=[str(g.engine/'UnrealEditor-Cmd.exe'),g.project,'-run=pythonscript','-script='+str(script),*g.guard.FLAGS]
        with reserve('texture'):
            g.run_tool(args,g.host,'asset',out,dict(os.environ,WF_CAVERN613_LAB=str(g.lab),WAYFARER_COMMANDLET='1'))
    info=g.read(out/'asset.json')
    if not (out/'bundle/files.json').exists():
        g.bundle(out,Path(info['asset'].removeprefix('/Game/')),'Cavern613MetricCook')

def capture():
    g.capture('RockC579',folder=out/'720',bundle_dir=out/'bundle')
    review()

def review():
    a=g.read(g.out/'720/approach/captures.json')['samples'][0]
    b=g.read(out/'720/captures.json')['samples'][0]
    assert all(a[k]==b[k] for k in ('siteCameraCm','siteRoot','rotation','fov','exposure','state'))
    roots=[g.out/'720/approach',out/'720']
    paths=[root/b['file'] for root in roots]
    regions={'left rock face':[98,275,177,354],'right rock face':[969,308,1078,398]}
    values={k:[] for k in regions}
    for path in paths:
        with Image.open(path) as photo:
            gray=photo.convert('L')
        deviation=np.abs(np.asarray(gray,dtype=float)-np.asarray(gray.filter(ImageFilter.GaussianBlur(2)),dtype=float))
        for key,(x,y,X,Y) in regions.items():
            values[key].append(round(float(deviation[y:Y,x:X].mean()),3))
    info=g.read(out/'asset.json')
    g.write(out/'review.json',dict(testOnly=True,installed=False,images=[{'path':str(p),'sha256':g.digest(p)} for p in paths],
            sameCameraExposureAndState=True,geometryAndUVsIdentical=True,size=[1280,720],
            projectedRepeatMBefore=info['beforeMetres'],projectedRepeatMAfter=info['afterMetres'],
            otherChange='Disabled macro terms from the old rock atlas on this projected study.',
            regions=regions,meanAbsLocalLumaResidual0To255=values))
    print(values)

if __name__=='__main__':
    processes=g.guard.guard.processes
    def checked():
        if (g.lab/'Automation/stop-shipping-acceptance').exists():raise RuntimeError('User stop requested')
        return processes()
    g.guard.guard.processes=checked
    {'prepare':prepare,'capture':capture,'review':review}[sys.argv[1]]()
