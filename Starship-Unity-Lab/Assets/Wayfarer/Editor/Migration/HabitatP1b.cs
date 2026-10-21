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
        public static string Stage(string expected)
        {
            Guard(expected);
            for(int i=0;i<Files.Length;i++){
                if(!string.Equals(BackgroundBridge.Hash(Staging+Files[i]),Hashes[i],StringComparison.OrdinalIgnoreCase))throw new Exception("P1b delivery hash mismatch: "+Files[i]);
                if(EditorUtility.IsDirty(AssetDatabase.LoadMainAssetAtPath(CorridorSample.Folder+"/"+Files[i])))throw new Exception("Unsaved P1b asset: "+Files[i]);
            }
            if(BackgroundBridge.Hash(Staging+"codex-moves.json")!="2c46b5fdf3245c6161395412ec47c380b81ade3d4dce32f103745696808cecee")throw new Exception("P1b moves changed");
            var old=JsonUtility.FromJson<CorridorSample.Manifest>(File.ReadAllText(CorridorSample.Folder+"/manifest.json"));
            var next=JsonUtility.FromJson<CorridorSample.Manifest>(File.ReadAllText(Staging+"manifest.json"));
            if(old.meshCount!=185||next.meshCount!=191||next.replaced.Length!=161||old.replaced.Except(next.replaced).Any())throw new Exception("P1b manifest baseline mismatch or already installed");
            string backup="Automation/Backups/habitat-p1b-pair-"+Guid.NewGuid().ToString("N");Directory.CreateDirectory(backup);
            foreach(string f in Files){File.Copy(CorridorSample.Folder+"/"+f,backup+"/"+f);File.Copy(CorridorSample.Folder+"/"+f+".meta",backup+"/"+f+".meta");}
            File.Copy(LabBuild.Prefab,backup+"/Kestrel.prefab");
            // Both writes occur on one editor callback while imports and auto-refresh are suspended.
            // On IO failure restore the pair before imports resume; never touch existing GUID metadata.
            AssetDatabase.DisallowAutoRefresh();AssetDatabase.StartAssetEditing();
            try{
                try{
                    foreach(string f in Files)File.Copy(Staging+f,CorridorSample.Folder+"/"+f,true);
                    for(int i=0;i<Files.Length;i++)if(!string.Equals(BackgroundBridge.Hash(CorridorSample.Folder+"/"+Files[i]),Hashes[i],StringComparison.OrdinalIgnoreCase))throw new Exception("P1b copy hash mismatch");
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
