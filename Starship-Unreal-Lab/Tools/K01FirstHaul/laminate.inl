// Facings share one shipyard module. A large rolled wall breaks into bays,
  // each with two skin cassettes and the exposed edge of a compression rail.
  // Their seams die at the actual extent of each plate, not in world coords.
  float2 dimensions=max(.01,LimitsCm*.02);
  float2 count=max(1.,floor(dimensions*float2(.096,.151)+.51));
  float2 spacing=dimensions/count;
  float2 mm=(CentreCm+LimitsCm)*.01;
  float2 units=clamp(mm/max(.01,spacing),0.,count-.00011);
  float2 bin=floor(units);
  float2 loc=(units-bin-.5)*spacing;
  float2 clearance=max(.0,spacing*.5-abs(loc));
  float ramp=max(.012,.01*stepCm);
  // The sampling footprint decides contrast at a distance. All changes of
  // finish within a particular cassette share a single installer number.
  float field=smoothstep(1.42,4.5,min(dimensions.x,dimensions.y));
  float medium=smoothstep(.62,1.65,min(dimensions.x,dimensions.y));
  float localAA=1.-smoothstep(.18,.78,ramp);
  float broad=1.-smoothstep(.76,4.2,ramp);
  float2 stamp=floor((UV0m-CentreCm/130.)*8.+.03);
  float3 h=frac((bin.xyx+stamp.yxy+dimensions.yxy*.192)*float3(.1031,.11369,.13787));
  h+=dot(h,h.yzx+19.19);
  float2 r=frac((h.xx+h.yz)*h.zy);
  float seamWidth=.026+.035*field;
  float heel=min(clearance.x,clearance.y);
  float seam=1.-smoothstep(.0,seamWidth+.65*ramp,heel);
  float fold=max(0.,1.-abs(heel-1.75*seamWidth)/(seamWidth+ramp));
  float metalRail=smoothstep(.45,.89,r.y);
  float2 edge=max(0.,clearance-.11);
  float2 offset=abs(loc+.07*spacing);
  float2 tub=offset-spacing*float2(.375,.306);
  float corner=max(tub.x+tub.y+.41,max(tub.x,tub.y));
  float roll=1.-smoothstep(.011,.105+.61*ramp,abs(corner));
  float inset=(1.-smoothstep(-.02,.02+ramp,corner));
  float lower=1.-smoothstep(.21,.28+.75*ramp,clearance.y);
  float extra=(1.-smoothstep(.14,.22+.28*ramp,clearance.x))*step(.5,r.y);
  float rib=max(extra,lower*(.48+.52*step(.5,r.x)));
  float gasket=saturate(.81*seam+.35*rib);
  float shoulder=(.66+.62*r.x)*(.981+.063*r.y);
  float occlusion=lerp(1.,shoulder,broad*medium*.94);
  float3 tint=lerp(float3(.95,.974,1.05),float3(1.082,1.01,.903),r.y);
  result*=lerp(float3(1,1,1),tint,medium*broad)*occlusion;
  // Long sheets retain a dark folded hem visible at port scale.
  result*=1.-medium*lerp(.77,.39,metalRail)*broad*gasket*min(1.,.39/ramp);
  result+=medium*fold*localAA*(float3(.101,.102,.095)+result*.18);
  result*=1.-.47*field*metalRail*broad*(.86*roll+.26*inset)*min(1.,.53/ramp);
  // Independent slip and rolling direction on each sloping panel.
  result*=1.+medium*(.24*mill.g+.38*worn.r+.25*bath.r);
  finish+=medium*(.068*rib+.083*inset*metalRail+.11*(r.x-.54)-.14*fold*localAA);
  // Only the larger unlit energy collectors have cell fingers. Their
  // dimensions identify real glass plates; a cabin pane never gets them.
  float photovoltaic=field*(1.-smoothstep(.256,.305,BaseRough))*step(7.,min(dimensions.x,dimensions.y));
  float2 pvscale=max(1.,round(dimensions*float2(1.48,.94)));
  float2 cell=abs(frac((mm/dimensions)*pvscale+.5)-.5);
  float contactLine=1.-smoothstep(.015,.067+.39*ramp,min(cell.x,cell.y));
  float viewCos=saturate(abs(mul(Parameters.TangentToWorld,Parameters.CameraVector).z));
  float3 pv=lerp(float3(.009,.052,.091),float3(.063,.153,.201),pow(1.-viewCos,1.82));
  pv*=.68+dot(r,float2(.41,.21));
  pv+=float3(.10,.14,.16)*localAA*contactLine;
  result=lerp(result,pv,photovoltaic);
  // Blend broad bounce into the measured sunlit side. This does not put a
  // second light on the back of the structure or the far side of a bulkhead.
  float lit=Pool.a*Pool.a;
  result*=.87+.112*lit;
  finish=lerp(finish,.216+.08*r.x,photovoltaic);
  float relief=smoothstep(.012,.965,Pool.r);
  float contact=lerp(.192,1.,relief);
  result*=contact;
  return float4(max(.0001,result),clamp(finish+(1.-relief)*.094,.203,.93));
