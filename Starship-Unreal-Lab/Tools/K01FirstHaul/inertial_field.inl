// Material custom expression. Star positions are catalogue directions, not a dome
// texture fixed to the pilot. The backdrop remains behind all station and body depth.
float3 ray = normalize(Position - Eye);
float3 dir = normalize(float3(dot(ray,SystemX),dot(ray,SystemY),dot(ray,SystemZ)));
float3 mag = abs(dir);
float3 q;
uint face;
if(mag.x>=max(mag.y,mag.z)){q=dir.yzx;face=0;}
else if(mag.y>=mag.z){q=dir.zxy;face=1;}
else {q=dir.xyz;face=2;}
uint2 tile=uint2(face,q.z<0?1:0);
float2 faceXY=q.xy/abs(q.z);
uint2 cell=tile*256+uint2(clamp(floor((faceXY+1.)*128.),0.,255.));
uint4 index=(uint4)round(Texture2DSampleLevel(Atlas,AtlasSampler,(float2(cell)+.5)/1024.,0)*255.);
uint base=index.x+index.y*256+index.z*65536;
float3 n=float3(.279962,.549926,.786894);
float3 e1=normalize(float3(0,n.z,-n.y));
float3 e2=cross(n,e1);
float lat=asin(clamp(dot(n,dir),-1.,1.));
float lon=atan2(dot(dir,e2),dot(dir,e1))*(.5/3.14159265)+.5;
float2 armUV=float2(lon+.5/1024.,.75+.25*clamp(lat/1.35+.5,.002,.998));
float3 arm=Texture2DSampleLevel(Atlas,AtlasSampler,armUV,0).rgb;
float3 colour=float3(.0019,.0024,.0036)+arm*arm*float3(.040,.043,.052);
// Finite optical core integrated over a pixel. Use ray derivatives before the
// per-cell branch; no derivative of a cube-face index or wrapped longitude.
float3 a=ddx(dir), b=ddy(dir);
float aa=max(dot(a,a),1.e-12),bb=max(dot(b,b),1.e-12);
float pixel=min(.00172,sqrt((aa+bb)*.5));
float variance=.00043*.00043 + pixel*pixel*.51;
[loop] for(uint i=0;i<min(index.w,4u);i++){
    uint id=base+i;
    float2 address=float2(2*(id%512)+.5,(id/512)+512.5);
    float4 code=round(Texture2DSampleLevel(Atlas,AtlasSampler,address/1024.,0)*255.);
    float4 sampleStar=Texture2DSampleLevel(Atlas,AtlasSampler,(address+float2(1,0))/1024.,0);
    float2 at=((code.xz+256.*code.yw)/65535.-.5)*2.0625;
    float3 vector=normalize(float3(at,q.z>0.?1.:-1.))-q;
    float d2=dot(vector,vector);
    float psf=exp(-.5*d2/variance)*(.00000071/variance)+.051*exp(-.5*d2/(variance+.0000025));
    float flux=exp2(-1.32877124*(7.*sampleStar.w-1.));
    colour+=sampleStar.rgb*(flux*psf*1.11*(1.-smoothstep(.000014,.000024,d2)));
}
return colour*Gain;
