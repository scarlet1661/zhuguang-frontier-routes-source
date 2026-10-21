using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using Wayfarer.Game;
using Wayfarer.Presentation;
namespace Wayfarer.Editor
{
    // CL-113: the exterior maneuver bank n01889 pierces the cockpit's lower pressure skin n02189 below both side windows;
    // its lit top face showed as a bright crack. Same approach as SurfaceSeamRepair (MAIN-098): a visual copy of the
    // mesh replaces only the MeshFilter reference (n01889 has no collider). The copy is the original with the part that
    // lies inside the cockpit cut away along the skin's side-face plane, so everything outside keeps its exact shape.
    public static class BankClearance
    {
        const string Path="Assets/Wayfarer/Art/Stability/n01889.asset";
        const string OriginalPath="Assets/Wayfarer/Generated/Meshes/Mesh_1263.asset";
        // n02189 side face (two coplanar triangles per side, measured from the exported mesh): n.p+d > 0 is the cabin.
        static readonly Vector3 SkinNormal=new Vector3(-.9869f,.148f,-.0645f);const float SkinD=3.1891f,Tolerance=.003f;
        struct V {public Vector3 p,local,n;public Vector4 t;public Vector2 uv;}
        static V Lerp(V a,V b,float k)=>new V{p=Vector3.Lerp(a.p,b.p,k),local=Vector3.Lerp(a.local,b.local,k),n=Vector3.Lerp(a.n,b.n,k).normalized,t=Vector4.Lerp(a.t,b.t,k),uv=Vector2.Lerp(a.uv,b.uv,k)};
        // Removal region for one side: cabin side of the skin plane, within its z span, above the bank's top band.
        static Func<Vector3,float>[] Region(float s)=>new Func<Vector3,float>[]{
            p=>Vector3.Dot(new Vector3(SkinNormal.x*s,SkinNormal.y,SkinNormal.z),p)+SkinD+Tolerance,
            p=>9.2f+Tolerance-p.z,p=>p.z-7.9f,p=>s*p.x-2.3f,p=>p.y-.70f};
        static List<V> Clip(List<V> poly,Func<Vector3,float> f,bool keepPositive)
        {
            var o=new List<V>();
            for(int i=0;i<poly.Count;i++){
                var a=poly[i];var b=poly[(i+1)%poly.Count];float fa=keepPositive?f(a.p):-f(a.p),fb=keepPositive?f(b.p):-f(b.p);
                if(fa>=0)o.Add(a);
                if(fa>=0!=fb>=0)o.Add(Lerp(a,b,fa/(fa-fb)));
            }
            return o;
        }
        static float Area(List<V> poly){float a=0;for(int i=1;i+1<poly.Count;i++)a+=Vector3.Cross(poly[i].p-poly[0].p,poly[i+1].p-poly[0].p).magnitude*.5f;return a;}
        static string ProtectedState(GameObject root)=>string.Join("\n",root.GetComponentsInChildren<Transform>(true).Select(t=>t.name+JsonUtility.ToJson(t.localPosition)+JsonUtility.ToJson(t.localRotation)+JsonUtility.ToJson(t.localScale)+t.gameObject.activeSelf+string.Join(";",t.GetComponents<Collider>().Select(c=>EditorJsonUtility.ToJson(c)))));
        public static string Run(string expected,bool repair)
        {
            string prefab=LabBuild.Prefab;
            if(repair&&(string.IsNullOrEmpty(expected)||!string.Equals(expected,BackgroundBridge.Hash(prefab),StringComparison.OrdinalIgnoreCase)))throw new Exception("Stale ship prefab hash");
            if(repair&&EditorUtility.IsDirty(AssetDatabase.LoadMainAssetAtPath(prefab)))throw new Exception("Unsaved ship prefab edits");
            if(repair&&File.Exists(Path))throw new Exception("Bank clearance mesh already exists; inspect instead of overwriting");
            string run=Guid.NewGuid().ToString("N"),dir="Automation/BankClearance/"+run,backup="";Directory.CreateDirectory(dir);string beforeHash=BackgroundBridge.Hash(prefab);
            var root=PrefabUtility.LoadPrefabContents(prefab);
            try{
                var part=root.GetComponentsInChildren<ShipPart>(true).First(p=>p.sourceId=="n01889");var mf=part.GetComponent<MeshFilter>();var source=mf.sharedMesh;
                string sourcePath=AssetDatabase.GetAssetPath(source);
                bool installed=string.Equals(sourcePath,Path,StringComparison.Ordinal);
                // Inspection must measure the installed visual mesh, not silently substitute the old one.
                // Repair stays limited to the original input and cannot overwrite an artist's replacement.
                bool original=string.Equals(sourcePath,OriginalPath,StringComparison.Ordinal)&&source&&source.vertexCount==1536;
                if(!source||(!original&&!installed)||(repair&&!original)||part.GetComponents<Collider>().Length!=0)throw new Exception("Unexpected n01889 mesh or collider: "+sourcePath);
                string before=ProtectedState(root);
                var toRoot=root.transform.worldToLocalMatrix*part.transform.localToWorldMatrix;
                var pos=source.vertices;var nrm=source.normals;var uv=source.uv;var tan=source.tangents;
                V Get(int i)=>new V{local=pos[i],p=toRoot.MultiplyPoint3x4(pos[i]),n=nrm.Length>i?nrm[i]:Vector3.up,uv=uv.Length>i?uv[i]:Vector2.zero,t=tan.Length>i?tan[i]:new Vector4(1,0,0,1)};
                var regions=new[]{Region(1),Region(-1)};
                var verts=new List<V>();var subs=new List<List<int>>();int cut=0;float removed=0,kept=0;
                for(int sm=0;sm<source.subMeshCount;sm++){
                    var tris=new List<int>();var t=source.GetTriangles(sm);
                    for(int k=0;k<t.Length;k+=3){
                        var pieces=new List<List<V>>{new List<V>{Get(t[k]),Get(t[k+1]),Get(t[k+2])}};
                        foreach(var region in regions){
                            var next=new List<List<V>>();
                            foreach(var poly in pieces){
                                if(!region.All(f=>poly.Any(v=>f(v.p)>0))){next.Add(poly);continue;}   // cannot touch this region
                                // poly minus region = union over i of (inside h_0..h_{i-1}) and (outside h_i)
                                var inside=poly;
                                foreach(var f in region){
                                    var outPart=Clip(inside,f,false);if(outPart.Count>=3&&Area(outPart)>1e-9f)next.Add(outPart);
                                    inside=Clip(inside,f,true);if(inside.Count<3)break;
                                }
                                if(inside.Count>=3){removed+=Area(inside);cut++;}
                            }
                            pieces=next;
                        }
                        foreach(var poly in pieces){kept+=Area(poly);int b=verts.Count;verts.AddRange(poly);for(int i=1;i+1<poly.Count;i++){tris.Add(b);tris.Add(b+i);tris.Add(b+i+1);}}
                    }
                    subs.Add(tris);
                }
                // Every kept triangle's centroid must lie outside both removal regions.
                var flat=subs.SelectMany(s=>s).ToList();bool outside=true;
                for(int i=0;i<flat.Count;i+=3){var c=(verts[flat[i]].p+verts[flat[i+1]].p+verts[flat[i+2]].p)/3;if(regions.Any(r=>r.All(f=>f(c)>1e-4f)))outside=false;}
                var result=D.M("repair",repair,"source",AssetDatabase.GetAssetPath(source),"cutTriangles",cut,"removedArea",(double)removed,"keptArea",(double)kept,"keptOutsideCabin",outside,"vertices",verts.Count,"beforeHash",beforeHash);
                // keptOutsideCabin describes the hypothetical clipping output, not the input being inspected.
                // Report the input's actual remaining overlap separately so a bad installed mesh cannot pass.
                result["installedVisualMesh"]=installed;
                result["inputVertices"]=source.vertexCount;
                result["inputOverlapArea"]=(double)removed;
                result["inputClearancePass"]=removed<=.000001f;
                if(repair){
                    if(cut==0||removed<1e-4f||!outside)throw new Exception("Clearance did not remove a clean region; nothing written");
                    var mesh=new Mesh{name="n01889 cockpit-clear visual shell",indexFormat=source.indexFormat};
                    mesh.SetVertices(verts.Select(v=>v.local).ToList());mesh.SetNormals(verts.Select(v=>v.n).ToList());
                    if(uv.Length>0)mesh.SetUVs(0,verts.Select(v=>v.uv).ToList());if(tan.Length>0)mesh.SetTangents(verts.Select(v=>v.t).ToList());
                    mesh.subMeshCount=subs.Count;for(int sm=0;sm<subs.Count;sm++)mesh.SetTriangles(subs[sm],sm);mesh.RecalculateBounds();
                    backup="Automation/Backups/bank-clearance-"+run;Directory.CreateDirectory(backup);
                    File.Copy(prefab,backup+"/Kestrel.prefab");File.Copy(prefab+".meta",backup+"/Kestrel.prefab.meta");
                    AssetDatabase.CreateAsset(mesh,Path);mf.sharedMesh=mesh;
                    if(ProtectedState(root)!=before)throw new Exception("Transforms or colliders changed");
                    PrefabUtility.SaveAsPrefabAsset(root,prefab);
                }
                result["backup"]=backup;result["afterHash"]=BackgroundBridge.Hash(prefab);result["gpuVerified"]=false;
                File.WriteAllText(dir+"/result.json",GameJson.Serialize(result));return dir+"/result.json";
            }finally{PrefabUtility.UnloadPrefabContents(root);}
        }
    }
}
