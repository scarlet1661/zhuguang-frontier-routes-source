using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Security.Cryptography;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;
using UnityEditor;
using UnityEditor.SceneManagement;
using Wayfarer.Game;
using Wayfarer.ApplicationModel;
using Wayfarer.Presentation;
using Object=UnityEngine.Object;

namespace Wayfarer.Editor
{
    // A narrow, hash-guarded correction of fields omitted by the frozen Godot export.
    // Source evidence: original authored kestrel.tscn and canopy textures, MAIN-085.
    // Never regenerates meshes, changes transforms, or touches persistent game data.
    public static class AppearanceRepair
    {
        static readonly string[] ShadowIds={"n00958","n00974","n00990","n01006","n01022","n01261","n01400","n01612","n01652","n02184"};
        static readonly int[] TwoSided={6,8,17,19,23,98,99,123,128,129,190,191,229};
        static readonly string[] ProbeIds={"n02178","n02179","n02180","n02181"};
        static readonly Vector3[] ProbeSizes={new Vector3(4.5f,2.5f,4.8f),new Vector3(6.4f,2.8f,6.2f),new Vector3(6.4f,2.8f,5.2f),new Vector3(6.4f,2.8f,2.45f)};
        static readonly string[] GlassIds={"n01810","n01811","n01812"};
        static string Mat(int id)=>Directory.GetFiles(LabBuild.Generated+"/Materials",id.ToString("D3")+"_*.mat").Single();
        static string Rough(int id)=>LabBuild.Generated+"/Textures/canopy_roughness_"+id+".png";
        static string Albedo(int id)=>LabBuild.Generated+"/Textures/texture_"+(id==192?5:6).ToString("D4")+".png";
        static string[] Assets()=>new[]{LabBuild.Prefab}.Concat(TwoSided.Concat(new[]{192,193}).Select(Mat)).Concat(new[]{192,193}.SelectMany(i=>new[]{Rough(i),Albedo(i)})).OrderBy(s=>s,StringComparer.Ordinal).ToArray();
        static string Digest(string s){using(var sha=SHA256.Create())return BitConverter.ToString(sha.ComputeHash(Encoding.UTF8.GetBytes(s))).Replace("-","").ToLowerInvariant();}
        public static string Hash()=>Digest(string.Join("\n",Assets().SelectMany(p=>new[]{p,p+".meta"}).Where(File.Exists).Select(p=>p+":"+BackgroundBridge.Hash(p))));
        static Dictionary<string,ShipPart> Parts(GameObject go)=>go.GetComponentsInChildren<ShipPart>(true).Where(p=>!string.IsNullOrEmpty(p.sourceId)).ToDictionary(p=>p.sourceId);
        static string Geometry(GameObject go)
        {
            var rows=new List<string>();
            foreach(var p in Parts(go).OrderBy(p=>p.Key)){
                var t=p.Value.transform;rows.Add(p.Key+JsonUtility.ToJson(t.localPosition)+JsonUtility.ToJson(t.localRotation)+JsonUtility.ToJson(t.localScale)+t.gameObject.activeSelf);
                var mf=t.GetComponent<MeshFilter>();if(mf)rows.Add(p.Key+AssetDatabase.GetAssetPath(mf.sharedMesh));
                foreach(var c in t.GetComponents<Collider>()){
                    string shape="";
                    if(c is MeshCollider mc)shape=AssetDatabase.GetAssetPath(mc.sharedMesh)+mc.convex+mc.cookingOptions;
                    if(c is BoxCollider bc)shape=JsonUtility.ToJson(bc.center)+JsonUtility.ToJson(bc.size);
                    if(c is CapsuleCollider cc)shape=JsonUtility.ToJson(cc.center)+cc.radius+"/"+cc.height+"/"+cc.direction;
                    if(c is SphereCollider sc)shape=JsonUtility.ToJson(sc.center)+sc.radius;
                    rows.Add(p.Key+c.GetType().Name+c.enabled+c.isTrigger+shape);
                }
            }return Digest(string.Join("\n",rows));
        }
        static string LightShape(GameObject go)=>Digest(string.Join("\n",Parts(go).OrderBy(p=>p.Key).Where(p=>p.Value.GetComponent<Light>()).Select(p=>{
            var l=p.Value.GetComponent<Light>();return p.Key+JsonUtility.ToJson(l.color)+l.intensity.ToString("R",System.Globalization.CultureInfo.InvariantCulture)+"/"+l.range.ToString("R",System.Globalization.CultureInfo.InvariantCulture)+"/"+l.spotAngle.ToString("R",System.Globalization.CultureInfo.InvariantCulture)+l.type;
        })));
        public static string Repair(string expected)
        {
            if(Hash()!=expected)throw new Exception("Stale appearance asset hash; inspect again");
            foreach(string p in Assets())if(EditorUtility.IsDirty(AssetDatabase.LoadMainAssetAtPath(p)))throw new Exception("Unsaved asset: "+p);
            var shader=Shader.Find("Wayfarer/Canopy Glass");
            if(!shader||ShaderUtil.ShaderHasError(shader))throw new Exception("Glass shader missing or has errors");
            string backup="Automation/Backups/appearance-"+Guid.NewGuid().ToString("N");
            foreach(string p in Assets().SelectMany(p=>new[]{p,p+".meta"}).Where(File.Exists)){
                string target=backup+"/"+p;Directory.CreateDirectory(Path.GetDirectoryName(target));File.Copy(p,target);
            }
            GameObject ship=PrefabUtility.LoadPrefabContents(LabBuild.Prefab);
            try{
                var parts=Parts(ship);string geometry=Geometry(ship),lights=LightShape(ship);
                foreach(var pair in parts){var light=pair.Value.GetComponent<Light>();if(!light)continue;
                    light.shadows=ShadowIds.Contains(pair.Key)?LightShadows.Soft:LightShadows.None;
                    if(ShadowIds.Contains(pair.Key))light.renderMode=LightRenderMode.ForcePixel;
                }
                foreach(string id in GlassIds)parts[id].GetComponent<Renderer>().shadowCastingMode=ShadowCastingMode.Off;
                for(int i=0;i<ProbeIds.Length;i++){
                    var probe=parts[ProbeIds[i]].GetComponent<ReflectionProbe>();
                    if(!probe)probe=parts[ProbeIds[i]].gameObject.AddComponent<ReflectionProbe>();
                    probe.enabled=false;probe.refreshMode=ReflectionProbeRefreshMode.ViaScripting;probe.mode=ReflectionProbeMode.Realtime;
                    probe.timeSlicingMode=ReflectionProbeTimeSlicingMode.IndividualFaces;probe.resolution=128;probe.hdr=true;
                    probe.boxProjection=true;probe.size=ProbeSizes[i];probe.center=Vector3.zero;probe.intensity=.55f;
                    probe.nearClipPlane=.1f;probe.farClipPlane=12;probe.blendDistance=.3f;probe.importance=1;
                    probe.clearFlags=ReflectionProbeClearFlags.SolidColor;probe.backgroundColor=new Color(.035f,.04f,.05f);
                    probe.enabled=true;
                }
                if(Geometry(ship)!=geometry||LightShape(ship)!=lights)throw new Exception("Repair changed geometry/collision or light color/shape");
                PrefabUtility.SaveAsPrefabAsset(ship,LabBuild.Prefab);
            }finally{PrefabUtility.UnloadPrefabContents(ship);}
            foreach(int id in TwoSided){var m=AssetDatabase.LoadAssetAtPath<Material>(Mat(id));m.SetFloat("_Cull",0);EditorUtility.SetDirty(m);AssetDatabase.SaveAssetIfDirty(m);}
            foreach(int id in new[]{192,193}){
                var rough=(TextureImporter)AssetImporter.GetAtPath(Rough(id));rough.sRGBTexture=false;rough.mipmapEnabled=true;rough.filterMode=FilterMode.Trilinear;rough.anisoLevel=4;rough.wrapMode=TextureWrapMode.Clamp;rough.textureCompression=TextureImporterCompression.Uncompressed;rough.SaveAndReimport();
                var albedo=(TextureImporter)AssetImporter.GetAtPath(Albedo(id));albedo.anisoLevel=4;albedo.SaveAndReimport();
                var m=AssetDatabase.LoadAssetAtPath<Material>(Mat(id));var tex=m.mainTexture;var color=m.color;
                m.shader=shader;m.shaderKeywords=Array.Empty<string>();m.color=color;m.mainTexture=tex;
                m.SetTexture("_RoughnessMap",AssetDatabase.LoadAssetAtPath<Texture2D>(Rough(id)));m.SetFloat("_Roughness",1);m.SetFloat("_Metallic",0);m.renderQueue=3000;
                EditorUtility.SetDirty(m);AssetDatabase.SaveAssetIfDirty(m);
            }
            return "Backed up to "+backup+"; repaired omitted appearance fields; afterHash="+Hash();
        }
        public static string Verify()
        {
            string dir="Automation/AppearanceVerification/"+Guid.NewGuid().ToString("N");Directory.CreateDirectory(dir);
            var original=SceneManager.GetActiveScene();bool dirty=original.isDirty;var cursor=Cursor.lockState;bool visible=Cursor.visible;
            var scene=EditorSceneManager.NewPreviewScene();var checks=new List<object>();bool passed=true;
            void Check(string name,bool ok){checks.Add(D.M("name",name,"pass",ok));passed&=ok;}
            try{
                var root=((GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(GameBuild.PrefabPath),scene)).GetComponent<GameRoot>();
                var parts=Parts(root.Ship.gameObject);var source=LabBuild.ReadSource();
                Check("four authored probes present",root.Ship.GetComponentsInChildren<ReflectionProbe>(true).Length==4);
                for(int i=0;i<ProbeIds.Length;i++){
                    var p=parts[ProbeIds[i]].GetComponent<ReflectionProbe>();
                    Check(ProbeIds[i]+" bounded local reflection, no automatic editor rendering",p&&p.size==ProbeSizes[i]&&p.boxProjection&&p.mode==ReflectionProbeMode.Realtime&&p.refreshMode==ReflectionProbeRefreshMode.ViaScripting&&p.resolution==128&&Mathf.Approximately(p.intensity,.55f));
                }
                foreach(var n in source.nodes.Where(n=>!string.IsNullOrEmpty(n.lightType))){
                    var l=parts[n.bindingId].GetComponent<Light>();bool cast=ShadowIds.Contains(n.bindingId);
                    // Authored refinements replace the export values only for their own lights: the two corridor lamps
                    // (MAIN-096 CorridorSample.Install) and the three cockpit lights (CockpitLighting, CL-111/112).
                    float energy=n.energy,range=n.range,angle=n.angle;
                    if(CockpitLighting.TryExpected(n.bindingId,out var authored)){energy=authored.intensity;range=authored.range;angle=authored.spotAngle;}
                    else if(n.bindingId=="n00974")energy=HabitatP1b.RoomIntensity;
                    else if(n.bindingId=="n00958")energy=HabitatP1b.ForwardIntensity;
                    else if(n.bindingId=="n00990")energy=.86f;
                    else if(n.bindingId=="n01022")energy=MaintenanceP1a.Intensity; // CL-114 P1a authored height/illuminance adjustment.
                    Check(n.bindingId+" original shadows and light shape",l&&((l.shadows!=LightShadows.None)==cast)&&(!cast||l.renderMode==LightRenderMode.ForcePixel)&&Mathf.Abs(l.intensity-energy)<.0001f&&Mathf.Abs(l.range-range)<.0001f&&l.color==LabBuild.C(n.lightColor)&&(l.type!=LightType.Spot||Mathf.Abs(l.spotAngle-angle)<.0001f));
                }
                foreach(string id in GlassIds)Check(id+" transparent glass does not cast opaque shadow",parts[id].GetComponent<Renderer>().shadowCastingMode==ShadowCastingMode.Off);
                foreach(int id in TwoSided)Check(id+" original industrial backfaces retained",AssetDatabase.LoadAssetAtPath<Material>(Mat(id)).GetFloat("_Cull")==0);
                foreach(int id in new[]{192,193}){
                    var m=AssetDatabase.LoadAssetAtPath<Material>(Mat(id));var importer=(TextureImporter)AssetImporter.GetAtPath(Rough(id));
                    Check(id+" original alpha image and linear roughness restored",m.shader.name=="Wayfarer/Canopy Glass"&&m.renderQueue==3000&&m.mainTexture==AssetDatabase.LoadAssetAtPath<Texture2D>(Albedo(id))&&m.GetTexture("_RoughnessMap")==AssetDatabase.LoadAssetAtPath<Texture2D>(Rough(id))&&!importer.sRGBTexture&&importer.mipmapEnabled&&m.GetFloat("_Roughness")==1);
                }
                foreach(var originalMaterial in source.materials.Where(m=>m.family==1)){
                    var m=AssetDatabase.LoadAssetAtPath<Material>(Mat(originalMaterial.id));
                    var detail=m.GetTexture("_Detail");
                    Check(originalMaterial.id+" original metalness, roughness and linear grain",m.shader.name=="Wayfarer/Industrial Finish"&&Mathf.Approximately(m.GetFloat("_Metallic"),originalMaterial.metallic)&&Mathf.Approximately(m.GetFloat("_Glossiness"),1-originalMaterial.roughness)&&m.color==LabBuild.C(originalMaterial.color)&&detail&&!((TextureImporter)AssetImporter.GetAtPath(AssetDatabase.GetAssetPath(detail))).sRGBTexture);
                }
                foreach(string name in new[]{"Wayfarer/Canopy Glass","Wayfarer/Industrial Finish","Wayfarer/Double Sided PBR"}){
                    var shader=Shader.Find(name);Check(name+" native shader import has no errors",shader&&!ShaderUtil.ShaderHasError(shader));
                    File.WriteAllText(dir+"/"+name.Split('/').Last().Replace(" ","-")+"-messages.txt",shader?string.Join("\n",ShaderUtil.GetShaderMessages(shader).Select(m=>m.severity+": "+m.message)):"missing");
                }
                Check("editor preview refuses runtime reflection capture",!CabinReflections.CanCapture);
                File.WriteAllText(dir+"/invariants.json",GameJson.Serialize(D.M("geometry",Geometry(root.Ship.gameObject),"lightShape",LightShape(root.Ship.gameObject),"assetHash",Hash())));
            }finally{EditorSceneManager.ClosePreviewScene(scene);}
            Check("active scene, dirty state and cursor unchanged",SceneManager.GetActiveScene()==original&&original.isDirty==dirty&&cursor==Cursor.lockState&&visible==Cursor.visible);
            File.WriteAllText(dir+"/result.json",GameJson.Serialize(D.M("passed",passed,"checks",checks,"graphicsValidated",false,"renderSubmitted",false,"personalSavesAccessed",false)));
            if(!passed)throw new Exception("Appearance verification failed; "+dir);
            return dir;
        }
    }
}
