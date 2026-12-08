using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEngine;
using Wayfarer.Game;

namespace Wayfarer.ApplicationModel
{
    // MAIN-123: geometric audit, not a GPU flicker claim. A solid metal band
    // occupies the same planes as the original case skin. Keep one visible face.
    public static class CargoEdgeVerification
    {
        public static MeshFilter Body(Transform item)=>item.GetComponentsInChildren<MeshFilter>(true).Single(m=>m.name=="Package00");
        public static Bounds BoundsIn(Transform root,MeshFilter mf){
            var v=mf.sharedMesh.vertices.Select(p=>root.InverseTransformPoint(mf.transform.TransformPoint(p))).ToArray();
            var b=new Bounds(v[0],Vector3.zero);foreach(var p in v)b.Encapsulate(p);return b;
        }
        public static Bounds[] Bands(Transform item){
            var body=BoundsIn(item,Body(item));
            return item.GetComponentsInChildren<MeshFilter>(true).Where(m=>m.name!="Package00").Select(m=>BoundsIn(item,m))
                .Where(b=>Mathf.Abs(b.size.y-.035f)<.00001f&&Mathf.Abs(b.size.x-body.size.x)<.00001f&&Mathf.Abs(b.size.z-body.size.z)<.00001f).OrderBy(b=>b.center.y).ToArray();
        }
        public static List<Vector3> Clip(List<Vector3> p,float y,bool above){
            var result=new List<Vector3>();for(int i=0;i<p.Count;i++){
                var a=p[i];var b=p[(i+1)%p.Count];float da=above?a.y-y:y-a.y,db=above?b.y-y:y-b.y;
                if(da>=0)result.Add(a);if((da>=0)!=(db>=0))result.Add(Vector3.Lerp(a,b,da/(da-db)));
            }return result;
        }
        public static float Area(List<Vector3> p){float sum=0;for(int i=1;i+1<p.Count;i++)sum+=Vector3.Cross(p[i]-p[0],p[i+1]-p[0]).magnitude*.5f;return sum;}
        public static Dictionary<string,object> Measure(Transform item){
            var body=Body(item);var mesh=body.sharedMesh;var vs=mesh.vertices.Select(v=>item.InverseTransformPoint(body.transform.TransformPoint(v))).ToArray();var ts=mesh.triangles;var bands=Bands(item);
            float covered=0,coplanar=0,area=0;int degenerate=0;
            for(int i=0;i<ts.Length;i+=3){var tri=new List<Vector3>{vs[ts[i]],vs[ts[i+1]],vs[ts[i+2]]};float a=Area(tri);area+=a;if(a<1e-10f)degenerate++;
                foreach(var band in bands){var p=Clip(Clip(tri,band.min.y,true),band.max.y,false);float overlap=Area(p);covered+=overlap;
                    bool onPlane=new[]{0,2}.Any(axis=>new[]{band.min[axis],band.max[axis]}.Any(edge=>tri.All(v=>Mathf.Abs(v[axis]-edge)<.000001f)));
                    if(onPlane)coplanar+=overlap;
                }
            }
            return D.M("name",item.name,"bands",bands.Length,"vertices",mesh.vertexCount,"triangles",ts.Length/3,"area",area,"coveredArea",covered,"coplanarArea",coplanar,"degenerate",degenerate);
        }
        public static bool Run(GameRoot root,string directory){
            var results=new List<object>();
            foreach(Transform item in root.Cargo.casePrototypes.transform)results.Add(Measure(item));
            bool pass=results.Count==10&&results.All(r=>{var d=(Dictionary<string,object>)r;return D.I(d,"bands")==2&&D.I(d,"degenerate")==0&&D.N(d,"area")>.5&&D.N(d,"coplanarArea")<.000001&&D.N(d,"coveredArea")<.000001;});
            File.WriteAllText(Path.Combine(directory,"cargo-edges.json"),GameJson.Serialize(D.M("pass",pass,"cases",results,"graphicsValidated",false,"syntheticOnly",true)));
            return pass;
        }
    }
}
