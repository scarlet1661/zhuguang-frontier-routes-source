"""Rebalance the two end bay returns without raising exposure or desaturating the reading alcove."""
from bounce1075 import shape
def tune(lamps,profile):
    shape(lamps,'cove75c')
    refs={tuple(x['centre']):x for x in lamps}
    # Light from the floor and pale wall liners is broad and cannot create a second specular image.
    # Keep direct throw on the centre door and fan the return toward the two opaque ends.
    for side,src,tc in [(-1,(367,-151,207),[1,.889,.794]),(1,(320,113,185),[.96,.939,.90])]:
        p=refs[src]
        p.update(centre=[308,159*side,168],direction=[1.,.58*side,-.15],
                 height=103,width=133,cd=1.08 if side<0 else 1.13,radius=226,
                 rgb=tc,occlude=1,bounce=0,surfaceResponse=0)
    lamps.append(dict(centre=[-88,-144,26],direction=[-.83,-.62,.56],
                      height=69,width=116,cd=.54,radius=185,rgb=[.849,.874,.927],
                      occlude=1,bounce=0,surfaceResponse=0))
    if profile=='cove82a': return
    cold=lamps[-1]
    cold.update(centre=[-157,-137,67],direction=[-.51,-.84,-.12],height=93,width=108,
                cd=1.09,radius=234)
    # The gathered curtain cuts the bay in two. Return light from the berth side of it.
    refs[(367,-151,207)].update(centre=[295,-237,166],direction=[.97,.18,-.23],cd=1.,radius=210,height=93,width=96)
    refs[(320,113,185)].update(centre=[296,174,178],height=113,width=133,cd=.98)
    refs[(228,149,6.5)].update(centre=[162,115,15],direction=[.74,.57,.39],height=54,width=91,
                              cd=.36,radius=185,occlude=1)
    if profile=='cove82b': return
    cold.update(centre=[-140,-106,79],height=102,width=122,cd=.72,radius=212)
    refs[(367,-151,207)].update(cd=.845,radius=208)
    refs[(320,113,185)].update(direction=[.8,.64,-.26],centre=[288,177,165],cd=1.05,radius=238)
    # Preserve the soft return local to both exposed feet, angle the indirect component 
    # under the warmer along the seat leg axes. No additional direct emitter.
    refs[(228,149,6.5)].update(centre=[221,153,6.5],direction=[0,.24,.94],width=73,height=85,cd=.088,radius=107,occlude=0)
    refs[(271,148,98)].update(centre=[239,143,80],direction=[.26,.88,-.86],cd=.88,width=91,height=47,
                              surfaceResponse=0,bounce=0,occlude=1)
    if profile=='cove82c':return
    if profile in ('cove82d','cove82e','cove82f','cove82g'):
        cold.update(centre=[-151,-129,62],cd=.929,width=112,height=105,radius=222)
        refs[(228,149,6.5)].update(centre=[219,155,8],cd=.107,radius=128)
        refs[(271,148,98)].update(direction=[.43,.83,-.72],cd=.954)
        if profile=='cove82d':return
        cold.update(rgb=[.996,.94,.885])
        refs[(320,113,185)].update(rgb=[1.,.869,.729])
        # Keep the boundary of the end return off the bevel through the book well.
        if profile in ('cove82e','cove82g'):
            refs[(367,-151,207)].update(centre=[351,-227,167],direction=[.94,.47,-.11],
                 cd=.445,height=126,width=115,radius=159)
            if profile=='cove82g':
                # Keep the broad end return on the bulkhead, add the weaker cloth-side bounce
                # in the sense of the book light. No extra shadow or specular image on fabric.
                lamps.append(dict(centre=[212,-158,148],direction=[.90,-.47,-.02],
                                  height=86,width=116,cd=.316,radius=257,rgb=[1.,.84,.65],
                                  occlude=0,bounce=0,surfaceResponse=0))
        else:
            refs[(367,-151,207)].update(centre=[217,-205,166],direction=[1.,-.09,-.12],
                 cd=1.01,height=114,width=132,radius=299)
        return
    raise ValueError(profile)

def shots(camera):
    import round1032
    round1032.plan('tour20D-M',[],camera,None)
    camera.JOINTS.update({
       'bolster':([236,-102,165],[410,-259,154],61),
       'splash':([230,85,162],[406,249,145],64),
       'toe':([-20,-82,151],[-174,-282,70],67),
       'fold':([141,72,134],[272,236,52],62),
    })
    return ['from-hold','galley','from-helm','dining','bolster','splash','toe','fold','pillow','seated','hab-fwd-look-aft','overhead']
