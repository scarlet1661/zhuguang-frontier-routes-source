"""H25. Only touch the surfaces exposed to a specific operation. All coordinates in cm."""
import numpy as np

def bell(x):return np.exp(-x*x)
def contact(key,x,y,grain,large,fine,refined):
    if key=='Walk1045':
        X=x*456-105
        Y=76-y*152
        # Registered to the old anti-slip texture, including the stagger of the coins.
        u=(X*12/38+.25*np.cos(np.pi*np.floor(Y*14/38)))%1-.5
        v=Y*14/38%1-.5
        r=np.hypot(u*1.08,v)
        rib=np.clip((.39-r)*15,0,1)
        crown=rib*(1-.67*bell(r/.14))
        # Staggered footfalls along the aisle, turning to the worktop and fold-down seat.
        turn=bell((X+57)/34)*bell((Y+47)/29)+bell((X-224)/33)*bell((Y-46)/28)
        lane=(bell((Y-11-4*np.sin(X*.037))/13)+.78*bell((Y+14-6*np.sin(X*.018))/13))
        travel=np.clip(lane*(.79+.10*large+.058*grain)+.66*turn,0,1)
        polish=travel*crown
        d=(.93*rib-.36*np.exp(-45*r*r))*(1-.19*travel)+.046*grain+.019*fine
        rough=191-18*rib+8*grain+5*large-45*polish
        col=[64,74,78]+(4*large+10*rib+3*fine+4*grain-7*polish)[...,None]
        if refined:
            # The flat of each raised coin is burnished before the recess can wear.
            rough-=32*polish
            col+=(polish*14)[...,None]
            d*=1-.16*polish
        return col,rough,d
    # Four separate handrail strips plus the three recessed rocker faces.
    strip=np.floor(x/.1875)
    arc=(x/.1875-strip-.055)/.89
    Z=32*y+89
    press=bell((Z-105.9+.51*strip)/6.1)*(.72+.26*np.cos(2*np.pi*arc+.87*strip))
    knurl=np.cos(2*np.pi*36*arc)*np.cos(2*np.pi*y*87)
    polish=np.clip(press*(1+.14*large+.16*grain),0,1)
    d=(.084*knurl+.066*grain+.05*fine)*(1-.52*polish)
    rough=181+12*large+8*grain-14*knurl-57*polish
    col=[58,65,67]+(2.1*large+4*grain+5*fine+2*knurl-6*polish)[...,None]
    if refined:
        band=bell((Z-105.6+.54*strip)/5.7)*np.clip(1+.13*grain+.17*large,0,1)
        rough-=64*band
        d*=1-.45*band
        col+=(11*band)[...,None]
    X=(x-.77)*60+211
    Z=(y-.1)*8+102
    tip=0
    for i,(cx,cz,k) in enumerate([(213.74,103.78,.96),(217.56,103.58,.62),(221.15,103.74,.33)]):
        s=X-cx+.21*(Z-cz)
        t=Z-cz
        radius=np.hypot(s*.87,t*1.25)
        ridges=np.sin(122*radius+1.9*np.sin(3*s)+.45*grain)
        tip+=k*bell(radius/.72)*np.clip(.78+.19*ridges+.14*large,0,1)
    rock=x>.75
    col[rock]=[46,49,49]+(3*grain+2*large+3*fine+7*tip)[rock,None]
    rough[rock]=(159+9*grain+6*large-70*tip)[rock]
    d[rock]=(.085*grain+.03*fine)[rock]
    return col,rough,d

def scuff(k,x,y,col,r,m,d,grain,large,refined):
    if k=='Basin1032':
        X=x*178-154
        Y=y*140+181
        # The mounting gasket is 4.80 cm in radius. A broken hard water trace outside it.
        radius=np.hypot(X+22,Y-290)
        lime=bell((radius-5.23-.08*grain-.10*large)/.19)*np.clip(.55+.45*grain+.16*large,0,1)
        # Drying droplets local to the tap and the far side of the drain, never across the galley.
        rng=np.random.default_rng(1045)
        for i in range(10 if refined else 58):
            cx,cy=((-22,290) if i<33 else (-32.6,262))
            sx,sy=rng.normal([cx,cy],[7.3,4.5])
            rad=rng.uniform(.086,.34)
            if refined:
                # Fine, partly dissolved deposits migrate toward the bowl, not the backsplash.
                sx,sy,rad=[(-25,284.6,.23),(-24.1,284.2,.095),(-23.4,282.6,.32),
                           (-29,287,.14),(-16.7,287.7,.16),(-16,287,.31),(-19.2,282,.12),
                           (-21,284.5,.18),(-27.5,286,.23),(-25.6,283.9,.14)][i]
            if i<33 and (sx+22)**2+(sy-290)**2<25:continue
            ix,iy=int((sx+154)/178*x.shape[1]),int((321-sy)/140*x.shape[0])
            roi=np.s_[max(0,iy-12):iy+13,max(0,ix-10):ix+11]
            spot=np.hypot(X[roi]-sx,(Y[roi]-sy)*.93)
            if refined:
                lime[roi]+=(.36*bell(spot/rad)+.16*bell((spot-rad)/.092))*(.85+.14*grain[roi])
            else:lime[roi]+=bell((spot-rad)/.078)*(.42+.17*grain[roi])
        lime=np.clip(lime,0,1)
        # Interrupted wiping arcs and very short tray scuffs. Scratches change the lobe more than the colour.
        arc=np.hypot(X+59,Y-172)
        wipe=bell((arc-62)/21)*bell((X+64)/43)
        stroke=wipe*(.36+.64*np.cos(.64*arc+.29*large)**8)
        nick=0
        for cx,cy,dx,dy in [(-72,216,4.5,.08),(-63,222,3.7,-.21),(-68,222,1.77,-.36),(-43,246,3.1,-.04),(-43,247,2.4,.03),(-32,258,2.9,.38)]:
            nick+=bell((X-cx)/dx)*bell((Y-cy-(X-cx)*dy+.012*grain)/.071)
        col+=(18*lime-2*stroke+9*nick)[...,None]
        r+=56*lime-19*stroke+31*nick
        m-=85*lime
        d+=.14*lime-.13*nick
    elif k=='Coat1035':
        X=x*170-150
        Z=y*202+14
        for cx,cz,side in [(-72.5,183,1),(-57.5,183,-1),(3.3,63,1)]:
            # Four soft, unequal rubs on the finger side, no dirt baked into shadows.
            palm=bell((X-cx+side*2.4+.17*(Z-cz))/2.8)*bell((Z-cz)/6.8)
            burnish=palm*(.67+.24*np.sin((Z-cz)*3.26+.52*large)+.085*grain)
            if refined:
                sweep=bell((X-cx+.12*(Z-cz)-side*.98)/2.03)*bell((Z-cz)/7.9)
                col-=(7.5*sweep+2*burnish)[...,None]
                r-=35*sweep
            r-=39*burnish
            d*=1-.31*burnish
            col-=(4*burnish)[...,None]
        for cx,cz,a,b in [(-66.29,170.5,.15,.31),(-66.34,170.05,.085,.10),(-63.6,199,.109,.26),(5.5,39.3,.14,.25),(5.53,39.75,.078,.11)]:
            chip=np.clip((1-np.hypot((X-cx)/a,(Z-cz)/b)+.15*grain)*3,0,1)
            if refined:chip*=.48
            col-=chip[...,None]*[53,57,55]
            m+=117*chip
            r-=37*chip
            d-=.21*chip

