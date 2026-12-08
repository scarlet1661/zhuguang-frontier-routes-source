using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using Wayfarer.Game;
using Map=System.Collections.Generic.Dictionary<string,object>;

namespace Wayfarer.Editor
{
    public static partial class DrivesP4a
    {
        const string FixSource="../Starship-Interior/artifacts/exterior-plan-v114/p4a-fix/staging/";
        const string FixFolder="Assets/Wayfarer/Art/DrivesP4aReviewFix";
        const string FixEvidence=Evidence+"fix/";
        const string FixFbx="dac8dd31c2a7805bd4453ae96c5280c73aa5755463fbc6ede25894361ae8eda9";
        const string FixManifest="7adac35aeb27e5233ab1392954e97ca6834a33b52d6857ed729b66bf1ef8c969";
        const string FixBlend="ba70ac22276c52faf5e816d9a5e4ba223abf82dbef56dcf8e917746bab9e19d1";
        static void FixPair(string folder)
        {
            if(BackgroundBridge.Hash(folder+"/KestrelDrivesP4a.fbx")!=FixFbx||BackgroundBridge.Hash(folder+"/manifest.json")!=FixManifest)throw new Exception("P4a-fix pair changed");
        }
        public static string StageFix(string expected)
        {
            Guard(expected);FixPair(FixSource.TrimEnd('/'));Delivery(Folder+"/");
            if(Directory.Exists(FixFolder))throw new Exception("Fix review assets already exist; inspect instead");
            Directory.CreateDirectory(FixEvidence);
            AssetDatabase.DisallowAutoRefresh();AssetDatabase.StartAssetEditing();
            try{
                Directory.CreateDirectory(FixFolder);
                foreach(string f in new[]{"KestrelDrivesP4a.fbx","manifest.json"})File.Copy(FixSource+f,FixFolder+"/"+f);
                string meta=File.ReadAllText(Folder+"/KestrelDrivesP4a.fbx.meta");
                meta=System.Text.RegularExpressions.Regex.Replace(meta,@"(?m)^guid: .*","guid: "+Guid.NewGuid().ToString("N"));
                File.WriteAllText(FixFolder+"/KestrelDrivesP4a.fbx.meta",meta);
            }finally{try{AssetDatabase.StopAssetEditing();}finally{AssetDatabase.AllowAutoRefresh();}}
            return "P4a-fix staged for native comparison; playable prefab unchanged";
        }
        static object FixGeometry(Transform ship,MeshFilter mf)
        {
            var (v,t)=ShipMesh(ship,mf);var mesh=mf.sharedMesh;
            using var data=MeshUtility.AcquireReadOnlyMeshData(mesh);
            using var ns=new Unity.Collections.NativeArray<Vector3>(data[0].vertexCount,Unity.Collections.Allocator.Temp);
            using var uv=new Unity.Collections.NativeArray<Vector2>(data[0].vertexCount,Unity.Collections.Allocator.Temp);
            data[0].GetNormals(ns);bool hasUv=mesh.HasVertexAttribute(UnityEngine.Rendering.VertexAttribute.TexCoord0);if(hasUv)data[0].GetUVs(0,uv);
            AssetDatabase.TryGetGUIDAndLocalFileIdentifier(mesh,out string guid,out long fileId);
            var r=mf.GetComponent<MeshRenderer>();
            return D.M("name",mf.name,"vertices",v.Select(V).ToList(),"triangles",t,"normals",ns.ToArray().Select(V).ToList(),"uv",hasUv?uv.ToArray().Select(p=>D.A(p.x,p.y)).ToList():null,"submeshCounts",Enumerable.Range(0,mesh.subMeshCount).Select(i=>(int)mesh.GetIndexCount(i)).ToArray(),"materials",r.sharedMaterials.Select(m=>m.name).ToArray(),"fileId",fileId,"guid",guid);
        }
        // Read native mesh streams, including Unity's generated subasset identities, in an
        // isolated prefab fixture. Never modify the open scene or the playable prefab.
        public static string InspectFix(string expected,bool installed=false)
        {
            Guard(expected);FixPair(installed?Folder:FixFolder);
            string file=FixEvidence+(installed?"installed-native.json":"candidate-native.json");
            if(File.Exists(file))throw new Exception("Native evidence exists; do not overwrite");
            var ship=PrefabUtility.LoadPrefabContents(LabBuild.Prefab);
            try{
                var old=ship.transform.Find("DrivesP4a");if(!old)throw new Exception("Installed drives missing");
                var target=old;
                if(!installed){
                    var asset=AssetDatabase.LoadAssetAtPath<GameObject>(FixFolder+"/KestrelDrivesP4a.fbx");if(!asset)throw new Exception("Refresh fix assets first");
                    var go=(GameObject)PrefabUtility.InstantiatePrefab(asset,ship.transform);target=go.transform;
                    target.localPosition=old.localPosition;target.localRotation=old.localRotation;target.localScale=old.localScale;
                }
                object Nodes(Transform model)=>model.GetComponentsInChildren<Transform>(true).Where(t=>t!=model).Select(t=>D.M("name",t.name,"parent",t.parent==model?"root":t.parent.name,"position",V(t.localPosition),"rotation",JsonUtility.ToJson(t.localRotation),"scale",V(t.localScale))).ToArray();
                var hull=ship.transform.Find("ExteriorP2").GetComponentsInChildren<MeshFilter>().Single(m=>m.name=="Hull_Main");
                bool components=target.GetComponentsInChildren<Component>(true).All(c=>c is Transform||c is MeshFilter||c is MeshRenderer);
                if(!components)throw new Exception("Unexpected imported behaviours or collision");
                var geometry=target.GetComponentsInChildren<MeshFilter>().Select(m=>FixGeometry(ship.transform,m)).ToArray();
                File.WriteAllText(file,GameJson.Serialize(D.M("pass",true,"prefabHash",expected.ToLowerInvariant(),"fbxHash",FixFbx,"manifestHash",FixManifest,"installed",installed,"candidate",geometry,"original",installed?null:old.GetComponentsInChildren<MeshFilter>().Select(m=>FixGeometry(ship.transform,m)).ToArray(),"candidateNodes",Nodes(target),"originalNodes",installed?null:Nodes(old),"hull",FixGeometry(ship.transform,hull),"prefabUnchanged",BackgroundBridge.Hash(LabBuild.Prefab)==expected.ToLowerInvariant(),"gpuVerified",false)));
                return file;
            }finally{PrefabUtility.UnloadPrefabContents(ship);}
        }
        public static string InstallFix(string expected)
        {
            Guard(expected);FixPair(FixSource.TrimEnd('/'));FixPair(FixFolder);Delivery(Folder+"/");
            var gate=GameJson.Parse(File.ReadAllText(FixEvidence+"acceptance.json")) as Map;
            if(!D.B(gate,"pass")||D.S(gate,"prefabHash")!=expected.ToLowerInvariant()||D.S(gate,"fbxHash")!=FixFbx||D.S(gate,"manifestHash")!=FixManifest)throw new Exception("Fix acceptance missing or stale");
            foreach(string name in new[]{"candidate-native.json","support-audit.json"})if(BackgroundBridge.Hash(FixEvidence+name)!=D.S(D.Map(gate,"reports"),name))throw new Exception("Fix acceptance evidence changed: "+name);
            const string art="ArtSource/Exterior/KestrelExterior.blend";
            if(BackgroundBridge.Hash(art)!="816387b6475887493658c383e39f7cb0e1e0556de943adb91f0f50b8c9be955c"||BackgroundBridge.Hash(FixSource+"source/KestrelExterior.blend")!=FixBlend)throw new Exception("Editable source changed");
            foreach(var asset in AssetDatabase.LoadAllAssetsAtPath(Folder+"/KestrelDrivesP4a.fbx"))if(EditorUtility.IsDirty(asset))throw new Exception("Unsaved drive asset");
            foreach(var asset in AssetDatabase.LoadAllAssetsAtPath(Folder+"/manifest.json"))if(EditorUtility.IsDirty(asset))throw new Exception("Unsaved manifest");
            string backup="Automation/Backups/drives-p4a-fix-"+Guid.NewGuid().ToString("N");Directory.CreateDirectory(backup);
            string[] paths={Folder+"/KestrelDrivesP4a.fbx",Folder+"/manifest.json",Folder+"/KestrelDrivesP4a.fbx.meta",Folder+"/manifest.json.meta",art,"ArtSource/Exterior/README.md"};
            foreach(var p in paths)File.Copy(p,backup+"/"+Path.GetFileName(p));
            // Both imported files exist before import resumes; restore the backed-up
            // pair if either write fails. Keep GUIDs, prefab overrides and colliders.
            AssetDatabase.DisallowAutoRefresh();AssetDatabase.StartAssetEditing();
            try{
                try{
                    File.Copy(FixSource+"KestrelDrivesP4a.fbx",paths[0],true);
                    File.Copy(FixSource+"manifest.json",paths[1],true);
                    File.Copy(FixSource+"source/KestrelExterior.blend",art,true);
                }catch{foreach(var p in new[]{paths[0],paths[1],art})File.Copy(backup+"/"+Path.GetFileName(p),p,true);throw;}
            }finally{try{AssetDatabase.StopAssetEditing();}finally{AssetDatabase.AllowAutoRefresh();}}
            File.WriteAllText(FixEvidence+"install.json",GameJson.Serialize(D.M("pass",true,"prefabHash",expected.ToLowerInvariant(),"prefabUnchanged",BackgroundBridge.Hash(LabBuild.Prefab)==expected.ToLowerInvariant(),"fbxHash",BackgroundBridge.Hash(paths[0]),"manifestHash",BackgroundBridge.Hash(paths[1]),"blendHash",BackgroundBridge.Hash(art),"backup",backup,"desktopUpdated",false,"saveAccess",false,"gpuVerified",false)));
            return FixEvidence+"install.json";
        }
    }
}
