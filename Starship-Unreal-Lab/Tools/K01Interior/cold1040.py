"""Cold locker components in ship cm. Called with the habitat modelling namespace."""
# The obsolete short tube pierces the front of the new light valance.
stub=refs['part_01409']
assert len(stub[1])==48 and np.allclose(stub[0].min(0),[-66.8,-215,158.214],atol=.002)
assert np.allclose(stub[0].max(0),[-63.2,-195.777,162.8],atol=.002)
retire.append('part_01409')
old['retire']=retire
assert 'part_00199' in refs and 'part_01335' in refs
frame=None
zone='Cold liner'
support='part_00199. Folded grip trim snaps over the two existing shelf noses, Z83.83 / Z115.83'
for h in [83.83,115.83]:
    # Satin rolled edge with two returned lips, dark resilient insert and stops.
    panel('shelf pressed edge',satin,-171.25,-216.611,h,30.26,1.32,.38,.21)
    panel('grip insert',ink,-171.25,-216.395,h,26.23,.67,.28,.098)
    for x in [-185.26,-157.24]:
        face('stop button',oxide,x,-216.397,h,.4,.16)
        face('socket recess',ink,x,-216.228,h,.176,.034,6)
    for x in [-185.44,-157.06]:
        box('spring return',satin,x-.52,x+.52,-217.46,-216.605,h+.92,h+1.08,.064)
        box('spring nose',satin,x-.52,x+.52,-216.599,-216.429,h+.664,h+1.08,.091)
# Return vent flange on the back of the fridge. The existing slots remain unobstructed.
support='part_00199 forced-air case at rear. Channel returns around existing louvres'
rim('evaporator bezel',satin,-171.05,-263.929,140.55,20.99,10.69,1.42,.59,.49)
rim('insulating reveal',ink,-171.05,-263.929,140.55,19.79,9.49, .93,.36,.28)
for x in [-177.51,-164.59]:
    face('flange screw',oxide,x,-263.433,145.591,.252,.131,24)
    face('hex socket',ink,x,-263.295,145.591,.125,.015,6)
# Fixed to the moving inner skin of part_01335. Use the existing hardware pivot.
zone='Cold leaf'
support='part_01335. Padded channel keeps the contents in each cantilevered door bin'
for h in (63.,101.6):
    for x in (-180.837,-161.13):
        panel('rail flange',oxide,x,-200.62,h+8.04,1.64,4.25,.65,.29)
        face('rail shoulder',satin,x,-201.43,h+8.04,.65,.799)
        for z in [h+6.57,h+9.51]:
            face('screw crown',satin,x,-200.766,z,.288,.139,24)
            face('screw well',ink,x,-200.79,z,.13,.02,6)
    # Bend both sockets back to the liner on a 1.4 cm mandrel.
    rail=[(-180.837,-201.44,h+8.04),(-180.837,-208.55,h+8.04)]
    for i in range(1,13):
        a=pi/2*i/12
        rail.append((-179.437-1.4*cs(a),-208.55-1.4*sn(a),h+8.04))
    for i in range(13):
        a=pi/2*i/12
        rail.append((-162.53+1.4*sn(a),-208.55-1.4*cs(a),h+8.04))
    rail.append((-161.13,-201.44,h+8.04))
    pipe('bottle check rail',satin,rail,.291,18)
    if h<90:continue  # original bottle bears on the lower bin floor
    box('bin resilient floor',ink,-182.39,-159.56,-210.87,-200.52,h+.857,h+1.024,.063)
    for i in range(7):
        x=-181.2+i*3.4
        box('raised drainage bead',ink,x-.085,x+.085,-210.06,-201.59,h+1.03,h+1.152,.055)

