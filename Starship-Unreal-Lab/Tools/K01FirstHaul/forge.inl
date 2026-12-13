// Mill the skin in long folded extrusions with expansion collars. Both
  // textures and machining coordinates stay with each moving facet.
  float2 dimensions=max(.01,LimitsCm*.02);
  float major=step(dimensions.y,dimensions.x);
  float2 sizeMB=lerp(dimensions.yx,dimensions,major);
  float2 mm=(CentreCm+LimitsCm)*.01;
  float2 xy=lerp(mm.yx,mm,major);
  float2 countB=max(1.,floor(sizeMB/float2(29.,12.)+.41));
  float2 pitchB=sizeMB/countB;
  float2 localB=clamp(xy/pitchB,0.,countB-.0001);
  float2 bin=floor(localB);
  float2 q=frac(localB)*pitchB;
  float2 edgeB=min(q,pitchB-q);
  float aa=max(.012,.01*stepCm);
  float ramp=aa;
  float field=smoothstep(1.9,5.8,sizeMB.y);
  float usable=smoothstep(6.,13.,sizeMB.x)*field;
  float medium=smoothstep(.48,1.97,sizeMB.y);
  float localAA=1.-smoothstep(.124,.59,aa);
  float broad=1.-smoothstep(.75,3.9,aa);
  // A seed based on sheet size and plate, NOT on the difference of two
  // large texture coordinates. The GPU can store UV0 in half precision.
  float3 h=frac((bin.xyx+round(sizeMB.yxy*6.)*.187)*float3(.1031,.11369,.13787));
  h+=dot(h,h.yzx+19.19);
  float2 r=frac((h.xx+h.yz)*h.zy);
  float circ=edgeB.x, strip=edgeB.y;
  float hemi=min(strip,circ);
  float raised=1.-smoothstep(.047,.169+.44*aa,abs(strip-.238));
  float joint=1.-smoothstep(.008,.086+.48*aa,hemi);
  float lip=1.-smoothstep(.055,.136+.5*aa,abs(hemi-.156));
  float collar=1.-smoothstep(.20,.29+.74*aa,circ);
  float shelf=smoothstep(.11,.44+.6*aa,strip);
  float feature=max(raised,collar);
  float wear=medium*(.14*mill.g+.13*worn.r+.08*bath.r);
  float metallic=1.-smoothstep(.33,.52,BaseRough);
  result*=lerp(1.,.937+.115*r.x,medium*broad)+wear;
  result*=lerp(float3(1,1,1),float3(.931,.964,1.035),r.y*field*broad);
  // The same snap joint carries pressure at both ends. Two parallel
  // creases and a narrow lip along the roll direction. Keep sidewalls calm.
  result*=1.-medium*broad*(.56*joint+.28*raised+.22*collar)*min(1.,.38/aa);
  result+=medium*localAA*(.033*lip+.052*saturate(collar-joint))*(.62+result);
  // A removable narrow lid along the lower race, with chamfered ends.
  // The ports fit the real panel width and never cross a joint.
  float distanceToRace=q.y-min(1.12,pitchB.y*.23);
  float insetB=max(.87-circ,abs(distanceToRace)-.367);
  insetB=max(insetB,.69-circ+abs(distanceToRace)-.06);
  float channel=1.-smoothstep(-.03,.053+.47*aa,insetB);
  float fold=1.-smoothstep(.01,.064+.55*aa,abs(insetB-.012));
  float latchCount=max(2.,round(pitchB.x*.13));
  float lugX=abs(frac((q.x-.81)/max(pitchB.x-1.62,.01)*latchCount)-.5)*pitchB.x/latchCount;
  float clipEdge=max(lugX-.24,abs(distanceToRace)-.134);
  float keeper=1.-smoothstep(-.02,.035+.51*aa,clipEdge);
  float litMetal=usable*lerp(.17,1.,smoothstep(.14,.79,r.y))*broad;
  result*=1.-litMetal*(.36*channel+.31*fold)*min(1.,.86/aa);
  result+=keeper*channel*localAA*litMetal*float3(.146,.151,.151);
  // Replaceable foil leading edge. Long, broken, restrained highlight.
  float hi=1.-smoothstep(.0,.078+.31*aa,abs(strip-.45));
  result+=float3(.061,.069,.08)*hi*usable*localAA;
  finish+=medium*(.093*feature+.067*channel+.067*(r.x-.54)-.115*lip*localAA-.046*shelf*metallic);
