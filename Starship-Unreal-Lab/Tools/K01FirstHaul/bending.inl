// Reproject only the astronomical background in the moving field. Sample a
// single direction for catalogue and dust. Geometric planets keep real depth.
// Tide: coupling, normalised path length, speed relative to the planned run.
float3 incident=ray;
float strength=saturate(Tide.x);
float travel=saturate(Tide.y);
float rate=saturate(Tide.z);
float kappa=.455*strength*rate;
float invGamma=sqrt(max(.0001,1.-kappa*kappa));
incident=float3(ray.x-kappa,ray.yz*invGamma)/max(.01,1.-kappa*ray.x);
