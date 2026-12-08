using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEngine;
using UnityEditor;
using Wayfarer.Presentation;
namespace Wayfarer.Editor
{
    // MAIN-096: fixed asset scope; exports the authored prefab, never the frozen source.
    public static class CorridorSample
    {
        public const string Folder="Assets/Wayfarer/Art/Corridor";
        public const string Evidence="Automation/CorridorSample";
        [Serializable] public class Surface {public string id,path;public Vector3[] vertices;public int[] triangles;public Color color,emission;public float metal,rough;}
        [Serializable] public class Label {public string id,text,shader;public Vector3 position,right,up,forward;public int fontSize;public float size;public Color color;}
        [Serializable] public class Lamp {public string id;public Vector3 position;public Color color;public float energy,range;}
        [Serializable] public class Snapshot {public string hash;public Surface[] surfaces;public Label[] labels;public Lamp[] lamps;}
        [Serializable] public class Finish {public string name;public float[] color;public float metallic,roughness;}
        [Serializable] public class Manifest {public string sourceHash;public string[] replaced;public Finish[] materials;public int meshCount;}
        public static string InspectModel()
        {
            var asset=AssetDatabase.LoadAssetAtPath<GameObject>(Folder+"/CorridorSample.fbx");
            if(!asset)throw new Exception("Corridor FBX not imported");
            var go=UnityEngine.Object.Instantiate(asset);
            try{return string.Join("; ",go.GetComponentsInChildren<Transform>().Where(t=>t.name.StartsWith("Calibration_")).Select(t=>t.name+"="+t.position.ToString("F4")))+"; mesh renderers="+go.GetComponentsInChildren<MeshRenderer>().Length;}
            finally{UnityEngine.Object.DestroyImmediate(go);}
        }
        static string ProtectedState(GameObject root)
        {
            // Existing semantic node transforms, active state, meshes and every collider.
            // Renderers are intentionally excluded: this task replaces only visible surfaces.
            return string.Join("\n",root.GetComponentsInChildren<ShipPart>(true).OrderBy(p=>p.sourceId).Select(p=>{
                var t=p.transform;var mf=p.GetComponent<MeshFilter>();
                return p.sourceId+"|"+p.sourcePath+"|"+JsonUtility.ToJson(t.localPosition)+JsonUtility.ToJson(t.localRotation)+JsonUtility.ToJson(t.localScale)+p.gameObject.activeSelf+"|"+(mf?AssetDatabase.GetAssetPath(mf.sharedMesh):"")+"|"+string.Join(";",p.GetComponents<Collider>().Select(c=>EditorJsonUtility.ToJson(c)));
            }));
        }
        public static string Install(string expected)
        {
            if(expected!=BackgroundBridge.Hash(LabBuild.Prefab))throw new Exception("Stale prefab hash");
            if(EditorUtility.IsDirty(AssetDatabase.LoadMainAssetAtPath(LabBuild.Prefab)))throw new Exception("Unsaved ship prefab edits");
            var plan=JsonUtility.FromJson<Manifest>(File.ReadAllText(Folder+"/manifest.json"));
            if(plan.sourceHash!=expected)throw new Exception("Blender sample was made from a different prefab revision");
            var asset=AssetDatabase.LoadAssetAtPath<GameObject>(Folder+"/CorridorSample.fbx");if(!asset)throw new Exception("FBX missing");
            var shader=Shader.Find("Wayfarer/Industrial Finish");var textShader=Resources.Load<Shader>("WorldLabel");
            if(!shader||!textShader||ShaderUtil.ShaderHasError(shader)||ShaderUtil.ShaderHasError(textShader))throw new Exception("Sample shaders missing or failed compilation");
            Directory.CreateDirectory(Folder+"/Materials");
            foreach(var f in plan.materials)if(File.Exists(Folder+"/Materials/"+f.name+".mat"))throw new Exception("Sample already installed; preserve authored materials");
            string backup="Automation/Backups/corridor-"+Guid.NewGuid().ToString("N");Directory.CreateDirectory(backup);
            File.Copy(LabBuild.Prefab,backup+"/Kestrel.prefab");File.Copy(LabBuild.Prefab+".meta",backup+"/Kestrel.prefab.meta");
            var root=PrefabUtility.LoadPrefabContents(LabBuild.Prefab);
            try{
                if(root.transform.Find("CorridorSample"))throw new Exception("Sample already installed");
                string before=ProtectedState(root);var parts=root.GetComponentsInChildren<ShipPart>(true).ToDictionary(p=>p.sourceId);
                foreach(string id in plan.replaced)if(!parts.ContainsKey(id)||!parts[id].GetComponent<MeshRenderer>())throw new Exception("Replacement target missing: "+id);
                var materials=new Dictionary<string,Material>();
                var reference=AssetDatabase.LoadAssetAtPath<Material>(Directory.GetFiles(LabBuild.Generated+"/Materials","*.mat").First(p=>AssetDatabase.LoadAssetAtPath<Material>(p).shader==shader));
                foreach(var f in plan.materials){
                    var m=new Material(shader){name=f.name,color=new Color(f.color[0],f.color[1],f.color[2],1)};
                    m.SetFloat("_Metallic",f.metallic);m.SetFloat("_Glossiness",1-f.roughness);
                    m.SetFloat("_Family",f.name=="FrameMetal"?1:f.name=="DeckGrip"?3:f.name=="Seals"?4:0);
                    m.SetFloat("_Broad",.035f);m.SetFloat("_Stain",.025f);m.SetFloat("_RoughVariation",.12f);
                    m.SetTexture("_Detail",reference.GetTexture("_Detail"));AssetDatabase.CreateAsset(m,Folder+"/Materials/"+f.name+".mat");materials.Add(f.name,m);
                }
                var model=(GameObject)PrefabUtility.InstantiatePrefab(asset,root.transform);model.name="CorridorSample";model.transform.localRotation=Quaternion.Euler(0,180,0);
                var anchors=model.GetComponentsInChildren<Transform>().Where(t=>t.name.StartsWith("Calibration_")).ToDictionary(t=>t.name);
                foreach(var pair in new[]{("Origin",Vector3.zero),("AxisX",Vector3.right),("AxisY",Vector3.up),("AxisZ",Vector3.forward)})
                    if(Vector3.Distance(root.transform.InverseTransformPoint(anchors["Calibration_"+pair.Item1].position),pair.Item2)>.0001f)throw new Exception("FBX metre/axis mismatch: "+pair.Item1);
                if(model.GetComponentsInChildren<Collider>(true).Length!=0)throw new Exception("Imported visual sample must not add colliders");
                foreach(var r in model.GetComponentsInChildren<MeshRenderer>())r.sharedMaterials=r.sharedMaterials.Select(m=>materials[m.name]).ToArray();
                foreach(string id in plan.replaced)parts[id].GetComponent<MeshRenderer>().enabled=false;
                var font=AssetDatabase.LoadAssetAtPath<Font>("Assets/Wayfarer/Fonts/NotoSansSC.ttf");
                var textMat=new Material(textShader){name="Corridor signage",mainTexture=font.material.mainTexture};AssetDatabase.CreateAsset(textMat,Folder+"/Materials/Signage.mat");
                // Existing cargo capacity sign faces habitat; add a real opposite face toward cargo.
                var rear=new GameObject("Habitat return sign");rear.transform.SetParent(root.transform,false);rear.transform.localPosition=new Vector3(0,2.65f,-2.139f);
                var label=rear.AddComponent<TextMesh>();label.font=font;label.fontSize=128;label.characterSize=.008f;label.anchor=TextAnchor.MiddleCenter;label.alignment=TextAlignment.Center;label.text="02  生活区 / HABITAT";label.color=new Color(.70f,.83f,.82f);label.GetComponent<Renderer>().sharedMaterial=textMat;
                foreach(var t in root.GetComponentsInChildren<TextMesh>(true)){
                    if(t.fontSize>0&&t.fontSize<128){t.characterSize*=t.fontSize/128f;t.fontSize=128;}
                    t.GetComponent<Renderer>().sharedMaterial=textMat;
                }
                foreach(string id in new[]{"n00974","n00990"})parts[id].GetComponent<Light>().intensity=id=="n00974"?HabitatP1b.RoomIntensity:.86f;
                if(before!=ProtectedState(root))throw new Exception("Protected source nodes or collision changed");
                PrefabUtility.SaveAsPrefabAsset(root,LabBuild.Prefab);
                File.WriteAllText(Evidence+"/install.json",JsonUtility.ToJson(new InstallReport{backup=backup,sourceHash=expected,afterHash=BackgroundBridge.Hash(LabBuild.Prefab),replaced=plan.replaced,protectedStateUnchanged=true,meshCount=model.GetComponentsInChildren<MeshRenderer>().Length},true));
                return "Installed Blender FBX; metre/axis and collision/semantic-state invariants passed. Backup: "+backup;
            }finally{PrefabUtility.UnloadPrefabContents(root);}
        }
        [Serializable] class InstallReport {public string backup,sourceHash,afterHash;public string[] replaced;public bool protectedStateUnchanged;public int meshCount;}
        // CL-100: later sample growth (new FBX parts, more replaced ids) without re-running Install.
        // Only hides still-visible manifest ids and maps new FBX renderers to the corridor materials by name.
        public static string Extend(string expected)
        {
            if(expected!=BackgroundBridge.Hash(LabBuild.Prefab))throw new Exception("Stale prefab hash");
            if(EditorUtility.IsDirty(AssetDatabase.LoadMainAssetAtPath(LabBuild.Prefab)))throw new Exception("Unsaved ship prefab edits");
            var plan=JsonUtility.FromJson<Manifest>(File.ReadAllText(Folder+"/manifest.json"));
            var shader=Shader.Find("Wayfarer/Industrial Finish");
            if(!shader||ShaderUtil.ShaderHasError(shader))throw new Exception("Industrial Finish shader missing or failed compilation");
            string backup="Automation/Backups/corridor-extend-"+Guid.NewGuid().ToString("N");Directory.CreateDirectory(backup);
            File.Copy(LabBuild.Prefab,backup+"/Kestrel.prefab");File.Copy(LabBuild.Prefab+".meta",backup+"/Kestrel.prefab.meta");
            var root=PrefabUtility.LoadPrefabContents(LabBuild.Prefab);
            try{
                var model=root.transform.Find("CorridorSample");if(!model)throw new Exception("Sample not installed; use install_corridor");
                if(model.GetComponentsInChildren<Collider>(true).Length!=0)throw new Exception("Imported visual sample must not add colliders");
                int count=model.GetComponentsInChildren<MeshRenderer>(true).Length;
                if(count!=plan.meshCount)throw new Exception("Imported FBX has "+count+" renderers, manifest expects "+plan.meshCount+"; refresh assets first");
                string before=ProtectedState(root);var parts=root.GetComponentsInChildren<ShipPart>(true).ToDictionary(p=>p.sourceId);
                foreach(string id in plan.replaced)if(!parts.ContainsKey(id)||!parts[id].GetComponent<MeshRenderer>())throw new Exception("Replacement target missing: "+id);
                var hide=plan.replaced.Where(id=>parts[id].GetComponent<MeshRenderer>().enabled).ToArray();
                var created=new List<string>();
                var reference=AssetDatabase.LoadAssetAtPath<Material>(Directory.GetFiles(LabBuild.Generated+"/Materials","*.mat").First(p=>AssetDatabase.LoadAssetAtPath<Material>(p).shader==shader));
                foreach(var f in plan.materials){
                    string path=Folder+"/Materials/"+f.name+".mat";if(File.Exists(path))continue;
                    // Same recipe as Install with the CL-099 corridor wear values; authored materials are never rewritten.
                    var m=new Material(shader){name=f.name,color=new Color(f.color[0],f.color[1],f.color[2],1)};
                    m.SetFloat("_Metallic",f.metallic);m.SetFloat("_Glossiness",1-f.roughness);
                    m.SetFloat("_Family",f.name=="FrameMetal"?1:f.name=="DeckGrip"?3:f.name=="Seals"?4:0);
                    m.SetFloat("_Broad",.06f);m.SetFloat("_Stain",.05f);m.SetFloat("_RoughVariation",.20f);
                    m.SetTexture("_Detail",reference.GetTexture("_Detail"));AssetDatabase.CreateAsset(m,path);created.Add(f.name);
                }
                var mapped=new List<string>();
                foreach(var r in model.GetComponentsInChildren<MeshRenderer>(true)){
                    if(r.sharedMaterials.All(m=>m&&m.shader==shader))continue;
                    r.sharedMaterials=r.sharedMaterials.Select(m=>{var mat=m?AssetDatabase.LoadAssetAtPath<Material>(Folder+"/Materials/"+m.name+".mat"):null;if(!mat)throw new Exception("No corridor material for "+r.name);return mat;}).ToArray();
                    mapped.Add(r.name);
                }
                // Geometry-only FBX repairs keep the same node/material mapping. Validate without rewriting the prefab.
                bool changed=hide.Length!=0||mapped.Count!=0;
                foreach(string id in hide)parts[id].GetComponent<MeshRenderer>().enabled=false;
                if(before!=ProtectedState(root))throw new Exception("Protected source nodes or collision changed");
                if(changed)PrefabUtility.SaveAsPrefabAsset(root,LabBuild.Prefab);
                File.WriteAllText(Evidence+"/extend.json",JsonUtility.ToJson(new ExtendReport{backup=backup,sourceHash=expected,afterHash=BackgroundBridge.Hash(LabBuild.Prefab),hidden=hide,mapped=mapped.ToArray(),createdMaterials=created.ToArray(),protectedStateUnchanged=true,meshCount=count},true));
                return "Extended corridor sample: hid "+hide.Length+" originals, mapped "+mapped.Count+" new renderers, created "+created.Count+" materials; collision/semantic-state invariants passed. Backup: "+backup;
            }finally{PrefabUtility.UnloadPrefabContents(root);}
        }
        [Serializable] class ExtendReport {public string backup,sourceHash,afterHash;public string[] hidden,mapped,createdMaterials;public bool protectedStateUnchanged;public int meshCount;}
        public static string Verify()
        {
            var checks=new List<string>();
            void Check(string message,bool pass){checks.Add((pass?"PASS ":"FAIL ")+message);}
            var root=PrefabUtility.LoadPrefabContents(LabBuild.Prefab);
            try{
                var model=root.transform.Find("CorridorSample");Check("Blender visual sample present",model);
                Check("visual model adds no colliders",model.GetComponentsInChildren<Collider>().Length==0);
                var plan=JsonUtility.FromJson<Manifest>(File.ReadAllText(Folder+"/manifest.json"));
                var parts=root.GetComponentsInChildren<ShipPart>(true).ToDictionary(p=>p.sourceId);
                Check("old static faces hidden, semantic nodes retained",plan.replaced.All(id=>parts[id].gameObject.activeInHierarchy&&!parts[id].GetComponent<Renderer>().enabled));
                Check(plan.meshCount+" imported editable renderer parts",model.GetComponentsInChildren<MeshRenderer>().Length==plan.meshCount);
                Check("all imported materials use existing industrial shader",model.GetComponentsInChildren<Renderer>().All(r=>r.sharedMaterials.All(m=>m&&m.shader.name=="Wayfarer/Industrial Finish")));
                var labels=root.GetComponentsInChildren<TextMesh>(true);
                Check("all static text uses depth-tested one-sided shader",labels.All(t=>t.GetComponent<Renderer>().sharedMaterial.shader.name=="Wayfarer/World Label"));
                Check("world font density at least 128",labels.All(t=>t.fontSize>=128));
                var rear=root.transform.Find("Habitat return sign").GetComponent<TextMesh>();rear.font.RequestCharactersInTexture(rear.text,rear.fontSize);
                var b=rear.GetComponent<Renderer>().localBounds;
                Check("rear sign glyphs fit physical 1.62m board: "+b.size,b.size.x>0&&b.size.x<1.59f&&b.size.y>0&&b.size.y<.23f);
                var front=parts["n01571"].GetComponentInChildren<TextMesh>();
                Check("two signs face opposite approach directions",Vector3.Dot(-rear.transform.forward,Vector3.back)>.999f&&Vector3.Dot(-front.transform.forward,Vector3.forward)>.999f);
                Check("rear glyph plane outside opaque backing",rear.transform.localPosition.z< -2.134f);
                Check("room lamp refinement retains soft shadow sources",new[]{"n00974","n00990"}.All(id=>parts[id].GetComponent<Light>().shadows==LightShadows.Soft&&Mathf.Approximately(parts[id].GetComponent<Light>().intensity,id=="n00974"?HabitatP1b.RoomIntensity:.86f)));
                Check("cockpit lights at CL-112 state (downward key spot, lowered fill, dash glow behind screen), key still soft-shadowed",CockpitLighting.Applied(root)&&parts["n01261"].GetComponent<Light>().shadows==LightShadows.Soft&&parts["n02177"].GetComponent<Light>().shadows==LightShadows.None&&parts["n01262"].GetComponent<Light>().shadows==LightShadows.None);
                Check("font shader compiled",!ShaderUtil.ShaderHasError(Resources.Load<Shader>("WorldLabel")));
                File.WriteAllLines(Evidence+"/verification.txt",checks);
                if(checks.Any(s=>s.StartsWith("FAIL")))throw new Exception("Corridor verification failed; "+Evidence+"/verification.txt");
                return checks.Count+" checks passed; GPU rendering not executed; "+Evidence+"/verification.txt";
            }finally{PrefabUtility.UnloadPrefabContents(root);}
        }
        static bool Active(Transform t){while(t){if(!t.gameObject.activeSelf)return false;t=t.parent;}return true;}
        public static string SnapshotCurrent(bool fixtures=false)
        {
            Directory.CreateDirectory(Evidence);
            var root=PrefabUtility.LoadPrefabContents(fixtures?GameBuild.PrefabPath:LabBuild.Prefab);
            try{
                var surfaces=new List<Surface>();var labels=new List<Label>();var lamps=new List<Lamp>();
                var target=fixtures?root.GetComponent<Wayfarer.ApplicationModel.GameRoot>().Fixtures:root.transform;
                foreach(var p in target.GetComponentsInChildren<ShipPart>(true)){
                    if(p.exterior||!Active(p.transform))continue;
                    var mf=p.GetComponent<MeshFilter>();var r=p.GetComponent<MeshRenderer>();
                    if(mf&&r&&r.enabled){var mesh=mf.sharedMesh;
                        for(int sub=0;sub<mesh.subMeshCount;sub++){
                            var m=r.sharedMaterials[Math.Min(sub,r.sharedMaterials.Length-1)];
                            surfaces.Add(new Surface{id=p.sourceId,path=p.sourcePath,vertices=mesh.vertices.Select(v=>root.transform.InverseTransformPoint(p.transform.TransformPoint(v))).ToArray(),triangles=mesh.GetTriangles(sub),color=m&&m.HasProperty("_Color")?m.color:Color.gray,emission=m&&m.HasProperty("_EmissionColor")?m.GetColor("_EmissionColor"):Color.black,metal=m&&m.HasProperty("_Metallic")?m.GetFloat("_Metallic"):0,rough=m&&m.HasProperty("_Glossiness")?1-m.GetFloat("_Glossiness"):.6f});
                        }
                    }
                    var t=p.GetComponentsInChildren<TextMesh>().FirstOrDefault(t=>t.transform.parent==p.transform||t.transform==p.transform);
                    if(t&&t.GetComponent<Renderer>().enabled)labels.Add(new Label{id=p.sourceId,text=t.text,shader=t.GetComponent<Renderer>().sharedMaterial.shader.name,position=t.transform.position,right=t.transform.right,up=t.transform.up,forward=t.transform.forward,fontSize=t.fontSize,size=t.characterSize,color=t.color});
                    var l=p.GetComponent<Light>();if(l&&l.enabled)lamps.Add(new Lamp{id=p.sourceId,position=l.transform.position,color=l.color,energy=l.intensity,range=l.range});
                }
                var data=new Snapshot{hash=BackgroundBridge.Hash(LabBuild.Prefab),surfaces=surfaces.ToArray(),labels=labels.ToArray(),lamps=lamps.ToArray()};
                string path=Evidence+(fixtures?"/fixtures.json":"/before.json");
                File.WriteAllText(path,JsonUtility.ToJson(data));return path+": "+surfaces.Count+" surfaces, "+labels.Count+" labels";
            }finally{PrefabUtility.UnloadPrefabContents(root);}
        }
    }
}
