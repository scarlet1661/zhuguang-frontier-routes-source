"""A short real client pass over the initial handover, two offers and first lift.
All movement, focus and commands follow the Pilot route into a new private profile.
This checks the presentation as a group; it isn't the complete qualification trip.
"""
from pilot import Pilot,Cockpit,sys
def run(v,tag,height,live):
    box=Cockpit(v,tag,tag,height,48 if live else 9,live=live)
    if live:
        from native_movie import NativeMovie
        box.encoder=NativeMovie(box.target,30)
    with box:
        t=Pilot(box)
        t.fresh()
        t.face(48,-23,.68);t.pause(.63);t.mark('table')
        t.face(-72,-9,1.12);t.pause(.55);t.mark('galley')
        t.face(0,0)
        t.walk(137,3)
        t.pause(.4);t.mark('fore')
        t.walk(574,-54);t.sit()
        t.press('本港委托')
        t.pause(.65)
        a=t.mark('jobs');assert a['data']['order_key']=='relief'
        t.press('温室循环泵补给');t.pause(.28)
        m=t.mark('pump');assert m['data']['order_key']=='relief'
        def offer(name):
            matches=[r['text'] for r in t.buttons() if name in r['text']]
            assert len(matches)==1,(matches,name)
            t.press(matches[0])
        offer('青禾地表补给');t.mark('agri')
        offer('大宗工程物资');t.mark('oversize')
        t.press('异地机会');t.mark('elsewhere')
        t.press('本港委托');t.press('边境补给')
        t.press('接取委托')
        a=t.mark('accepted');assert a['stage']=='loading' and a['data']['order_key']=='relief'
        t.press('一键装货')
        t.pause(.44);s=t.mark('load-start')
        assert s['pending']==12 and s['credits']==0
        box.key('C')
        t.pause(.33);t.mark('blocked-load')
        t.wait(lambda s:s['pending']==4,'second batch',39)
        t.pause(.77);t.mark('load-two')
        t.pause(.33)
if __name__=='__main__':
    run(sys.argv[1],sys.argv[2],int(sys.argv[3]),'--live' in sys.argv)
