"""MAIN258 CPU reference for P1 data binding; not an installed Unreal renderer.

Angles refer to the physical sphere, never a camera-sized replacement globe.
These are representation weights, not orbital motion or final photometry.
"""
import math

def smooth(a,b,x):
    t=max(0.,min(1.,(x-a)/(b-a)))
    return t*t*(3.-2.*t)

def body_view(radius_metres,distance_metres,horizontal_fov_degrees,width_pixels):
    values=(radius_metres,distance_metres,horizontal_fov_degrees,width_pixels)
    if not all(isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) for v in values):
        return {'valid':False,'reason':'nonfinite_or_invalid_input'}
    if radius_metres<=0 or distance_metres<=radius_metres or not 1<horizontal_fov_degrees<179 or width_pixels<=0:
        return {'valid':False,'reason':'inside_body_or_invalid_projection'}
    angular=2.*math.asin(radius_metres/distance_metres)
    degrees=math.degrees(angular)
    pixels=width_pixels*math.tan(angular*.5)/math.tan(math.radians(horizontal_fov_degrees*.5))
    point=1.-smooth(.08,.12,degrees)
    resolved=smooth(1.6,2.4,degrees)
    return {'valid':True,'angularDiameterDegrees':degrees,'unclippedOnAxisDiameterPixels':pixels,
            'weights':{'subpixel':point,'phaseDisc':1.-point-resolved,'resolvedBody':resolved},
            'radiusScale':1.,'normalisedDepthMustMatchAcrossTiers':True}

def solar_direction(star,observer,frame):
    def dot(a,b):return sum(x*y for x,y in zip(a,b))
    vectors=[star,observer,frame.get('back'),frame.get('right'),frame.get('up')]
    if any(not isinstance(v,(tuple,list)) or len(v)!=3 or not all(isinstance(x,(int,float)) and math.isfinite(x) for x in v) for v in vectors):
        raise ValueError('nonfinite solar input')
    axes=[frame['back'],frame['right'],frame['up']]
    if any(abs(dot(a,b)-(1. if i==j else 0.))>1e-8 for i,a in enumerate(axes) for j,b in enumerate(axes)):
        raise ValueError('invalid local frame')
    delta=[a-b for a,b in zip(star,observer)];length=math.sqrt(dot(delta,delta))
    if length<=0:raise ValueError('observer at star centre')
    direction=[v/length for v in delta]
    local=[-dot(direction,frame['back']),dot(direction,frame['right']),dot(direction,frame['up'])]
    return {'toSunSystem':direction,'toSunLocalUE':local,'lightForwardLocalUE':[-v for v in local]}
