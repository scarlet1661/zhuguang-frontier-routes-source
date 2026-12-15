"""Red Falcon formed panels: aircraft coordinates X forward, Y right, cm.
The pressure body, actuator transforms, glass, cabin and service openings are
surveyed originals. Additional parts are measured from the actual contact lands.
"""
from press_die import *
from foils import package2
from cowling43 import cowls
from well46 import well46
from canopy import wind
from brow import reduced
from trunnions import keel
from loft_deck import roof,handle_faces
from rib_loft import frames,stays,stand

from forming import *
import afterdeck,sill,pressform48,hotliner,sternpost49
from pumps41 import pumps,retained
from dataclasses import replace

def foredeck():
    # Existing anti-glare cowl is 54.52 mm lower per 100 mm run.
    # Stops below the ray through the bottom of all three panes.
    d=D('WindshieldPlenum')
    T=align((921,0,145.72),(1,0,-.5452),(0,1,0),(0,0,.63))
    outline=poly([(6,-153),(11,-161),(118,-105),(133,-87),(133,87),
                  (118,105),(11,161),(6,153)])
    foot=inset(outline,-3.4)
    d.land(T(spun(foot,-4,1.77,3.26)),'primer')
    d.land(T(spun(outline,.87,2.14,.67)),'deep')
    # Hinged windscreen service bonnet with two machined pressure returns.
    lid=d.die(T(spun(inset(outline,1.15),1.92,4.74,1.32)),'jade')
    for side in [1,-1]:
        for x,y in [(13,141),(119,89)]:
            lid=quarter(d,lid,T,x,side*y,1.96,4.74,flat=True)
        # The wiper sill collects runoff at the outer hinge and drains down
        # a coined gutter to a recessed screen at the forward corner.
        def half(w):return w if side>0 else w.mirror([0,1])
        basin=half(poly([(17.,129.8),(20.,133.),(28.,135.5),(30.5,141.),
            (100.,104.3),(103.,99.5),(112.,95.),(119.,96.5),(116.9,103.),
            (108.,108.),(103.9,108.),(28.7,147.7),(20.,147.2),(17.,144.)]))
        lid-=d.die(T(prism(basin,2.48,6.0)),'toolGrip')
        run=d.die(T(prism(inset(basin,.51),2.48,3.49)),'toolBand')
        drain=half(poly([(104.,102.),(112.4,97.7),(116.,98.2),
                         (115.,101.2),(107.,105.5),(104.,105.5)]))
        run-=d.die(T(prism(drain,2.,4.)),'well')
        for offset in (-2.3,0.,2.3):
            U=align([110.,101.6*side,3.0],[.88,-.475*side,0],[.475,.88*side,0],[0,0,1.])
            d.land(T(U(prism(rect(offset-.23,-1.23,offset+.23,1.16,.11),2.48-3,.32))),'toolSteel')
        d.land(run)
        for y in (38,99):
            land=cutcorner(14,side*y,9.5,17,1.75)
            lid-=d.die(T(prism(land,1.93,6.1)),'well')
            d.land(T(spun(inset(land,.65),1.93,4.29,.46)),'rim')
            hinge=align([13.9,side*y,4.28],[1,0,0],[0,0,1],[0,1,0])
            for p,q in [(-6.4,-4.15),(-3.96,3.96),(4.15,6.4)]:
                d.land(T(hinge(prism(disc(0,0,.86,16),p,q))),'rail'if p<0<q else 'web')
    # Recess for a hand in a work glove. Dark rebate suppresses glare.
    lid=paddle(d,lid,T,112,0,4.74,14.8,24.)
    d.land(lid)
    # Fold the foredeck itself over the terminal edge of the old liner.
    # Under the lip water and ice drain to the two lateral gutters.
    sections=[]
    for y,reach,fall in corner([[-149,27.,43.],[-136,13,25],[-123,5.5,12.35],
            [-112,1.73,6.22],[-99,.22,1.67],[-80,0.,0.],[80,0.,0.],
            [99,.22,1.67],[112,1.73,6.22],[123,5.5,12.35],[136,13,25],[149,27.,43.]],6):
        sections.append([(x-reach,y,z-.53*fall)for x,z in [
            (1044.,66.),(1052.8,75.14),(1063.8,71.59),
            (1070.,65.39),(1075.,53.9),(1075.,43.),(1059.,42.)]])
    d.land(sheet(loft('NoseReturn',sections,['primer']*7,rad=[1.,.66,1.74,2.2,1.32,.72,.8])),'primer')
    return d.result()

def aftdoor():
    # The pad is inside the original seal. Reach the latches from the side.
    # Top edge recessed, lower return angles into the lip of the bumper.
    d=D('TailLock')
    T=align([-1150.58,0,0],[0,1,0],[0,0,1],[-1,0,0])
    boundary=poly([(-180,53),(180,53),(198,71),(198,213),(179,230),(-179,230),(-198,213),(-198,71)])
    d.land(T(prism(boundary,-1.,.86)),'well')
    hatch=d.die(T(spun(inset(boundary,1.64),.86,6.,1.23)),'rim')
    # Roll the lower sill into the cargo end, without an overhanging grip.
    q=poly([(-184,115),(-143,81),(143,81),(184,115),
             (184,200),(165,217),(-165,217),(-184,200)])
    hatch-=d.die(T(prism(q,3.,12.)),'deep')
    # The inboard maintenance door is a drawn sheet with a stiffening
    # jog above the hinges. A gloved hand can pull only when unlocked.
    leaf=d.die(T(spun(inset(q,.83),3.,4.72,.76)),'web')
    draw=poly([(-139,110),(-120,93),(120,93),(139,110),(111,113),(-111,113)])
    leaf-=d.die(T(prism(draw,3.21,6)),'rim')
    d.land(T(spun(inset(draw,1.42),3.21,3.61,.34)),'rail')
    stand=poly([(-172,186),(-144,201),(144,201),(172,186),
                (170,183),(143,192),(-143,192),(-170,183)])
    d.land(T(spun(stand,4.57,6.78,1.24)),'web')
    pocket=rect(-17,155,17,165,1.6)
    leaf-=d.die(T(prism(pocket,3.35,6)),'well')
    d.land(T(spun(rect(-16.1,161,16.1,165.5,.83),4.35,5.29,.47)),'rail')
    for sign in (-1,1):
        for y,z in ((144.,178.),(141.,119.),(28.,208.),(28.,155.)):
            leaf=quarter(d,leaf,T,y*sign,z,1.6,4.72,flat=True,tone='rail')
    d.land(leaf)
    # Perimeter transitions are actual stepped planes, preserving a working
    # seam without a second full rectangular rim.
    for side in [-1,1]:
        J=align([-1150.58,0,0],[0,side,0],[0,0,1],[-1,0,0])
        shoe=cutcorner(164.8,140,23.3,38,3.8)
        d.land(J(spun(shoe,4.51,6.12,.77)),'well')
        pad=d.die(J(spun(inset(shoe,1.36),6.12,8.6,.53)),'web')
        opening=cutcorner(164.8,140,14.6,24.8,2.1)
        pad-=d.die(J(prism(opening,6.34,9.1)),'rim')
        latch=d.die(J(prism(inset(opening,1.47),6.34,7.92)),'rail')
        latch=quarter(d,latch,J,164.8,143.2,2.07,7.92,flat=True,tone='bronze')
        latch-=d.die(J(prism(cutcorner(164.8,134,7.6,2.5,.59),6.69,8.1)),'well')
        d.land(latch);d.land(pad)
        for h in (80.,210.):
            hatch=quarter(d,hatch,J,187. if h<100 else 180.,h,1.79,6.)
        for x in (64,137):
            pocket=cutcorner(x,64,25,12,1.9)
            hatch-=d.die(J(prism(pocket,2.55,7)),'well')
            hinge=align((x,64,5.7),(0,1,0),(0,0,1),(1,0,0))
            d.land(J(prism(inset(pocket,.86),2.55,4.51)),'rim')
            for a,b in [(-10.8,-6.7),(-6.4,6.4),(6.7,10.8)]:
                d.land(J(hinge(prism(disc(0,0,1.8,20),a,b))),'rail' if a<0<b else 'web')
    d.land(hatch)
    return d.result()

def shroud():
    d=D('ThermalReturn')
    # This is the dark return of the rolled hood. Its lower edge clears a
    # 157 cm circle about the actual drive axis (470,78) in the engine plane.
    # It laps both fixed ends so the rim cannot look suspended in a black gap.
    T=align([-1156,0,0],[0,1,0],[0,0,1],[-1,0,0])
    rim=poly([(243,178),(280,178),(312,185),(350,212),
         (380,232),(427,246),(484,250),(534,244),(579,220),
         (610,192),(624,186),(624,229),(589,243),(524,298),
         (453,304),(381,283),(314,249),(282,231),(246,227)])
    # Return on the actual centre casing (X grows by .63 per cm at Y>260).
    # Roll the lower nose of both leaves back onto the same stepped flange.
    # The old rear-facing profile had a pointed shelf under the white cover.
    def seat(m,colour):
        # The graphite backer sits behind the metal hem along the entire cut.
        # Coplanar cuts on separate parts would shimmer under a grazing view.
        setback=1.15 if colour=='deep' else 0.
        for x,h,slope,rake in [(-1154.5,166.,-1.36,.615),(-1160.62,170.5,-.71,.531),
                               (-1164.88,176.5,-.29,.45),(-1167.49,185.5,-.18,.36)]:
            bend=align([x+setback,253.,h],[rake,1.,0.],[slope,0.,1.],[-1.,0.,0.])
            m-=d.die(bend(prism(rect(-40.,-65.,120.,170.),0.,188.)),colour)
        return m
    d.land(seat(d.die(T(spun(rim,-55,-1.68,1.26)),'deep'),'deep'))
    cover=poly([(246,170),(250,166.4),(257,166.4),(266,169),(293,182),(318,204),(318,278),
          (303,295),(287,276),(269,246),(246,231),(244,196),(244,176)])
    # Transition from the curved tail frame to the port and starboard arch.
    S=align([-1199.,0,0],[.152,1,0],[.052,0,1],[-1,0,0])
    plate=d.die(S(spun(cover,-73,15.7,3.24)),'primer')
    plate=seat(plate,'primer')
    for y,z in ((264,205),(304,265)):
        plate=quarter(d,plate,S,y,z,1.81,15.7)
    d.land(plate)
    return d.result()

def assemblies():
    return [foredeck(),aftdoor(),*mate(shroud()),*mate(afterdeck.lid())]
def returned_strip(panel,metrics):
    # Keep Claude's surveyed centreline. Replace the squeezed tail of the old
    # die with a formed return behind the bedding. Land the cap inside the post.
    side=panel.name.endswith('_L')
    base=pressform48._flip(panel) if side else panel
    m=metrics; tab=m['table']
    e,c=m['E'],m['O']
    good=np.isfinite(tab[:,[2,5]]).all(axis=1)
    x,b,h=tab[good][:,[0,2,5]].T
    lo,hi=m['head'],m['foot']
    assert 135<hi-lo<148
    # Recover width from the real extrusion, not a guessed screen width.
    body=tab[(tab[:,0]>=9)&(tab[:,0]<=105)]
    width=float(np.median(body[:,7]-body[:,6]))
    assert 4.3<width<4.8
    section=[]
    stops=np.array([0,.26,.56,.93,1.4,2.1,3.1,4.3,5.5])
    for a in np.r_[lo+stops,x[(x>lo+6)&(x<hi-6)],hi-stops[::-1]]:
        # The tips fold into the bed. The seal remains a fraction wider
        # than the metal and covers the whole pressure joint.
        t=min((a-lo)/3.7,(hi-a)/5.5,1.)
        eased=t*t*(3.-2.*t)
        seal=.5*width*(.81+.19*eased)
        mid=np.interp(a,x,b)+pressform48.LAP-width*.5
        upper=pressform48.RISE*(1-(1-eased)**2.4)-.39*(1-eased)
        bed=np.interp(a,x,h)
        sect=[(-1,-1.37),(-1,.23*upper-.76),(-.80,.57*upper-.49),
              (-.59,upper),(.58,upper),(.80,.57*upper-.49),(1,.26*upper-.7),(1,-1.37)]
        section.append([np.array([a,mid+u*seal,bed+w])@e+c for u,w in sect])
    skin=loft(base.name,section,['toolCast','toolGrip','toolGrip','toolBand','toolBand',
                'toolGrip','toolGrip','toolCast'],rad=[.1,.19,.29,.28,.28,.29,.19,.1],parts=3)
    assert set(skin.slots)==set(panel.slots)-{"toolSteel"}
    return pressform48._flip(skin) if side else skin

def fixed(base=None):
    # No projected ship name, decal wear or dirt on the turned edges of a
    # moulding. Use a distinct rolled metal and rubber material even where
    # a dark return and a light skin coincide in orthographic projection.
    clean={'Rocker','Retainer','GlazingLand','WindshieldPlenum','WindowSill'}
    coat={'web':'toolBand','rail':'toolSteel','rim':'toolCast','deep':'toolGrip'}
    result=[]
    for panel in [*package2('tern',sill.die),*assemblies(),*cowls(),*hotliner.fitted(),*wind(),*keel(),*pumps(),*roof(),*well46()]:
        key=panel.name.removesuffix('_L')
        if key in clean:
            shade=dict(coat)
            if key in ('Rocker','WindshieldPlenum','GlazingLand'):
                shade['primer']='toolLip'
            panel=replace(panel,slots=[shade.get(s,s) for s in panel.slots])
        result.append(panel)
    if base is None:base=foundation()
    # Install bare cast lower shoes and return them into the dark engine
    # socket. The tall formed web shares the desaturated side-wall enamel.
    for post in sternpost49.shoes(base):
        tint={'toolBand':'toolCast','toolLip':'toolCast','toolSteel':'toolOxide'}
        if post.name.startswith('SternPost_'):tint.update(jade='toolSage')
        slots=list(dict.fromkeys(tint.get(x,x)for x in post.slots))
        remap=np.array([slots.index(tint.get(x,x))for x in post.slots])
        result.append(replace(post,slots=slots,mat=remap[post.mat]))
    seeds=pressform48.measure(base,result)
    return [returned_strip(t,seeds[t.name]) if t.name in seeds else t for t in result]
def foundation():
    # Work from the exact signed source, leave it intact. The superseded
    # sheets and fake grooves never go into the new render or cook.
    parts=[]
    for skin in frames().values():
        if skin.name=="SM_K01_ForwardShell829":
            parts.append(sill.reform(reduced(skin)))
            continue
        if skin.name=="part_02484":skin=afterdeck.remove_pad(skin)
        keep=retained(skin)
        target={'part_02488':5348,'part_02487':266}.get(skin.name,0)
        if np.count_nonzero(~keep)!=target:
            raise RuntimeError(skin.name+' pump wall moved')
        keep=keep & ~handle_faces(skin)
        parts.append(replace(skin,idx=skin.idx[keep],n=skin.n[keep],mat=skin.mat[keep]))
    return parts
def survey(folder,keys):
    from rib_loft import collect
    import json
    rows=json.loads((folder/'manifest.json').read_bytes())['parts']
    yield from collect({k:dict(rows[k],fbx=str(folder/rows[k]['fbx']))for k in keys},keys)
def recovered():
    from rib_loft import LAB
    yield from survey(LAB/'Tools/K01HullArcs867/model',['batch_013_part_02480','batch_013_part_02481'])
    yield from survey(LAB/'Automation/Evidence/K01KeelEdge928/model',['batch_013_part_02483'])
def shared():
    from rib_loft import LAB
    yield from survey(LAB/'Tools/K01HullArcs867/model',['batch_013_part_02482'])
    yield from survey(LAB/'Automation/Evidence/K01VentDetail940/model',['SM_K01_Roof935Cover'])
    yield from survey(LAB/'Automation/Evidence/K01RoofService935/model',['SM_K01_Roof935Latch'])
def still():
    from rib_loft import collect,catalog
    return [*shared(),*[s for s in stays() if not s.name.startswith(('SM_n01115','SM_n01127','SM_PortSkin')) and s.name not in ('SM_K01_FlushSkin','batch_013_part_02507','batch_013_part_02515','batch_013_part_02516')],*collect(catalog(),[k for k in catalog() if 'Vent93' in k])]
def raw_frames():
    return [*frames().values(),*recovered(),*(s for s in stays() if s.name in ('batch_013_part_02507','batch_013_part_02515','batch_013_part_02516'))]


def press_glass():
    """Keep buried metal out of the glazing. The exact same two cuts go to
    the web stand and editor. Old straps are confined to the before view."""
    import mullion50
    a=foundation()
    from liner_seat import seat
    hardware=still()
    a,b,c=mullion50.glaze(a,fixed(a),hardware)
    c,_=seat(c)
    old=next(p for p in hardware if p.name==mullion50.POST)
    frame=next(p for p in c if p.name==old.name)
    cut=mullion50.strap(old,1)|mullion50.strap(old,-1)
    if not np.array_equal(old.idx[~cut],frame.idx) or cut.sum()!=142:raise ValueError('unexpected glazing cut')
    before=replace(old,name='OriginalStraps',idx=old.idx[cut],mat=old.mat[cut],n=old.n[cut])
    from gasket51 import fit
    a,b,c=fit(a,b,c)
    from sill52 import fit as return_to_cowling
    a,b,c=return_to_cowling(a,b,c)
    from fair53 import fit as stern_shoulder
    a,b,c=stern_shoulder(a,b,c)
    return a,b,c,before,old,frame

def stand_up():
    a,b,c,old,_,_=press_glass()
    stand(dict(base=raw_frames()+[old],hardware=c,tern=a+b))
if __name__=='__main__':stand_up()
