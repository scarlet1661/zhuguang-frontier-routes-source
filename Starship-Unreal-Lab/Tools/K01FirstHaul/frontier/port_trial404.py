"""T0017, other open pads. Start only at verified synthetic berths. Walk, reopen, return.
The sector editions assign the second mine apron. The relay rotates all three berths between the player and two local ships.
"""
import sys,uuid,json,math,time
from walk_trial403 import (Walker,OUT,SLOT,gate,store,load,certified,arrival,version,
                           envelope,digest,test_client,Path)

SOURCE={
 'relay':('career328-911810','b2b4b29d637a91d849d623462874e21253e0733a052d5e98c1bc35a47e5255ea'),
 'meadow':('garden160a','c901bc47bf676e50f90218228d391892af79a33bbb54d76dcc7c7798b32a9122'),
 'outer_hub':('sheet399-1920-157167','6e442137d146068dc4c5e398d934f7125112e815a057281abb875e5f88dfeabb'),
 'belt_mine':('slides372-f5151a','ece92d27a25750492f5647b1a35a3f50de82acd3d8e3a1f060f8130a9e0db2a3'),
 'agri_surface':('market376-5c5315','626b2323528a566149c6f1e68d0103caf8b7ad6662766cb490a05da83791662f'),
 'mine1':('cargo392-5eea4d2','0f3bd4ca7d6c794f31fee2c535014238b7086dda92b61638cf8c8055822678cf'),
 'mine2':('cargo393-a7c1ca1','7809f0398538cea18eff564118c0013f5985274e887f4d2f92e84045434090e3')}
SEEDS={'silent_relay':('Interstellar494/outbound-seed.json','e79cf42aa3ba234aa97b04f33cd65d9be026a6fafb60f81c1088cfe2bc46d5f7'),
       'industrial_exchange':('IndustrialSample740/normal/shipping/720/campaign-unreal.json','0373bbf9603a5e8536612c2f5594ca30d30a6bf3f67bc2767e2f0b7111183461')}
def test_save(mode):
    if mode in ('relay2','relay3'):
        # Legacy empty ship, two or three normal market ticks. No payment,
        # absent warehouse receipt or synthetic berth number. Session.Valid
        # must derive the same stocks by replay. Only UE assigns the bay.
        r=arrival();d=json.loads(r['payload']);e=d['economy']
        assert e['market']=={'cycle':0,'last_port':'haven'} and e['frontier']['phase']=='shortage'
        assert not e['frontier']['booked'] and 'district'not in e and d['destination']=='relay'
        route=['meadow','relay'] if mode=='relay2' else ['meadow','haven','relay']
        base=json.loads(r['payload'])['economy']['stocks']
        for turn,port in enumerate(route,1):
            e['market']=dict(cycle=turn,last_port=port)
            e['ledger'].append(dict(kind='market_tick',delta=0,port=port,cycle=turn))
            for place,stock in e['stocks'].items():
                for k,val in base[place].items():stock[k]=min(val,stock[k]+8)
                focus='parts' if place=='meadow' else ['water','food','medicine','ore'][(turn+3*(place=='haven'))%4]
                stock[focus]=max(0,stock[focus]-6)
        d['flight'].update(dock='relay',pos=[0,0,-6000])
        return envelope(r,d),digest(OUT/'profiles/co205-d6d3f8a'/SLOT)
    if mode in SOURCE:
        src,h=SOURCE[mode]
        return certified(OUT/'profiles'/src/SLOT,h),h
    src,pin=SEEDS[mode]
    p=OUT.parent/src
    assert p.resolve()==p and digest(p)==pin
    seat=arrival()
    if mode=='silent_relay':
        # The preflight side of the known synthetic sector seed. No jump or award is inferred.
        data=load(p)
        assert data['flight']['interstellar_transfer']['corridor']=='silent-industrial'
        assert data['economy']['market']['last_port']==mode and data['stage']=='available'
        data['flight']=dict(pos=[6000,3000,9000],scene_context=mode,dock=mode,yaw=0,pitch=0)
        template=dict(seat,version=33)
    else:
        template=certified(p,pin);data=json.loads(template['payload'])
    assert not data.get('crew_view') and data['flight']['dock']==mode
    data['crew_view']=json.loads(seat['payload'])['crew_view']
    return envelope(template,data),pin

class Visit(Walker):
    def check_assignment(self):
        if self.port!='relay':return
        s=self.c.action('state')
        r,=[g for g in s['scene']['district']['groups'] if g['id']=='relay']
        assert r['ready'] and not r['failure'] and r['assigned']==self.pier,(r['ready'],r['failure'],r['assigned'],self.pier)
        self.info['turn']=r['watch']
        self.info['assigned']=r['assigned']
        print('watch',r['watch'],'bay',r['assigned'],flush=True)
    def deck(self):
        self.c.key('E');self.wait(lambda a:not a['sit'],'stand',5);self.pause(1.23)
        self.steps([(102,-9),(4,27),(3,187)])
        self.locate('inside')
        self.steps([(3,434,-21),(531,430,-27),(546,889,-10)])
        self.locate('apron')
    def sitdown(self):
        self.steps([(534,884),(531,430),(4,431,20),(3,120)])
        self.locate('returned')
        self.steps([(4,27),(140,3),(567,-53)])
        self.face(math.degrees(math.atan2(-self.c.latest['at'][1],676-self.c.latest['at'][0])),-26,.46)
        self.wait(lambda a:a['aim']=='seat','seat',5)
        self.c.key('E');self.wait(lambda a:a['sit'],'sit',6);self.pause(1.21)
        s=self.locate('reboarded',True)
        assert s['sit'] and math.dist(s['at'][:2],[725,0])<3
    def outward(self):
        if self.port in ('relay','meadow'):
            self.leave()
            if self.port=='relay':
                self.steps([(-6130,-1140),(-9150,-1140,16),(-13370,-1140)])
                self.see('hall',162,2)
                self.walkto(-14510,-1140)
                self.see('window',132,-7)
            else:
                self.steps([(-5480,-1140),(-5895,-1140),(-6420,-1140),(-6800,-1140),(-7440,-1140),
                            (-7450,-2490),(-7450,-9710),(-7450,-16525),(-2434,-16500),(-2434,-15994)])
                self.see('window',90,-26)
            return
        self.deck()
        if self.port in ('outer_hub','industrial_exchange'):
            self.steps([(19,1150),(0,5790),(0,8270)])
            self.see('bridge',90,-2)
            self.steps([(0,9770),(-307,10340),(-316,10757)])
            self.screen('window','station_trade',-25)
        else:
            x=520+(4200 if self.mode=='mine1' else 0)
            self.steps([(246,902),(247,1200),(x-164,1200)])
            self.screen('window','surface_service',-3)

    def screen(self,name,expected,tilt):
        self.face(90 if expected=='station_trade' else 0,tilt,.56);self.pause(.47)
        a=self.locate(name,True)
        assert a['aim']==expected,(expected,a['aim'],a['at'])
        self.info['service']=expected
    def return_leg(self):
        c=self.c
        if self.port in ('relay','meadow'):
            if self.port=='relay':
                self.steps([(-13200,-1140),(-9200,-1140,-9),(-6000,-1140,-18)])
            else:
                self.steps([(-2434,-16500),(-7450,-16525),(-7450,-9710),(-7450,-2490),(-7440,-1140),
                            (-6800,-1140),(-6420,-1140),(-5895,-1140)])
            self.locate('backgate');self.aboard()
            return
        initial=self.info['marks']['resumed']
        type_id='station_trade' if self.port in ('outer_hub','industrial_exchange') else 'surface_service'
        assert initial['aim']==type_id
        c.key('E');self.pause(.59)
        after=c.action('state')
        # Slate emits the service state before the first interactable
        # buttons on a cold dock page. Require both in the same observation.
        since=time.monotonic()
        if not (type_id=='surface_service' and c.version=='crossing404'):
            while (not any(v['on'] and '交易' in v['text'] for v in after['menu'])
                   and time.monotonic()-since<6):
                self.pause(.18);after=c.action('state')
                assert not after['outside'] and after['service']==type_id
        self.info['waitForDockMenu']=round(time.monotonic()-since,3)
        assert not after['move'] and not after['sit'] and after['dock']==self.port
        assert math.dist(initial['at'],after['at'])<4
        self.info['active']=dict(aim=after['aim'],external=after['outside'],service=after['service'],
                                 text=[v['text']for v in after['menu'] if v['on']][:16])
        print('service',self.port,after['service'],after['outside'],self.info['active']['text'][:4],flush=True)
        self.photo('service')
        if type_id=='surface_service' and c.version=='crossing404':
            assert after['outside'] and after['aim']=='interior'
        else:
            assert not after['outside'] and after['service']==type_id
            assert not any('进入船内' in s for s in self.info['active']['text'])
            assert any('交易' in s for s in self.info['active']['text']),self.info['active']
        c.key('E');self.pause(.63)
        s=self.locate('released')
        assert not s['service'] and math.dist(s['at'],initial['at'])<4
        if self.port=='outer_hub':
            self.steps([(-305,10332),(835,10334),(844,10496)])
            self.screen('resupply','station_supply',-3)
            c.key('E');self.pause(.65)
            u=c.action('state')
            assert u['service']=='station_supply' and not u['outside']
            self.info['resupply']=u['service']
            self.photo('supply')
            c.key('E');self.pause(.68)
            assert not self.locate('closed')['service']
            self.steps([(835,10334),(2,10340)])
        if type_id=='station_trade':
            self.steps([(-307,10340),(0,9780),(0,8370),(0,5640),(0,1140)])
        else:self.steps([(247,1198),(246,900)])
        assert not self.locate('away')['aim'].startswith(('station_','surface_'))
        self.sitdown()

def test(n,ticket,mode):
    gate(ticket)
    v,signature=version(n)
    backup,h=test_save(mode)
    d=json.loads(backup['payload'])
    port='mine_surface' if mode in ('mine1','mine2') else 'relay' if mode in ('relay2','relay3') else mode
    assert d['flight']['dock']==port and d['crew_view']['seated']
    assert bool(d['flight'].get('quay_one'))==(mode=='mine1')
    name='pierwalk'+n+'-'+mode.replace('_','')+'-'+uuid.uuid4().hex[:6]
    print(name,flush=True)
    def start(c):
        t=Visit(c,ticket,int(mode[-1]) if mode[-1].isdigit() else 1,port)
        t.mode=mode
        t.info.update(portScript=digest(Path(__file__)),sourceParent=h)
        return t
    def leave(c):
        t=start(c)
        a=t.begin()
        assert a['sit'] and a['stage']==d['stage']
        t.check_assignment();t.outward()
        return t
    out,one=test_client(v,name,name,None,None,backup,leave,ticket)
    where=one['crew_view']
    assert not where['seated'] and where['ship']==d['crew_view']['ship']
    assert math.dist(where['at'],out.info['marks']['window']['at'])<4
    def back(c):
        t=start(c)
        t.begin(where)
        t.check_assignment()
        t.return_leg()
        return t
    b,two=test_client(v,name+'-back',name,None,None,None,back,ticket)
    assert two['crew_view']['seated'] and two['crew_view']['ship']==where['ship']
    assert two['flight']['dock']==port and two['credits']==one['credits']==d['credits']
    assert bool(two['flight'].get('quay_one'))==(mode=='mine1')
    gate(ticket)
    store(OUT/'tests'/name/'link.json',dict(bay=b.pier,there=name,back=name+'-back',loaded=where['at'],returned=two['crew_view']['at'],
            owner=where['ship'],unchanged=one['credits']==two['credits'],authored=signature))
    print('verified',mode,b.info['reopened_error_cm'],flush=True)

def kiosk(n,ticket,mode,prior):
    gate(ticket)
    assert n=='405' and mode in ('silent_relay','belt_mine')
    import re
    assert re.fullmatch('pierwalk404-'+mode.replace('_','')+'-[a-f0-9]{6}',prior)
    v,signature=version(n)
    name='pierwalk'+n+'-'+mode.replace('_','')+'-'+uuid.uuid4().hex[:6]
    print(name,flush=True)
    # Reopen the exact halfway save from the prior verified walk.
    lap=load(OUT/'tests'/prior/'link.json')
    assert lap['there']==prior and lap['back']==prior+'-back' and lap['unchanged']
    src=load(OUT/'tests'/lap['back']/'walk.json')
    backup=certified((OUT/'profiles'/prior/SLOT).with_suffix('.json.bak'),src['sourceSave'])
    one=json.loads(backup['payload'])
    where=one['crew_view']
    assert src['dock']==one['flight']['dock']==mode and where['ship']==lap['owner']
    assert not where['seated'] and where['at']==lap['loaded']
    def back(c):
        t=Visit(c,ticket,1,mode);t.mode=mode
        t.info.update(portScript=digest(Path(__file__)),prior=prior)
        t.begin(where);t.return_leg()
        return t
    b,two=test_client(v,name,name,None,None,backup,back,ticket)
    assert two['crew_view']['seated'] and two['crew_view']['ship']==where['ship']
    assert two['flight']['dock']==mode and one['credits']==two['credits']
    gate(ticket)
    store(OUT/'tests'/name/'link.json',dict(bay=1,there=prior,back=name,loaded=where['at'],
             returned=two['crew_view']['at'],owner=where['ship'],unchanged=True,authored=signature))
    print('kiosk',mode,b.info['reopened_error_cm'],flush=True)

if __name__=='__main__':(kiosk if len(sys.argv)==5 else test)(*sys.argv[1:])
