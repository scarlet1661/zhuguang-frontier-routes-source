"""Measure actual paired Shipping screenshots; never edits author assets/images."""
from pathlib import Path
import json,sys
import numpy as np
from PIL import Image
LAB=Path(__file__).resolve().parents[1]
def read(p):return json.loads(p.read_text('utf-8-sig'))
def linear(v):return np.where(v<=.04045,v/12.92,((v+.055)/1.055)**2.4)
def main():
    p=Path(sys.argv[1]).resolve();assert p.is_relative_to(LAB/'Automation/Evidence/ShippingAcceptance')
    status=read(p/'status.json');assert status['scope']=='fixed-shipping-flight-visual-28-29' and status['passed']
    results=[]
    for off in sorted(p.glob('flight-*-off.png')):
        on=off.with_name(off.name.replace('-off','-on'))
        a=np.array(Image.open(off).convert('RGB'),np.float32)/255;b=np.array(Image.open(on).convert('RGB'),np.float32)/255
        assert a.shape==b.shape
        delta=(linear(b)-linear(a))@np.array([.2126,.7152,.0722]);positive=np.maximum(0,delta);h,w=delta.shape
        def region(box):
            x,y,xx,yy=box;d=positive[int(y*h):int(yy*h),int(x*w):int(xx*w)]
            return dict(mean=float(d.mean()),p95=float(np.percentile(d,95)),max=float(d.max()))
        row=dict(pair=off.name.replace('-off.png',''),mean=float(positive.mean()),p95=float(np.percentile(positive,95)),max=float(positive.max()),
                 hudStatus=region((.025,.04,.195,.07)),hudRight=region((.795,.04,.97,.50)))
        if off.name.startswith('flight-28-03'):
            row['hullRoof']=region((.36,.42,.57,.48));row['hullSide']=region((.49,.54,.60,.62))
        if off.name.startswith(('flight-28-00','flight-28-01','flight-28-02')):
            yy,xx=np.mgrid[:h,:w];mask=((xx/w-.5)/.28)**2+((yy/h-.46)/.25)**2<1
            row['cockpitCentre']=dict(mean=float(positive[mask].mean()),p95=float(np.percentile(positive[mask],95)),max=float(positive[mask].max()))
        results.append(row)
    # Author limits are display-linear full-frame estimates, not engine emissive units.
    thresholds={'flight-28-00':.02,'flight-28-02':.035,'flight-28-03':.035,'flight-28-04':.03,'flight-29-03':.04}
    checks=[dict(name=n+' mean luminance',actual=next(r['mean'] for r in results if r['pair']==n),maximum=v) for n,v in thresholds.items()]
    for c in checks:c['passed']=c['actual']<=c['maximum']
    result=dict(task='MAIN237',run=str(p),resolution=status['resolution'],method='Paired actual Shipping PNG; sRGB decoded to display-linear Rec.709 relative luminance; positive on-off delta. Temporal AA/noise and time-varying HUD must be reviewed separately.',
                pairs=results,luminanceChecks=checks,luminancePassed=all(c['passed'] for c in checks),visualAcceptanceNotAutomatic=True)
    out=LAB/'Automation/Evidence/FlightVisuals237-20261030'/('pixels-'+p.name+'.json');out.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
