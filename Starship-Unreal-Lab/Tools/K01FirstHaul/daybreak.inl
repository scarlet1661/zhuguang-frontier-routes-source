// W01 projection and day-night boundary are unchanged. Evaluate ocean and
// cloud reflectance in system space, anchored to the same coastline at all ports.
if(selected==0){
    float3 L=normalize(sun),V=-ray;
    float mu=saturate(dot(normal,V));
    float day=smoothstep(-.075,.12,ndl);
    float direct=max(ndl,0);
    float3 east=-sin(6.2831853*(uv.x-.5))*ax-cos(6.2831853*(uv.x-.5))*az;
    float3 south=normalize(cross(east,normal));
    south=dot(south,ay)>0?-south:south;
    float2 scale=1.0/float2(6.2831853*max(.053,sin(3.14159265*uv.y)),3.14159265);
    float2 viewStep=float2(dot(V,east),dot(V,south))*scale;
    float2 sunStep=float2(dot(L,east),dot(L,south))*scale;
    float shadowShift=.0015/max(.19,direct);
    float parallax=.00124/(.085+mu);
    float2 front=uv+viewStep*parallax;
    float3 atlas=Texture2DSampleGrad(Fronts,FrontsSampler,uv,dx,dy).rgb;
    float lower=Texture2DSampleGrad(Fronts,FrontsSampler,front,dx,dy).r;
    float upper=Texture2DSampleGrad(Fronts,FrontsSampler,uv+viewStep*parallax*1.91,dx,dy).g;
    float2 shade=Texture2DSampleGrad(Fronts,FrontsSampler,uv+sunStep*shadowShift,dx,dy).rg;
    float cSun=Texture2DSampleGrad(Fronts,FrontsSampler,front+sunStep*.0018,dx,dy).r;
    float cBack=Texture2DSampleGrad(Fronts,FrontsSampler,front-sunStep*.00125,dx,dy).r;
    // A detail octave resolves areas under 5 km without a moving or screen-space noise.
    float2 fuv=uv*float2(4.,2.)+float2(.23,.11);
    float2 fdx=dx*float2(4.,2.),fdy=dy*float2(4.,2.);
    float grain=Texture2DSampleGrad(Fronts,FrontsSampler,float2(fuv.x,abs(frac(fuv.y*.5)*2.-1.)),fdx,fdy).b;
    float sea=1.-smoothstep(-.012,.018,colour.r-colour.b+.012);
    float shallows=saturate(21.*(colour.g-.024));
    float3 ocean=lerp(float3(.005,.023,.043),float3(.012,.105,.139),shallows);
    float3 land=.72*colour*float3(.83,.96,.76)*(.60+.69*atlas.b+.19*grain);
    float groundShadow=exp2(-1.92*shade.r-.56*shade.g);
    float3 ice=lerp(float3(.62,.73,.81),float3(.91,.93,.97),atlas.b);
    float3 terrain=lerp(lerp(land,ocean,sea),ice,smoothstep(.44,.73,colour.g));
    float3 halfWay=normalize(L+V);
    float gloss=pow(saturate(dot(normal,halfWay)),175);
    float3 lit=lerp(float3(1.38,.632,.324),float3(1.03,.957,.885),smoothstep(.03,.31,direct));
    float3 base=terrain*lit*(direct*groundShadow+.043*day+.004);
    base+=sea*lit*direct*groundShadow*gloss*(.41+.19*grain)*(.46+.54*pow(1.-mu,3.));
    // W01 night chart is populated only by existing settlement lights.
    base+=Texture2DSampleGrad(Night,NightSampler,uv,dx,dy).r*.39*saturate(-ndl*7)*float3(1,.595,.21);
    float layer=saturate(lower+(grain-.49)*.26*sqrt(lower));
    float optical=1.-exp2(-layer*4.75);
    float rim=clamp((cBack-cSun)*.97,-.34,.36);
    float3 sheet=(lit*(.22+.74*direct+rim)+float3(.033,.065,.108))*day;
    sheet*=.56+.36*layer+.2*grain;
    sheet+=float3(.003,.004,.008);
    radiance=lerp(base,sheet,optical);
    radiance=lerp(radiance,lit*(.18+.5*direct)*day,upper*.67);
    // Slant path through a clear atmosphere. UE retains the actual limb
    // beyond the solid planet. Do not paint a second outline beyond it.
    float air=min(12.,rsqrt(mu*mu+.0064));
    float3 trans=exp2(-air*float3(.078,.148,.316));
    float3 haze=lerp(float3(.68,.218,.083),float3(.187,.332,.584),smoothstep(-.041,.224,ndl));
    float phase=.61+.23*dot(L,V)*dot(L,V)+.49*pow(saturate(dot(-V,L)),7);
    radiance=radiance*trans+day*haze*phase*(1.-trans);
    radiance+=float3(.015,.041,.076)*day*pow(1.-mu,5);
}
return radiance;
