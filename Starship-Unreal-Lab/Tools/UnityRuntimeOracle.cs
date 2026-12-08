using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEngine;
using UnityEditor;
using Wayfarer.Game;
using Wayfarer.Presentation;
using Map=System.Collections.Generic.Dictionary<string,object>;

// Only the existing isolated asset export project. Never instantiate GameRoot or SaveStore.
public static class UnityRuntimeOracle
{
    public static void Run()
    {
        string cwd=Path.GetFullPath(Directory.GetCurrentDirectory()).Replace('\\','/');
        if(!cwd.EndsWith("/Starship-Unreal-Lab/Intermediate/UnityReadOnlyExport",StringComparison.Ordinal))throw new Exception("Isolated project required");
        string lab=Path.GetFullPath("../..");
        var bindings=(Map)GameJson.Parse(File.ReadAllText(lab+"/SourceData/runtime-bindings.json"));
        var wanted=new HashSet<string>(D.List(bindings,"nodes").Cast<Map>().Select(n=>D.S(n,"source")));
        var root=PrefabUtility.LoadPrefabContents("Assets/Wayfarer/Generated/Kestrel.prefab");
        try{
            var ship=root.AddComponent<ShipPresentation>();ship.motionData=AssetDatabase.LoadAssetAtPath<TextAsset>("Assets/Wayfarer/World/world-presentation.json");ship.Bind(root.transform);ship.Player=null;
            var nodes=root.GetComponentsInChildren<Wayfarer.ShipPart>(true).Where(p=>wanted.Contains(p.sourceId)).ToArray();
            if(nodes.Length!=wanted.Count)throw new Exception("Oracle source nodes missing");
            var frames=new List<object>();
            for(int i=0;i<=100;i++){
                ship.SetDocked(false,true);ship.SetLanding(true,true);ship.SetDocked(true);ship.Tick(i*.031f);
                var poses=new List<object>();
                foreach(var p in nodes){var m=root.transform.worldToLocalMatrix*p.transform.localToWorldMatrix;var values=new List<object>();for(int r=0;r<4;r++)for(int c=0;c<4;c++)values.Add(m[r,c]);poses.Add(D.M("id",p.sourceId,"world",values));}
                frames.Add(D.M("extension",ship.Extension,"poses",poses));
            }
            File.WriteAllText(lab+"/SourceData/runtime-unity-oracle.json",GameJson.Serialize(D.M("task","MAIN-131","frames",frames,"nodes",nodes.Length,"saveFilesAccessed",false)));
            Debug.Log("WAYFARER_RUNTIME_ORACLE_OK frames="+frames.Count+" nodes="+nodes.Length);
        }finally{PrefabUtility.UnloadPrefabContents(root);}
    }
}
