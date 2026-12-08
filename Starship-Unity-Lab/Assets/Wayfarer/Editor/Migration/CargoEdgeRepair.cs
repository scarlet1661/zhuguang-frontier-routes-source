using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using Wayfarer.ApplicationModel;
using Wayfarer.Game;

namespace Wayfarer.Editor
{
    public static class CargoEdgeRepair
    {
        const string Prefab="Assets/Wayfarer/World/CasePrototypes.prefab",Folder="Assets/Wayfarer/Art/Stability/CargoRims123",Evidence="../Starship-Interior/artifacts/cargo-edges-v123/";
        struct Vertex{public Vector3 p,n;public Vector2 uv;public Vector4 t;}
        static Vertex Lerp(Vertex a,Vertex b,float t)=>new Vertex{p=Vector3.Lerp(a.p,b.p,t),n=Vector3.Lerp(a.n,b.n,t).normalized,uv=Vector2.Lerp(a.uv,b.uv,t),t=Vector4.Lerp(a.t,b.t,t)};
        static List<Vertex> Clip(List<Vertex> p,float y,bool above){
            var result=new List<Vertex>();for(int i=0;i<p.Count;i++){var a=p[i];var b=p[(i+1)%p.Count];float da=above?a.p.y-y:y-a.p.y,db=above?b.p.y-y:y-b.p.y;if(da>=0)result.Add(a);if((da>=0)!=(db>=0))result.Add(Lerp(a,b,da/(da-db)));}return result;
        }
        static Mesh Trim(Mesh source,Bounds[] bands){
            var positions=source.vertices;var normals=source.normals;var uv=source.uv;var tangents=source.tangents;
            if(normals.Length!=positions.Length||uv.Length!=positions.Length||tangents.Length!=positions.Length)throw new Exception("Unexpected case vertex channels");
            Vertex Get(int i)=>new Vertex{p=positions[i],n=normals[i],uv=uv[i],t=tangents[i]};
            var output=new List<Vertex>();var subs=new List<List<int>>();
            for(int sm=0;sm<source.subMeshCount;sm++){var indices=new List<int>();var ts=source.GetTriangles(sm);
                for(int i=0;i<ts.Length;i+=3){var polys=new List<List<Vertex>>{new List<Vertex>{Get(ts[i]),Get(ts[i+1]),Get(ts[i+2])}};
                    foreach(var band in bands){var next=new List<List<Vertex>>();foreach(var poly in polys){next.Add(Clip(poly,band.min.y,false));next.Add(Clip(poly,band.max.y,true));}polys=next.Where(p=>p.Count>=3).ToList();}
                    foreach(var poly in polys){for(int n=1;n+1<poly.Count;n++){if(Vector3.Cross(poly[n].p-poly[0].p,poly[n+1].p-poly[0].p).sqrMagnitude<1e-20f)continue;int offset=output.Count;output.Add(poly[0]);output.Add(poly[n]);output.Add(poly[n+1]);indices.AddRange(new[]{offset,offset+1,offset+2});}}
                }subs.Add(indices);
            }
            var mesh=new Mesh{name=source.name+" band-covered faces removed",indexFormat=source.indexFormat};mesh.SetVertices(output.Select(v=>v.p).ToList());mesh.SetNormals(output.Select(v=>v.n).ToList());mesh.SetUVs(0,output.Select(v=>v.uv).ToList());mesh.SetTangents(output.Select(v=>v.t).ToList());mesh.subMeshCount=subs.Count;for(int i=0;i<subs.Count;i++)mesh.SetTriangles(subs[i],i);mesh.RecalculateBounds();return mesh;
        }
        static void Guard(string expected){if(BackgroundBridge.BusyReason()!=null)throw new Exception(BackgroundBridge.BusyReason());if(!string.Equals(expected,BackgroundBridge.Hash(Prefab),StringComparison.OrdinalIgnoreCase))throw new Exception("Stale cargo case prefab hash");if(EditorUtility.IsDirty(AssetDatabase.LoadMainAssetAtPath(Prefab)))throw new Exception("Unsaved cargo case prefab");}
        static object V(Vector3 v)=>D.A(v.x,v.y,v.z);
        static object Geometry(Transform item)=>D.M("name",item.name,"meshes",item.GetComponentsInChildren<MeshFilter>(true).Select(m=>(object)D.M("name",m.name,"mesh",AssetDatabase.GetAssetPath(m.sharedMesh),"vertices",m.sharedMesh.vertices.Select(v=>V(item.InverseTransformPoint(m.transform.TransformPoint(v)))).ToList(),"triangles",m.sharedMesh.triangles)).ToList());
        public static string Run(string expected,bool repair){
            Guard(expected);var root=PrefabUtility.LoadPrefabContents(Prefab);string dir=Evidence+(repair?"repair-":"inspect-")+DateTime.UtcNow.ToString("yyyyMMdd-HHmmss");Directory.CreateDirectory(dir);var created=new List<Mesh>();bool saved=false;
            try{
                var items=root.transform.Cast<Transform>().ToArray();if(items.Length!=10)throw new Exception("Unexpected cargo prototype inventory");
                var before=items.Select(t=>(object)CargoEdgeVerification.Measure(t)).ToList();
                File.WriteAllText(dir+"/before-geometry.json",GameJson.Serialize(items.Select(Geometry).ToList()));
                var protectedComponents=root.GetComponentsInChildren<Component>(true).Where(c=>c).ToDictionary(c=>c,c=>EditorJsonUtility.ToJson(c));
                var changed=new HashSet<MeshFilter>();
                if(repair){
                    if(AssetDatabase.IsValidFolder(Folder))throw new Exception("Cargo edge derivatives already exist; inspect instead of overwriting");
                    foreach(var item in items){
                        var mf=CargoEdgeVerification.Body(item);var bands=CargoEdgeVerification.Bands(item);var source=mf.sharedMesh;var b=source.bounds;
                        if(mf.transform.localPosition.sqrMagnitude>1e-12f||Quaternion.Angle(mf.transform.localRotation,Quaternion.identity)>.001f||(mf.transform.localScale-Vector3.one).sqrMagnitude>1e-12f||bands.Length!=2||mf.GetComponents<Collider>().Length!=0)throw new Exception("Unexpected case transform/contact");
                        if(bands.Any(r=>r.min.x>b.min.x+.000001f||r.max.x<b.max.x-.000001f||r.min.z>b.min.z+.000001f||r.max.z<b.max.z-.000001f)||D.N(CargoEdgeVerification.Measure(item),"coplanarArea")<.001)throw new Exception("No completely covered coplanar case skin");
                        var mesh=Trim(source,bands);created.Add(mesh);mf.sharedMesh=mesh;changed.Add(mf);
                        var result=CargoEdgeVerification.Measure(item);
                        if(D.N(result,"coveredArea")>.000001||D.I(result,"degenerate")!=0||(mesh.bounds.min-b.min).magnitude>.000001f||(mesh.bounds.max-b.max).magnitude>.000001f)throw new Exception("Cargo face trim changed envelope or left overlap");
                    }
                    foreach(var pair in protectedComponents)if(!changed.Contains(pair.Key as MeshFilter)&&EditorJsonUtility.ToJson(pair.Key)!=pair.Value)throw new Exception("Protected cargo component changed");
                    Guard(expected);string backup="Automation/Backups/cargo-edges-"+Guid.NewGuid().ToString("N");Directory.CreateDirectory(backup);File.Copy(Prefab,backup+"/CasePrototypes.prefab");File.Copy(Prefab+".meta",backup+"/CasePrototypes.prefab.meta");
                    AssetDatabase.CreateFolder("Assets/Wayfarer/Art/Stability","CargoRims123");
                    foreach(var item in items){var mf=CargoEdgeVerification.Body(item);AssetDatabase.CreateAsset(mf.sharedMesh,Folder+"/"+item.name+".asset");}
                    PrefabUtility.SaveAsPrefabAsset(root,Prefab,out saved);if(!saved)throw new Exception("Cargo case prefab save failed; backup "+backup);
                    File.WriteAllText(dir+"/backup.txt",backup);
                }
                File.WriteAllText(dir+"/after-geometry.json",GameJson.Serialize(items.Select(Geometry).ToList()));
                File.WriteAllText(dir+"/result.json",GameJson.Serialize(D.M("repair",repair,"beforeHash",expected,"afterHash",BackgroundBridge.Hash(Prefab),"before",before,"after",items.Select(t=>(object)CargoEdgeVerification.Measure(t)).ToList(),"changedMeshFilters",changed.Count,"protectedComponents",protectedComponents.Count-changed.Count,"gpuVerified",false)));
                return dir+"/result.json";
            }finally{PrefabUtility.UnloadPrefabContents(root);foreach(var mesh in created)if(mesh&&!AssetDatabase.Contains(mesh))UnityEngine.Object.DestroyImmediate(mesh);}
        }
    }
}
