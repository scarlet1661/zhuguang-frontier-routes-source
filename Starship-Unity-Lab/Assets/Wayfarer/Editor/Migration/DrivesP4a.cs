using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine.SceneManagement;
using Wayfarer.ApplicationModel;
using Wayfarer.Game;
using Wayfarer.Presentation;
using Map=System.Collections.Generic.Dictionary<string,object>;
using Object=UnityEngine.Object;
namespace Wayfarer.Editor
{
    // MAIN-119: fixed artist delivery. All preflight instances are disposable.
    public static partial class DrivesP4a
    {
        const string Folder="Assets/Wayfarer/Art/DrivesP4a", Source="../Starship-Interior/artifacts/exterior-plan-v114/p4a/staging/";
        public const string Evidence="../Starship-Interior/artifacts/drives-install-v119/";
        static readonly string[] Files={"KestrelDrivesP4a.fbx","manifest.json","textures/T_DriveHeat_BaseColor.png","textures/T_DriveHeat_MetalGloss.png","textures/T_DriveSoot_BaseColor.png","textures/T_DriveSoot_MetalGloss.png"};
        static readonly string[] Hashes={"3b77370d3cf4b621901590d96218b339b1957124800ed513b3f1214eb8f591f6","00e64a6468a6cfbc6eb826275a03ef352905e9b49e427ed6372d5e221005fa42","b0e9876efbdb19a000e9d5141e675b37b909a6b47942bcfd61b8d96c39920723","6afcf02b7446046e998788d009ac338c9ad8f6625463d51b61e3fedd711d85d8","f5371c988bc4b687d72b86d318a59a55efa84ed627380cf98b989fc20b568015","8296abdbce213c19d2b611ee182927044f699f3554a50bd0946a5611b5157e23"};
        static object V(Vector3 v)=>D.A(v.x,v.y,v.z);
        static Map Plan()=>GameJson.Parse(File.ReadAllText(Folder+"/manifest.json")) as Map;
        static void Guard(string expected)
        {
            if(BackgroundBridge.BusyReason()!=null)throw new Exception(BackgroundBridge.BusyReason());
            if(string.IsNullOrEmpty(expected)||!string.Equals(expected,BackgroundBridge.Hash(LabBuild.Prefab),StringComparison.OrdinalIgnoreCase))throw new Exception("Stale ship prefab hash");
            if(EditorUtility.IsDirty(AssetDatabase.LoadMainAssetAtPath(LabBuild.Prefab)))throw new Exception("Unsaved ship prefab");
        }
        static void Delivery(string folder){for(int i=0;i<Files.Length;i++)if(BackgroundBridge.Hash(folder+Files[i])!=Hashes[i])throw new Exception("P4a delivery changed: "+Files[i]);}
        public static string Stage(string expected)
        {
            Guard(expected);Delivery(Source);Directory.CreateDirectory(Evidence);
            if(Directory.Exists(Folder))throw new Exception("P4a staging already exists; do not overwrite authored resources");
            AssetDatabase.DisallowAutoRefresh();AssetDatabase.StartAssetEditing();
            try{
                Directory.CreateDirectory(Folder+"/textures");foreach(var file in Files)File.Copy(Source+file,Folder+"/"+file);
                string meta=File.ReadAllText(CorridorSample.Folder+"/CorridorSample.fbx.meta");
                meta=System.Text.RegularExpressions.Regex.Replace(meta,@"(?m)^guid: .*","guid: "+Guid.NewGuid().ToString("N"));
                File.WriteAllText(Folder+"/KestrelDrivesP4a.fbx.meta",meta);
            }finally{try{AssetDatabase.StopAssetEditing();}finally{AssetDatabase.AllowAutoRefresh();}}
            File.WriteAllText(Evidence+"stage.json",GameJson.Serialize(D.M("pass",true,"prefabHash",expected,"sourceHashes",Hashes,"installed",false)));
            return Evidence+"stage.json";
        }
        static Dictionary<string,Material> Materials(List<Material> owned,bool persistent)
        {
            var mats=new Dictionary<string,Material>();
            foreach(string name in new[]{"HullPaint","HullGraphite","NacelleSlate","TrimSteel","213_StandardMaterial3D_0031"}){
                string path=name.StartsWith("213")?"Assets/Wayfarer/Generated/Materials/"+name+".mat":"Assets/Wayfarer/Art/ExteriorP2R12/Materials/"+name+".mat";
                var m=AssetDatabase.LoadAssetAtPath<Material>(path);if(!m||EditorUtility.IsDirty(m))throw new Exception("Missing or unsaved protected material: "+path);mats.Add(name,m);
            }
            foreach(string name in new[]{"DriveHeatMetal","DriveSootSteel"}){
                if(persistent){var saved=AssetDatabase.LoadAssetAtPath<Material>(Folder+"/Materials/"+name+".mat");if(!saved)throw new Exception("Installed material missing");mats.Add(name,saved);continue;}
                var shader=Shader.Find("Universal Render Pipeline/Lit");if(!shader||ShaderUtil.ShaderHasError(shader))throw new Exception("URP Lit unavailable");
                var mat=new Material(shader){name=name};owned.Add(mat);string texture=name=="DriveHeatMetal"?"T_DriveHeat":"T_DriveSoot";
                foreach(string suffix in new[]{"BaseColor","MetalGloss"}){
                    string path=Folder+"/textures/"+texture+"_"+suffix+".png";var importer=AssetImporter.GetAtPath(path) as TextureImporter;if(!importer)throw new Exception("Texture not imported");
                    bool srgb=suffix=="BaseColor";
                    if(importer.sRGBTexture!=srgb||!importer.mipmapEnabled||importer.maxTextureSize<1024){if(EditorUtility.IsDirty(importer))throw new Exception("Unsaved texture importer");importer.sRGBTexture=srgb;importer.mipmapEnabled=true;importer.maxTextureSize=1024;importer.SaveAndReimport();}
                    var tex=AssetDatabase.LoadAssetAtPath<Texture2D>(path);if(!tex)throw new Exception("Texture missing");mat.SetTexture(srgb?"_BaseMap":"_MetallicGlossMap",tex);
                }
                mat.SetColor("_BaseColor",Color.white);mat.SetFloat("_WorkflowMode",1);mat.SetFloat("_Metallic",1);mat.SetFloat("_Smoothness",1);mat.SetFloat("_SmoothnessTextureChannel",0);mat.SetFloat("_Surface",0);mat.SetFloat("_Cull",2);mat.SetFloat("_ZWrite",1);mat.EnableKeyword("_METALLICSPECGLOSSMAP");mat.DisableKeyword("_EMISSION");mat.SetColor("_EmissionColor",Color.black);mats.Add(name,mat);
            }return mats;
        }
        static Renderer[] Replaced(Transform ship)
        {
            var plan=Plan();var parts=ship.GetComponentsInChildren<ShipPart>(true).ToDictionary(p=>p.sourceId);var list=new List<Renderer>();
            foreach(Map record in D.List(D.Map(plan,"disableRenderers"),"shipParts")){
                if(!parts.TryGetValue(D.S(record,"sourceId"),out var p)||p.sourcePath!=D.S(record,"sourcePath"))throw new Exception("P4a source identity mismatch");
                var r=p.GetComponent<MeshRenderer>();if(!r||p.GetComponent<Collider>())throw new Exception("Unexpected source components");list.Add(r);
            }
            foreach(string side in new[]{"P","S"}){var r=ship.Find("ExteriorP2")?.GetComponentsInChildren<MeshRenderer>(true).SingleOrDefault(m=>m.name=="Hull_RCS_"+side);if(!r)throw new Exception("RCS mapping missing");list.Add(r);}
            if(list.Count!=46||list.Distinct().Count()!=46)throw new Exception("Expected 44 drive and 2 RCS renderers");return list.ToArray();
        }
        static GameObject Assemble(Transform ship,List<Material> owned,bool persistent=false)
        {
            Delivery(Folder+"/");if(ship.Find("DrivesP4a"))throw new Exception("P4a already present");var replaced=Replaced(ship);
            var asset=AssetDatabase.LoadAssetAtPath<GameObject>(Folder+"/KestrelDrivesP4a.fbx");if(!asset)throw new Exception("Refresh assets before P4a preflight");
            var model=(GameObject)PrefabUtility.InstantiatePrefab(asset,ship);model.name="DrivesP4a";model.transform.localPosition=Vector3.zero;model.transform.localRotation=Quaternion.Euler(0,180,0);model.transform.localScale=Vector3.one;
            var mats=Materials(owned,persistent);foreach(var r in model.GetComponentsInChildren<MeshRenderer>(true))r.sharedMaterials=r.sharedMaterials.Select(m=>mats[m.name]).ToArray();
            foreach(var r in replaced)r.enabled=false;return model;
        }
        static string State(Component c,HashSet<Renderer> replaced)
        {
            if(c is Transform t)return JsonUtility.ToJson(t.localPosition)+JsonUtility.ToJson(t.localRotation)+JsonUtility.ToJson(t.localScale)+"|"+t.name+"|"+t.gameObject.activeSelf+"|"+t.gameObject.layer+"|"+(t.parent?t.parent.GetEntityId().ToString():"root");
            var value=GameJson.Parse(EditorJsonUtility.ToJson(c)) as Map;if(c is Renderer r&&replaced.Contains(r))D.Map(value,"MeshRenderer")["m_Enabled"]=false;return GameJson.Serialize(value);
        }
        static void AddCasingContacts(Transform ship,GameObject model,List<Mesh> owned)
        {
            // Preserve every original collider. Only supplement the four changed outer
            // casing/nozzle surfaces where ground approaches otherwise clip the camera.
            if(ship.Find("DriveContactsP4a"))throw new Exception("Casing contacts already installed");
            var reference=ship.GetComponentsInChildren<ShipPart>(true).Single(p=>p.sourceId=="n01904").GetComponent<MeshCollider>();
            var parent=new GameObject("DriveContactsP4a");parent.transform.SetParent(ship,false);parent.layer=reference.gameObject.layer;
            foreach(var mf in model.GetComponentsInChildren<MeshFilter>().Where(m=>m.name.StartsWith("Drive_Casing_")||m.name.StartsWith("Drive_Nozzle_"))){
                var (vs,ts)=ExteriorR10.LocalMesh(mf.sharedMesh);var mesh=new Mesh{name=mf.name+" contact",vertices=vs.Select(v=>ship.InverseTransformPoint(mf.transform.TransformPoint(v))).ToArray(),triangles=ts};mesh.RecalculateBounds();owned.Add(mesh);
                var go=new GameObject(mf.name+" contact");go.transform.SetParent(parent.transform,false);go.layer=reference.gameObject.layer;var c=go.AddComponent<MeshCollider>();c.sharedMesh=mesh;c.sharedMaterial=reference.sharedMaterial;c.cookingOptions=reference.cookingOptions;
            }
            if(owned.Count!=4)throw new Exception("Four drive contact meshes required");
        }
        public static string Envelope(string expected){Guard(expected);var mats=new List<Material>();try{return EnvelopeVerification.Run(ship=>Assemble(ship,mats));}finally{foreach(var m in mats)Object.DestroyImmediate(m);}}
        public static string Presentation(string expected){Guard(expected);var mats=new List<Material>();var meshes=new List<Mesh>();try{return PresentationVerification.Run(ship=>{var model=Assemble(ship,mats);AddCasingContacts(ship,model,meshes);});}finally{foreach(var m in mats)Object.DestroyImmediate(m);foreach(var m in meshes)Object.DestroyImmediate(m);}}
        static List<object> CameraClearance(GameRoot root,GameObject model,string dir)
        {
            var results=new List<object>();var eyes=new List<Vector3>();var scene=root.gameObject.scene;
            // Ground-level approaches using the shipping capsule size and eye offset.
            // Physics remains the existing ship; visual probes are created only afterwards.
            var actor=new GameObject("P4a synthetic walker");SceneManager.MoveGameObjectToScene(actor,scene);actor.layer=9;
            var cc=actor.AddComponent<CharacterController>();cc.radius=.32f;cc.height=1.78f;cc.center=new Vector3(0,.92f,0);cc.stepOffset=.30f;cc.slopeLimit=48;cc.skinWidth=.025f;cc.minMoveDistance=0;
            try{
                foreach(float side in new[]{-1f,1f}){
                    var paths=new List<(Vector3,Vector3)>();foreach(float z in new[]{-9.8f,-10.6f,-11.6f,-12.25f,3.4f,3.7f,4f})paths.Add((new Vector3(side*8,-1.6f,z),new Vector3(-side,0,0)));
                    foreach(float x in new[]{4.0f,4.7f,5.4f})paths.Add((new Vector3(side*x,-1.6f,-15.5f),Vector3.forward));
                    foreach(var path in paths){cc.enabled=false;actor.transform.position=path.Item1;cc.enabled=true;Physics.SyncTransforms();for(int i=0;i<180;i++){cc.Move((path.Item2*1.5f+Vector3.down*2)*.02f);eyes.Add(actor.transform.position+Vector3.up*1.68f);}results.Add(D.M("start",V(path.Item1),"final",V(actor.transform.position),"eye",V(eyes.Last())));}
                }
            }finally{Object.DestroyImmediate(actor);}
            File.WriteAllText(dir+"/camera-routes.json",GameJson.Serialize(D.M("routes",results,"sampledEyes",eyes.Count)));
            var contacts=new List<object>();
            var probe=new GameObject("P4a camera clearance");SceneManager.MoveGameObjectToScene(probe,scene);var sphere=probe.AddComponent<SphereCollider>();sphere.radius=.07f;
            try{
                foreach(var mf in model.GetComponentsInChildren<MeshFilter>()){
                    var (v,t)=ExteriorR10.LocalMesh(mf.sharedMesh);var mesh=new Mesh{vertices=v.Select(mf.transform.TransformPoint).ToArray(),triangles=t};mesh.RecalculateBounds();
                    var go=new GameObject("P4a visual contact");SceneManager.MoveGameObjectToScene(go,scene);var c=go.AddComponent<MeshCollider>();c.sharedMesh=mesh;
                    try{for(int i=0;i<eyes.Count;i++)if(Physics.ComputePenetration(sphere,eyes[i],Quaternion.identity,c,Vector3.zero,Quaternion.identity,out var direction,out float depth))contacts.Add(D.M("mesh",mf.name,"route",i,"eye",V(eyes[i]),"direction",V(direction),"depth",depth));}
                    finally{Object.DestroyImmediate(go);Object.DestroyImmediate(mesh);}
                }
            }finally{Object.DestroyImmediate(probe);}
            File.WriteAllText(dir+"/camera-contacts.json",GameJson.Serialize(D.M("pass",contacts.Count==0,"contacts",contacts)));
            if(contacts.Count!=0)throw new Exception("P4a ground camera visual contacts: "+contacts.Count+"; see "+dir+"/camera-contacts.json");return results;
        }
        public static string Verify(string expected,bool installed=false)
        {
            Guard(expected);Directory.CreateDirectory(Evidence);var previous=SceneManager.GetActiveScene();bool dirty=previous.isDirty;var cursor=Cursor.lockState;bool visible=Cursor.visible;var scene=EditorSceneManager.NewPreviewScene();var owned=new List<Material>();var contactMeshes=new List<Mesh>();var checks=new List<object>();bool completed=false;
            string dir=Evidence+(installed?"installed-":"native-")+DateTime.UtcNow.ToString("yyyyMMdd-HHmmss");Directory.CreateDirectory(dir);
            void Check(string name,bool pass){checks.Add(D.M("name",name,"pass",pass));if(!pass)throw new Exception("P4a check failed: "+name);}
            try{
                var root=((GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(GameBuild.PrefabPath),scene)).GetComponent<GameRoot>();
                var hidden=new HashSet<Renderer>(Replaced(root.Ship));var baseline=root.Ship.GetComponentsInChildren<Component>(true).Where(c=>c).ToDictionary(c=>c,c=>State(c,hidden));
                var model=installed?root.Ship.Find("DrivesP4a")?.gameObject:Assemble(root.Ship,owned);Check("model present",model);
                if(!installed)AddCasingContacts(root.Ship,model,contactMeshes);
                Check("four supplemental drive contacts",root.Ship.Find("DriveContactsP4a").GetComponentsInChildren<MeshCollider>().Length==4);
                Check("protected transforms components colliders unchanged",baseline.All(c=>c.Key&&State(c.Key,hidden)==c.Value));
                Check("only intended old renderers hidden",hidden.All(r=>!r.enabled));
                var anchors=new Dictionary<string,Vector3>{{"P4aCal_origin",Vector3.zero},{"P4aCal_x1",Vector3.right},{"P4aCal_y1",Vector3.up},{"P4aCal_z1",Vector3.forward}};
                var marks=model.GetComponentsInChildren<Transform>().Where(t=>t.name.StartsWith("P4aCal_")).ToArray();Check("four calibrated metre axes",marks.Length==4&&marks.All(t=>anchors.ContainsKey(t.name)&&Vector3.Distance(root.Ship.InverseTransformPoint(t.position),anchors[t.name])<.001f));
                var renderers=model.GetComponentsInChildren<MeshRenderer>();Check("18 meshes no imported behaviour",renderers.Length==18&&model.GetComponentsInChildren<Component>(true).All(c=>c is Transform||c is MeshFilter||c is MeshRenderer));
                var geometry=new List<object>();int triangles=0;var specs=D.List(Plan(),"objects").Cast<Map>().ToDictionary(p=>D.S(p,"object"));
                foreach(var mf in model.GetComponentsInChildren<MeshFilter>()){
                    var (vs,ts)=ExteriorR10.LocalMesh(mf.sharedMesh);triangles+=ts.Length/3;
                    var shipVertices=vs.Select(v=>root.Ship.InverseTransformPoint(mf.transform.TransformPoint(v))).ToArray();float minArea=float.PositiveInfinity;
                    for(int i=0;i<ts.Length;i+=3)minArea=Mathf.Min(minArea,Vector3.Cross(shipVertices[ts[i+1]]-shipVertices[ts[i]],shipVertices[ts[i+2]]-shipVertices[ts[i]]).magnitude*.5f);
                    bool areas=minArea>=1e-8f;
                    File.WriteAllText(dir+"/mesh-"+mf.name+".json",GameJson.Serialize(D.M("name",mf.name,"vertices",vs.Length,"triangles",ts.Length/3,"expectedTriangles",specs.ContainsKey(mf.name)?D.I(specs[mf.name],"triangles"):-1,"nonDegenerate",areas,"minAreaSquareMetres",minArea,"lossyScale",V(mf.transform.lossyScale),"hasUV0",mf.sharedMesh.HasVertexAttribute(UnityEngine.Rendering.VertexAttribute.TexCoord0))));
                    Check("geometry and UV0 "+mf.name,specs.ContainsKey(mf.name)&&ts.Length/3==D.I(specs[mf.name],"triangles")&&areas&&(!D.B(specs[mf.name],"uv")||mf.sharedMesh.HasVertexAttribute(UnityEngine.Rendering.VertexAttribute.TexCoord0)));
                    var r=mf.GetComponent<Renderer>();Check("material slots "+mf.name,r.sharedMaterials.Select(m=>m.name).SequenceEqual(D.List(specs[mf.name],"materials").Cast<string>()));
                    geometry.Add(D.M("name",mf.name,"vertices",vs.Select(v=>V(root.Ship.InverseTransformPoint(mf.transform.TransformPoint(v)))).ToList(),"triangles",ts,"materials",r.sharedMaterials.Select(m=>m.name).ToArray()));
                    if(mf.name.StartsWith("Drive_Nozzle_")){var p=vs.Select(v=>root.Ship.InverseTransformPoint(mf.transform.TransformPoint(v))).ToArray();float sign=mf.name.EndsWith("_P")?-1:1;Check("nozzle axis and exit "+mf.name,Mathf.Abs((p.Min(v=>v.x)+p.Max(v=>v.x))/2-sign*4.7f)<.001f&&Mathf.Abs((p.Min(v=>v.y)+p.Max(v=>v.y))/2-.78f)<.001f&&Mathf.Abs(p.Min(v=>v.z)+12.43f)<.001f);}
                }
                int expectedTriangles=BackgroundBridge.Hash(Folder+"/KestrelDrivesP4a.fbx")==FixFbx?16892:16296;Check(expectedTriangles+" imported triangles",triangles==expectedTriangles);File.WriteAllText(dir+"/geometry.json",GameJson.Serialize(D.M("meshes",geometry)));
                var mats=renderers.SelectMany(r=>r.sharedMaterials).Distinct().ToArray();Check("seven assigned materials",mats.Length==7&&mats.All(m=>m.shader&&!ShaderUtil.ShaderHasError(m.shader)));
                foreach(var m in mats.Where(m=>m.name.StartsWith("Drive"))){Check("URP metallic alpha recipe "+m.name,m.shader.name=="Universal Render Pipeline/Lit"&&m.GetFloat("_Smoothness")==1&&m.GetFloat("_SmoothnessTextureChannel")==0&&m.IsKeywordEnabled("_METALLICSPECGLOSSMAP")&&!m.IsKeywordEnabled("_EMISSION")&&m.GetFloat("_Cull")==2);foreach(var prop in new[]{"_BaseMap","_MetallicGlossMap"}){var tex=m.GetTexture(prop);var ti=AssetImporter.GetAtPath(AssetDatabase.GetAssetPath(tex)) as TextureImporter;Check("texture colour space and mipmaps "+m.name+prop,ti&&ti.sRGBTexture==(prop=="_BaseMap")&&ti.mipmapEnabled&&tex.width==1024&&tex.height==512);}}
                var emitter=AssetDatabase.LoadAssetAtPath<Material>("Assets/Wayfarer/Generated/Materials/213_StandardMaterial3D_0031.mat");Check("two cores retain original emissive material",renderers.Where(r=>r.name.StartsWith("Drive_Core_")).Count(r=>r.sharedMaterial==emitter)==2&&emitter.IsKeywordEnabled("_EMISSION")&&(emitter.globalIlluminationFlags&MaterialGlobalIlluminationFlags.EmissiveIsBlack)==0);
                root.Player.GetComponent<CharacterController>().enabled=false;root.Mechanism.Bind(root.Ship);root.Mechanism.SetDocked(true,true);root.Mechanism.SetLanding(true,true);root.Mechanism.Player=null;Physics.SyncTransforms();
                var routes=CameraClearance(root,model,dir);File.WriteAllText(dir+"/camera-clearance.json",GameJson.Serialize(D.M("pass",true,"routes",routes,"sampledEyes",3600,"scope","20 complete ground-level approaches; original capsule with four additional casing/nozzle contacts, 70 mm eye probe against new visual meshes")));Check("ground camera clearance",routes.Count==20);
                Check("user editor and prefab unchanged",SceneManager.GetActiveScene()==previous&&previous.isDirty==dirty&&Cursor.lockState==cursor&&Cursor.visible==visible&&string.Equals(BackgroundBridge.Hash(LabBuild.Prefab),expected,StringComparison.OrdinalIgnoreCase));
                completed=true;return dir+"/native.json";
            }finally{File.WriteAllText(dir+"/native.json",GameJson.Serialize(D.M("pass",completed&&checks.Count>=47&&checks.Cast<Map>().All(c=>D.B(c,"pass")),"checks",checks,"prefabHash",expected,"installed",installed,"gpuVerified",false)));EditorSceneManager.ClosePreviewScene(scene);foreach(var m in owned)Object.DestroyImmediate(m);foreach(var m in contactMeshes)Object.DestroyImmediate(m);}
        }
    }
}
