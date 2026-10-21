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
    // Fixed-scope cockpit lighting, authored in two steps. Colour, shadows/render mode (asserted by the packaged run),
    // enabled state, scale and every other light and node stay as they are.
    // CL-111 (Built-in): intensity/range only, more reach for the key, trimmed aft fill, dash glow reaching the worktops.
    // CL-112 (URP linear intensity, inverse-square falloff):
    //   n01261 key sat 12.5 cm under the roof and blew out a ~35 cm patch; it becomes a downward wide spot at the same
    //          place (like the corridor's room lamps), so the roof and the upper windscreen get no direct key light.
    //   n02177 aft fill drops 0.22 m so the roof above it stays below clipping while it still lifts the roof and corners.
    //   n01262 dash glow sat 15 cm in front of the centre screen face and washed it out; it moves behind the screen
    //          housing (it casts no shadow, so it still reaches the dash top and helm) and the screen keeps its contrast.
    public static class CockpitLighting
    {
        public struct State {public LightType type;public Vector3 position,euler;public float intensity,range,spotAngle,innerSpotAngle;}
        static State Point(Vector3 p,float i,float r)=>new State{type=LightType.Point,position=p,euler=Vector3.zero,intensity=i,range=r};
        public static readonly (string id,State previous,State next)[] Plan={
            ("n01261",Point(new Vector3(0,2.3f,6.6f),.66f,5f),new State{type=LightType.Spot,position=new Vector3(0,2.3f,6.6f),euler=new Vector3(90,0,0),intensity=1f,range=5f,spotAngle=150,innerSpotAngle=100}),
            ("n02177",Point(new Vector3(0,2.22f,5.4f),.48f,4.6f),Point(new Vector3(0,2f,5.4f),.7f,4.6f)),
            ("n01262",Point(new Vector3(0,1.45f,8.4f),.2f,2.4f),Point(new Vector3(0,1.45f,8.8f),.3f,2.6f))};
        static bool Matches(Light l,State s)=>l.type==s.type&&Vector3.Distance(l.transform.localPosition,s.position)<.001f&&Quaternion.Angle(l.transform.localRotation,Quaternion.Euler(s.euler))<.01f
            &&Mathf.Abs(l.intensity-s.intensity)<.001f&&Mathf.Abs(l.range-s.range)<.001f&&(s.type!=LightType.Spot||Mathf.Abs(l.spotAngle-s.spotAngle)<.01f&&Mathf.Abs(l.innerSpotAngle-s.innerSpotAngle)<.01f);
        static string Describe(Light l)=>l.type+" "+l.transform.localPosition.ToString("F3")+" "+l.transform.localEulerAngles.ToString("F1")+" "+l.intensity+"/"+l.range+(l.type==LightType.Spot?" "+l.spotAngle+"/"+l.innerSpotAngle:"");
        // Everything except the planned lights' position/rotation/type/intensity/range/cone: node transforms, meshes,
        // colliders and all other light settings.
        static string Protected(GameObject root)=>string.Join("\n",root.GetComponentsInChildren<ShipPart>(true).OrderBy(p=>p.sourceId).Select(p=>{
            var t=p.transform;var mf=p.GetComponent<MeshFilter>();var l=p.GetComponent<Light>();bool planned=Plan.Any(x=>x.id==p.sourceId);
            return p.sourceId+"|"+(planned?"":JsonUtility.ToJson(t.localPosition)+JsonUtility.ToJson(t.localRotation))+JsonUtility.ToJson(t.localScale)+p.gameObject.activeSelf+"|"+
                (mf?AssetDatabase.GetAssetPath(mf.sharedMesh):"")+"|"+string.Join(";",p.GetComponents<Collider>().Select(c=>EditorJsonUtility.ToJson(c)))+"|"+
                (l?l.color+"/"+l.shadows+"/"+l.renderMode+"/"+l.enabled+"/"+(planned?"":l.type+"/"+l.intensity+"/"+l.range+"/"+l.spotAngle):"");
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
                    if(!parts.ContainsKey(p.id)||!parts[p.id].TryGetComponent(out light))throw new Exception("Cockpit light missing: "+p.id);
                    bool previous=Matches(light,p.previous),applied=Matches(light,p.next);string was=Describe(light);
                    if(repair&&!previous)throw new Exception(p.id+" is not at its recorded CL-111 state ("+was+"); refusing to overwrite");
                    if(repair){
                        light.type=p.next.type;light.transform.localPosition=p.next.position;light.transform.localRotation=Quaternion.Euler(p.next.euler);
                        light.intensity=p.next.intensity;light.range=p.next.range;
                        if(p.next.type==LightType.Spot){light.spotAngle=p.next.spotAngle;light.innerSpotAngle=p.next.innerSpotAngle;}
                    }
                    rows.Add(D.M("id",p.id,"before",was,"after",Describe(light),"shadows",light.shadows.ToString(),"alreadyApplied",applied));
                }
                bool preserved=Protected(root)==before;
                if(repair){
                    if(!preserved)throw new Exception("Protected nodes, collision or other light settings changed");
                    if(!Plan.All(p=>Matches(parts[p.id].GetComponent<Light>(),p.next)))throw new Exception("Planned light state not reached");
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
            return Plan.All(p=>parts.ContainsKey(p.id)&&parts[p.id].TryGetComponent<Light>(out var l)&&Matches(l,p.next));
        }
        // Authored value for lights this tool owns (AppearanceRepair compares every other light with the original export).
        public static bool TryExpected(string id,out State state)
        {
            foreach(var p in Plan)if(p.id==id){state=p.next;return true;}
            state=default;return false;
        }
    }
}
