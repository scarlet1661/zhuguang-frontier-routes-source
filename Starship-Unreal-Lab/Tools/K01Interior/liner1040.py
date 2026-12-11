"""Door liner and shelf supports fitted to the 01335 inside skin and stationary jamb."""
zone='Cold leaf'
support='part_01335. Magnetic bulb on return ledge and folded pinch seam around the inner moulding'
form('compression seal',seal,-171.25,-199.278,98.635,33.50,104.21,2.64,
     [(a,b*.253) for a,b in [(.08,0),(0,-.12),(.03,-.24),(.25,-.35),(.08,-.46),(0,-.64),(.06,-.80),(.22,-.89),(.85,-.89),
      (1.02,-.81),(1.10,-.63),(.86,-.32),(1.11,-.13),(1.04,0)]])
rim('magnetic face',oxide,-171.25,-199.548,98.635,33.01,103.72,2.395,.555,.036)
support='part_01335. Vacuum-formed fields, stiffening the spans between bins'
for h,ht in [(55.88,10.13),(89.53,16.00),(131.25,30.78)]:
    form('liner pressing',shell,-171.15,-200.327,h,25.36,ht,2.14,
          [(.13,0),(0,-.04),(.06,-.125),(.23,-.223),(.58,-.30),(.72,-.296),
           (.88,-.244),(1.12,-.139),(1.40,-.096),(1.56,-.086)],solid=True)
    if ht>24:
        for k in [-1,1]:
            panel('embossed rib',shell,-171.15+6.7*k,-200.602,h,1.04,ht-8.4,.515,.18)
for h in [63.,101.6]:
    support='part_01335. Folded restraint cap on existing door bin with pressed side stiffeners'
    box('rolled edge',satin,-182.417,-159.53,-211.82,-210.98,h+2.85,h+3.08,.102)
    box('edge insert',oxide,-182.22,-159.72,-211.913,-211.827,h+2.91,h+3.03,.032)
    for x,s in [(-183.367,-1),(-158.583,1)]:
        # A horizontal rounded swage, seat for a removable retainer at the front.
        for j in range(2):
            z=h+1.49+j*1.52
            p=[(x+s*t,y,z) for t,y in [(.035,-210.82),(.114,-210.65),(.152,-210.45),(.159,-209.81),(.159,-202.31),(.151,-201.84),(.111,-201.58),(.034,-201.38)]]
            pipe('bin side press',oxide if j==0 else shell,p,[.031,.103,.135,.135,.135,.117,.067,.026],14)
        pin('rail keeper',satin,(x,-209.54,h+4.82),(x+s*.17,-209.54,h+4.82),.44,32)
        pin('keeper socket',ink,(x+s*.178,-209.54,h+4.82),(x+s*.209,-209.54,h+4.82),.186,6)
zone='Cold liner'
support='part_00199. Integral adjustment rails and sockets on both insulated sides'
for x,s in [(-189.052,1),(-153.448,-1)]:
    for h in [75,91,107,123,131]:
        def layer(label,finish,start,end,y0,y1,lo,hi,r):
            a,b=sorted([x+start*s,x+end*s])
            box(label,finish,a,b,y0,y1,h+lo,h+hi,r)
        layer('shelf runner',shell,0,.52,-260.74,-219.42,-.52,.52,.215)
        layer('slot liner',oxide,.527,.598,-259.54,-220.56,-.165,.165,.032)
        for y in [-223.22,-256.41]:
            pin('locator socket',ink,(x+s*.605,y,h),(x+s*.645,y,h),.245,16)

