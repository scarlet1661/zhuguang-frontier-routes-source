using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Collections.Generic;
using UnityEngine;
using UnityEditor;
using Wayfarer.Game;
using Wayfarer.Presentation;
using Map=System.Collections.Generic.Dictionary<string,object>;

// Executes the untouched production packing and transfer implementation, only
// in the existing isolated asset snapshot. Never creates GameRoot/SaveStore.
public static class UnityCargoOracle
{
    static object Field(object o,string key)=>o.GetType().GetField(key,BindingFlags.Instance|BindingFlags.NonPublic).GetValue(o);
    static List<object> Vec(Vector3 p)=>D.A(p.x,p.y,p.z);
    static object Packing(Map data)=>CargoStandard.Plan(data).Select(b=>(object)D.M("index",b.Index,"units",b.Units,"contents",b.Contents,"cases",b.Cases.Select(c=>(object)D.M("kind",c.Kind,"role",c.Role,"good",c.Good??"","units",c.Units,"position",D.A(c.X,c.Y,-c.Z),"size",D.A(c.Width,c.Height,c.Depth))).ToList())).ToList();
    static Map Snapshot(CargoPresentation cargo,ShipPresentation ship)
    {
        var rover=(GameObject)Field(cargo,"rover");var carrier=(GameObject)Field(cargo,"carrier");
        var d=D.M("busy",cargo.Busy,"waiting",cargo.Waiting,"status",cargo.Status,"roverVisible",rover.activeSelf,"rover",Vec(rover.transform.localPosition),"carrierExists",carrier!=null,"units",Enumerable.Range(0,5).Select(i=>(object)cargo.SeatedUnits(i)).ToList(),"received",((System.Collections.ICollection)Field(cargo,"received")).Count,"lift",Field(ship,"lift"),"gate",Field(ship,"gate"),"entry",Field(ship,"entry"),"travel",Field(cargo,"travel"));
        if(carrier){d["carrierVisible"]=carrier.activeSelf;d["carrier"]=Vec(carrier.transform.localPosition);}return d;
    }
    public static void Run()
    {
        var cwd=Path.GetFullPath(Directory.GetCurrentDirectory()).Replace('\\','/');if(!cwd.EndsWith("/Starship-Unreal-Lab/Intermediate/UnityReadOnlyExport",StringComparison.Ordinal))throw new Exception("Isolated project required");
        var output=Path.GetFullPath("../../SourceData/cargo-unity-oracle.json");if(File.Exists(output))throw new Exception("Preserve existing oracle");
        var domain=(Map)GameJson.Parse(File.ReadAllText("../../SourceData/domain-unity-oracle.json"));var packing=new List<object>();var transfers=new List<object>();
        foreach(Map scenario in D.List(domain,"cases")){
            Map previous=null;foreach(Map step in D.List(scenario,"steps")){
                var current=D.Map(step,"state");packing.Add(D.M("state",current,"plan",Packing(current)));
                string op=(string)D.Get(D.Map(step,"args"),"action","");if(previous!=null&&D.B(step,"ok")&&(op=="load"||op=="deliver")&&(D.S(scenario,"name")=="contract-relief"||D.S(scenario,"name")=="contract-bulk"))transfers.Add(D.M("name",D.S(scenario,"name")+"-"+op,"before",previous,"after",current));previous=current;
            }
        }
        var root=PrefabUtility.LoadPrefabContents("Assets/Wayfarer/Generated/Kestrel.prefab");var owner=new GameObject("Cargo oracle");var player=new GameObject("Synthetic obstacle");
        try{
            var ship=root.AddComponent<ShipPresentation>();ship.motionData=AssetDatabase.LoadAssetAtPath<TextAsset>("Assets/Wayfarer/World/world-presentation.json");ship.Bind(root.transform);ship.Player=null;
            foreach(Map transfer in transfers){
                var cargo=owner.AddComponent<CargoPresentation>();cargo.palletPrototypes=AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Wayfarer/World/PayloadPrototypes.prefab");cargo.casePrototypes=AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Wayfarer/World/CasePrototypes.prefab");cargo.roverPrefab=AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Wayfarer/World/CargoRover.prefab");cargo.font=AssetDatabase.LoadAssetAtPath<Font>("Assets/Wayfarer/Fonts/NotoSansSC.ttf");if(!cargo.font)throw new Exception("Original font missing");cargo.Bind(root.transform,ship);cargo.Sync(D.Map(transfer,"before"));cargo.Enqueue(D.Map(transfer,"before"),D.Map(transfer,"after"),false);
                var frames=new List<object>();for(int i=0;i<6000&&cargo.Busy;i++){
                    bool ready=i>=8;if(i==0||i==8)ship.SetDocked(ready,true);Vector3? obstacle=i<16?new Vector3(28,-1.635f,0):i>=60&&i<85?new Vector3(6.44f,0,0):(Vector3?)null;
                    cargo.Player=obstacle.HasValue?player.transform:null;if(obstacle.HasValue)player.transform.position=obstacle.Value;cargo.Tick(.1f);var frame=D.M("delta",.1f,"ready",ready,"snapshot",Snapshot(cargo,ship));if(obstacle.HasValue)frame["crew"]=Vec(obstacle.Value);
                    if(i%10==0||!cargo.Busy){var poses=new List<object>();foreach(var part in ((GameObject)Field(cargo,"rover")).GetComponentsInChildren<Wayfarer.ShipPart>(true)){var m=part.transform.localToWorldMatrix;var values=new List<object>();for(int row=0;row<4;row++)for(int col=0;col<4;col++)values.Add(m[row,col]);poses.Add(D.M("id",part.sourceId,"world",values));}frame["roverPoses"]=poses;}
                    frames.Add(frame);
                }if(cargo.Busy)throw new Exception("Source transfer timeout");transfer["frames"]=frames;cargo.Finish(D.Map(transfer,"after"));UnityEngine.Object.DestroyImmediate(cargo);
                foreach(Transform child in owner.transform.Cast<Transform>().ToArray())UnityEngine.Object.DestroyImmediate(child.gameObject);
            }
            File.WriteAllText(output,GameJson.Serialize(D.M("task","MAIN-131-P3-cargo","packing",packing,"transfers",transfers,"saveFilesAccessed",false)));
            Debug.Log("WAYFARER_CARGO_ORACLE_OK packing="+packing.Count+" transfers="+transfers.Count);
        }finally{UnityEngine.Object.DestroyImmediate(owner);UnityEngine.Object.DestroyImmediate(player);PrefabUtility.UnloadPrefabContents(root);}
    }
}
