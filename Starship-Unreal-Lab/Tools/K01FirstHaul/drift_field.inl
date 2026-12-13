// In the frame of the hull. Follow glowing eddies in three layers of the
// wake, at three transverse distances. Each site moves parallel to X.
// cot(theta) is its true longitudinal distance in layer radii. It stays
// continuous through a side window and behind the pilot. Quiet forward pole.
[branch] if(Tide.x>0.0001 && dot(ray.yz,ray.yz)>.004) {
    float crossR = length(ray.yz);
    float invR=rcp(crossR);
    float slope=ray.x*invR;
    float circle=atan2(ray.z,ray.y)*.15915494309+.5;
    float2 sideway=ray.yz*invR;
    float sheetTime=Tide.y;
    float drive=saturate(Tide.z);
    float3 blue=float3(.275,.584,.963);
    float3 shaft=0.;
    [unroll] for(uint dg=0;dg<3;dg++) {
        float cellCount=(dg==0?69.:(dg==1?163.:263.));
        float drift=(dg==0?3.91:(dg==1?1.74:.774));
        float dz=(dg==0?2.18:(dg==1?1.48:1.275));
        float azimuth=circle*cellCount;
        float beam=floor(azimuth);
        float laneSeed=frac((beam+62.75)*.61803);
        float axial=(slope+sheetTime*drift)/dz+laneSeed;
        uint code=(uint(beam)+uint(349*dg))*3266489917u+uint(int(floor(axial)))*374761393u;
        code=(code^(code>>16))*2246822519u;
        code=(code^(code>>13))*3266489917u;
        code=code^(code>>16);
        float4 rv=float4(code&255u,(code>>8)&255u,(code>>16)&255u,code>>24)/255.;
        float laneWidth=6.28318530718/cellCount*crossR;
        float axisDist=(frac(axial)-(.244+.477*rv.y))*dz;
        float sideDist=abs(frac(azimuth)-(.149+.702*rv.x))*laneWidth;
        // Integrate over a finite exposure in travel space. A soft limb
        // spends less time per pixel as its angular speed grows.
        float aperture=drift*(.009+.042*drive)*(.57+.87*rv.w);
        float softZ=.00158*invR*invR;
        float tail=saturate(axisDist/(aperture+softZ));
        float width=(dg==0?.00102:(dg==1?.00078:.00058))*(1.1-.37*tail);
        float sdist=sideDist/width;
        float vertical=(axisDist-clamp(axisDist,0.,aperture))/(.80*softZ+aperture*.105);
        float d2=sdist*sdist+vertical*vertical;
        float core=exp2(-2.16*d2)+.042*exp2(-.165*d2);
        core*=(1.-.775*tail)*smoothstep(.135,.56,crossR)*smoothstep(.44,.95,rv.z);
        float3 tint=lerp(blue,float3(.97,.968,.9),rv.w*rv.w);
        if(rv.w<.07)tint=float3(1.,.58,.25);
        shaft+=tint*core*(dg==0?2.7:(dg==1?1.05:.425));
    }
    // A single coherent sheet with changing refractive colour outside the
    // optical axis. Drawn behind every solid body. No screen coordinates.
    float2 baseSt=sideway*float2(.305,.35)+float2(.34,.5);
    float u0=slope*.074+.011*sheetTime;
    float3 dust0=Texture2DSampleLevel(Veil,VeilSampler,baseSt+float2(u0,.041*sin(5.*u0)),0.).rgb;
    float3 dust1=Texture2DSampleLevel(Veil,VeilSampler,baseSt.yx*float2(1.09,.8)+float2(.37*u0,.146),0.).rgb;
    float t0=dust0.g*dust0.g;
    float t1=dust1.g*dust1.g;
    float edgeFill=smoothstep(.133,.82,crossR);
    float3 radiance=blue*(.010+.255*t0+.22*t1)+t0*t1*float3(.186,.16,.13);
    float opening=Tide.x*smoothstep(.064,.192,crossR);
    colour=colour*(1.-opening*edgeFill*.206)+opening*(radiance*edgeFill+shaft);
}
