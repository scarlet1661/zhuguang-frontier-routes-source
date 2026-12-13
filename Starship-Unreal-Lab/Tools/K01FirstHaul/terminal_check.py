"""Side quay. Check the actual solids emitted for the two carriage positions
and the continuous, straight run, not just an instantaneous camera sample.
"""
import io,sys
import numpy as np
from orbit_verify import compile_dump,DUMP,read,cut,extent,measure,digest,HERE,OUT,store,ROOT
TUG=ROOT.parent/'candidate-firsthaul-lighter-08/lighter.inl'
SHA='8e11806c88519b0fd399e4fd7d241ad9f7b6f88eb146e736d7602ba8f336b4c8'

def payload():
    assert digest(TUG)==SHA
    return TUG.read_text('utf-8-sig')

def sections():
    s=(HERE/'orbital_pier.inl').read_text('utf8')
    s=s[:s.index('// This room is a protected volume')]+'};\n'
    batch=(HERE/'spur.inl').read_text('utf8')
    if len(sys.argv)>1 and int(sys.argv[1][8:])>=78:
        import tower_build
        batch=tower_build.extension(batch)
    cpp='\n'.join([s,batch,payload(),DUMP])
    out=compile_dump(cpp+"""
int main(){
    if(fopen_s(&outFile,"scan.bin","wb")!=0)return 1;
    {Metal M;ShipmentArm k(M);k.keel();emit(M);}
    {Metal M;ShipmentArm k(M);k.carryingWay();emit(M);}
    {Metal M;ShipmentArm k(M);k.bayhead(68.,-1);emit(M);}
    {Metal M;ShipmentArm k(M);k.bayhead(222.,1);emit(M);}
    {Metal M;ShipmentArm k(M);k.apron();emit(M);}
    {Metal M;portLighter(M,true,true);emit(M);}
    {Metal M;portLighter(M,false,true);emit(M);}
    return fclose(outFile);
}""")
    raw=io.BytesIO(out)
    data={k:read(raw) for k in ('keel','rail','inlet','cap','apron','loaded','empty')}
    assert not raw.read()
    return data

def check():
    data=sections()
    print({k:(len(t),extent(t)) for k,t in data.items()})
    tram=data.pop('loaded')
    empty=data.pop('empty')
    report={'file':digest(HERE/'spur.inl'),'signal':digest(HERE/'signal_gantry.inl'),'tug':digest(TUG),'tugBounds':extent(tram),'components':{}}
    assert len(tram)>=7000 and len(empty)>5200 and extent(empty)==extent(tram)
    # y = -92. z = 7. Bottom of feet is at 1.25, top at 12.60. Support
    # flange z=10.840..11.00, web is 76 cm thick. Split across the throat.
    for k,t in data.items():
        r=measure(t)
        assert not r['degenerate']
        r['hull']=int(cut(t,[-55.,-31.,-43.],[282.,31.,60.]).sum())
        assert not r['hull'],(k,r)
        for key,lo,hi in (
                ('car',[51.54,-99.2,1.24999],[237.34,-84.8,10.635]),
                ('right',[51.54,-90.80,10.63999],[237.34,-84.8,12.61]),
                ('left',[51.54,-99.2,10.63999],[237.34,-93.20,12.61])):
            faces=t[cut(t,lo,hi)]
            r[key]=[len(faces),extent(faces)]
            if len(faces):print(k,key,r[key])
        report['components'][k]=r
    # Extract actual flange planes; also test the leg clearance across the
    # two landings, not just the centreline height of the crossbar.
    rail=data['rail'];v=rail.reshape(-1,3)
    bottom=float(v[:,2].min());wheelline=11.
    assert abs(bottom-10.84)<1.e-6
    assert abs(v[:,2]-wheelline).min()<1.e-6
    shoe=tram+np.array([0.,-92.,7.])
    hardware=shoe[cut(shoe,[-16.5,-93.16,10.3],[16.5,-90.84,wheelline-.0001])]
    report['cabHeadroomM']=round(bottom-float(hardware[:,:,2].max()),4)
    assert report['cabHeadroomM']>=.045
    for w in (-6.95,-5.05,5.05,6.95):
        for side in (-.95,.95):
            v=shoe.reshape(-1,3);v=v[(abs(v[:,0]-w)<.12)&(abs(v[:,1]+92.-side)<.44)]
            assert len(v) and abs(v[:,2]-wheelline).min()<.017,(w,side,v.shape,float(abs(v[:,2]-wheelline).min()))
    print("cab clearance",report['cabHeadroomM'])
    for k,lo,hi in (
            ('web',[-16.5,-92.38,10.993],[16.5,-91.62,12.8]),
            ('tread',[-16.5,-93.16,bottom+.000001],[16.5,-90.84,10.99998])):
        faces=shoe[cut(shoe,lo,hi)]
        report[k]=[len(faces),extent(faces)]
        print(k,report[k])
    report['passed']=all(not r[k][0] for r in report['components'].values() for k in ('car','right','left')) and all(not report[k][0] for k in ('web','tread'))
    if len(sys.argv)>1:store(OUT/('arm-'+sys.argv[1]+'.json'),report)
    assert report['passed']
    return report

if __name__=='__main__':check()
