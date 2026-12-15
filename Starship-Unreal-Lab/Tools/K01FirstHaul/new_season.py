"""From a clean profile, verify installation, later yield, stock draw and second invoice.
Run the unmodified original harvest checks except for the *new* cycle-four
prediction: two serviced filters yield two crops, with no free replacement.
"""
import sys
import harvest as h
from journey import Cockpit
from room_check import Room
class Audit(Room):
    serviced_filters=True
    def mark(self,name,photo=True):
        s=super().mark(name,photo)
        e=s['data']['economy']
        if 'dispatch' not in e:return s
        d=e['dispatch'];g=d['nursery']; m=e['stocks']['meadow']
        draw=sum(r['qty'] for r in e['ledger'] if r['kind']=='client_accept' and r['order']=='meadow_return')
        expect=g['originFood']+g['harvest']-g['reserve']-g['customer']-draw
        assert expect==m['food'],(expect,m,d)
        assert m['parts']==g['originParts']+max(0,g['handoff']-6)-g['sparesUsed'],(m,d)
        if name in ('paid','paid-c','reject1') and self.route=='greenhouse':
            assert d['ticket']['signed'] and d['ticket']['posted']==0 and not e['frontier']['player_units'],e
        if name=='finished' and self.route=='greenhouse':
            assert g['handoff']==8 and not d['ticket'] and e['frontier']['repair_cycle']==1
        if name=='finished' and self.route=='meadow_return':
            assert g['sparesUsed']==2 and g['harvest']==20 and m['food']==8 and not d['ticket'],(m,g)
        self.record[name]['dispatch']=d
        return s
def main(v,n,mode='--fresh',seed=''):
    if mode=='--from-receipt':
        from rig import OUT,load,digest,store,ident
        root=OUT/'tests'/ident(seed)
        profile=OUT/'profiles'/ident(seed)
        save=profile/'Saved/WayfarerRuntime/campaign-unreal.json'
        first=load(root/'start.json')
        assert not first['existing'] and first['user']==str(profile)
        assert root.name!=n
        hold=dict(prior=seed,save=digest(save),events=digest(root/'events.json'),
                  samples=digest(root/'samples.json'),order=digest(root/'order.json'))
        with Cockpit(v,n,seed,1080,6) as c:
            assert c.settings['existing'] and c.settings['exe']==first['exe']
            assert c.settings['programme']==first['programme']
            store(c.target/'continuation.json',hold)
            h.harvest(c,False,Audit)
        return
    with Cockpit(v,n,seed or n,900,6) as c:
        if mode=='--fresh':
            h.harvest(c,True,Audit)
        else:raise ValueError(mode)
if __name__=='__main__':main(*sys.argv[1:])
