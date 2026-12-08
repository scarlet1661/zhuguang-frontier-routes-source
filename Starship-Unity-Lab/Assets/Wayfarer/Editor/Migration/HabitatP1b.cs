using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using Wayfarer.Game;
using Wayfarer.Presentation;

namespace Wayfarer.Editor
{
    // MAIN-117: install exactly Claude's P1b delivery; never author or regenerate visual assets.
    public static class HabitatP1b
    {
        const string Staging="../Starship-Interior/artifacts/exterior-plan-v114/p1b/staging/";
        static readonly string[] Files={"CorridorSample.fbx","manifest.json"};
        static readonly string[] Hashes={"ad48b27244fb2c0b003a860653e41c0d9ee8ea9e990b86002c1d0ab2fd136447","11e4c3e1fb4cbdef540533f3baf08123d55b29fd4919d067baaaed9ff3a99ba8"};
        static readonly string[] Ids={"n00972","n00973","n00956","n00957","n00974","n00958"};
        static readonly Vector3[] Original={new Vector3(-.62f,2.854f,.5f),new Vector3(.62f,2.854f,.5f),new Vector3(-.62f,2.854f,3.5f),new Vector3(.62f,2.854f,3.5f),new Vector3(0,2.6599998f,.5f),new Vector3(0,2.6599998f,3.5f)};
        public const float RoomIntensity=.648f, ForwardIntensity=1.05f*.754f;
        static Vector3 Delta(int i)=>new Vector3(0,-.35f,(i==2||i==3||i==5)?-.5f:0);
        static void Guard(string expected)
        {
            if(BackgroundBridge.BusyReason()!=null)throw new Exception("Editor busy: "+BackgroundBridge.BusyReason());
            if(string.IsNullOrEmpty(expected)||!string.Equals(expected,BackgroundBridge.Hash(LabBuild.Prefab),StringComparison.OrdinalIgnoreCase))throw new Exception("Stale P1b prefab hash");
            if(EditorUtility.IsDirty(AssetDatabase.LoadMainAssetAtPath(LabBuild.Prefab)))throw new Exception("Unsaved ship prefab edits");
        }
        public static string Stage(string expected,bool repair=false)
        {
            Guard(expected);
            string source=repair?"../Starship-Interior/artifacts/exterior-plan-v114/p1b-fix/staging/":Staging;
            string[] hashes=repair?new[]{"f9197caf399b0dd832c5e652ac73317a77f6a1c80137d214c1bcfeb1fdcd154b",Hashes[1]}:Hashes;
            if(repair&&(BackgroundBridge.Hash(CorridorSample.Folder+"/CorridorSample.fbx")!=Hashes[0]||BackgroundBridge.Hash(CorridorSample.Folder+"/manifest.json")!=Hashes[1]))throw new Exception("P1b repair requires the exact installed original pair");
            for(int i=0;i<Files.Length;i++){
                if(!string.Equals(BackgroundBridge.Hash(source+Files[i]),hashes[i],StringComparison.OrdinalIgnoreCase))throw new Exception("P1b delivery hash mismatch: "+Files[i]);
                if(EditorUtility.IsDirty(AssetDatabase.LoadMainAssetAtPath(CorridorSample.Folder+"/"+Files[i])))throw new Exception("Unsaved P1b asset: "+Files[i]);
            }
            if(!repair&&BackgroundBridge.Hash(Staging+"codex-moves.json")!="2c46b5fdf3245c6161395412ec47c380b81ade3d4dce32f103745696808cecee")throw new Exception("P1b moves changed");
            var old=JsonUtility.FromJson<CorridorSample.Manifest>(File.ReadAllText(CorridorSample.Folder+"/manifest.json"));
            var next=JsonUtility.FromJson<CorridorSample.Manifest>(File.ReadAllText(source+"manifest.json"));
            if(old.meshCount!=(repair?191:185)||next.meshCount!=191||next.replaced.Length!=161||old.replaced.Except(next.replaced).Any())throw new Exception("P1b manifest baseline mismatch or already installed");
            string backup="Automation/Backups/habitat-p1b-"+(repair?"fix-":"pair-")+Guid.NewGuid().ToString("N");Directory.CreateDirectory(backup);
            foreach(string f in Files){File.Copy(CorridorSample.Folder+"/"+f,backup+"/"+f);File.Copy(CorridorSample.Folder+"/"+f+".meta",backup+"/"+f+".meta");}
            File.Copy(LabBuild.Prefab,backup+"/Kestrel.prefab");
            if(repair){Directory.CreateDirectory("Automation/HabitatP1bFix");File.WriteAllText("Automation/HabitatP1bFix/before.json",GameJson.Serialize(Snapshot()));}
            // Both writes occur on one editor callback while imports and auto-refresh are suspended.
            // On IO failure restore the pair before imports resume; never touch existing GUID metadata.
            AssetDatabase.DisallowAutoRefresh();AssetDatabase.StartAssetEditing();
            try{
                try{
                    foreach(string f in Files)File.Copy(source+f,CorridorSample.Folder+"/"+f,true);
                    for(int i=0;i<Files.Length;i++)if(!string.Equals(BackgroundBridge.Hash(CorridorSample.Folder+"/"+Files[i]),hashes[i],StringComparison.OrdinalIgnoreCase))throw new Exception("P1b copy hash mismatch");
                }catch{foreach(string f in Files)File.Copy(backup+"/"+f,CorridorSample.Folder+"/"+f,true);throw;}
            }finally{try{AssetDatabase.StopAssetEditing();}finally{AssetDatabase.AllowAutoRefresh();}}
            string report=backup+"/stage.json";
            File.WriteAllText(report,GameJson.Serialize(D.M("pass",true,"backup",backup,"meshCount",next.meshCount,"replaced",next.replaced.Length,"prefabUnchanged",string.Equals(BackgroundBridge.Hash(LabBuild.Prefab),expected,StringComparison.OrdinalIgnoreCase),"metaPreserved",Files.All(f=>BackgroundBridge.Hash(CorridorSample.Folder+"/"+f+".meta")==BackgroundBridge.Hash(backup+"/"+f+".meta")))));
            if(repair)File.Copy(report,"Automation/HabitatP1bFix/stage.json",true);
            return report;
        }
        static System.Collections.Generic.Dictionary<string,object> Snapshot()
        {
            var model=AssetDatabase.LoadAssetAtPath<GameObject>(CorridorSample.Folder+"/CorridorSample.fbx");
            var rows=new System.Collections.Generic.Dictionary<string,object>();
            foreach(var mf in model.GetComponentsInChildren<MeshFilter>(true)){
                using var stream=new MemoryStream();using var writer=new BinaryWriter(stream);
                void V(Vector4 v){writer.Write(v.x);writer.Write(v.y);writer.Write(v.z);writer.Write(v.w);}
                var m=mf.sharedMesh;foreach(var v in m.vertices)V(v);foreach(var n in m.normals)V(n);foreach(var t in m.tangents)V(t);
                for(int c=0;c<8;c++){var uv=new System.Collections.Generic.List<Vector4>();m.GetUVs(c,uv);writer.Write(uv.Count);foreach(var v in uv)V(v);}
                foreach(var c in m.colors)V(c);writer.Write(m.subMeshCount);
                for(int sub=0;sub<m.subMeshCount;sub++){writer.Write((int)m.GetTopology(sub));foreach(int i in m.GetIndices(sub))writer.Write(i);}
                for(int c=0;c<4;c++)V(mf.transform.localToWorldMatrix.GetColumn(c));
                foreach(var mat in mf.GetComponent<MeshRenderer>().sharedMaterials)writer.Write(mat?mat.name:"");
                writer.Flush();using var sha=System.Security.Cryptography.SHA256.Create();rows.Add(mf.name,BitConverter.ToString(sha.ComputeHash(stream.ToArray())).Replace("-","").ToLowerInvariant());
            }return rows;
        }
        static System.Collections.Generic.Dictionary<string,object> CanonicalSnapshot(string path,out System.Collections.Generic.Dictionary<string,object> detail,out System.Collections.Generic.Dictionary<string,System.Collections.Generic.Dictionary<string,System.Collections.Generic.List<Vector4>>> tangentSamples)
        {
            var rows=new System.Collections.Generic.Dictionary<string,object>();detail=new System.Collections.Generic.Dictionary<string,object>();tangentSamples=new System.Collections.Generic.Dictionary<string,System.Collections.Generic.Dictionary<string,System.Collections.Generic.List<Vector4>>>();
            // Importers may reorder vertices/triangles; compare oriented surface attributes instead.
            string F(float n){float q=Mathf.Round(n*100000f)/100000f;return (q==0?0:q).ToString("F5",System.Globalization.CultureInfo.InvariantCulture);}
            string V(Vector4 v)=>F(v.x)+","+F(v.y)+","+F(v.z)+","+F(v.w);
            foreach(var mf in AssetDatabase.LoadAssetAtPath<GameObject>(path).GetComponentsInChildren<MeshFilter>(true)){
                var m=mf.sharedMesh;var vertices=m.vertices;var normals=m.normals;var tangents=m.tangents;var colors=m.colors;
                var uv=new System.Collections.Generic.List<Vector4>[8];for(int c=0;c<8;c++){uv[c]=new System.Collections.Generic.List<Vector4>();m.GetUVs(c,uv[c]);}
                var attributes=new string[vertices.Length];
                for(int i=0;i<vertices.Length;i++)attributes[i]=V(vertices[i])+"/"+(normals.Length>i?V(normals[i]):"")+"/"+(colors.Length>i?V(colors[i]):"")+"/"+string.Join("/",uv.Select(channel=>channel.Count>i?V(channel[i]):""));
                var tangentGroups=new System.Collections.Generic.Dictionary<string,System.Collections.Generic.List<Vector4>>();
                for(int i=0;i<attributes.Length;i++){if(!tangentGroups.TryGetValue(attributes[i],out var group)){group=new System.Collections.Generic.List<Vector4>();tangentGroups.Add(attributes[i],group);}if(tangents.Length>i)group.Add(tangents[i]);}
                tangentSamples.Add(mf.name,tangentGroups);
                var surfaces=new System.Collections.Generic.List<string>();var materials=mf.GetComponent<MeshRenderer>().sharedMaterials;
                for(int sub=0;sub<m.subMeshCount;sub++){
                    if(m.GetTopology(sub)!=MeshTopology.Triangles)throw new Exception("Unexpected P1b mesh topology");var indices=m.GetIndices(sub);
                    for(int i=0;i<indices.Length;i+=3){var a=attributes[indices[i]];var b=attributes[indices[i+1]];var c=attributes[indices[i+2]];
                        string triangle=string.CompareOrdinal(a,b)<=0&&string.CompareOrdinal(a,c)<=0?a+"|"+b+"|"+c:string.CompareOrdinal(b,c)<=0?b+"|"+c+"|"+a:c+"|"+a+"|"+b;
                        surfaces.Add(materials[sub].name+":"+triangle);
                    }
                }
                string Hash(string text){using var sha=System.Security.Cryptography.SHA256.Create();return BitConverter.ToString(sha.ComputeHash(System.Text.Encoding.UTF8.GetBytes(text)));}
                string Set(System.Collections.Generic.IEnumerable<string> values)=>Hash(string.Join("|",values.OrderBy(v=>v,StringComparer.Ordinal)));
                detail[mf.name]=D.M("vertices",Set(vertices.Select(v=>V(v))),"normals",Set(normals.Select(v=>V(v))),"tangents",Set(tangents.Select(V)),"uv",Set(uv.SelectMany(ch=>ch).Select(V)),"colors",Set(colors.Select(c=>V(c))),"materials",string.Join("/",materials.Select(mat=>mat.name)),"transform",string.Join("/",Enumerable.Range(0,4).Select(c=>V(mf.transform.localToWorldMatrix.GetColumn(c)))));
                surfaces.Sort(StringComparer.Ordinal);string text=string.Join("\n",surfaces)+string.Join("/",Enumerable.Range(0,4).Select(c=>V(mf.transform.localToWorldMatrix.GetColumn(c))));
                using var sha=System.Security.Cryptography.SHA256.Create();rows.Add(mf.name,BitConverter.ToString(sha.ComputeHash(System.Text.Encoding.UTF8.GetBytes(text))).Replace("-","").ToLowerInvariant());
            }return rows;
        }
        public static string VerifyRepair()
        {
            if(BackgroundBridge.BusyReason()!=null)throw new Exception("Editor busy");
            const string temp="Assets/Wayfarer/P1bVerificationTemporary";
            if(Directory.Exists(temp)||File.Exists(temp+".meta"))throw new Exception("Temporary verification path already exists; do not overwrite");
            var stage=(System.Collections.Generic.Dictionary<string,object>)GameJson.Parse(File.ReadAllText("Automation/HabitatP1bFix/stage.json"));string backup=D.S(stage,"backup");
            if(!Path.GetFullPath(backup).StartsWith(Path.GetFullPath("Automation/Backups").TrimEnd(Path.DirectorySeparatorChar,Path.AltDirectorySeparatorChar)+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase)||BackgroundBridge.Hash(backup+"/CorridorSample.fbx")!=Hashes[0])throw new Exception("Unexpected original FBX backup");
            string beforeHash=BackgroundBridge.Hash(LabBuild.Prefab);
            try{
                AssetDatabase.CreateFolder("Assets/Wayfarer","P1bVerificationTemporary");
                string path=temp+"/Before.fbx";
                AssetDatabase.DisallowAutoRefresh();AssetDatabase.StartAssetEditing();
                try{File.Copy(backup+"/CorridorSample.fbx",path);string meta=File.ReadAllText(backup+"/CorridorSample.fbx.meta");meta=System.Text.RegularExpressions.Regex.Replace(meta,@"(?m)^guid: .*", "guid: "+Guid.NewGuid().ToString("N"));File.WriteAllText(path+".meta",meta);}
                finally{try{AssetDatabase.StopAssetEditing();}finally{AssetDatabase.AllowAutoRefresh();}}
                AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport);
                var before=CanonicalSnapshot(path,out var beforeDetails,out var beforeTangents);var after=CanonicalSnapshot(CorridorSample.Folder+"/CorridorSample.fbx",out var afterDetails,out var afterTangents);
                File.WriteAllText("Automation/HabitatP1bFix/channel-diff.json",GameJson.Serialize(D.M("before",beforeDetails,"after",afterDetails)));
                var changed=after.Keys.Where(k=>!before.ContainsKey(k)||(string)before[k]!=(string)after[k]).OrderBy(k=>k).ToArray();
                var tangentDeltas=new System.Collections.Generic.List<object>();bool tangentsPass=true;
                foreach(string name in before.Keys.Except(new[]{"Ceiling_n01173_alcove","Soffit_n01173_alcove"})){
                    float maximum=0;var aa=beforeTangents[name];var bb=afterTangents[name];
                    foreach(var pair in aa){
                        if(!bb.TryGetValue(pair.Key,out var other)||pair.Value.Count!=other.Count){maximum=float.MaxValue;break;}
                        foreach(var v in pair.Value)maximum=Mathf.Max(maximum,other.Min(w=>Vector4.Distance(v,w)));
                        foreach(var v in other)maximum=Mathf.Max(maximum,pair.Value.Min(w=>Vector4.Distance(v,w)));
                    }
                    bool valid=maximum<=.0001f;tangentsPass&=valid;tangentDeltas.Add(D.M("mesh",name,"maxVectorDelta",maximum,"pass",valid));
                }
                File.WriteAllText("Automation/HabitatP1bFix/tangent-diff.json",GameJson.Serialize(D.M("pass",tangentsPass,"tolerance",.0001f,"parts",tangentDeltas)));
                bool pass=tangentsPass&&before.Count==191&&after.Count==191&&!before.Keys.Except(after.Keys).Any()&&changed.SequenceEqual(new[]{"Ceiling_n01173_alcove","Soffit_n01173_alcove"})&&beforeHash==BackgroundBridge.Hash(LabBuild.Prefab);
                string report="Automation/HabitatP1bFix/mesh-diff.json";File.WriteAllText(report,GameJson.Serialize(D.M("pass",pass,"before",before.Count,"after",after.Count,"changed",changed,"unchanged",after.Count-changed.Length,"method","oriented triangles with positions/normals/8 UV channels/colors/materials/transforms at 1e-5; computed tangents separately matched by vertex attributes, max 1e-4; same importer settings")));
                if(!pass)throw new Exception("P1b repair changed unexpected canonical surfaces: "+report);return report;
            }finally{
                // This exact folder was proven absent and created by this invocation only.
                if(AssetDatabase.IsValidFolder(temp)&&!AssetDatabase.DeleteAsset(temp))throw new Exception("Unable to remove temporary verification import");
            }
        }
        public static string ApplyLights(string expected)
        {
            Guard(expected);var root=PrefabUtility.LoadPrefabContents(LabBuild.Prefab);
            try{
                var parts=root.GetComponentsInChildren<ShipPart>(true).ToDictionary(p=>p.sourceId);
                var model=root.transform.Find("CorridorSample");
                if(!model||model.GetComponentsInChildren<MeshRenderer>(true).Length!=191)throw new Exception("Install and extend P1b first");
                for(int i=0;i<Ids.Length;i++){
                    var t=parts[Ids[i]].transform;
                    if(Vector3.Distance(t.localPosition,Original[i])>.00001f)throw new Exception("Unexpected or already moved P1b node: "+Ids[i]);
                    // Authored translations are local; both axes must match ship space without scaling.
                    var up=root.transform.worldToLocalMatrix.MultiplyVector(t.parent.localToWorldMatrix.MultiplyVector(Vector3.up));
                    var forward=root.transform.worldToLocalMatrix.MultiplyVector(t.parent.localToWorldMatrix.MultiplyVector(Vector3.forward));
                    if(Vector3.Distance(forward,Vector3.forward)>.00001f||Vector3.Distance(up,Vector3.up)>.00001f||t.GetComponents<Collider>().Length!=0||t.childCount!=0)throw new Exception("P1b transform/collision contract changed: "+Ids[i]);
                }
                var lamp=parts["n00974"].GetComponent<Light>();var front=parts["n00958"].GetComponent<Light>();
                if(!lamp||!Mathf.Approximately(lamp.intensity,.86f)||!front||!Mathf.Approximately(front.intensity,1.05f))throw new Exception("Unexpected original P1b lamp intensity");
                string backup="Automation/Backups/habitat-p1b-lights-"+Guid.NewGuid().ToString("N");Directory.CreateDirectory(backup);
                File.Copy(LabBuild.Prefab,backup+"/Kestrel.prefab");File.Copy(LabBuild.Prefab+".meta",backup+"/Kestrel.prefab.meta");
                for(int i=0;i<Ids.Length;i++)parts[Ids[i]].transform.localPosition=Original[i]+Delta(i);
                lamp.intensity=RoomIntensity;front.intensity=ForwardIntensity;
                PrefabUtility.SaveAsPrefabAsset(root,LabBuild.Prefab);
                string report=backup+"/lights.json";
                File.WriteAllText(report,GameJson.Serialize(D.M("pass",true,"beforeHash",expected,"afterHash",BackgroundBridge.Hash(LabBuild.Prefab),"backup",backup,"roomIntensity",lamp.intensity,"forwardIntensity",front.intensity,"nodes",Ids.Select((id,i)=>(object)D.M("id",id,"y",parts[id].transform.localPosition.y,"z",parts[id].transform.localPosition.z)).ToList(),"gpuVerified",false)));
                return report;
            }finally{PrefabUtility.UnloadPrefabContents(root);}
        }
    }
}
