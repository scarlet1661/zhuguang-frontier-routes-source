using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEngine;
using Wayfarer.Game;
using Wayfarer.ApplicationModel;
namespace Wayfarer.Editor
{
    // Visual triangle checks use actual production transforms, with no added colliders.
    // Physical hull/player contacts remain independently covered by TransitVerification.
    internal static class ExteriorAttachmentVerification
    {
        static object V(Vector3 v)=>D.A(v.x,v.y,v.z);
        sealed class Geometry
        {
            public Vector3[] local,world; public int[] triangles; public (int,int)[] edges; public Bounds bounds;
            public Geometry(Mesh mesh){
                (local,triangles)=ExteriorR10.LocalMesh(mesh);
                var seen=new HashSet<(int,int)>();
                for(int i=0;i<triangles.Length;i+=3)for(int j=0;j<3;j++){int a=triangles[i+j],b=triangles[i+(j+1)%3];seen.Add((Math.Min(a,b),Math.Max(a,b)));}
                edges=seen.ToArray();
            }
            public void Transform(Transform t){world=local.Select(t.TransformPoint).ToArray();bounds=new Bounds(world[0],Vector3.zero);foreach(var v in world)bounds.Encapsulate(v);}
            public bool Ray(Vector3 start,Vector3 direction,float distance,out Vector3 hit){
                for(int i=0;i<triangles.Length;i+=3)if(Triangle(start,direction,distance,world[triangles[i]],world[triangles[i+1]],world[triangles[i+2]],out hit))return true;
                hit=Vector3.zero;return false;
            }
        }
        // Two-sided Moller-Trumbore. Segment endpoint inset is in metres, not a
        // barycentric clearance waiver. Parallel/coplanar triangles are not crossings.
        static bool Triangle(Vector3 start,Vector3 direction,float distance,Vector3 a,Vector3 b,Vector3 c,out Vector3 hit)
        {
            hit=Vector3.zero;var e1=b-a;var e2=c-a;var p=Vector3.Cross(direction,e2);double det=Vector3.Dot(e1,p);
            if(Math.Abs(det)<1e-10)return false;double inv=1/det;var s=start-a;double u=Vector3.Dot(s,p)*inv;if(u< -1e-6||u>1.000001)return false;
            var q=Vector3.Cross(s,e1);double v=Vector3.Dot(direction,q)*inv;if(v< -1e-6||u+v>1.000001)return false;
            double t=Vector3.Dot(e2,q)*inv;if(t<0||t>distance)return false;hit=start+direction*(float)t;return true;
        }
        static bool Crosses(Geometry source,Geometry target,out Vector3 hit)
        {
            hit=Vector3.zero;if(!source.bounds.Intersects(target.bounds))return false;
            foreach(var (a,b) in source.edges){var d=source.world[b]-source.world[a];float length=d.magnitude;if(length<=.0002f)continue;d/=length;
                if(target.Ray(source.world[a]+d*.0001f,d,length-.0002f,out hit))return true;
            }return false;
        }
        public static void Run(GameRoot root,string dir)
        {
            bool control=Triangle(new Vector3(.2f,.2f,-1),Vector3.forward,2,Vector3.zero,Vector3.right,Vector3.up,out _)
                &&!Triangle(new Vector3(2,2,-1),Vector3.forward,2,Vector3.zero,Vector3.right,Vector3.up,out _)
                &&Triangle(new Vector3(.2f,.2f,1),Vector3.back,2,Vector3.zero,Vector3.right,Vector3.up,out _);
            if(!control)throw new Exception("Triangle audit control failed");
            var mech=root.Mechanism;
            var ids=new[]{"n02137","n02148","n02159","n02170","n02135","n02136","n02146","n02147","n02157","n02158","n02168","n02169"};
            var filters=ids.SelectMany(id=>mech.Resolve(id).GetComponentsInChildren<MeshFilter>(true)).Distinct().ToArray();
            var covers=filters.Where(m=>m.name.StartsWith("GearCover_")).ToArray();if(covers.Length!=2)throw new Exception("Two visible cover meshes required");
            var data=filters.ToDictionary(m=>m,m=>new Geometry(m.sharedMesh));var contacts=new List<object>();
            bool inherited=covers.All(m=>m.GetComponent<Renderer>().sharedMaterial==m.GetComponentInParent<ShipPart>().GetComponent<Renderer>().sharedMaterial);
            foreach(bool retract in new[]{true,false}){
                mech.SetLanding(retract,true);mech.SetLanding(!retract);
                for(int step=0;step<=64;step++){
                    if(step>0)mech.Tick(1f/(.7f*64));foreach(var mf in filters)data[mf].Transform(mf.transform);
                    foreach(var cover in covers)foreach(var other in filters){
                        if(cover==other||!cover.gameObject.activeInHierarchy||!other.gameObject.activeInHierarchy||!other.GetComponent<Renderer>().enabled)continue;
                        if(Crosses(data[cover],data[other],out var hit)||Crosses(data[other],data[cover],out hit))contacts.Add(D.M("cover",cover.name,"other",other.name,"retract",retract,"step",step,"point",V(hit)));
                    }
                }
            }
            mech.SetLanding(false,true);foreach(var mf in filters)data[mf].Transform(mf.transform);
            var coverage=new List<object>();bool covered=true;
            var shutters=filters.Where(m=>m.name.StartsWith("GearCover_")||new[]{"n02135","n02136","n02157","n02158"}.Contains(m.GetComponentInParent<ShipPart>().sourceId)).ToArray();
            foreach(int side in new[]{-1,1})foreach(bool cellCenters in new[]{true,false}){int hit=0,total=0;var misses=new List<object>();
                for(int x=0;x<41;x++)for(int z=0;z<49;z++){
                    var point=new Vector3(side*Mathf.Lerp(1.38f,2.22f,cellCenters?(x+.5f)/41:x/40f),-.88f,Mathf.Lerp(5.12f,6.10f,cellCenters?(z+.5f)/49:z/48f));total++;
                    if(shutters.Any(m=>data[m].Ray(point,Vector3.up,.26f,out _)))hit++;else misses.Add(V(point));
                }
                float ratio=hit/(float)total;if(cellCenters)covered&=ratio>=.98f;
                coverage.Add(D.M("side",side,"grid",cellCenters?"delivery cell centres":"endpoint diagnostic","rays",total,"covered",hit,"ratio",ratio,"misses",misses));
            }
            bool pass=contacts.Count==0&&inherited&&covered;
            File.WriteAllText(dir+"/attachments.json",GameJson.Serialize(D.M("pass",pass,"poses",130,"method","two-sided actual mesh segment/triangle; both edge sets","controls",control,"materialInherited",inherited,"movingContacts",contacts,"closedCoverage",coverage,"coverageMinimum",.98f,"note","Same 41x49 cell-centre coverage as delivery. Endpoint grid also reported: 10-20mm designed joints alias on its samples. Coverage is not an airtight cabin-envelope test; physical contacts checked separately.")));
            if(!pass)throw new Exception("Cover attachment verification failed: "+dir);
        }
    }
}
