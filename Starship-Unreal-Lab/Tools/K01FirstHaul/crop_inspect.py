"""Short rendering witnesses from recorded private landing + measured foot coordinates.
A camera fixture for the three phases, not a substitute for the walked access/save test.
"""
from visit_garden import Grower,Cockpit,OUT,ident,digest,open_save,SLOT,blake3
from pathlib import Path
import math,sys,json
phase={'shortage':90,'restoring':105,'recovered':165}

def layout(c,mode):
    target,post={
        'emptybin':('restoring',1020),'readybin':('recovered',1020),
        'shortage':('shortage',911),'restoring':('restoring',911),'recovered':('recovered',708),
        'gallery':('recovered',1149),'canopy':('recovered',1355),'atrium':('recovered',1229),'landings':('recovered',1229),'cradle':('recovered',1229)
    }[mode]
    seed=OUT/'tests'/'seed126'/('state-%03d.json'%phase[target])
    feet=OUT/'tests'/('g165cradle' if mode.endswith('bin') else 'walk160a')/('state-%03d.json'%post)
    a=json.loads(feet.read_bytes());d=json.loads(seed.read_bytes())['data']
    assert a['dock']==d['flight']['dock']=='meadow' and d['state_schema']==9 and not a['sit']
    assert not d['flight'].get('stellar_transfer') and d['economy']['frontier']['phase']==target
    d['crew_view']=dict(ship=d['crew_view']['ship'],at=a['at'],look=[-5.,180.,0.],seated=False)
    assert a['data']['crew_view']['ship']==d['crew_view']['ship']
    body=json.dumps(d,ensure_ascii=False,separators=(',',':'),allow_nan=False)
    envelope=dict(engine='unreal',version=9,payload=body,blake3=blake3(body.encode()).hexdigest())
    dst=c.user/SLOT
    assert dst.resolve().is_relative_to(c.user.resolve()) and not any(c.user.iterdir())
    dst.parent.mkdir(parents=True)
    with dst.open('x',encoding='utf8') as f:json.dump(envelope,f,ensure_ascii=False)
    c.deferred['checkpoint.json']=dict(test='render from recorded foot and economic inputs',source=digest(seed),floor=digest(feet),fixture=digest(dst))
    return d

def run(version,name,mode):
    c=Cockpit(version,ident(name),ident(name),1080,6,timeout=118)
    d=layout(c,mode)
    with c:
        t=Grower(c,'greenhouse')
        a=open_save(t)
        t.status(a,mode)
        assert a['dock']=='meadow' and not a['sit'] and not a['move'] and math.dist(a['at'],d['crew_view']['at'])<19.
        def proof(state):
            for k in ('market','stocks','frontier','ledger','dispatch'):
                assert state['data']['economy'][k]==d['economy'][k],k
            assert state['credits']==a['credits'] and a['slot']==state['slot']
        proof(a)
        if mode.endswith('bin'):
            # Use actual old aisle coordinates and two tagged production states.
            # The stored stock alone is insufficient before local production.
            econ=d['economy']
            assert econ['stocks']['meadow']['food']>0
            assert bool(econ['dispatch']['nursery']['crop'])==(mode=='readybin')
            t.local([['crate',-57,-3],['sort',-42,-24],[-211,-16807],['handover',-90,-5],['produce',-90,-15]])
            if mode=='readybin':
                t.local([[-952,-16807],[-952,-16500],[-2434,-16500],[-2434,-15994],
                         ['bunch',90,-9],['root',90,-26],['row',49,-19],
                         [-2434,-16193],[-3175,-16193],['feed',90,4],['upper',90,55]])
        elif mode=='gallery':
            t.local([['pipe',-90,0],['ahead',-128,-1],['well',178,3],['header',0,4],[-7450,-13060],
                ['bay',-145,-4],['nutrient',-179,-1],['tail',-87,-2]])
        elif mode=='landings':
            t.local([[-4650,-16500],['bridge',0,3],[-3000,-16500],['stack',28,21],
                [-2434,-16500],['rack',90,0],[-2434,-15994],['bunch',90,-9],['hoist',171,23],
                [-2187,-15994],['return',-137,1],[-2434,-15994],[-2434,-16500],
                [-952,-16500],[-952,-17006],['west',-90,-14],['transfer',0,-2],
                [-952,-16500],[-1370,-16500],['lift',-72,3]])
        elif mode=='cradle':
            # Through the existing visitor gate, around the supporting pier,
            # inspect the two transfer heads from in front of the safety rail.
            t.local([[-4650,-16500],['bridge',0,3],[-2434,-16500],['rack',90,0],
                     [-2434,-15994],['bunch',90,-9],['root',90,-26],['row',49,-19],
                     [-2434,-16193],[-3175,-16193],['feed',90,4],['upper',90,55],
                     [-2434,-16193],[-2434,-16500],[-952,-16500],[-952,-17006],['west',-90,-14],
                     [-952,-16807],['span',0,1],[-211,-16807],['handover',-90,-5],
                     ['motor',-93,46],[-338,-16807],['crate',-57,-3],[-952,-16807],
                     [-952,-16500],['out',0,1]])
        elif mode=='atrium':
            t.local([[-4650,-16500],['bridge',0,3],[-3000,-16500],['stack',28,21],
                ['daylight',-5,79],['below',-54,-41],[-1370,-16500],['lift',-72,3],
                [518,-16500],['back',180,2],[1789,-16500],['pick',-123,-6],
                [1801,-16874],['still',-167,-5],['reach',-128,22]])
        elif mode=='canopy':
            t.local([['green',0,-7],['cut',38,-18],['side',88,-6],['reverse',179,-2],['arch',-41,17],['picking',-119,-6],['inside',88,13]])
        else:
            if mode=='recovered':
                t.local([['crop',-129,-22],['entrance',180,-7],[-7440,-1140]])
            t.local([['lift',180,-3],['detail',168,-9],['plants',15,-9],['link',-90,-2],
                [-7635,-1140],['intake',180,-8]])
        b=t.mark('proof',False);proof(b)
        assert b['dock']=='meadow' and not b['outside'] and not b['move']
    assert json.loads((c.target/'end.json').read_bytes())['exit']==0

if __name__=='__main__':run(*sys.argv[1:4])
