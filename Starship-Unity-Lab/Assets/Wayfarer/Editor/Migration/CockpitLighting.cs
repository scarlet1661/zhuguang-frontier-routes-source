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
    // CL-111: fixed-scope cockpit light levels. Only intensity and range of the three cockpit point lights change:
    // a little more reach for the overhead key so the side consoles and footwells are not dead black, the aft fill
    // trimmed so the door end does not out-shine the helm, and the dash glow behind the centre screen reaching the
    // worktops. Type, colour, shadows/render mode (asserted by the packaged run), position and every other light stay.
    public static class CockpitLighting
    {
        public static readonly (string id,float oldIntensity,float oldRange,float intensity,float range)[] Plan={
            ("n01261",.6f,4f,.66f,5f),("n02177",.52f,3.8f,.48f,4.6f),("n01262",.13f,1.8f,.2f,2.4f)};
        // Everything except the planned lights' intensity/range: node transforms, meshes, colliders, all other light settings.
        static string Protected(GameObject root)=>string.Join("\n",root.GetComponentsInChildren<ShipPart>(true).OrderBy(p=>p.sourceId).Select(p=>{
            var t=p.transform;var mf=p.GetComponent<MeshFilter>();var l=p.GetComponent<Light>();bool planned=Plan.Any(x=>x.id==p.sourceId);
            return p.sourceId+"|"+JsonUtility.ToJson(t.localPosition)+JsonUtility.ToJson(t.localRotation)+JsonUtility.ToJson(t.localScale)+p.gameObject.activeSelf+"|"+
                (mf?AssetDatabase.GetAssetPath(mf.sharedMesh):"")+"|"+string.Join(";",p.GetComponents<Collider>().Select(c=>EditorJsonUtility.ToJson(c)))+"|"+
                (l?l.type+"/"+l.color+"/"+l.shadows+"/"+l.renderMode+"/"+l.enabled+"/"+(planned?"":l.intensity+"/"+l.range):"");
        }));
        public static string Run(string expected,bool repair)
        {
            string path=LabBuild.Prefab;
            if(repair&&(string.IsNullOrEmpty(expected)||!string.Equals(expected,BackgroundBridge.Hash(path),StringComparison.OrdinalIgnoreCase)))throw new Exception("Stale ship prefab hash");
            if(repair&&EditorUtility.IsDirty(AssetDatabase.LoadMainAssetAtPath(path)))throw new Exception("Unsaved ship prefab edits");
            string run=Guid.NewGuid().ToString("N"),dir="Automation/CockpitLighting/"+run,backup="";Directory.CreateDirectory(dir);
            string beforeHash=BackgroundBridge.Hash(path);
            var root=PrefabUtility.LoadPrefabContents(path);
            try{
                var parts=root.GetComponentsInChildren<ShipPart>(true).ToDictionary(p=>p.sourceId);string before=Protected(root);var rows=new List<object>();
                foreach(var p in Plan){
                    Light light=null;
                    if(!parts.ContainsKey(p.id)||!parts[p.id].TryGetComponent(out light)||light.type!=LightType.Point)throw new Exception("Cockpit point light missing: "+p.id);
                    bool original=Mathf.Abs(light.intensity-p.oldIntensity)<.001f&&Mathf.Abs(light.range-p.oldRange)<.001f;
                    bool applied=Mathf.Abs(light.intensity-p.intensity)<.001f&&Mathf.Abs(light.range-p.range)<.001f;
                    if(repair&&!original)throw new Exception(p.id+" is not at its recorded level ("+light.intensity+"/"+light.range+"); refusing to overwrite");
                    rows.Add(D.M("id",p.id,"intensityBefore",(double)light.intensity,"rangeBefore",(double)light.range,"shadows",light.shadows.ToString(),"applied",applied));
                    if(repair){light.intensity=p.intensity;light.range=p.range;}
                }
                bool preserved=Protected(root)==before;
                if(repair){
                    if(!preserved)throw new Exception("Protected nodes, collision or other light settings changed");
                    backup="Automation/Backups/cockpit-lighting-"+run;Directory.CreateDirectory(backup);
                    File.Copy(path,backup+"/Kestrel.prefab");File.Copy(path+".meta",backup+"/Kestrel.prefab.meta");
                    PrefabUtility.SaveAsPrefabAsset(root,path);
                }
                string report=dir+"/result.json";
                File.WriteAllText(report,GameJson.Serialize(D.M("repair",repair,"backup",backup,"rows",rows,"protectedStateUnchanged",preserved,"beforeHash",beforeHash,"afterHash",BackgroundBridge.Hash(path),"gpuVerified",false)));
                return report;
            }finally{PrefabUtility.UnloadPrefabContents(root);}
        }
        public static bool Applied(GameObject root)
        {
            var parts=root.GetComponentsInChildren<ShipPart>(true).ToDictionary(p=>p.sourceId);
            return Plan.All(p=>parts.ContainsKey(p.id)&&parts[p.id].TryGetComponent<Light>(out var l)&&Mathf.Abs(l.intensity-p.intensity)<.001f&&Mathf.Abs(l.range-p.range)<.001f);
        }
    }
}
