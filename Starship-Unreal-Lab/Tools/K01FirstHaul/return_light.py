"""86A. Vary the existing diffuse return by the dining table in a private mount only."""
import hashlib,json
from pathlib import Path
KEY="WayfarerCandidate/Content/Vessels/K01/interior-habitat.json"
SOURCE="7a5e4bfc977b00313ca99f9c6d4b1bcfd19105dbc1c73ebc0c5ff219466cf605"
def relight(base,look):
    data=(base/KEY).read_bytes()
    assert hashlib.sha256(data).hexdigest()==SOURCE
    j=json.loads(data.decode("utf-8-sig"))
    rect,=[x for x in j["lamps"] if x["centre"]==[288,177,165]]
    # Cast along the embossed lip and across the vent rather than illuminate
    # the offset panel in isolation. No additional fixture or camera gain.
    if look=='port':
        rect.update(centre=[320,132,195],direction=[.79,.64,-.08],
                    width=107,height=84,cd=1.09,radius=258,rgb=[1,.937,.857],surfaceResponse=.14)
    elif look=='linen':
        rect.update(centre=[272,211,192],direction=[1,.22,-.12],
                    width=138,height=85,cd=1.38,radius=258,rgb=[1,.892,.782],surfaceResponse=.18)
    elif look in ('vent','lip'):
        rect.update(centre=[292,180,165],direction=[.87,.66,-.13],
                    width=124,height=103,cd=.94,radius=258,rgb=[1,.90,.788],surfaceResponse=.12)
        # Narrow register of light reflected off the pale headliner near
        # the return-air slot. No additional specular image on the table.
        high=(look=='vent')
        j['lamps'].append(dict(centre=[345,255 if high else 290,246 if high else 228],
            direction=[1.,0. if high else -.63,-.23 if high else -.05],rgb=[.98,.976,.929],
            width=95 if high else 49,height=14 if high else 43,
            cd=.255 if high else .29,radius=112 if high else 135,occlude=0,bounce=0,surfaceResponse=.52))
    else:raise ValueError(look)
    return json.dumps(j,ensure_ascii=False,separators=(',',':')).encode('utf8')

def walk(build,tag,look):
    from pilot import Pilot,Cockpit
    with Cockpit(build,tag,tag,height=1080,hz=4,look=look) as c:
        t=Pilot(c);t.fresh()
        t.face(48,-23,.78);t.pause(.46);t.mark('table')
        t.walk(293,122,-4)
        t.face(6,0);t.pause(.38);t.mark('torch')
        t.face(47,12);t.pause(.38);t.mark('header')
        t.face(132,-13);t.pause(.38);t.mark('back')
        t.walk(127,42)
        t.face(-46,-13);t.pause(.33);t.mark('bed')
        t.face(0,-6);t.pause(.29);t.mark('fore')
        t.walk(574,-45);t.sit()
if __name__=='__main__':
    import sys
    for l in sys.argv[3:]:walk(sys.argv[1],sys.argv[2]+l,l if l!='src' else '')
