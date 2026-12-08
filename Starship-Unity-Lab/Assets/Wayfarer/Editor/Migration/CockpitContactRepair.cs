using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using Wayfarer.ApplicationModel;
using Wayfarer.Game;
using Object=UnityEngine.Object;

namespace Wayfarer.Editor
{
    // Fixed MAIN-122 scope. Preserve imported art and original colliders. Add
    // sibling contacts so extending CorridorSample never deletes this repair.
    public static class CockpitContactRepair
    {
        const string Evidence="../Starship-Interior/artifacts/cockpit-contact-v122/";
        static void Guard(string expected){if(BackgroundBridge.BusyReason()!=null)throw new Exception(BackgroundBridge.BusyReason());if(!string.Equals(expected,BackgroundBridge.Hash(LabBuild.Prefab),StringComparison.OrdinalIgnoreCase))throw new Exception("Stale cockpit prefab");if(EditorUtility.IsDirty(AssetDatabase.LoadMainAssetAtPath(LabBuild.Prefab)))throw new Exception("Unsaved ship prefab");}
        static void Add(Transform ship){
            if(ship.Find(CockpitContactVerification.ContactRoot))throw new Exception("Cockpit contacts already exist; inspect instead of overwriting");
            var sources=ship.GetComponentsInChildren<MeshFilter>(true).Where(m=>CockpitContactVerification.ContactSurfaces.Contains(m.name)&&m.GetComponent<Renderer>()&&m.GetComponent<Renderer>().enabled).ToArray();
            if(sources.Length!=2)throw new Exception("Authored cockpit surfaces changed");
            var parent=new GameObject(CockpitContactVerification.ContactRoot);parent.transform.SetParent(ship,false);
            foreach(var m in sources){
                if(!m.sharedMesh||m.GetComponents<Collider>().Length!=0)throw new Exception("Unexpected existing contact on "+m.name);
                var go=new GameObject(m.name);go.transform.SetParent(parent.transform,false);
                go.transform.SetPositionAndRotation(m.transform.position,m.transform.rotation);
                go.transform.localScale=new Vector3(m.transform.lossyScale.x/ship.lossyScale.x,m.transform.lossyScale.y/ship.lossyScale.y,m.transform.lossyScale.z/ship.lossyScale.z);
                var c=go.AddComponent<MeshCollider>();c.sharedMesh=m.sharedMesh;c.convex=false;c.isTrigger=false;
            }
        }
        static string Protected(Component c)=>c is Transform t?JsonUtility.ToJson(t.localPosition)+JsonUtility.ToJson(t.localRotation)+JsonUtility.ToJson(t.localScale)+t.name+t.gameObject.activeSelf+t.gameObject.layer:EditorJsonUtility.ToJson(c);
        public static string Run(string expected,string mode){
            Guard(expected);string dir=Evidence+mode+"-"+DateTime.UtcNow.ToString("yyyyMMdd-HHmmss");Directory.CreateDirectory(dir);
            var previous=SceneManager.GetActiveScene();bool dirty=previous.isDirty;var cursor=Cursor.lockState;bool visible=Cursor.visible;
            bool ignore8=Physics.GetIgnoreLayerCollision(9,8),ignore12=Physics.GetIgnoreLayerCollision(9,12);
            var scene=EditorSceneManager.NewPreviewScene();bool pass=false;string backup="";
            try{
                var g=(GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(GameBuild.PrefabPath),scene);var root=g.GetComponent<GameRoot>();root.Mechanism.Bind(root.Ship);
                if(mode=="candidate"||mode=="install")Add(root.Ship);
                Physics.SyncTransforms();
                var region=new Bounds(new Vector3(0,1.3f,6),new Vector3(7,4,4));
                File.WriteAllText(dir+"/existing-colliders.json",GameJson.Serialize(root.Ship.GetComponentsInChildren<Collider>(true).Where(c=>c.enabled&&c.bounds.Intersects(region)).Select(c=>(object)D.M("name",c.name,"id",c.GetComponentInParent<ShipPart>()?c.GetComponentInParent<ShipPart>().sourceId:"","type",c.GetType().Name,"boundsMin",D.A(c.bounds.min.x,c.bounds.min.y,c.bounds.min.z),"boundsMax",D.A(c.bounds.max.x,c.bounds.max.y,c.bounds.max.z),"layer",c.gameObject.layer)).ToList()));
                pass=CockpitContactVerification.Run(root,dir,mode!="baseline");
                if(mode!="baseline"&&!pass)throw new Exception("Cockpit contact checks failed; see "+dir+"/cockpit-contact.json");
                if(SceneManager.GetActiveScene()!=previous||previous.isDirty!=dirty||cursor!=Cursor.lockState||visible!=Cursor.visible)throw new Exception("User editor state changed");
            }finally{Physics.IgnoreLayerCollision(9,8,ignore8);Physics.IgnoreLayerCollision(9,12,ignore12);EditorSceneManager.ClosePreviewScene(scene);}
            if(mode=="install"){
                Guard(expected);var prefab=PrefabUtility.LoadPrefabContents(LabBuild.Prefab);
                try{
                    var original=prefab.GetComponentsInChildren<Component>(true).Where(c=>c).ToDictionary(c=>c,Protected);
                    Add(prefab.transform);
                    if(original.Any(p=>!p.Key||Protected(p.Key)!=p.Value))throw new Exception("Original component changed");
                    backup="Automation/Backups/cockpit-contact-"+Guid.NewGuid().ToString("N");Directory.CreateDirectory(backup);File.Copy(LabBuild.Prefab,backup+"/Kestrel.prefab");File.Copy(LabBuild.Prefab+".meta",backup+"/Kestrel.prefab.meta");
                    PrefabUtility.SaveAsPrefabAsset(prefab,LabBuild.Prefab,out bool success);if(!success)throw new Exception("Cockpit contact save failed");
                }finally{PrefabUtility.UnloadPrefabContents(prefab);}
            }
            File.WriteAllText(dir+"/result.json",GameJson.Serialize(D.M("mode",mode,"pass",pass,"beforeHash",expected,"afterHash",BackgroundBridge.Hash(LabBuild.Prefab),"backup",backup,"graphicsValidated",false,"userEditorStatePreserved",true)));
            return dir+"/result.json";
        }
    }
}
