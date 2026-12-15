// Angular compression of the far field. A small on-axis window stays open.
// Driven only by optical speed derived from the actual trajectory.
float strength=saturate(Tide.x);
float travel=saturate(Tide.y);
float rate=saturate(Tide.z);
float kappa=.75*strength*rate;
float invGamma=sqrt(max(.0001,1.-kappa*kappa));
float3 incident=float3(ray.x-kappa,ray.yz*invGamma)/max(.01,1.-kappa*ray.x);
