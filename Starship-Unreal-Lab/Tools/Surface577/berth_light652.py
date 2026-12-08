"""Use the ordinary MAIN650 render content and a private observer, without a new cook."""
import sys
from hangar646 import L,probe,flight_audit,seed,ref,read,write,Path

out=L/'Automation/Evidence/BerthLight652'
normal=out.parent/'Tank650/normal/static.json'
source=Path(__file__).with_suffix('.inl')

def identity():
    return dict(published=ref(normal),fixture=ref(seed),observer=ref(source),driver=ref(Path(__file__)))

def edit(name,raw):
    if name=='WayfarerPackageAudit.cpp':
        anchor=b'#include "WayfarerPackageAudit.h"'
        assert raw.count(anchor)==1
        return raw.replace(anchor,anchor+b'\n#include "Components/DirectionalLightComponent.h"')
    return source.read_bytes()

def validate(result):
    assert result['passed'] and not any(result[k] for k in ('personalSaveAccessed','osInput','nativeWindow'))
    m=result['presentationMetrics'];a,b,c,d=m['samples']
    assert m['passed'] and m['restored'] and a['angleDeg']>5 and c['angleDeg']<.1
    assert [r['fillShadows'] for r in (a,b,c,d)]==[True,False,True,True]
    assert a['fillDirection']==b['fillDirection']==d['fillDirection']
    assert all(r[k]==a[k] for r in (b,c,d) for k in ('eye','rot','fov','exposure','fill','sun','sunDirection'))

if __name__=='__main__':
    out.mkdir(exist_ok=True); action=sys.argv[1]
    assert not (L/'Automation/stop-shipping-acceptance').exists()
    if action=='build':
        write(out/'inputs.json',identity())
        flight_audit.OUT=out/'build';flight_audit.OUT.mkdir(exist_ok=True)
        flight_audit.build(prepare=identity,audit=L/probe.SOURCE/'Private/WayfarerPatch323Audit.inl',
           edit_names={'WayfarerConsole603Audit.inl','WayfarerPackageAudit.cpp'},edit_source=edit,marker='north berth secondary shadow')
    elif action in ('720','1080'):
        probe.capture(out,normal,identity,validate,'MAIN652 lighting',seed=seed,height=int(action))
