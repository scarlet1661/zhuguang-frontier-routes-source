using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEngine;
using UnityEditor;
using Wayfarer.Game;
using Wayfarer.ApplicationModel;
using Map=System.Collections.Generic.Dictionary<string,object>;
using Object=UnityEngine.Object;
namespace Wayfarer.Editor
{
    public static partial class DrivesP4a
    {
        public static string Install(string expected)
        {
            Guard(expected);Delivery(Folder+"/");
            var gate=GameJson.Parse(File.ReadAllText(Evidence+"acceptance.json")) as Map;
            if(D.S(gate,"prefabHash")!=expected.ToLowerInvariant()||!D.List(gate,"sourceHashes").Cast<string>().SequenceEqual(Hashes))throw new Exception("P4a accepted inputs changed");
            var names=new[]{"native-accepted.json","envelope.json","presentation.json","transit.json","gear-clearance.json"};
            var records=D.List(gate,"reports").Cast<Map>().ToArray();
            if(records.Length!=names.Length||!records.Select(r=>D.S(r,"path")).OrderBy(x=>x).SequenceEqual(names.OrderBy(x=>x)))throw new Exception("Five P4a acceptance reports required");
            foreach(var record in records){string p=Evidence+D.S(record,"path");if(BackgroundBridge.Hash(p)!=D.S(record,"sha256"))throw new Exception("P4a acceptance evidence changed");var report=GameJson.Parse(File.ReadAllText(p)) as Map;
                if(report.ContainsKey("pass")&&!D.B(report,"pass"))throw new Exception("Failed P4a acceptance");
                if(report.ContainsKey("checks")&&(D.List(report,"checks").Count==0||D.List(report,"checks").Cast<Map>().Any(c=>!D.B(c,"pass"))))throw new Exception("Failed P4a checks");
            }
            if(Directory.Exists(Folder+"/Materials")||Directory.Exists(Folder+"/Collision"))throw new Exception("P4a installation outputs exist; never overwrite authored resources");
            string backup="Automation/Backups/drives-p4a-"+Guid.NewGuid().ToString("N");Directory.CreateDirectory(backup);
            File.Copy(LabBuild.Prefab,backup+"/Kestrel.prefab");File.Copy(LabBuild.Prefab+".meta",backup+"/Kestrel.prefab.meta");
            var root=PrefabUtility.LoadPrefabContents(LabBuild.Prefab);var mats=new List<Material>();var meshes=new List<Mesh>();
            try{
                var hidden=new HashSet<Renderer>(Replaced(root.transform));
                var original=root.GetComponentsInChildren<Component>(true).Where(c=>c).ToDictionary(c=>c,c=>State(c,hidden));
                int beforeColliders=root.GetComponentsInChildren<Collider>(true).Length;
                var model=Assemble(root.transform,mats);AddCasingContacts(root.transform,model,meshes);
                if(mats.Count!=2||meshes.Count!=4||root.GetComponentsInChildren<Collider>(true).Length!=beforeColliders+4)throw new Exception("Unexpected P4a outputs");
                foreach(var c in original)if(!c.Key||State(c.Key,hidden)!=c.Value)throw new Exception("P4a changed protected component: "+c.Key?.name);
                Directory.CreateDirectory(Folder+"/Materials");Directory.CreateDirectory(Folder+"/Collision");
                foreach(var m in mats)AssetDatabase.CreateAsset(m,Folder+"/Materials/"+m.name+".mat");
                foreach(var m in meshes)AssetDatabase.CreateAsset(m,Folder+"/Collision/"+m.name.Replace(' ','_')+".asset");
                // Save this prefab and the four new contacts/two materials only. No SaveAssets.
                Guard(expected);PrefabUtility.SaveAsPrefabAsset(root,LabBuild.Prefab,out bool success);if(!success)throw new Exception("P4a prefab save failed; backup "+backup);
                File.WriteAllText(Evidence+"install.json",GameJson.Serialize(D.M("pass",true,"beforeHash",expected.ToLowerInvariant(),"afterHash",BackgroundBridge.Hash(LabBuild.Prefab),"backup",backup,"protectedComponents",original.Count,"protectedUnchanged",true,"originalCollidersUnchanged",true,"additionalContacts",4,"renderers",18,"hiddenRenderers",46,"newMaterials",2,"graphicsValidated",false,"desktopUpdated",false,"saveAccess",false)));
                return Evidence+"install.json";
            }finally{PrefabUtility.UnloadPrefabContents(root);foreach(var m in mats)if(m&&!AssetDatabase.Contains(m))Object.DestroyImmediate(m);foreach(var m in meshes)if(m&&!AssetDatabase.Contains(m))Object.DestroyImmediate(m);}
        }
    }
}
