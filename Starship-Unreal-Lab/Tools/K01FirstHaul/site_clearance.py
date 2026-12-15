"""Run the independent terrain checker against signed project quantities."""
from pathlib import Path
import hashlib,json,sys
g=Path(__file__).resolve().parents[3]/'交付包/Antigravity-逐光美术/K01-FIRSTHAUL-TERRAIN-CHECK'
assert hashlib.sha256((g/'terrain_check.py').read_bytes()).hexdigest()=='4c1a983b400e35cd516026a69c0f3b13f341ae2220fc977d7ba730ca1c8fdd1b'
from terrain_survey import *
import floodplain
from surface_layout import lots,routes
sys.path.insert(0,str(g))
from terrain_check import assess
def test(m,reverse=False):
 s,a,_=scope(m)
 lo=np.array(a['hullMin'])*.01;hi=np.array(a['hullMax'])*.01
 pf=(np.array(s['flightCorridorM'])+(hi+lo)*.5).tolist()
 if reverse:pf=pf[::-1]
 return assess(floodplain.AX.tolist(),(floodplain.grid(m)*.01).tolist(),[[x0,y0,x1,y1,-2.08,h-2.08]for k,x0,y0,x1,y1,h in lots(m)], [[w,p]for t,w,p in routes(m) if t=='lorry'],pf, ((hi-lo)*.5).tolist(),[-70,-60,70,60,-2.15,-1.655])

if __name__=='__main__':
    pairs={}
    for m in [0,1]:
        x=test(m);y=test(m,True)
        for v in [x,y]:
            assert v['passed'] and not v['conservative_flags']
            assert not v['roads_vs_lots']['intrusions']
            assert abs(v['lot_ground']['max_abs_error_m'])<.0001
            assert abs(v['pad_ground']['max_buried_m']-.07)<.0001
            assert abs(v['ship_sweep']['overall_min_vertical_margin_m']-.02)<.0001
            assert not v['ship_sweep']['has_any_collision']
        assert x['ship_sweep']['overall_min_vertical_source']==y['ship_sweep']['overall_min_vertical_source']
        pairs[('agri','mine')[m]]={'arrival':x,'departure':y}
        print(m,x['lot_count'],x['road_count'],x['lot_ground']['max_abs_error_m'],x['ship_sweep']['overall_min_vertical_margin_m'])
    report=dict(checker=hashlib.sha256((g/'terrain_check.py').read_bytes()).hexdigest(),
        caveats='Fixed axes; local approach and vertical touchdown only. Excludes turns, moving vehicles, port surface fixtures, controller behaviour and render.',
        survey=hashlib.sha256((E/'survey.json').read_bytes()).hexdigest(),terrain=floodplain.source(),results=pairs)
    (E/'tangent-envelope.json').write_text(json.dumps(report,ensure_ascii=False,indent=1),'utf8')
