"""Walk the new wet deck in the offscreen observer. Start from the real previous landing."""
from haven_pass import Visitor,APRON,RETURN
from flight_marker import OUT,SLOT,Cockpit,ident,digest,open_save
from meadow_glass import blake3
import sys,json,math
class Grower(Visitor):
    port='meadow'

def check(version,tag,profile,leg):
    start=leg in ('out','early','install')
    ix={'early':90,'install':105}.get(leg,165)
    c=Cockpit(version,ident(tag),ident(profile),1080,6,timeout=252)
    if start:
        origin=OUT/'tests/seed126'/f'state-{ix:03}.json'
        data=json.loads(origin.read_bytes())['data']
        assert data['flight']['dock']=='meadow' and data['crew_view']['seated']
        assert data['state_schema']==9
        body=json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False)
        envelope=dict(engine='unreal',version=9,payload=body,blake3=blake3(body.encode()).hexdigest())
        path=c.user/SLOT
        assert path.resolve().is_relative_to(c.user.resolve()) and not any(c.user.iterdir())
        path.parent.mkdir(parents=True)
        with path.open('x',encoding='utf8') as file:json.dump(envelope,file,ensure_ascii=False)
        c.deferred['checkpoint.json']=dict(name=origin.name,sourceHash=digest(origin),testHash=digest(path))
    with c:
        t=Grower(c,'greenhouse')
        a=open_save(t);t.status(a,'reload')
        assert a['dock']=='meadow' and not a['move']
        capture=lambda s:tuple(s['data']['economy'][k] for k in ('market','stocks','frontier','ledger'))
        if start:
            assert a['sit'] and capture(a)==capture(dict(data=data))
            c.key('E');t.wait(lambda s:not s['sit'],'stand');t.pause(.87)
            t.local([[102,-9],[4,27],[3,188]]+APRON[:9]+[
                [-5480,-1140],['seal',180,-2],[-5895,-1140],['inside',180,-4],[-6420,-1140],
                ['sprouts',180,-6],[-6800,-1140],['crop',-129,-22],[-7440,-1140],['lift',180,-3],
                ['safe'],['plants',15,-9],['link',-90,-2]])
            if leg=='out':
                t.local([[-7450,-2490],['turnback',90,1],[-7450,-9710],['pipe',-90,0],[-7450,-16525],
                    ['turn',0,-3],[470,-16500],['vista',0,-3],[1815,-16500],['green',0,-7],
                    ['cut',38,-18],['safe'],[2570,-16500],['glass',0,-1],['behind',158,-8]])
            else:t.local([[-7620,-1140],['number',180,3]])
        elif leg=='back':
            assert not a['sit'] and math.dist(a['at'][:2],[2570,-16500])<63
            t.local([['homeward',180,-5],[-7450,-16500],[-7450,-1140],['reverse',0,-5],
                [-6075,-1140],[-5607,-1140],['threshold',0,-3]])
        elif leg=='home':
            assert not a['sit'] and math.dist(a['at'][:2],[-5607,-1140])<85
            t.local(RETURN[9:]+[[4,27],[140,3],[567,-53]])
            t.sit()
            t.mark('aboard')
        else:raise ValueError(leg)
        t.pause(2.3);s=t.mark('saved',False)
        assert s['sit']==(leg=='home') and not s['outside'] and not s['move'] and s['dock']=='meadow'
        assert capture(s)==capture(a) and s['slot']==a['slot'] and s['credits']==a['credits']
if __name__=='__main__':check(*sys.argv[1:5])
