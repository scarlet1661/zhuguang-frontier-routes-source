"""Cast the pressure terminal into both stations. Identical input to light bake,
clearance test, grey preview and Shipping. Never replace the old acceptance job."""
from pathlib import Path
def revise(key,src):
    def cut(b,e,replacement=''):
        nonlocal src
        a=src.index(b)
        src=src[:a]+replacement+src[src.index(e,a):]
    def change(b,e):
        nonlocal src
        if src.count(b)!=1:raise ValueError((key,b))
        src=src.replace(b,e)
    if key=='freight':
        change('        cabBridge(x,side,top);','        innerGuide(x,side,top);cabBridge(x,side,top);')
        change('    void cabBridge(double x,', (Path(__file__).with_name('winchhouse.inl')).read_text('utf8')+'\n    void cabBridge(double x,')
    if key=='keel':
        cut('    void headstock(bool relay){','    // Partitioned view deck',
            Path(__file__).with_suffix('.inl').read_text('utf8')+'\n')
        # Occupied double-glazed gallery at human scale, lights only over desks.
        cut('        double width=V3::Distance(start,end),pitch=', '        panel(Seal,mid+out*',
            '        double width=V3::Distance(start,end);\n        count=FMath::Max(count,int(width/2.12));\n        double pitch=width/count;\n')
        change('pitch*.89,height*.71,1.4,.35,.043','pitch*.86,FMath::Min(height*.61,1.83),1.4,.15,.043')
        change('if(seed<11){','if(seed<8){')
        change('(.134*height)','FMath::Min(.11*height,.54)')
        change('pitch*.79,height*.22,.83,.24,.013','pitch*.71,.39,.83,.073,.013')
        change("pitch*.64,height*.094,.51","pitch*.64,.23,.51")
    if key=='morningstar':
        cut('            loft(X,Y,{{at(-3.,33.,-9.)','            loft(X,Y,{{cap-.7*X')
        cut('        // The doorway has the same pitch','    }\n    void build()')
        change('(j+e+i)%5==0?Glass:e==0?Lamp:Frost','(j+e+i)%5<3?Glass:e==0?Lamp:Frost')
        change('radialIn,V,out,6.3,1.4,1.,.24','radialIn,V,out,3.7,.73,1.,.1')
        change('%11<4?Glass:i==2?Lamp:Frost,69.1,d,2.65','%11<7?Glass:i==2?Lamp:Frost,69.1,d,.98')
        change('mat<6?Frost:mat<9?Lamp:Glass,399.5,3.+deck*4.,2.,to,from','mat<2?Frost:mat<5?Lamp:Glass,399.5,3.+deck*4.,1.06,to-.0015,from+.0015')
        change('488.7,30.,3.,c+.006,c+.043','488.7,30.,.87,c+.016,c+.033')
        change('c%4==0?Lamp:Glass,424.,155.8,2.','c%4==0?Lamp:Glass,424.,155.8,1.')
    if key=='meridian':
        cut('        // A lift well takes the upper bridge','        headstock(true);')
        cut('            loft(X,Z,{{c(-7.,24.,43.)','            // The aft arch','            abutments(t);\n')
        cut('        // The receiving arm actually','        headstock(true);',
            '        bay(V3(-95.,74.,9.),(X+.062*Y).GetSafeNormal(),Z,1.01,3,false);\n')
        change('seed<18?Glass:seed<26?Lamp:seed<38?Frost:Seal','seed<22?Glass:seed<30?Lamp:seed<35?Frost:Seal')
        change('275.4,z,3.,v+.00064,v+.01183','275.4,z,1.54,v+.00174,v+.01073')
        change('if(j%3==0)strip(Frost,286.,182.5,2.2,low,hi,6);','if(j%3==0)strip(Frost,286.,182.5,.77,low+.04,hi-.04,5);')
        change('%11>=7?Glass:offset>.5?Lamp:Frost,120.65,z+4.5,3.8,v+.002,v+.028','%11>=4?Glass:offset>.5?Lamp:Frost,120.65,z+4.5,1.35,v+.006,v+.024')
    return src
