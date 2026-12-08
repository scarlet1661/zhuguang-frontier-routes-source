using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using Wayfarer.Game;
using Wayfarer.ApplicationModel;
using Wayfarer.Presentation;
using Map=System.Collections.Generic.Dictionary<string,object>;
using Object=UnityEngine.Object;
namespace Wayfarer.Editor
{
    public sealed partial class ExteriorR10
    {
        void AcceptanceGate(string expected)
        {
            if(Version!="r12")throw new Exception("Only approved r12 installation is supported");
            var gate=GameJson.Parse(File.ReadAllText(Evidence+"acceptance.json")) as Map;
            if(D.S(gate,"prefabHash")!=expected.ToLowerInvariant()||!D.List(gate,"sourceHashes").Cast<string>().SequenceEqual(Hashes))throw new Exception("Pre-install acceptance baseline changed");
            var records=D.List(gate,"reports");if(records.Count!=6)throw new Exception("Six independent acceptance reports required");
            foreach(Map record in records){
                string path=D.S(record,"path");if(!(path.StartsWith(Evidence)||path.StartsWith("Automation/"))||path.Contains("/../"))throw new Exception("Invalid evidence path");
                if(BackgroundBridge.Hash(path)!=D.S(record,"sha256"))throw new Exception("Evidence changed: "+path);
                var report=GameJson.Parse(File.ReadAllText(path)) as Map;
                if(report.ContainsKey("checks")){if(D.List(report,"checks").Count==0||D.List(report,"checks").Cast<Map>().Any(c=>!D.B(c,"pass")))throw new Exception("Checks failed: "+path);}
                else if(report.ContainsKey("pass")){if(!D.B(report,"pass"))throw new Exception("Report failed: "+path);}
                else if(!D.B(report,"prefabUnchanged")||!D.B(report,"sceneUnchanged")||!D.B(report,"cursorUnchanged")||D.I(report,"renderers")!=60||D.I(report,"triangles")!=25072)throw new Exception("Native preflight failed");
            }
        }
        static string ProtectedComponent(Component c,HashSet<string> hidden)
        {
            var json=GameJson.Parse(EditorJsonUtility.ToJson(c)) as Map;
            var part=c.GetComponent<ShipPart>();
            if(c is MeshRenderer&&part&&hidden.Contains(part.sourceId))D.Map(json,"MeshRenderer")["m_Enabled"]=false;
            if(c is MeshCollider&&part&&new[]{"n01898","n01902"}.Contains(part.sourceId))D.Map(json,"MeshCollider")["m_Mesh"]=null;
            return GameJson.Serialize(json);
        }
        static string TransformState(Transform t)=>JsonUtility.ToJson(t.localPosition)+JsonUtility.ToJson(t.localRotation)+JsonUtility.ToJson(t.localScale)+"|"+t.gameObject.activeSelf+"|"+t.gameObject.layer+"|"+(t.parent?t.parent.GetEntityId().ToString():"root")+"|"+t.name;
        public string Install(string expected)
        {
            Guard(expected);AcceptanceGate(expected);
            if(Directory.Exists(Folder+"/Materials")||Directory.Exists(Folder+"/Collision"))throw new Exception("Installation outputs already exist; do not overwrite authored assets");
            var plan=JsonUtility.FromJson<Plan>(File.ReadAllText(Folder+"/manifest.json"));var hidden=new HashSet<string>(plan.replaced);
            string backup="Automation/Backups/exterior-r12-"+Guid.NewGuid().ToString("N");Directory.CreateDirectory(backup);
            File.Copy(LabBuild.Prefab,backup+"/Kestrel.prefab");File.Copy(LabBuild.Prefab+".meta",backup+"/Kestrel.prefab.meta");
            var root=PrefabUtility.LoadPrefabContents(LabBuild.Prefab);var materials=new List<Material>();var meshes=new List<Mesh>();
            try{
                if(root.transform.Find("ExteriorP2"))throw new Exception("Exterior already installed");
                var transforms=root.GetComponentsInChildren<Transform>(true).ToDictionary(t=>t,TransformState);
                var protectedComponents=root.GetComponentsInChildren<Component>(true).Where(c=>c&&!(c is Transform)).ToDictionary(c=>c,c=>ProtectedComponent(c,hidden));
                int oldColliders=root.GetComponentsInChildren<Collider>(true).Length;
                var model=Assemble(root.transform,materials);CollisionCandidate(root.transform,model,meshes);
                foreach(var part in root.GetComponentsInChildren<ShipPart>(true).Where(p=>p.sourcePath.StartsWith("ExteriorHullCollision/"))){
                    if(part.GetComponent<MeshCollider>()&&!part.GetComponent<InnerHullCollision>())part.gameObject.AddComponent<InnerHullCollision>();
                }
                if(root.GetComponentsInChildren<InnerHullCollision>(true).Length!=17||root.GetComponentsInChildren<Collider>(true).Length!=oldColliders+17||root.GetComponentsInChildren<Transform>(true).Any(t=>t.name=="Interior collision face"))throw new Exception("Unexpected permanent collision layout");
                foreach(var t in transforms)if(!t.Key||TransformState(t.Key)!=t.Value)throw new Exception("Protected transform changed: "+t.Key?.name);
                foreach(var c in protectedComponents)if(!c.Key||ProtectedComponent(c.Key,hidden)!=c.Value){
                    File.WriteAllText(Evidence+"protection-failure-"+DateTime.UtcNow.ToString("yyyyMMdd-HHmmss")+".json",GameJson.Serialize(D.M("component",c.Key?.name,"type",c.Key?.GetType().Name,"before",c.Value,"after",c.Key?ProtectedComponent(c.Key,hidden):"destroyed")));
                    throw new Exception("Protected component changed: "+c.Key?.name+" "+c.Key?.GetType().Name);
                }
                if(materials.Count!=6||meshes.Count!=19)throw new Exception("Unexpected installed assets");
                Directory.CreateDirectory(Folder+"/Materials");Directory.CreateDirectory(Folder+"/Collision");
                foreach(var mat in materials)AssetDatabase.CreateAsset(mat,Folder+"/Materials/"+mat.name+".mat");
                foreach(var mesh in meshes)AssetDatabase.CreateAsset(mesh,Folder+"/Collision/"+mesh.name.Replace(' ','_')+".asset");
                // CreateAsset persists only these new outputs. Never SaveAssets (which
                // would also save unrelated user changes in the editor).
                Guard(expected);
                PrefabUtility.SaveAsPrefabAsset(root,LabBuild.Prefab,out bool success);if(!success)throw new Exception("Prefab save failed; backup: "+backup);
                File.WriteAllText(Evidence+"install.json",GameJson.Serialize(D.M("version",Version,"beforeHash",expected.ToLowerInvariant(),"afterHash",BackgroundBridge.Hash(LabBuild.Prefab),"backup",backup,"originalTransforms",transforms.Count,"originalComponents",protectedComponents.Count,"protectedUnchanged",true,"hiddenRenderers",89,"meshRenderers",60,"coverAttachments",2,"hollowSkins",17,"solidRails",4,"materials",6,"collisionAssets",19,"graphicsValidated",false,"desktopUpdated",false,"saveAccess",false)));
                return Evidence+"install.json";
            }finally{
                PrefabUtility.UnloadPrefabContents(root);
                foreach(var m in materials)if(m&&!AssetDatabase.Contains(m))Object.DestroyImmediate(m);
                foreach(var m in meshes)if(m&&!AssetDatabase.Contains(m))Object.DestroyImmediate(m);
            }
        }
        public string VerifyInstalled(string expected)
        {
            Guard(expected);var previous=SceneManager.GetActiveScene();bool dirty=previous.isDirty;var cursor=Cursor.lockState;bool visible=Cursor.visible;
            string dir=Evidence+"installed-"+DateTime.UtcNow.ToString("yyyyMMdd-HHmmss");Directory.CreateDirectory(dir);
            var scene=EditorSceneManager.NewPreviewScene();
            try{
                var root=((GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(GameBuild.PrefabPath),scene)).GetComponent<GameRoot>();
                root.Player.GetComponent<CharacterController>().enabled=false;root.Mechanism.Bind(root.Ship);root.Mechanism.Player=null;
                var model=root.Ship.Find("ExteriorP2");if(!model||model.GetComponentsInChildren<MeshRenderer>(true).Length!=60)throw new Exception("Game prefab did not inherit new hull");
                var materials=model.GetComponentsInChildren<MeshRenderer>(true).SelectMany(r=>r.sharedMaterials).Distinct().ToArray();
                var plan=JsonUtility.FromJson<Plan>(File.ReadAllText(Folder+"/manifest.json"));
                bool materialPass=materials.Length==6&&materials.All(m=>{
                    var recipe=plan.materials.Single(f=>f.name==m.name);return AssetDatabase.GetAssetPath(m)==Folder+"/Materials/"+m.name+".mat"&&m.shader.name=="Wayfarer/Industrial Finish"&&!ShaderUtil.ShaderHasError(m.shader)&&m.GetFloat("_Cull")==2&&m.GetTexture("_Detail")&&Mathf.Abs(m.GetFloat("_Metallic")-recipe.metallic)<.00001f&&Mathf.Abs(m.GetFloat("_Glossiness")-(1-recipe.roughness))<.00001f&&Vector3.Distance(new Vector3(m.color.r,m.color.g,m.color.b),new Vector3(recipe.color[0],recipe.color[1],recipe.color[2]))<.00001f;
                });
                var inner=root.Ship.GetComponentsInChildren<InnerHullCollision>(true);var identities=inner.Select(c=>c.Inner).ToArray();int colliders=root.Ship.GetComponentsInChildren<Collider>(true).Length;
                InnerHullCollision.Bind(root.Ship);
                bool stable=inner.Length==17&&identities.All(c=>c&&c.enabled)&&identities.SequenceEqual(root.Ship.GetComponentsInChildren<InnerHullCollision>(true).Select(c=>c.Inner))&&colliders==root.Ship.GetComponentsInChildren<Collider>(true).Length;
                bool original=plan.replaced.All(id=>!root.Mechanism.Resolve(id).GetComponent<Renderer>().enabled);
                bool known=KnownContactRegression(root.Ship);ExteriorAttachmentVerification.Run(root,dir);
                bool untouched=SceneManager.GetActiveScene()==previous&&previous.isDirty==dirty&&Cursor.lockState==cursor&&Cursor.visible==visible;
                bool pass=materialPass&&stable&&original&&known&&untouched;
                File.WriteAllText(dir+"/installed.json",GameJson.Serialize(D.M("pass",pass,"prefabHash",expected.ToLowerInvariant(),"materialRecipe",materialPass,"hullRebindIdempotent",stable,"oldVisualsHidden",original,"knownTailContact",known,"editorUntouched",untouched,"graphicsValidated",false,"syntheticOnly",true)));
                if(!pass)throw new Exception("Installed exterior check failed: "+dir);return dir+"/installed.json";
            }finally{EditorSceneManager.ClosePreviewScene(scene);}
        }
    }
}
