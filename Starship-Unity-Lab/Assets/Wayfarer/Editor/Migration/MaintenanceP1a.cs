using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using Wayfarer.Game;
using Wayfarer.Presentation;

namespace Wayfarer.Editor
{
    // MAIN-116: install exactly Claude's P1a delivery; never author or regenerate visual assets.
    public static class MaintenanceP1a
    {
        const string Staging="../Starship-Interior/artifacts/exterior-plan-v114/p1a/staging/";
        static readonly string[] Files={"CorridorSample.fbx","manifest.json"};
        static readonly string[] Hashes={"bbb685a06e030717decc19c0d7e79ecac07ddc4e46c0ceB62f6b23d8e0fe4716","41e41a7ca8d04febd2ca656140087830a1f7ff0224bb4e9669e88c0bc380a879"};
        static readonly string[] Ids={"n01020","n01021","n01022"};
        static readonly Vector3[] Original={new Vector3(-.62f,2.854f,-8.5f),new Vector3(.62f,2.854f,-8.5f),new Vector3(0,2.6599998f,-8.5f)};
        public const float Intensity=.94f*.685f;
        static void Guard(string expected)
        {
            if(BackgroundBridge.BusyReason()!=null)throw new Exception("Editor busy: "+BackgroundBridge.BusyReason());
            if(string.IsNullOrEmpty(expected)||!string.Equals(expected,BackgroundBridge.Hash(LabBuild.Prefab),StringComparison.OrdinalIgnoreCase))throw new Exception("Stale P1a prefab hash");
            if(EditorUtility.IsDirty(AssetDatabase.LoadMainAssetAtPath(LabBuild.Prefab)))throw new Exception("Unsaved ship prefab edits");
        }
        public static string Stage(string expected)
        {
            Guard(expected);
            for(int i=0;i<Files.Length;i++){
                if(!string.Equals(BackgroundBridge.Hash(Staging+Files[i]),Hashes[i],StringComparison.OrdinalIgnoreCase))throw new Exception("P1a delivery hash mismatch: "+Files[i]);
                if(EditorUtility.IsDirty(AssetDatabase.LoadMainAssetAtPath(CorridorSample.Folder+"/"+Files[i])))throw new Exception("Unsaved P1a asset: "+Files[i]);
            }
            if(BackgroundBridge.Hash(Staging+"codex-moves.json")!="53f0107580ab844c76220cd45114f9a74156b84916d2fa400e214d8234c766b8")throw new Exception("P1a moves changed");
            var old=JsonUtility.FromJson<CorridorSample.Manifest>(File.ReadAllText(CorridorSample.Folder+"/manifest.json"));
            var next=JsonUtility.FromJson<CorridorSample.Manifest>(File.ReadAllText(Staging+"manifest.json"));
            if(old.meshCount!=170||next.meshCount!=185||next.replaced.Length!=155||old.replaced.Except(next.replaced).Any())throw new Exception("P1a manifest baseline mismatch or already installed");
            string backup="Automation/Backups/maintenance-p1a-pair-"+Guid.NewGuid().ToString("N");Directory.CreateDirectory(backup);
            foreach(string f in Files){File.Copy(CorridorSample.Folder+"/"+f,backup+"/"+f);File.Copy(CorridorSample.Folder+"/"+f+".meta",backup+"/"+f+".meta");}
            File.Copy(LabBuild.Prefab,backup+"/Kestrel.prefab");
            // Both writes occur on one editor callback while imports and auto-refresh are suspended.
            // On IO failure restore the pair before imports resume; never touch existing GUID metadata.
            AssetDatabase.DisallowAutoRefresh();AssetDatabase.StartAssetEditing();
            try{
                try{
                    foreach(string f in Files)File.Copy(Staging+f,CorridorSample.Folder+"/"+f,true);
                    for(int i=0;i<Files.Length;i++)if(!string.Equals(BackgroundBridge.Hash(CorridorSample.Folder+"/"+Files[i]),Hashes[i],StringComparison.OrdinalIgnoreCase))throw new Exception("P1a copy hash mismatch");
                }catch{foreach(string f in Files)File.Copy(backup+"/"+f,CorridorSample.Folder+"/"+f,true);throw;}
            }finally{try{AssetDatabase.StopAssetEditing();}finally{AssetDatabase.AllowAutoRefresh();}}
            string report=backup+"/stage.json";
            File.WriteAllText(report,GameJson.Serialize(D.M("pass",true,"backup",backup,"meshCount",next.meshCount,"replaced",next.replaced.Length,"prefabUnchanged",string.Equals(BackgroundBridge.Hash(LabBuild.Prefab),expected,StringComparison.OrdinalIgnoreCase),"metaPreserved",Files.All(f=>BackgroundBridge.Hash(CorridorSample.Folder+"/"+f+".meta")==BackgroundBridge.Hash(backup+"/"+f+".meta")))));
            return report;
        }
        public static string ApplyLights(string expected)
        {
            Guard(expected);var root=PrefabUtility.LoadPrefabContents(LabBuild.Prefab);
            try{
                var parts=root.GetComponentsInChildren<ShipPart>(true).ToDictionary(p=>p.sourceId);
                var model=root.transform.Find("CorridorSample");
                if(!model||model.GetComponentsInChildren<MeshRenderer>(true).Length!=185)throw new Exception("Install and extend P1a first");
                for(int i=0;i<Ids.Length;i++){
                    var t=parts[Ids[i]].transform;
                    if(Vector3.Distance(t.localPosition,Original[i])>.00001f)throw new Exception("Unexpected or already moved P1a node: "+Ids[i]);
                    // dY is local; confirm parent maps local up to ship up without scaling.
                    var up=root.transform.worldToLocalMatrix.MultiplyVector(t.parent.localToWorldMatrix.MultiplyVector(Vector3.up));
                    if(Vector3.Distance(up,Vector3.up)>.00001f||t.GetComponents<Collider>().Length!=0||t.childCount!=0)throw new Exception("P1a transform/collision contract changed: "+Ids[i]);
                }
                var lamp=parts["n01022"].GetComponent<Light>();
                if(!lamp||!Mathf.Approximately(lamp.intensity,.94f))throw new Exception("Unexpected original P1a lamp intensity");
                string backup="Automation/Backups/maintenance-p1a-lights-"+Guid.NewGuid().ToString("N");Directory.CreateDirectory(backup);
                File.Copy(LabBuild.Prefab,backup+"/Kestrel.prefab");File.Copy(LabBuild.Prefab+".meta",backup+"/Kestrel.prefab.meta");
                for(int i=0;i<Ids.Length;i++)parts[Ids[i]].transform.localPosition=Original[i]+Vector3.down*.465f;
                lamp.intensity=Intensity;
                PrefabUtility.SaveAsPrefabAsset(root,LabBuild.Prefab);
                string report=backup+"/lights.json";
                File.WriteAllText(report,GameJson.Serialize(D.M("pass",true,"beforeHash",expected,"afterHash",BackgroundBridge.Hash(LabBuild.Prefab),"backup",backup,"intensity",lamp.intensity,"nodes",Ids.Select((id,i)=>(object)D.M("id",id,"y",parts[id].transform.localPosition.y)).ToList(),"gpuVerified",false)));
                return report;
            }finally{PrefabUtility.UnloadPrefabContents(root);}
        }
    }
}
