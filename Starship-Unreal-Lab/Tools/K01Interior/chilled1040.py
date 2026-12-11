# The insulated bottle is in a shared stock cabin mesh. Fit the sleeve to the
# measured cylindrical body, preserving the original shoulder and stopper.
zone='Cold liner'
support='part_00199 bottle shoulder R3.87, 117.11..127.35, textured grip below neck'
bx,by=-165.60,-227.10
def sleeve(label,material,lo,hi,r,thick):
    loop(label,material,bx,by,[(lo,r),(lo,r+thick*.62),(lo+.033,r+thick),
                             (hi-.033,r+thick),(hi,r+thick*.62),(hi,r)],80)
sleeve('reusable bottle sleeve',oxide,118.80,124.46,3.885,.073)
sleeve('lower sleeve welt',satin,118.51,118.786,3.885,.093)
sleeve('top sleeve welt',satin,124.474,124.745,3.885,.093)
sleeve('painted return band',amber,123.57,123.904,3.965,.035)
sleeve('lid captive band',oxide,129.83,130.415,2.337,.20)
sleeve('tamper ring',amber,130.421,130.511,2.406,.132)
for i in range(36):
    xo,yo=bx+2.598*cs(i*pi/18),by+2.598*sn(i*pi/18)
    pin('cap knurl',oxide,(xo,yo,130.76),(xo,yo,131.80),.046,8)
# Injection-moulded index ticks on the sleeve follow the local tangent.
for idx in range(7):
    a=1.21
    length=.335 if idx%3 else .76
    r=3.989
    h=119.35+idx*.586
    ds=[a+j*length/(r*5) for j in range(6)]
    pipe('fill graduation',shell,[(bx+r*cs(t),by+r*sn(t),h) for t in ds],.029,8)
support='part_00199 cold box body, front below the rolled top lip'
panel('chilled box latch',oxide,-175.25,-221.884,88.22,5.2,1.18,.31,.416)
panel('latch rubber',ink,-175.25,-221.451,88.22,3.89,.65,.24,.12)
for x in [-176.39,-175.82,-175.25,-174.68,-174.11]:
    box('latch rib',oxide,x-.071,x+.071,-221.323,-221.199,88.024,88.413,.052)

