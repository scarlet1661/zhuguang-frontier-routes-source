using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using Wayfarer.Game;
namespace Wayfarer.Editor
{
    // Separate, finite migration inbox: does not edit Claude's bridge, prefab or material parameters.
    // Uses the same live-editor busy guard; never consumes work in a build/batch process.
    [InitializeOnLoad] public static class UrpMigration
    {
        const string Queue="Automation/URP", Folder="Assets/Wayfarer/RenderPipeline";
        const string PipelinePath=Folder+"/WayfarerURP.asset", RendererPath=Folder+"/WayfarerRenderer.asset";
        [Serializable] public class Request { public string id,operation,expectedHash; }
        [Serializable] public class Entry { public string path,hash,shader; }
        [Serializable] public class Plan { public Entry[] files; }
        [Serializable] class MigrationReceipt { public string backup; }
        static double next;
        static UrpMigration(){EditorApplication.update+=Tick;}
        static void Tick()
        {
            if(Application.isBatchMode||EditorApplication.timeSinceStartup<next)return;
            next=EditorApplication.timeSinceStartup+1;
            if(BackgroundBridge.BusyReason()!=null||BuildPipeline.isBuildingPlayer)return;
            if(Directory.Exists("Automation/Processing")&&Directory.GetFiles("Automation/Processing","*.json").Length>0)return;
            if(!Directory.Exists(Queue+"/Inbox"))return;
            var path=Directory.GetFiles(Queue+"/Inbox","*.json").OrderBy(x=>x).FirstOrDefault();if(path==null)return;
            Request r=null;
            try {
                r=JsonUtility.FromJson<Request>(File.ReadAllText(path));
                if(r==null||!System.Text.RegularExpressions.Regex.IsMatch(r.id??"","\\A[a-zA-Z0-9_-]{1,80}\\z"))throw new Exception("Invalid URP request");
                string result=r.operation=="inspect"?Inspect():r.operation=="migrate"?Migrate(r.expectedHash):r.operation=="persist"?Persist(r.expectedHash):r.operation=="repair_keywords"?RepairKeywords(r.expectedHash):r.operation=="verify"?Verify():throw new Exception("Unsupported fixed URP operation");
                WriteReceipt(r,"ok",result);
            }catch(Exception e){if(r!=null)WriteReceipt(r,"error",e.ToString());}
            finally{Directory.CreateDirectory(Queue+"/Archive");File.Move(path,Queue+"/Archive/"+Path.GetFileName(path));}
        }
        static void WriteReceipt(Request r,string status,string message){Directory.CreateDirectory(Queue+"/Results");File.WriteAllText(Queue+"/Results/"+r.id+".json",GameJson.Serialize(D.M("status",status,"message",message,"utc",DateTime.UtcNow.ToString("o"))));}
        // Font sub-assets legitimately use GUI/Text Shader for IMGUI. Only authored .mat assets are converted.
        static IEnumerable<string> Materials()=>AssetDatabase.FindAssets("t:Material",new[]{"Assets/Wayfarer"}).Select(AssetDatabase.GUIDToAssetPath).Where(p=>p.EndsWith(".mat",StringComparison.OrdinalIgnoreCase)).OrderBy(x=>x);
        static string Inspect()
        {
            Directory.CreateDirectory(Queue);
            var entries=new List<Entry>();var inventory=new List<object>();
            foreach(string p in Materials()){
                var m=AssetDatabase.LoadAssetAtPath<Material>(p);string shader=m.shader?m.shader.name:"MISSING";
                inventory.Add(D.M("path",p,"shader",shader,"dirty",EditorUtility.IsDirty(m),"queue",m.renderQueue,"keywords",m.shaderKeywords,"oldKeywords",OldKeywords(p)));
                if(EditorUtility.IsDirty(m)&&OldKeywords(p)!=null){
                    var disk=UnityEditorInternal.InternalEditorUtility.LoadSerializedFileAndForget(p);
                    try { Directory.CreateDirectory(Queue+"/DirtyAudit");File.WriteAllText(Queue+"/DirtyAudit/"+Path.GetFileName(p)+".json",GameJson.Serialize(D.M("live",EditorJsonUtility.ToJson(m),"disk",EditorJsonUtility.ToJson(disk.OfType<Material>().Single())))); }
                    finally {foreach(var o in disk)UnityEngine.Object.DestroyImmediate(o);}
                }
                if(shader=="Standard"||shader=="Universal Render Pipeline/Lit")entries.Add(new Entry{path=p,hash=BackgroundBridge.Hash(p),shader=shader});
            }
            foreach(string p in new[]{"ProjectSettings/GraphicsSettings.asset","ProjectSettings/QualitySettings.asset"})entries.Add(new Entry{path=p,hash=BackgroundBridge.Hash(p),shader="settings"});
            foreach(string p in new[]{PipelinePath,RendererPath})if(File.Exists(p))entries.Add(new Entry{path=p,hash=BackgroundBridge.Hash(p),shader="settings"});
            File.WriteAllText(Queue+"/plan.json",JsonUtility.ToJson(new Plan{files=entries.ToArray()},true));
            File.WriteAllText(Queue+"/inventory.json",GameJson.Serialize(D.M("materials",inventory,"pipeline",GraphicsSettings.currentRenderPipeline?GraphicsSettings.currentRenderPipeline.name:"Built-in","planHash",BackgroundBridge.Hash(Queue+"/plan.json"))));
            return Queue+"/inventory.json";
        }
        static bool IsPipelineSetting(string path)=>path=="ProjectSettings/GraphicsSettings.asset"||path=="ProjectSettings/QualitySettings.asset";
        static void SaveSettings(UniversalRenderPipelineAsset pipeline)
        {
            GraphicsSettings.defaultRenderPipeline=pipeline;
            string guid=AssetDatabase.AssetPathToGUID(PipelinePath);
            foreach(string path in new[]{"ProjectSettings/GraphicsSettings.asset","ProjectSettings/QualitySettings.asset"}){
                // Patch only pipeline references on disk. Do not Save Project, serialize native settings wholesale,
                // clear their dirty flags, or flush unrelated unsaved settings/assets from the user's editor.
                string text=File.ReadAllText(path),hash=BackgroundBridge.Hash(path);
                string field=path.Contains("Quality")?"customRenderPipeline":"m_CustomRenderPipeline";
                string pattern=@"(?m)^(\s*"+field+@":) \{[^\r\n]*\}";
                int count=System.Text.RegularExpressions.Regex.Matches(text,pattern).Count;
                if(count!=(path.Contains("Quality")?QualitySettings.names.Length:1))throw new Exception("Unexpected pipeline setting layout: "+path);
                string updated=System.Text.RegularExpressions.Regex.Replace(text,pattern,"$1 {fileID: 11400000, guid: "+guid+", type: 2}");
                var so=new SerializedObject(AssetDatabase.LoadAllAssetsAtPath(path).First());
                if(path.Contains("Quality")){
                    var levels=so.FindProperty("m_QualitySettings");for(int i=0;i<levels.arraySize;i++)levels.GetArrayElementAtIndex(i).FindPropertyRelative(field).objectReferenceValue=pipeline;
                }else so.FindProperty(field).objectReferenceValue=pipeline;
                so.ApplyModifiedPropertiesWithoutUndo();
                if(BackgroundBridge.Hash(path)!=hash)throw new Exception("Settings changed before pipeline write: "+path);
                string temp=path+".urp-tmp";File.WriteAllText(temp,updated,new System.Text.UTF8Encoding(false));File.Replace(temp,path,null);
                if(!File.ReadAllText(path).Contains(guid))throw new Exception("Pipeline setting did not persist: "+path);
            }
        }
        static string Persist(string expected)
        {
            string planPath=Queue+"/plan.json";if(string.IsNullOrEmpty(expected)||BackgroundBridge.Hash(planPath)!=expected)throw new Exception("Stale persist plan");
            var plan=JsonUtility.FromJson<Plan>(File.ReadAllText(planPath));
            foreach(var e in plan.files){if(BackgroundBridge.Hash(e.path)!=e.hash)throw new Exception("Changed since inspect: "+e.path);var o=AssetDatabase.LoadMainAssetAtPath(e.path);if(o&&EditorUtility.IsDirty(o)&&!IsPipelineSetting(e.path))throw new Exception("Unsaved asset edits: "+e.path);}
            string backup=Queue+"/Backups/persist-"+Guid.NewGuid().ToString("N");Directory.CreateDirectory(backup);
            foreach(var e in plan.files.Where(e=>e.shader=="settings")){string target=backup+"/"+e.path;Directory.CreateDirectory(Path.GetDirectoryName(target));File.Copy(e.path,target);}
            var p=AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(PipelinePath);if(!p)throw new Exception("Missing pipeline");
            var ps=new SerializedObject(p);ps.FindProperty("m_AdditionalLightsShadowResolutionTierLow").intValue=128;ps.FindProperty("m_AdditionalLightsShadowResolutionTierMedium").intValue=256;ps.FindProperty("m_AdditionalLightsShadowResolutionTierHigh").intValue=512;ps.ApplyModifiedPropertiesWithoutUndo();EditorUtility.SetDirty(p);AssetDatabase.SaveAssetIfDirty(p);
            SaveSettings(p);return "URP settings persisted; backup "+backup;
        }
        static void Bool(SerializedObject s,string name,bool value){var p=s.FindProperty(name);if(p==null)throw new Exception("URP property missing: "+name);p.boolValue=value;}
        static string Migrate(string expected)
        {
            string planPath=Queue+"/plan.json";
            if(string.IsNullOrEmpty(expected)||!File.Exists(planPath)||BackgroundBridge.Hash(planPath)!=expected)throw new Exception("Stale URP plan");
            var plan=JsonUtility.FromJson<Plan>(File.ReadAllText(planPath));
            if(AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(PipelinePath))throw new Exception("Pipeline already configured; inspect/verify without overwriting");
            foreach(var e in plan.files){
                if(e.hash!=BackgroundBridge.Hash(e.path))throw new Exception("Changed since inspect: "+e.path);
                var obj=AssetDatabase.LoadMainAssetAtPath(e.path);if(obj&&EditorUtility.IsDirty(obj))throw new Exception("Unsaved edits: "+e.path);
            }
            var protectedPaths=Directory.GetFiles("Assets/Wayfarer","*.prefab",SearchOption.AllDirectories).Concat(Directory.GetFiles("Assets/Wayfarer","*.unity",SearchOption.AllDirectories)).ToArray();
            var protectedHashes=protectedPaths.ToDictionary(p=>p,BackgroundBridge.Hash);
            string backup=Queue+"/Backups/"+Guid.NewGuid().ToString("N");Directory.CreateDirectory(backup);
            foreach(var e in plan.files){string dst=backup+"/"+e.path;Directory.CreateDirectory(Path.GetDirectoryName(dst));File.Copy(e.path,dst);}
            File.WriteAllText(backup+"/plan.json",File.ReadAllText(planPath));
            if(!AssetDatabase.IsValidFolder(Folder))AssetDatabase.CreateFolder("Assets/Wayfarer","RenderPipeline");
            var renderer=ScriptableObject.CreateInstance<UniversalRendererData>();renderer.name="Wayfarer Forward Plus";renderer.renderingMode=RenderingMode.ForwardPlus;
            AssetDatabase.CreateAsset(renderer,RendererPath);
            var pipeline=UniversalRenderPipelineAsset.Create(renderer);pipeline.name="Wayfarer URP";
            pipeline.renderScale=1;pipeline.msaaSampleCount=4;pipeline.supportsHDR=true;pipeline.supportsCameraDepthTexture=true;pipeline.supportsCameraOpaqueTexture=false;
            pipeline.shadowDistance=120;pipeline.mainLightShadowmapResolution=2048;pipeline.additionalLightsShadowmapResolution=4096;
            var ps=new SerializedObject(pipeline);
            ps.FindProperty("m_MainLightRenderingMode").intValue=(int)LightRenderingMode.PerPixel;
            ps.FindProperty("m_AdditionalLightsRenderingMode").intValue=(int)LightRenderingMode.PerPixel;
            Bool(ps,"m_MainLightShadowsSupported",true);Bool(ps,"m_AdditionalLightShadowsSupported",true);Bool(ps,"m_SoftShadowsSupported",true);
            Bool(ps,"m_ReflectionProbeBlending",true);Bool(ps,"m_ReflectionProbeBoxProjection",true);Bool(ps,"m_ReflectionProbeAtlas",true);ps.ApplyModifiedPropertiesWithoutUndo();
            AssetDatabase.CreateAsset(pipeline,PipelinePath);
            var converted=new List<object>();var lit=Shader.Find("Universal Render Pipeline/Lit");if(!lit)throw new Exception("URP Lit not installed");
            foreach(var e in plan.files.Where(e=>e.shader=="Standard")){
                // Recheck immediately before every write, preserving late edits in another session.
                if(e.hash!=BackgroundBridge.Hash(e.path))throw new Exception("Material changed during migration: "+e.path);
                var m=AssetDatabase.LoadAssetAtPath<Material>(e.path);if(EditorUtility.IsDirty(m))throw new Exception("Unsaved material: "+e.path);
                var color=m.color;var tex=m.mainTexture;var scale=m.mainTextureScale;var offset=m.mainTextureOffset;
                bool metallicMap=m.IsKeywordEnabled("_METALLICGLOSSMAP"),albedoSmooth=m.IsKeywordEnabled("_SMOOTHNESS_TEXTURE_ALBEDO_CHANNEL_A");
                float smooth=m.GetFloat(metallicMap||albedoSmooth?"_GlossMapScale":"_Glossiness"),mode=m.GetFloat("_Mode");
                var retainedKeywords=new[]{"_EMISSION","_NORMALMAP","_PARALLAXMAP","_SPECULARHIGHLIGHTS_OFF"}.Where(m.IsKeywordEnabled).ToArray();
                int queue=m.renderQueue;m.shader=lit;foreach(string key in retainedKeywords)m.EnableKeyword(key);m.SetColor("_BaseColor",color);m.SetTexture("_BaseMap",tex);m.SetTextureScale("_BaseMap",scale);m.SetTextureOffset("_BaseMap",offset);m.SetFloat("_Smoothness",smooth);
                // URP's material postprocessor derives _EMISSION from GI flags. Preserve the authored visible glow;
                // BakedEmissive enables that shader feature but does not start or schedule a lighting bake.
                if(retainedKeywords.Contains("_EMISSION"))m.globalIlluminationFlags=(m.globalIlluminationFlags&~MaterialGlobalIlluminationFlags.EmissiveIsBlack)|MaterialGlobalIlluminationFlags.BakedEmissive;
                m.SetFloat("_Surface",mode>=2?1:0);m.SetFloat("_Blend",mode==3?1:0);m.SetFloat("_AlphaClip",mode==1?1:0);
                m.SetFloat("_SmoothnessTextureChannel",albedoSmooth?1:0);
                SetKeyword(m,"_SURFACE_TYPE_TRANSPARENT",mode>=2);SetKeyword(m,"_ALPHATEST_ON",mode==1);SetKeyword(m,"_ALPHAPREMULTIPLY_ON",mode==3);
                SetKeyword(m,"_METALLICSPECGLOSSMAP",metallicMap);m.DisableKeyword("_METALLICGLOSSMAP");m.DisableKeyword("_ALPHABLEND_ON");
                m.SetFloat("_SrcBlend",mode==2?(int)BlendMode.SrcAlpha:(int)BlendMode.One);m.SetFloat("_DstBlend",mode>=2?(int)BlendMode.OneMinusSrcAlpha:(int)BlendMode.Zero);m.SetFloat("_ZWrite",mode>=2?0:1);
                m.SetOverrideTag("RenderType",mode>=2?"Transparent":mode==1?"TransparentCutout":"Opaque");m.renderQueue=queue;
                EditorUtility.SetDirty(m);AssetDatabase.SaveAssetIfDirty(m);converted.Add(D.M("path",e.path,"mode",mode,"queue",queue));
            }
            SaveSettings(pipeline);
            AssetDatabase.SaveAssetIfDirty(renderer);AssetDatabase.SaveAssetIfDirty(pipeline);
            bool preserved=protectedHashes.All(x=>BackgroundBridge.Hash(x.Key)==x.Value);
            File.WriteAllText(Queue+"/migration.json",GameJson.Serialize(D.M("backup",backup,"converted",converted,"prefabAndSceneFilesPreserved",preserved,"savesAccessed",false,"gpuVerified",false)));
            if(!preserved)throw new Exception("Prefab/scene changed concurrently; inspect before acceptance");
            return Queue+"/migration.json";
        }
        static void SetKeyword(Material m,string keyword,bool enabled){if(enabled)m.EnableKeyword(keyword);else m.DisableKeyword(keyword);}
        static string[] OldKeywords(string materialPath)
        {
            if(!File.Exists(Queue+"/migration.json"))return null;
            var receipt=JsonUtility.FromJson<MigrationReceipt>(File.ReadAllText(Queue+"/migration.json"));
            if(!receipt.backup.StartsWith(Queue+"/Backups/",StringComparison.Ordinal)||receipt.backup.Contains(".."))throw new Exception("Invalid migration backup");
            string path=receipt.backup+"/"+materialPath;if(!File.Exists(path))return null;
            string text=File.ReadAllText(path);var group=System.Text.RegularExpressions.Regex.Match(text,@"(?s)m_ValidKeywords:\s*\r?\n(.*?)  m_InvalidKeywords").Groups[1].Value;
            return group.Split('\n').Select(s=>s.Trim()).Where(s=>s.StartsWith("- _")).Select(s=>s.Substring(2)).ToArray();
        }
        static string RepairKeywords(string expected)
        {
            if(string.IsNullOrEmpty(expected)||BackgroundBridge.Hash(Queue+"/plan.json")!=expected)throw new Exception("Stale keyword plan");
            var plan=JsonUtility.FromJson<Plan>(File.ReadAllText(Queue+"/plan.json"));
            var targets=plan.files.Where(e=>e.shader=="Universal Render Pipeline/Lit"&&OldKeywords(e.path)!=null).ToArray();
            foreach(var e in targets){var m=AssetDatabase.LoadAssetAtPath<Material>(e.path);if(BackgroundBridge.Hash(e.path)!=e.hash||(EditorUtility.IsDirty(m)&&!OnlyEmissionPostprocessChange(m,e.path)))throw new Exception("Material changed or unsaved: "+e.path);}
            string backup=Queue+"/Backups/keywords-"+Guid.NewGuid().ToString("N");var repaired=new List<object>();
            foreach(var e in targets){
                var m=AssetDatabase.LoadAssetAtPath<Material>(e.path);var keys=OldKeywords(e.path);
                var desired=new[]{"_EMISSION","_NORMALMAP","_PARALLAXMAP","_SPECULARHIGHLIGHTS_OFF"};
                bool emissionFlag=!keys.Contains("_EMISSION")||(m.globalIlluminationFlags&MaterialGlobalIlluminationFlags.AnyEmissive)!=0;
                bool colorAlias=(m.GetColor("_Color")-m.GetColor("_BaseColor")).maxColorComponent>0.000001f||(m.GetColor("_BaseColor")-m.GetColor("_Color")).maxColorComponent>0.000001f;
                if(desired.All(k=>m.IsKeywordEnabled(k)==keys.Contains(k))&&emissionFlag&&!colorAlias&&!EditorUtility.IsDirty(m))continue;
                string dst=backup+"/"+e.path;Directory.CreateDirectory(Path.GetDirectoryName(dst));File.Copy(e.path,dst);
                if(keys.Contains("_EMISSION"))m.globalIlluminationFlags=(m.globalIlluminationFlags&~MaterialGlobalIlluminationFlags.EmissiveIsBlack)|MaterialGlobalIlluminationFlags.BakedEmissive;
                if(colorAlias)m.SetColor("_Color",m.GetColor("_BaseColor"));
                foreach(string k in desired)SetKeyword(m,k,keys.Contains(k));EditorUtility.SetDirty(m);AssetDatabase.SaveAssetIfDirty(m);repaired.Add(D.M("path",e.path,"keywords",keys));
            }
            File.WriteAllText(Queue+"/keywords.json",GameJson.Serialize(D.M("backup",backup,"repaired",repaired,"valuesAndTexturesChanged",false)));return Queue+"/keywords.json";
        }
        static bool OnlyEmissionPostprocessChange(Material live,string path)
        {
            // Never waive the dirty guard for authored changes. Compare every serialized field to a detached
            // disk object; only the installed URP material validator's derived changes are allowed. No scene is saved.
            var objects=UnityEditorInternal.InternalEditorUtility.LoadSerializedFileAndForget(path);
            try {
                var disk=objects.OfType<Material>().Single();
                if(EditorJsonUtility.ToJson(live)==EditorJsonUtility.ToJson(disk))return true;
                BaseShaderGUI.SetMaterialKeywords(disk,UnityEditor.Rendering.Universal.ShaderGUI.LitGUI.SetMaterialKeywords);
                return EditorJsonUtility.ToJson(live)==EditorJsonUtility.ToJson(disk);
            }finally{foreach(var o in objects)UnityEngine.Object.DestroyImmediate(o);}
        }
        static string Verify()
        {
            var checks=new List<object>();void Check(string name,bool pass){checks.Add(D.M("name",name,"pass",pass));}
            var p=GraphicsSettings.defaultRenderPipeline as UniversalRenderPipelineAsset;
            Check("URP selected",p&&GraphicsSettings.currentRenderPipeline==p);
            string guid=AssetDatabase.AssetPathToGUID(PipelinePath);
            Check("graphics and all quality levels persisted",!string.IsNullOrEmpty(guid)&&File.ReadAllText("ProjectSettings/GraphicsSettings.asset").Contains(guid)&&System.Text.RegularExpressions.Regex.Matches(File.ReadAllText("ProjectSettings/QualitySettings.asset"),guid).Count==QualitySettings.names.Length);
            Check("native resolution HDR MSAA",p&&p.renderScale==1&&p.msaaSampleCount==4&&p.supportsHDR);
            Check("per-pixel cabin lights and shadows",p&&p.additionalLightsRenderingMode==LightRenderingMode.PerPixel&&p.supportsAdditionalLightShadows&&p.supportsMainLightShadows&&p.additionalLightsShadowmapResolution>=4096);
            Check("probe blending and box projection",p&&p.reflectionProbeBlending&&p.reflectionProbeBoxProjection);
            var rd=AssetDatabase.LoadAssetAtPath<UniversalRendererData>(RendererPath);Check("Forward Plus avoids per-object cabin light limit",rd&&rd.renderingMode==RenderingMode.ForwardPlus);
            var materials=new List<object>();
            foreach(string path in Materials()){
                var m=AssetDatabase.LoadAssetAtPath<Material>(path);string shader=m.shader?m.shader.name:"MISSING";
                bool compatible=m.shader&&(shader.StartsWith("Universal Render Pipeline/")||shader.StartsWith("Wayfarer/"));
                Check(path+" supported shader",compatible&&m.GetTag("RenderPipeline",false,"")=="UniversalPipeline");if(!compatible)materials.Add(D.M("path",path,"shader",shader));
                if(shader=="Universal Render Pipeline/Lit"){
                    var old=OldKeywords(path);if(old!=null)Check(path+" authored emission and normal-map keywords retained",new[]{"_EMISSION","_NORMALMAP","_PARALLAXMAP","_SPECULARHIGHLIGHTS_OFF"}.All(k=>m.IsKeywordEnabled(k)==old.Contains(k)));
                }
            }
            var errors=new List<object>();
            foreach(string path in AssetDatabase.FindAssets("t:Shader",new[]{"Assets/Wayfarer"}).Select(AssetDatabase.GUIDToAssetPath)){
                var s=AssetDatabase.LoadAssetAtPath<Shader>(path);
                // Compile the selected passes without submitting a camera render or opening a window.
                var probe=new Material(s);for(int pass=0;pass<probe.passCount;pass++)ShaderUtil.CompilePass(probe,pass,false);UnityEngine.Object.DestroyImmediate(probe);
                foreach(var e in ShaderUtil.GetShaderMessages(s))if(e.severity==UnityEditor.Rendering.ShaderCompilerMessageSeverity.Error)errors.Add(D.M("shader",s.name,"message",e.message,"line",e.line));
                Check(path+" no shader import errors",!ShaderUtil.ShaderHasError(s));
            }
            foreach(string file in new[]{"WorldLabel","InstrumentText"}){
                string src=File.ReadAllText("Assets/Wayfarer/Resources/"+file+".shader");var m=new Material(Resources.Load<Shader>(file));
                Check(file+" URP alpha text with scene depth",m.FindPass("WayfarerText")>=0&&src.Contains("ZTest LEqual")&&!src.Contains("ZTest Always"));UnityEngine.Object.DestroyImmediate(m);
            }
            var glass=new Material(Shader.Find("Wayfarer/Canopy Glass"));Check("glass premultiplied transparent without opaque shadow/depth",glass.FindPass("WayfarerForward")>=0&&glass.FindPass("ShadowCaster")<0&&glass.FindPass("DepthOnly")<0);UnityEngine.Object.DestroyImmediate(glass);
            string output=Queue+"/verify-"+Guid.NewGuid().ToString("N")+".json";
            File.WriteAllText(output,GameJson.Serialize(D.M("checks",checks,"unsupported",materials,"shaderErrors",errors,"gpuVerified",false,"syntheticOnly",true)));return output;
        }
    }
}
