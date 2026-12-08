"""Independent continuous angular clearance checks for the original box boom."""
import json
import math
from functools import lru_cache
from pathlib import Path

import numpy as np
from yard_heel_witness import check
from yard_stack_detail import current, digest, read, unpack


def main():
    s=read(current/'scope.json')
    lod=s['lods']['2']
    mesh=Path(lod['file'])
    assert digest(mesh)==lod['sha256']
    faces=unpack(mesh)['tris'][lod['faces']][:,:,[1,0,2]]/100+np.array(s['row']['locationUeCm'])/100
    pivot=np.array([-32.,-71.])
    rest=math.degrees(math.atan2(-40,42))
    lo,hi=np.array([[-32.5,-131.6,36.25],[-31.5,-70.4,37.45]])

    @lru_cache(None)
    def at(angle,eps=.0001):
        a=math.radians(angle-rest)
        c,s=math.cos(a),math.sin(a)
        tri=faces.copy()
        tri[:,:,:2]=(faces[:,:,:2]-pivot)@[[c,s],[-s,c]]+pivot
        return check(tri,pivot,lo,hi,eps)

    def certify(start,end,minimum):
        pending=[(start,end)]
        attained=[]
        while pending:
            a,b=pending.pop()
            mid=(a+b)/2
            row=at(mid)
            lower=row['lowerM']-8*math.radians(b-a)/2
            if lower>=minimum:
                attained.append(lower)
            elif row['upperM']<minimum or b-a<.00005:
                return dict(certified=False,midpoint=mid,witness=row)
            else:
                pending.extend([(a,mid),(mid,b)])
        return dict(certified=True,partitions=len(attained),lowerM=min(attained))

    def edge(a,b,threshold):
        def side(t):
            for eps in (.0001,.00001,.000001):
                r=at(t,eps)
                if r['upperM']<=threshold:return False
                if r['lowerM']>threshold:return True
            return None
        first,last=side(a),side(b)
        assert first is not None and last is not None and first!=last
        while b-a>.01:
            mid=(a+b)/2
            state=side(mid)
            if state is None:break
            if state==first:a=mid
            else:b=mid
        return [round(a,6),round(b,6)]

    def landing(rect):
        lo,hi=np.array(rect)-pivot
        # Monotone x and y coordinates for both landing rectangles in quadrant III.
        ends=[(math.degrees(-math.acos(x/58))) for x in (lo[0],hi[0])]
        yends=sorted(-180-math.degrees(math.asin(y/58)) if y>=-58 else -90 for y in (lo[1],hi[1]))
        # Beyond the circle bottom the rectangle imposes no extra restriction.
        return [max(ends[0],yends[0]),min(ends[1],yends[1])]

    zones={}
    for name,x in [('W1',-64.5),('E1',-48.5)]:
        rect=np.array([[x,-130.6],[x+13,-119.4]])
        zones[name]={}
        for key,inset in [('centre',0),('full',1)]:
            zones[name][key]=landing(rect+[[inset,inset],[-inset,-inset]])
    brackets={key:edge(*interval,d) for key,interval,d in [
        ('west5cm',(-100,-98),.05),('westContact',(-98,-97),0),
        ('eastContact',(-78,-76),0),('east5cm',(-77,-75),.05)]}
    runs={'W1slew':(-150,-115.7,.5942),'W1centre':(*zones['W1']['centre'],.05),
          'E1centreConservative':(zones['E1']['centre'][0],-99.364,.05),
          'parkedPositive1':(rest,180,1.2815),'parkedPositive2':(-180,-150,1.2815)}
    continuous={key:certify(*args) for key,args in runs.items()}
    result=dict(sourceSHA=digest(mesh),zones=zones,crossingBracketsDeg=brackets,
        continuousHeelChecks=continuous,parked=at(rest),shortArcExample=at(-90),
        angleChecks={str(t):at(t) for t in (-150,-115.7,-98.25,-98.215,-98,-76.191,-75.97)},
        method='True triangles clipped conservatively to r=3..8 m. Rotational distance Lipschitz bound 8 m * half-angle (radians). Brackets enclose a crossing; continuous listed usable spans proved separately.')
    print(json.dumps(result,indent=2),flush=True)
    (current/'erratum-slew.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    main()
