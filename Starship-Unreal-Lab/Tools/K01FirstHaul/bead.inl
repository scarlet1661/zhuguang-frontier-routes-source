// Match the flanged profiles to the same local plate as the base colour.
float2 extent=max(.01,LimitsCm*.02);
float major=step(extent.y,extent.x);
float2 count=max(1.,floor(extent/lerp(float2(12.,29.),float2(29.,12.),major)+.41));
float2 pitch=extent/count;
float2 p=clamp((CentreCm+LimitsCm)*.01/pitch,0.,count-.00011);
float2 at=(frac(p)-.5)*pitch;
float2 leave=max(0.,pitch*.5-abs(at));
float dx=max(.006,.01*max(fwidth(CentreCm.x),fwidth(CentreCm.y)));
float use=smoothstep(.79,2.46,min(extent.x,extent.y))*(1.-smoothstep(.16,.64,dx));
float2 nearEdge=1.-smoothstep(.019,.118+.52*dx,leave);
float2 trim=1.-smoothstep(.01,.076+.57*dx,abs(leave-.161));
float2 legs=1.-smoothstep(.0,.098+.37*dx,abs(leave-.328));
float2 dv=sign(at)*(.28*nearEdge-.136*trim+.084*legs);
return normalize(float3(Grain.xy*.64+float2(dv.x,-dv.y)*use, max(.38,Grain.z)));
