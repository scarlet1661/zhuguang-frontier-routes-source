"""Independent continuous ground-flap bound and load/chassis allowances, in cm."""
import math
import numpy as np
from west_loading654 import L, out, pkg, binding, read, ref, write

def main():
    scene=read(binding)['scene']
    geom=read(out/'geometry.json')
    vertices=np.array(geom['flapLocalCm'])
    joint=next(j for j in scene['jointMechanisms'] if j['id']=='lift_ramp_ground')['parts'][0]
    pivot=np.array(joint['pivot'])
    parent=scene['parents'][joint['id']]
    platform=next(m for m in scene['mechanisms'] if m['id']=='cargo_lift')['partTransforms'][parent]
    deployed=np.array(platform['t1'])
    assert np.allclose(deployed[:3,:3],np.eye(3))
    for k in joint['keys']:
        t=k['t']*math.pi/2;c,s=math.cos(t),math.sin(t)
        r=np.array([[1,0,0],[0,c,-s],[0,s,c]])
        matrix=np.array(k['matrix'])
        assert np.allclose(matrix[:3,:3],r) and np.allclose(matrix[:3,3],pivot-r@pivot,atol=.0001)
    chassis_edge=-840+74
    def edge(angle,dy,dz):
        return pivot[1]+deployed[1,3]+dy*math.cos(angle)-dz*math.sin(angle)
    samples=[]
    for _,dy,dz in vertices-pivot:
        minimum=math.atan2(dz,-dy)
        for angle in (0,math.pi/2,minimum):
            if 0<=angle<=math.pi/2:samples.append((edge(angle,dy,dz)-chassis_edge,math.degrees(angle)))
    minimum,angle=min(samples)
    # Runtime contact box from Visual(): 55 x 60 cm half extents, slightly larger than the pallet art.
    cargo=L/'SourceData/runtime-cargo-bindings.json'
    info=read(cargo)
    rows={n['sourceId']:n for n in info['nodes']}
    # Conservatively enclose rotating wheel detail in a sphere about its hub.
    # Preserves validity at every roll angle and direction change on a level floor.
    wheel_half_width=74.
    for name in info['motion']['rover']['wheels']:
        node=rows[name]
        center=np.asarray(node['matrix']).reshape(4,4)[:3,3][[2,0,1]]*100
        for m in info['models']:
            if not m['sourcePath'].startswith(node['path']+'/'):continue
            extent=np.maximum(np.abs(m['boundsMin']-center),np.abs(m['boundsMax']-center))
            wheel_half_width=max(wheel_half_width,abs(center[1])+np.linalg.norm(extent))
    aisle=150-wheel_half_width-60
    write(out/'clearance.json',dict(units='centimetres',sources=[ref(binding),ref(cargo),ref(pkg/'data/loading-plan.json')],
        continuousFlapToChassisCm=minimum,angleFromFoldedDegrees=angle,
        fullyOpenFlapToChassisCm=min(edge(math.pi/2,dy,dz)-chassis_edge for _,dy,dz in vertices-pivot),
        wheelSweptConservativeHalfWidthCm=wheel_half_width,flapToWheelEnvelopeLowerBoundCm=minimum-(wheel_half_width-74),
        aisleToPalletVisualCm=150-74-59,aisleToPalletCollisionCm=150-74-60,
        aisleWithTurningWheelEnvelopeAndPalletCollisionLowerBoundCm=aisle,
        k01NoseToChassisCm=geom['noseClearM']*100,k01ChassisToWallCm=(-112.05-(-113.025+.6225))*100,
        appliesTo='level floor, nominal poses; static cargo contact box, wheels and powered chassis; no station-side pallet carrier, human crossing or full physical station trial'))
    assert minimum>0 and aisle>0
    from PIL import Image,ImageDraw,ImageFont
    image=Image.new('RGB',(968,470),'#17212a')
    draw=ImageDraw.Draw(image)
    def font(size):return ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',size)
    draw.text((34,20),'雪鸮着地翻板  /  展开时的最小平面间距',font=font(28),fill='#edf1f3')
    draw.text((36,67),'按已装翻板顶点和机构轴复算  ·  固定待命车身  ·  单位 cm',font=font(16),fill='#b9c6ce')
    def coord(deg,cm):return (88+deg*8.9,378-(cm-15)*5.1)
    for value in (20,30,40,50,60):
        x,y=coord(0,value);draw.line((x,y,905,y),fill='#35434e')
        draw.text((50,y-12),str(value),font=font(16),fill='#cfdae2')
    profile=[]
    for deg in np.linspace(0,90,361):
        clearance=min(edge(math.radians(deg),dy,dz)-chassis_edge for _,dy,dz in vertices-pivot)
        profile.append(coord(deg,clearance))
    draw.line(profile,fill='#78d1cc',width=4)
    for deg in (0,30,60,90):
        x,y=coord(deg,15);draw.text((x-10,y+10),f'{deg}°',font=font(16),fill='#cbd8df')
    x,y=coord(angle,minimum);draw.ellipse((x-5,y-5,x+5,y+5),fill='#efb974')
    draw.text((x-128,y-44),f'{angle:.1f}°  /  {minimum:.2f} cm',font=font(19),fill='#efb974')
    draw.text((36,430),'完全放平为 18.00 cm。曲线按车身计算，车轮转向另计。',font=font(17),fill='#d9e3e9')
    image.save(out/'flap-clearance.png')

if __name__=='__main__':main()
