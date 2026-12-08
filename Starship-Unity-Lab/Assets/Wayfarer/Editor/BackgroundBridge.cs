using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

namespace Wayfarer.Editor
{
    [Serializable] public class LabRequest
    {
        public string id, operation, assetPath, targetId, expectedHash;
        public float[] position, rotation, scale, color;
        public float metallic=-1, roughness=-1;
    }
    [Serializable] public class PartInfo
    {
        public string id,path;
        public float[] position,rotation,scale;
        public string[] materials;
    }
    [Serializable] public class LabResult
    {
        public string bridgeVersion="82.2";
        public string id,operation,status,message,assetPath,beforeHash,afterHash,backup,utc;
        public PartInfo[] parts;
        public int editorPid;
    }
    [InitializeOnLoad]
    public static class BackgroundBridge
    {
        internal static string TestQueue;
        public static string Queue=>TestQueue??"Automation";
        static double nextTick,nextHeartbeat;
        static bool working;
        static bool refreshPending;
        static int heartbeatFailures;
        static double nextWarning;
        static BackgroundBridge(){EditorApplication.update+=Tick;}
        public static void EnsureDirectories()
        {
            foreach(string d in new[]{"Inbox","Processing","Results","Archive","Backups"})Directory.CreateDirectory(Queue+"/"+d);
        }
        public static string Hash(string path)
        {
            using(var sha=SHA256.Create())return BitConverter.ToString(sha.ComputeHash(File.ReadAllBytes(path))).Replace("-","").ToLowerInvariant();
        }
        static string HashText(string value)
        {
            using(var sha=SHA256.Create())return BitConverter.ToString(sha.ComputeHash(Encoding.UTF8.GetBytes(value))).Replace("-","").ToLowerInvariant();
        }
        static void AtomicWrite(string path,string text)
        {
            string tmp=path+".tmp";File.WriteAllText(tmp,text,new UTF8Encoding(false));
            if(File.Exists(path))File.Replace(tmp,path,null);else File.Move(tmp,path);
        }
        internal static bool TryHeartbeat(string text)
        {
            // Windows readers may briefly deny delete sharing. Keep the previous complete
            // heartbeat and retry on a later editor tick, without blocking commands or the UI.
            try{AtomicWrite(Queue+"/editor-status.json",text);heartbeatFailures=0;return true;}
            catch(IOException)
            {
                heartbeatFailures++;
                if(heartbeatFailures>=5)WarnThrottled("状态文件持续被占用；保留上次状态，稍后重试。命令队列继续处理。");
                return false;
            }
        }
        static void WarnThrottled(string message)
        {
            if(EditorApplication.timeSinceStartup<nextWarning)return;
            nextWarning=EditorApplication.timeSinceStartup+60;Debug.LogWarning("Wayfarer bridge: "+message);
        }
        static void Tick()
        {
            // Batch tests explicitly pump their isolated queue. A build never consumes user requests.
            if(Application.isBatchMode||working||EditorApplication.timeSinceStartup<nextTick)return;
            nextTick=EditorApplication.timeSinceStartup+.5;
            try
            {
                EnsureDirectories();
                // delayCall depends on inspector updates and may never run while unfocused.
                // Execute on the next regular update, after the request receipt is committed.
                if(refreshPending&&BusyReason()==null){refreshPending=false;AssetDatabase.Refresh(ImportAssetOptions.ForceUpdate);UnityEditor.Compilation.CompilationPipeline.RequestScriptCompilation();return;}
                if(EditorApplication.timeSinceStartup>=nextHeartbeat)
                {
                    bool saved=TryHeartbeat(JsonUtility.ToJson(new LabResult{status="ready",message=BusyReason()??"idle",utc=DateTime.UtcNow.ToString("o"),editorPid=System.Diagnostics.Process.GetCurrentProcess().Id},true));
                    nextHeartbeat=EditorApplication.timeSinceStartup+(saved?5:1);
                }
                PumpOne();
            }
            catch(Exception e){WarnThrottled(e.Message);}
        }
        public static string BusyReason()
        {
            if(File.Exists(Queue+"/paused.flag"))return "background bridge paused";
            if(EditorApplication.isCompiling||EditorApplication.isUpdating)return "compiling or importing";
            if(EditorApplication.isPlayingOrWillChangePlaymode)return "Play mode";
            if(PrefabStageUtility.GetCurrentPrefabStage()!=null)return "Prefab Mode is open; finish editing first";
            for(int i=0;i<SceneManager.sceneCount;i++)if(SceneManager.GetSceneAt(i).isDirty)return "unsaved scene edits";
            return null;
        }
        [MenuItem("Wayfarer/Pause background edits")]
        static void Pause(){EnsureDirectories();File.WriteAllText(Queue+"/paused.flag","paused by user");}
        [MenuItem("Wayfarer/Resume background edits")]
        static void Resume(){if(File.Exists(Queue+"/paused.flag"))File.Delete(Queue+"/paused.flag");}
        static string AssetPath(string path,string extension)
        {
            if(string.IsNullOrEmpty(path)||!path.StartsWith(LabBuild.Generated+"/",StringComparison.Ordinal)||path.Contains("\\")||path.Split('/').Any(p=>p==".."||p=="."))throw new Exception("Asset path outside editable lab assets");
            if(!string.Equals(Path.GetExtension(path),extension,StringComparison.OrdinalIgnoreCase)||!File.Exists(path))throw new Exception("Asset does not exist or has wrong type");
            var info=new FileInfo(Path.GetFullPath(path));
            if((info.Attributes&FileAttributes.ReparsePoint)!=0)throw new Exception("Linked asset paths are not allowed");
            for(var d=info.Directory;d!=null;d=d.Parent)if((d.Attributes&FileAttributes.ReparsePoint)!=0)throw new Exception("Linked directories are not allowed");
            return path;
        }
        static void ValidateVector(float[] a,int length,string field,bool positive=false)
        {
            if(a==null||a.Length!=length||a.Any(v=>float.IsNaN(v)||float.IsInfinity(v)||Math.Abs(v)>10000||(positive&&v<.001f)))throw new Exception("Invalid "+field);
        }
        static float[] Vec(Vector3 a)=>new[]{a.x,a.y,a.z};
        static float[] Quat(Quaternion q)=>new[]{q.x,q.y,q.z,q.w};
        public static LabResult Execute(LabRequest r)
        {
            var result=new LabResult{id=r.id,operation=r.operation,status="ok",utc=DateTime.UtcNow.ToString("o"),editorPid=System.Diagnostics.Process.GetCurrentProcess().Id};
            if(!Regex.IsMatch(r.id??"",@"\A[A-Za-z0-9_-]{1,80}\z"))throw new Exception("Invalid request ID");
            if(r.operation=="status"){result.message=BusyReason()??"idle";return result;}
            if(r.operation=="inspect_cargo_edges"){result.message=CargoEdgeRepair.Run(r.expectedHash,false);return result;}
            if(r.operation=="repair_cargo_edges"){result.message=CargoEdgeRepair.Run(r.expectedHash,true);return result;}
            if(r.operation=="inspect_cockpit_contacts"){result.message=CockpitContactRepair.Run(r.expectedHash,"baseline");return result;}
            if(r.operation=="verify_cockpit_contacts"){result.message=CockpitContactRepair.Run(r.expectedHash,"candidate");return result;}
            if(r.operation=="install_cockpit_contacts"){result.message=CockpitContactRepair.Run(r.expectedHash,"install");return result;}
            if(r.operation=="verify_installed_cockpit_contacts"){result.message=CockpitContactRepair.Run(r.expectedHash,"installed");return result;}
            if(r.operation=="inspect_freight_labels"){result.message=DrivesP4a.FreightLabels(r.expectedHash);return result;}
            if(r.operation=="repair_freight_labels"){result.message=DrivesP4a.FreightLabels(r.expectedHash,true);return result;}
            if(r.operation=="stage_drives_p4a_fix"){result.message=DrivesP4a.StageFix(r.expectedHash);return result;}
            if(r.operation=="inspect_drives_p4a_fix"){result.message=DrivesP4a.InspectFix(r.expectedHash);return result;}
            if(r.operation=="inspect_installed_drives_p4a_fix"){result.message=DrivesP4a.InspectFix(r.expectedHash,true);return result;}
            if(r.operation=="install_drives_p4a_fix"){result.message=DrivesP4a.InstallFix(r.expectedHash);return result;}
            if(r.operation=="inspect_exterior_attachments"){result.message=DrivesP4a.InspectAttachments(r.expectedHash);return result;}
            if(r.operation=="repair_exterior_attachments"){result.message=DrivesP4a.InspectAttachments(r.expectedHash,true);return result;}
            if(r.operation=="install_drives_p4a"){result.message=DrivesP4a.Install(r.expectedHash);return result;}
            if(r.operation=="stage_drives_p4a"){result.message=DrivesP4a.Stage(r.expectedHash);return result;}
            if(r.operation=="verify_drives_p4a"){result.message=DrivesP4a.Verify(r.expectedHash);return result;}
            if(r.operation=="verify_drives_p4a_envelope"){result.message=DrivesP4a.Envelope(r.expectedHash);return result;}
            if(r.operation=="verify_drives_p4a_presentation"){result.message=DrivesP4a.Presentation(r.expectedHash);return result;}
            if(r.operation=="verify_installed_drives_p4a"){result.message=DrivesP4a.Verify(r.expectedHash,true);return result;}
            if(r.operation=="install_exterior_r12"){result.message=ExteriorR10.R12.Install(r.expectedHash);return result;}
            if(r.operation=="verify_installed_exterior_r12"){result.message=ExteriorR10.R12.VerifyInstalled(r.expectedHash);return result;}
            if(r.operation=="stage_exterior_r12"){result.message=ExteriorR10.R12.Stage(r.expectedHash);return result;}
            if(r.operation=="verify_exterior_r12"){result.message=ExteriorR10.R12.Verify(r.expectedHash);return result;}
            if(r.operation=="verify_exterior_r12_envelope"){result.message=ExteriorR10.R12.Envelope(r.expectedHash);return result;}
            if(r.operation=="verify_exterior_r12_collision"){result.message=ExteriorR10.R12.CollisionPresentation(r.expectedHash);return result;}
            if(r.operation=="stage_exterior_r11"){result.message=ExteriorR10.R11.Stage(r.expectedHash);return result;}
            if(r.operation=="verify_exterior_r11"){result.message=ExteriorR10.R11.Verify(r.expectedHash);return result;}
            if(r.operation=="verify_exterior_r11_envelope"){result.message=ExteriorR10.R11.Envelope(r.expectedHash);return result;}
            if(r.operation=="verify_exterior_r11_presentation"){result.message=ExteriorR10.R11.Presentation(r.expectedHash);return result;}
            if(r.operation=="verify_exterior_r11_collision"){result.message=ExteriorR10.R11.CollisionPresentation(r.expectedHash);return result;}
            if(r.operation=="stage_exterior_r10"){result.message=ExteriorR10.R10.Stage(r.expectedHash);return result;}
            if(r.operation=="verify_exterior_r10"){result.message=ExteriorR10.R10.Verify(r.expectedHash);return result;}
            if(r.operation=="verify_exterior_envelope"){result.message=ExteriorR10.R10.Envelope(r.expectedHash);return result;}
            if(r.operation=="verify_exterior_presentation"){result.message=ExteriorR10.R10.Presentation(r.expectedHash);return result;}
            if(r.operation=="verify_exterior_collision"){result.message=ExteriorR10.R10.CollisionPresentation(r.expectedHash);return result;}
            if(r.operation=="refresh_assets")
            {
                if(BusyReason()!=null)throw new Exception("Editor busy: "+BusyReason());
                result.message="Asset refresh scheduled; query status after domain reload";
                refreshPending=true;
                return result;
            }
            if(r.operation=="verify_migration_domain")
            {
                if(BusyReason()!=null)throw new Exception("Editor busy: "+BusyReason());
                result.message=MigrationVerification.RunDomain();return result;
            }
            if(r.operation=="configure_game_scene_entry")
            {
                if(BusyReason()!=null)throw new Exception("Editor busy: "+BusyReason());
                result.message=GameSceneEntry.Configure();return result;
            }
            if(r.operation=="import_migration_world")
            {
                if(BusyReason()!=null)throw new Exception("Editor busy: "+BusyReason());
                result.message=WorldImport.Import();return result;
            }
            if(r.operation=="build_game_scene")
            {
                if(BusyReason()!=null)throw new Exception("Editor busy: "+BusyReason());
                result.message=GameBuild.Build();return result;
            }
            if(r.operation=="verify_game_presentation")
            {
                if(BusyReason()!=null)throw new Exception("Editor busy: "+BusyReason());
                result.message=PresentationVerification.Run();return result;
            }
            if(r.operation=="verify_game_ui")
            {
                if(BusyReason()!=null)throw new Exception("Editor busy: "+BusyReason());
                result.message=UiVerification.Run();return result;
            }
            if(r.operation=="inspect_game_appearance"||r.operation=="repair_game_appearance"||r.operation=="verify_game_appearance")
            {
                if(BusyReason()!=null)throw new Exception("Editor busy: "+BusyReason());
                result.beforeHash=AppearanceRepair.Hash();
                if(r.operation=="repair_game_appearance")result.message=AppearanceRepair.Repair(r.expectedHash);
                else if(r.operation=="verify_game_appearance")result.message=AppearanceRepair.Verify();
                else result.message="Current fixed appearance asset set; use beforeHash for the repair.";
                result.afterHash=AppearanceRepair.Hash();return result;
            }
            if(r.operation=="inspect_world_emission"||r.operation=="repair_world_emission")
            {
                if(BusyReason()!=null)throw new Exception("Editor busy: "+BusyReason());
                result.beforeHash=WorldEmissionRepair.Hash();
                result.message=WorldEmissionRepair.Run(r.operation=="repair_world_emission",r.expectedHash);
                result.afterHash=WorldEmissionRepair.Hash();return result;
            }
            if(r.operation=="inspect_world_text"||r.operation=="repair_world_text")
            {
                if(BusyReason()!=null)throw new Exception("Editor busy: "+BusyReason());
                result.message=WorldTextRepair.Run(r.assetPath,r.expectedHash,r.operation=="repair_world_text");return result;
            }
            if(r.operation=="repair_surface_seams")
            {
                if(BusyReason()!=null)throw new Exception("Editor busy: "+BusyReason());
                result.message=SurfaceSeamRepair.Run(r.expectedHash);return result;
            }
            if(r.operation=="verify_envelope")
            {
                if(BusyReason()!=null)throw new Exception("Editor busy: "+BusyReason());
                result.message=EnvelopeVerification.Run();return result;
            }
            if(r.operation=="inspect_render_stability")
            {
                if(BusyReason()!=null)throw new Exception("Editor busy: "+BusyReason());
                result.message=RenderInspection.Inspect();return result;
            }
            if(r.operation=="repair_game_view")
            {
                if(BusyReason()!=null)throw new Exception("Editor busy: "+BusyReason());
                result.message=RenderInspection.RepairGameView();return result;
            }
            if(r.operation=="verify_corridor")
            {
                if(BusyReason()!=null)throw new Exception("Editor busy: "+BusyReason());
                result.message=CorridorSample.Verify();return result;
            }
            if(r.operation=="install_corridor")
            {
                if(BusyReason()!=null)throw new Exception("Editor busy: "+BusyReason());
                result.message=CorridorSample.Install(r.expectedHash);return result;
            }
            if(r.operation=="inspect_label_contrast"||r.operation=="repair_label_contrast")
            {
                if(BusyReason()!=null)throw new Exception("Editor busy: "+BusyReason());
                result.message=LabelContrastRepair.Run(r.expectedHash,r.operation=="repair_label_contrast");return result;
            }
            if(r.operation=="inspect_bank_clearance"||r.operation=="repair_bank_clearance")
            {
                if(BusyReason()!=null)throw new Exception("Editor busy: "+BusyReason());
                result.message=BankClearance.Run(r.expectedHash,r.operation=="repair_bank_clearance");return result;
            }
            if(r.operation=="stage_habitat_p1b_fix"||r.operation=="verify_habitat_p1b_fix")
            {
                result.message=r.operation=="stage_habitat_p1b_fix"?HabitatP1b.Stage(r.expectedHash,true):HabitatP1b.VerifyRepair();return result;
            }
            if(r.operation=="stage_habitat_p1b"||r.operation=="apply_habitat_p1b_lights")
            {
                result.message=r.operation=="stage_habitat_p1b"?HabitatP1b.Stage(r.expectedHash):HabitatP1b.ApplyLights(r.expectedHash);return result;
            }
            if(r.operation=="stage_maintenance_p1a"||r.operation=="apply_maintenance_p1a_lights")
            {
                result.message=r.operation=="stage_maintenance_p1a"?MaintenanceP1a.Stage(r.expectedHash):MaintenanceP1a.ApplyLights(r.expectedHash);return result;
            }
            if(r.operation=="inspect_cockpit_geometry"||r.operation=="inspect_ship_exterior")
            {
                if(BusyReason()!=null)throw new Exception("Editor busy: "+BusyReason());
                result.message=r.operation=="inspect_ship_exterior"?CockpitGeometry.InspectShipExterior():CockpitGeometry.Inspect();return result;
            }
            if(r.operation=="inspect_cockpit_lighting"||r.operation=="repair_cockpit_lighting")
            {
                if(BusyReason()!=null)throw new Exception("Editor busy: "+BusyReason());
                result.message=CockpitLighting.Run(r.expectedHash,r.operation=="repair_cockpit_lighting");return result;
            }
            if(r.operation=="extend_corridor")
            {
                if(BusyReason()!=null)throw new Exception("Editor busy: "+BusyReason());
                result.message=CorridorSample.Extend(r.expectedHash);return result;
            }
            if(r.operation=="inspect_corridor_model")
            {
                if(BusyReason()!=null)throw new Exception("Editor busy: "+BusyReason());
                result.message=CorridorSample.InspectModel();return result;
            }
            if(r.operation=="snapshot_corridor"||r.operation=="snapshot_corridor_fixtures")
            {
                if(BusyReason()!=null)throw new Exception("Editor busy: "+BusyReason());
                result.message=CorridorSample.SnapshotCurrent(r.operation=="snapshot_corridor_fixtures");return result;
            }
            if(r.operation=="inspect_last_build")
            {
                if(BusyReason()!=null)throw new Exception("Editor busy: "+BusyReason());
                result.message=PlayerBuild.InspectLatest();return result;
            }
            if(r.operation=="build_game_player")
            {
                if(BusyReason()!=null)throw new Exception("Editor busy: "+BusyReason());
                result.message=PlayerBuild.Build();return result;
            }
            if(r.operation=="link_initial_game_scene")
            {
                if(BusyReason()!=null)throw new Exception("Editor busy: "+BusyReason());
                result.message=GameBuild.LinkInitialScene(r.expectedHash);return result;
            }
            if(r.operation=="verify_bridge_io")
            {
                string previous=TestQueue;
                try
                {
                    TestQueue="Automation/IOVerification/"+r.id;Directory.CreateDirectory(Queue);
                    const string oldState="{\"generation\":1}";const string newState="{\"generation\":2}";
                    if(!TryHeartbeat(oldState))throw new Exception("Cannot initialize synthetic heartbeat");
                    using(var held=new FileStream(Queue+"/editor-status.json",FileMode.Open,FileAccess.Read,FileShare.ReadWrite))
                    {
                        if(TryHeartbeat(newState))throw new Exception("Expected Windows delete-sharing conflict");
                        if(File.ReadAllText(Queue+"/editor-status.json")!=oldState)throw new Exception("Last complete heartbeat lost");
                    }
                    if(!TryHeartbeat(newState)||File.ReadAllText(Queue+"/editor-status.json")!=newState)throw new Exception("Heartbeat failed to recover after reader released file");
                    result.message="Sharing conflict retained old complete state; retry after release succeeded; live queue unchanged";
                }
                finally{TestQueue=previous;}
                return result;
            }
            if(!new[]{"list_parts","set_transform","set_material"}.Contains(r.operation))throw new Exception("Unsupported operation");
            bool write=r.operation.StartsWith("set_",StringComparison.Ordinal);
            if(write&&BusyReason()!=null)throw new Exception("Editor busy: "+BusyReason());
            string path=AssetPath(r.assetPath,r.operation=="set_material"?".mat":".prefab");result.assetPath=path;result.beforeHash=Hash(path);
            if(write)
            {
                if(string.IsNullOrEmpty(r.expectedHash)||!string.Equals(r.expectedHash,result.beforeHash,StringComparison.OrdinalIgnoreCase))throw new Exception("Stale asset hash: re-read before editing");
                if(EditorUtility.IsDirty(AssetDatabase.LoadMainAssetAtPath(path)))throw new Exception("Unsaved asset edits");
            }
            if(r.operation=="set_material")
            {
                if(r.color!=null&&r.color.Length>0){ValidateVector(r.color,4,"color");if(r.color.Any(v=>v<0||v>1))throw new Exception("Color must be 0..1");}
                if(float.IsNaN(r.metallic)||float.IsInfinity(r.metallic)||r.metallic< -1||r.metallic>1||float.IsNaN(r.roughness)||float.IsInfinity(r.roughness)||r.roughness< -1||r.roughness>1)throw new Exception("Material values out of range");
                var m=AssetDatabase.LoadAssetAtPath<Material>(path);if(!m)throw new Exception("Not a material");
                string smoothness=m.shader.name=="Universal Render Pipeline/Lit"?"_Smoothness":"_Glossiness";
                if(!m.HasProperty("_Color")||!m.HasProperty("_Metallic")||!m.HasProperty(smoothness))throw new Exception("Unsupported material properties");
                Backup(r,result,path);
                if(r.color!=null&&r.color.Length>0)m.color=LabBuild.C(r.color);
                if(r.metallic>=0)m.SetFloat("_Metallic",r.metallic);if(r.roughness>=0)m.SetFloat(smoothness,1-r.roughness);
                EditorUtility.SetDirty(m);AssetDatabase.SaveAssetIfDirty(m);
            }
            else
            {
                GameObject root=PrefabUtility.LoadPrefabContents(path);
                try
                {
                    var parts=root.GetComponentsInChildren<ShipPart>(true);
                    if(r.operation=="list_parts")
                    {
                        result.parts=parts.Select(p=>new PartInfo{id=p.sourceId,path=p.sourcePath,position=Vec(p.transform.localPosition),rotation=Quat(p.transform.localRotation),scale=Vec(p.transform.localScale),materials=p.GetComponent<Renderer>()?p.GetComponent<Renderer>().sharedMaterials.Select(m=>AssetDatabase.GetAssetPath(m)).ToArray():new string[0]}).ToArray();
                    }
                    else
                    {
                        var matched=parts.Where(p=>p.sourceId==r.targetId).ToArray();if(matched.Length!=1)throw new Exception("Target ID missing or ambiguous");
                        ValidateVector(r.position,3,"position");ValidateVector(r.rotation,4,"quaternion");ValidateVector(r.scale,3,"scale",true);
                        float norm=r.rotation.Sum(v=>v*v);if(Math.Abs(norm-1)>.01f)throw new Exception("Quaternion must be normalized");
                        Backup(r,result,path);var t=matched[0].transform;t.localPosition=new Vector3(r.position[0],r.position[1],r.position[2]);
                        t.localRotation=new Quaternion(r.rotation[0],r.rotation[1],r.rotation[2],r.rotation[3]);t.localScale=new Vector3(r.scale[0],r.scale[1],r.scale[2]);
                        PrefabUtility.SaveAsPrefabAsset(root,path,out bool success);if(!success)throw new Exception("Prefab save failed");
                    }
                }
                finally{PrefabUtility.UnloadPrefabContents(root);}
            }
            result.afterHash=Hash(path);return result;
        }
        static void Backup(LabRequest r,LabResult result,string path)
        {
            EnsureDirectories();string dir=Queue+"/Backups/"+r.id;if(Directory.Exists(dir))throw new Exception("Backup ID exists; use a new request ID");
            Directory.CreateDirectory(dir);result.backup=dir+"/"+Path.GetFileName(path);File.Copy(path,result.backup);File.Copy(path+".meta",result.backup+".meta");
            File.WriteAllText(dir+"/request.json",JsonUtility.ToJson(r,true));
        }
        public static bool PumpOne()
        {
            if(working)return false;EnsureDirectories();working=true;
            try
            {
                // An interrupted mutation is never retried implicitly after a domain reload.
                foreach(string interrupted in Directory.GetFiles(Queue+"/Processing","*.json"))
                {
                    string id=Path.GetFileNameWithoutExtension(interrupted),dest=Queue+"/Results/"+id+".json";
                    if(!File.Exists(dest))AtomicWrite(dest,JsonUtility.ToJson(new LabResult{id=id,status="interrupted",message="Inspect asset hash and backup before retrying with a new ID",utc=DateTime.UtcNow.ToString("o")},true));
                    File.Move(interrupted,Queue+"/Archive/"+id+"-interrupted-"+Guid.NewGuid().ToString("N")+".json");
                }
                string file=Directory.GetFiles(Queue+"/Inbox","*.json").OrderBy(p=>p,StringComparer.Ordinal).FirstOrDefault();if(file==null)return false;
                string stem=Path.GetFileNameWithoutExtension(file);if(!Regex.IsMatch(stem,@"\A[A-Za-z0-9_-]{1,80}\z"))return false;
                string payload=File.ReadAllText(file);LabRequest request=null;string parseError=null;
                try{request=JsonUtility.FromJson<LabRequest>(payload);if(request==null||request.id!=stem)throw new Exception("Request ID must match filename");}
                catch(Exception e){parseError=e.Message;}
                if(parseError==null&&request.operation!="status"&&BusyReason()!=null)return false;
                string receipt=Queue+"/Results/"+stem+".json",digest=Queue+"/Results/"+stem+".sha256";
                if(File.Exists(receipt))
                {
                    bool same=File.Exists(digest)&&File.ReadAllText(digest)==HashText(payload);
                    if(!same)AtomicWrite(Queue+"/Results/"+stem+"-duplicate-conflict.json",JsonUtility.ToJson(new LabResult{id=stem,status="error",message="ID reused with different payload; original result preserved"},true));
                    File.Move(file,Queue+"/Archive/"+stem+"-duplicate-"+Guid.NewGuid().ToString("N")+".json");return true;
                }
                string processing=Queue+"/Processing/"+stem+".json";File.Move(file,processing);LabResult result;
                try{if(parseError!=null)throw new Exception(parseError);result=Execute(request);}
                catch(Exception e){result=new LabResult{id=stem,status="error",message=e.Message,utc=DateTime.UtcNow.ToString("o")};}
                AtomicWrite(digest,HashText(payload));AtomicWrite(receipt,JsonUtility.ToJson(result,true));
                File.Move(processing,Queue+"/Archive/"+stem+".json");return true;
            }
            finally{working=false;}
        }
        public static void ProcessPendingOnce()
        {
            if(!Application.isBatchMode)throw new Exception("Batch entry only; running editors use their update callback");
            if(!PumpOne())throw new Exception("No executable queued request");
        }
    }
}
