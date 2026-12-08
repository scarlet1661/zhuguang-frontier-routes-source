"""Check both actual MID layers against input time and the actual fixed-step translation."""
import math
import re

def validate(metrics,files,height):
    assert metrics['passed'] and metrics['normalEntry'] and metrics['normalSessionUnchanged']
    assert [row['file'] for row in metrics['samples']]==files
    vertical=lambda face:{a+'-'+b+'-'+face for a in ('fore','aft') for b in ('port','starboard')}
    expected={'up':vertical('lower'),'down':vertical('upper'),
              'left':{'side-starboard','aft-side-starboard'},'right':{'side-port','aft-side-port'}}
    all_ports=set.union(*expected.values())
    for row in metrics['samples']:
        name=row['file']
        direction,frame=name[:-4].split('-');t=int(frame)
        if t<2:phase=0.
        elif t<=9:phase=(t-1)/8
        elif direction=='left' and t>=14:
            after_release=1-4/12
            if t<=17:phase=min(1.,after_release+(t-13)/8)
            else:phase=max(0.,1-(t-17)/12)
        else:phase=max(0.,1-(t-9)/12)
        strength=phase*phase*(3-2*phase)
        active=expected[direction] if strength>1e-6 else set()
        assert set(row['active'])==active,(name,row['active'],active)
        layers=row['layers']
        assert len(layers)==24 and len({(x['port'],x['card']) for x in layers})==24
        assert {x['port'] for x in layers}==all_ports
        for layer in layers:
            lit=layer['port'] in active
            level=4.5*strength if lit else 0.
            assert layer['on']==lit and abs(layer['intensity']-level)<.001,(name,layer,level)
            if lit:assert abs(layer['lengthCm']-224*(.12+.88*strength))<.08,(name,layer)
        presses=max(0,min(8,t-1))+(max(0,min(4,t-13)) if direction=='left' else 0)
        shift=list(map(float,re.findall(r'=([-\d.]+)',row['shiftCm'])))
        dist=presses*(40 if direction in ('up','down') else 24)
        expect=[0.,{'left':-dist,'right':dist}.get(direction,0.),{'up':dist,'down':-dist}.get(direction,0.)]
        assert all(abs(a-b)<.2 for a,b in zip(shift,expect)) and row['vpHeight']==height and not row['stop'],name

