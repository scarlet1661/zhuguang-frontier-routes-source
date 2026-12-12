"""Local, mount-scoped light transport approximations. Preserve the same camera and exposure."""
def shape(lamps,profile):
    assert profile in ('cove75','cove75b','cove75c','cove75d')
    refs={tuple(x['centre']):x for x in lamps}
    door=refs[(0,305,181)]
    desk=refs[(232,195,68)]
    # The stock lamp grazes the jamb; the pressure liner and the junction are beyond its cone.
    # A return from a broad patch on the pale door, not another point emitter on the ceiling.
    door.update(centre=[0,299,175],direction=[0,-.07,1],radius=240,width=175,height=50,
                rgb=[.9,.925,.9],cd=1.18 if profile=='cove75' else 1.48,
                surfaceResponse=0,bounce=0,occlude=1)
    # Existing floor contribution is moved beneath the actual seat footprint and aimed back
    # into the fork. Prevent the little light from drawing a second specular stripe.
    desk.update(centre=[228,149,6.5],direction=[0,.25,.96],width=61,height=86,
                cd=.045 if profile=='cove75' else .085,radius=99,rgb=[.836,.875,.887],
                surfaceResponse=0,bounce=0,occlude=0)
    if profile=='cove75d':
        # Estimate the return on the liner, without duplicating the shine of the steel under-table bracket.
        desk.update(centre=[227,183,64],direction=[0,.94,-.33],cd=.29,radius=158,
                    rgb=[.93,.89,.83],width=99,height=32,occlude=1)
    if profile in ('cove75c','cove75d'):
        # C: contain distant shadow passes to the part of the cabin that can see the origin.
        wall=refs[(18,-202,173)]
        ground=refs[(100,-140,7)]
        wall.update(radius=204,cd=1.14)
        ground.update(radius=333,cd=1.23)
        # 3.4 cm foot light, reflected spill on the floor only; the step remains fully visible.
        refs[(211,-188,15)].update(occlude=0,surfaceResponse=0)
    # indirect light cannot be a free-floating sharp reflection
    for light in (door,desk):
        assert not light['surfaceResponse'] and not light['bounce']

def shots(step,camera,out):
    import round1032
    for key in ('entry72-M','chair70-M','lock70rear-M','tour20D75-M'):
        round1032.plan(key,[],camera,out)
    return ['entry-context','alcove-up','standing-port','pocket-port','pocket-starboard',
            'approach','aft-throat','forward-throat','from-helm','from-hold','pillow','galley','dining','seated','overhead']