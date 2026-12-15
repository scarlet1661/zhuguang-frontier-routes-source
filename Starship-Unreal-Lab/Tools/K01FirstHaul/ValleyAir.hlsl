// All positions in the local tangent frame. Integrate along a view ray
// through the surveyed layer. Emit premultiplied light only once per ray.
float3 eye=AirEye*.01;
float3 here=AirPosition*.01;
float3 ray=normalize(here-eye);
float3 rcpD=(step(float3(0.,0.,0.),ray)*2.-1.)/max(float3(.000001,.000001,.000001),abs(ray));
float3 a=(float3(-31000.,-31000.,1610.)-eye)*rcpD;
float3 b=(float3(31000.,31000.,3910.)-eye)*rcpD;
float3 lo=min(a,b),hi=max(a,b);
float enter=max(0.,max(lo.x,max(lo.y,lo.z)));
float leave=min(hi.x,min(hi.y,hi.z));
float span=max(0.,leave-enter);
AirOpacity=0.;
if(span<1.||abs(length(here-eye)-(enter>0.?enter:leave))>.5*span)return float3(0.,0.,0.);
float3 sun=normalize(float3(15995.,32795.,25543.));
float spread=saturate(dot(ray,sun));
float forward=.104*pow(spread,8.)+.24*pow(spread,58.);
float3 trans=float3(0.,0.,0.);
float remain=1.;
float pickup=1.-smoothstep(41800.,84500.,length(eye));
if(pickup<=0.)return trans;
// Horizon rays have the largest horizontal step. Average the weather field
// over its footprint before taking an optical depth to suppress stacked bands.
float slices=29.+36.*smoothstep(1900.,10900.,span);
float dither=frac(52.982*frac(dot(floor(Parameters.SvPosition.xy),float2(.06711056,.00583715))));
float stepM=span/slices;
float m0=max(1.,length(ray.xy)*stepM*.018);
float3 haze=float3(.088,.15,.247);
// The lattice is fixed in the volume. R and G are adjacent Z slices
// of a tiled random field. Bilinear filtering and the interpolation of
// the third coordinate give continuous density, including under a turn.
[loop] for(int j=0;j<65;++j){
    if(float(j)+dither>=slices||remain<.008)break;
    float t=enter+(float(j)+dither)*stepM;
    float3 q=eye+t*ray;
    float sag=dot(q.xy,q.xy)/12000000.;
    float z=(q.z+sag-1690.)*.00052;
    if(z<.012||z>.905)continue;
    float2 drift=(z-.30)*float2(264.,913.);
    float2 uv=.5+(q.xy+drift)/62000.;
    float mip=log2(max(m0,t*.000041));
    float3 bank=Texture2DSampleLevel(Banks,BanksSampler,uv,mip).rgb;
    if(bank.r<.017)continue;
    float3 f0=(q+float3(drift,0.))*float3(.00181,.00196,.00324);
    float3 f1=f0*2.166+float3(71.,-34.,19.);
    float3 f2=f1*2.714+float3(38.,47.,11.);
    float3 c0=floor(f0),r0=frac(f0); r0=r0*r0*(3.-2.*r0);
    float3 c1=floor(f1),r1=frac(f1); r1=r1*r1*(3.-2.*r1);
    float3 c2=floor(f2),r2=frac(f2); r2=r2*r2*(3.-2.*r2);
    float2 n0=Texture2DSampleLevel(Vapour,VapourSampler,(c0.xy+c0.z*float2(37.,17.)+r0.xy+.5)/256.,0.).rg;
    float2 n1=Texture2DSampleLevel(Vapour,VapourSampler,(c1.xy+c1.z*float2(37.,17.)+r1.xy+.5)/256.,0.).rg;
    float2 n2=Texture2DSampleLevel(Vapour,VapourSampler,(c2.xy+c2.z*float2(37.,17.)+r2.xy+.5)/256.,0.).rg;
    float w=lerp(n0.r,n0.g,r0.z)-.5;
    float fine=lerp(n1.r,n1.g,r1.z)-.5;
    float finest=lerp(n2.r,n2.g,r2.z)-.5;
    float modulate=saturate(1.-stepM/455.);
    float eddy=(w*.255+fine*.221+finest*.136*modulate);
    float base=.213-bank.r*.035+eddy*.306;
    float dome=.256+bank.r*.205+eddy*.714;
    float cut=smoothstep(base,base+.087,z)*(1.-smoothstep(dome-.13,dome+.096,z));
    float fill=cut*smoothstep(.21,.89,bank.r+eddy*2.34);
    float absorb=1.-exp(-stepM*.00362*fill);
    float high=smoothstep(.17,.453,z);
    float through=saturate(bank.g*.67+bank.b*.39+high*.48-.04-fill*.256+w*.274);
    float edge=saturate(1.-fill*1.19);
    float3 tint=lerp(float3(.058,.084,.141),float3(.547,.561,.605),through*through);
    tint+=float3(1.,.932,.813)*(forward*(.14+.86*edge)+.079*edge*high);
    tint=lerp(tint,haze,.908*(1.-exp(-t/23900.)));
    trans+=remain*absorb*tint;
    remain*=1.-absorb;
}
AirOpacity=pickup*saturate(1.-remain);
return trans/max(.001,1.-remain);
