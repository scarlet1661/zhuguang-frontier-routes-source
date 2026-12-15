"""End-on and oblique traffic views, generated from the same operations and profiles."""
from slip_study import src,artwork,eye,Image,HERE,OUT,sys,io,np,read,cut,compile_dump,store,DUMP,extent

def entrance(build='crossing126'):
    gate=(OUT/(build+'-fixture')/'selection/WayfarerHangarSigns.cpp').read_text('utf-8-sig')
    def unit(name):return (HERE/name).read_text('utf8')
    # Export the actual casting and vacuum gate, including revisions made
    # since the last shipped selection. Harbour uses the common motor bay.
    pm=unit('pressure_leaf.inl').split('static void leaf(')[0]
    panes=unit('portlight.inl').replace('void build(int side,bool secondDisplay){','void build(int side){')
    a=panes.index('            if(face>0&&(side<0||secondDisplay)){')
    b=panes.index('                for(int k=0;k<3;k++){\n                    double u=290.',a)
    panes=panes[:a]+'            {\n'+panes[b:]
    from promenade_source import gates
    casting=unit('gate_cast.inl').replace('    // INSERT_QUAY_OUTFIT',gates())
    metal=pm+'\n'+panes+'\n'+casting+'\n'+gate[gate.index('static void aft(Metal& M,double Side){'):gate.index('// Supplemental skins only.')]
    glass=unit('range_line.inl')
    return metal+'\n'+glass.replace('UE_HALF_PI','(UE_PI*.5)')+'\n'
def code():
    from promenade_source import feeder
    return src()+'\n'+(HERE/'roadstead.inl').read_text('utf8')+'\n'+feeder((HERE/'feeder.inl').read_text('utf8'))
def proof(key,sec,turn=1):
    call="""{
    auto stockAt=[](Metal& M,V3 off){
        for(int n=0;n<Count;n++)for(int j=0;j<M.Sections[n].Vertex.Num();j++)M.Sections[n].Vertex[j]=M.Sections[n].Vertex[j]+off*100.;
        stock(M);
    };
    const double t=TIME;
    const auto b=WFQuay::Book(TURN,true,50.);
    {Metal M;Daybreak H(M);H.port(b.Bay);H.instrument();stock(M);}
    {Metal M;Basin S(M);S.runway();stockAt(M,Daybreak::socket(b.Bay));}
    for(int i=0;i<2;i++){
        const auto f=WFQuay::Ferry(b,i,t);const auto start=Daybreak::socket(f.Bay);
        {Metal M;Basin S(M);S.vessel(i);stockAt(M,start+V3(f.D,f.Y,f.Z));}
        for(int side:{-1,1}){Metal M;TerminalLight S(M);S.build(side);stockAt(M,start+V3(0.,side*WFQuay::LeafStrokeCM*f.Open*.01,0.));}
        {Metal M;Basin S(M);S.hoist();stockAt(M,start+V3(-30.+f.Crane*26.,0.,15.6));}
    }}""".replace('TIME',str(sec)).replace('TURN',str(turn))
    a=artwork([eye(330,-176,33,-1,-8,2,66), eye(232,6,30,-3,20,5,73),
           eye(107,-52,25,62,0,6,61),eye(163,66,-12,68,3,5,61)],
           entrance()+code(),call,width=768,aa=2,star=(.827,-.21,.43))
    out=Image.new('RGB',(1542,870),(42,52,64))
    for i,s in enumerate(a):out.paste(s,((i%2)*774,(i//2)*438))
    out.save(OUT/'daybreak'/(key+'.jpg'),quality=94,subsampling=0)

if __name__=='__main__':proof(sys.argv[1],float(sys.argv[2]))
