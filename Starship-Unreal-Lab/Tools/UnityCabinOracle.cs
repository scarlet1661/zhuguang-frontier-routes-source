using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Collections.Generic;
using UnityEngine;
using UnityEditor;
using Wayfarer;
using Wayfarer.Game;
using Wayfarer.Presentation;
using Wayfarer.ApplicationModel;
using Map=System.Collections.Generic.Dictionary<string,object>;


// Loads only the existing isolated prefabs. GameRoot.Start/Initialize and all
// persistence are deliberately excluded; all sessions are synthetic in memory.
public static class UnityCabinOracle
{
    static void Set(object o,string n,object value)=>o.GetType().GetProperty(n).SetValue(o,value);
    static string PathOf(Transform t){return t.parent?PathOf(t.parent)+"/"+t.name:t.name;}
    static string SourceOf(Transform t){for(;t;t=t.parent){var p=t.GetComponent<ShipPart>();if(p&&!string.IsNullOrEmpty(p.sourceId))return p.sourceId;}return "";}
    static List<object> Matrix(Transform t){var m=t.localToWorldMatrix;return Enumerable.Range(0,16).Select(i=>(object)m[i/4,i%4]).ToList();}
    public static void Run()
    {
        var cwd=Path.GetFullPath(Directory.GetCurrentDirectory()).Replace('\\','/');if(!cwd.EndsWith("/Starship-Unreal-Lab/Intermediate/UnityReadOnlyExport",StringComparison.Ordinal))throw new Exception("Isolated snapshot required");
        string output="../../SourceData/cabin-unity-oracle.json";if(File.Exists(output))throw new Exception("Preserve previous oracle");
        var ship=UnityEngine.Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Wayfarer/Generated/Kestrel.prefab"));ship.name="Kestrel";var fixtures=UnityEngine.Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Wayfarer/World/MissionFixtures.prefab"));fixtures.name="MissionFixtures";var owner=new GameObject("Cabin oracle");owner.SetActive(false);
        try{
            var game=owner.AddComponent<GameRoot>();game.enabled=false;game.Ship=ship.transform;game.Fixtures=fixtures.transform;
            var mechanism=owner.AddComponent<ShipPresentation>();mechanism.motionData=AssetDatabase.LoadAssetAtPath<TextAsset>("Assets/Wayfarer/World/world-presentation.json");
            ship.transform.SetParent(owner.transform,false);fixtures.transform.SetParent(owner.transform,false);mechanism.Bind(owner.transform);game.Mechanism=mechanism;
            var cargo=owner.AddComponent<CargoPresentation>();cargo.palletPrototypes=AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Wayfarer/World/PayloadPrototypes.prefab");cargo.casePrototypes=AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Wayfarer/World/CasePrototypes.prefab");cargo.roverPrefab=AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Wayfarer/World/CargoRover.prefab");cargo.font=AssetDatabase.LoadAssetAtPath<Font>("Assets/Wayfarer/Fonts/NotoSansSC.ttf");cargo.Bind(ship.transform,mechanism);game.Cargo=cargo;
            var labels=new List<object>();for(int i=0;i<5;i++){var part=mechanism.Resolve("fixture/_Label3D_"+(86+i));var text=part.GetComponentInChildren<TextMesh>(true);text.text="0 / "+CargoStandard.BayCapacity[i]+" U";var b=text.GetComponent<Renderer>().localBounds;
                labels.Add(D.M("key","bay"+i,"path",PathOf(text.transform).Substring(owner.name.Length+1),"matrix",Matrix(text.transform),"size",D.A(b.size.x,b.size.y,b.size.z),"center",D.A(b.center.x,b.center.y,b.center.z),"color",D.A(text.color.r,text.color.g,text.color.b,text.color.a),"text",text.text));}
            var domain=(Map)GameJson.Parse(File.ReadAllText("../../SourceData/domain-unity-oracle.json"));var states=new List<object>();CabinStatusPresentation cabin=null;
            foreach(Map scenario in D.List(domain,"cases"))foreach(Map step in D.List(scenario,"steps")){
                var data=D.Map(step,"state");var session=new GameSession(data,_=>true,new System.Random(0));Set(game,"Session",session);Set(game,"Flight",new FlightController(session));cargo.Sync(data);mechanism.SetUpgrades(Economy.Level(session.EconomyData,"hold"),Economy.Level(session.EconomyData,"insulation"),Economy.Level(session.EconomyData,"reliability"));
                if(!cabin){cabin=owner.AddComponent<CabinStatusPresentation>();cabin.Bind(game);}cabin.Tick(10);
                var handles=fixtures.GetComponentsInChildren<Transform>(true).Where(t=>t.Find("LatchLever")!=null).Select(t=>(object)D.M("path",PathOf(t).Substring(owner.name.Length+1),"matrix",Matrix(t))).ToList();
                var texts=owner.GetComponentsInChildren<TextMesh>(true).Where(t=>PathOf(t.transform).Contains("CargoBerths")||new[]{"n01571","fixture/_Label3D_85","fixture/_Label3D_86","fixture/_Label3D_87","fixture/_Label3D_88","fixture/_Label3D_89","fixture/_Label3D_90","fixture/_Label3D_92","n02039","n02127"}.Contains(SourceOf(t.transform))).Select(t=>(object)D.M("path",PathOf(t.transform).Substring(owner.name.Length+1),"text",t.text,"active",t.GetComponent<Renderer>().enabled&&t.transform.AncestorsActiveUntil(owner.transform))).ToList();
                states.Add(D.M("state",data,"handles",handles,"texts",texts,"emergency",game.EmergencyLighting));
            }
            File.WriteAllText(output,GameJson.Serialize(D.M("task","MAIN-131-cabin","labels",labels,"states",states,"personalSaveAccessed",false)));Debug.Log("WAYFARER_CABIN_ORACLE_OK "+states.Count);
        }finally{UnityEngine.Object.DestroyImmediate(ship);UnityEngine.Object.DestroyImmediate(fixtures);UnityEngine.Object.DestroyImmediate(owner);}
    }
    static bool AncestorsActiveUntil(this Transform t,Transform stop){for(;t&&t!=stop;t=t.parent)if(!t.gameObject.activeSelf)return false;return true;}
}
