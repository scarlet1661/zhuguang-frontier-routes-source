using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Text;
using UnityEngine;
using Wayfarer.Game;
using Map=System.Collections.Generic.Dictionary<string,object>;

namespace Wayfarer.ApplicationModel
{
    // Diagnostic snapshot only: never reads SaveStore or serializes the campaign.
    internal sealed class BugReport
    {
        public readonly string Id="BUG-"+DateTime.UtcNow.ToString("yyyyMMdd-HHmmss")+"-"+Guid.NewGuid().ToString("N").Substring(0,8);
        public readonly Map Data;
        public Vector2 Mark {get;private set;}=new Vector2(.5f,.5f);
        public bool Marked {get;private set;}
        public string SavedFolder {get;private set;}="";
        public string Summary {get;private set;}="";
        readonly GameRoot root;
        readonly Vector3[] origins=new Vector3[4],directions=new Vector3[4];
        readonly Rect viewport;
        readonly int cameraMask;
        readonly float maxDistance;
        readonly Renderer[] renderers;

        static List<object> Vec(Vector3 p)=>D.A(p.x,p.y,p.z);
        static List<object> Rot(Quaternion q)=>D.A(q.x,q.y,q.z,q.w);
        public BugReport(GameRoot root)
        {
            this.root=root;
            var player=root.Player;var camera=player.External?player.OrbitCamera:player.InteriorCamera;
            cameraMask=camera.cullingMask;maxDistance=Mathf.Min(500,camera.farClipPlane);
            // Preserve the camera rays, including orthographic origins, independently of later camera changes.
            viewport=camera.rect;
            var corners=new[]{camera.ViewportPointToRay(new Vector3(0,0)),camera.ViewportPointToRay(new Vector3(1,0)),camera.ViewportPointToRay(new Vector3(0,1)),camera.ViewportPointToRay(new Vector3(1,1))};
            for(int i=0;i<corners.Length;i++){origins[i]=corners[i].origin;directions[i]=corners[i].direction/Mathf.Max(.001f,Vector3.Dot(corners[i].direction,camera.transform.forward));}
            renderers=root.GetComponentsInChildren<Renderer>(false);
            var f=root.Flight;var s=root.Session;var v=s.Voyage;
            Data=D.M("schema",1,"id",Id,"utc",DateTime.UtcNow.ToString("O"),"coordinates","Unity world / meters; screen mark uses bottom-left normalized coordinates",
                "build",D.M("product",UnityEngine.Application.productName,"version",UnityEngine.Application.version,"guid",UnityEngine.Application.buildGUID,"unity",UnityEngine.Application.unityVersion,"editor",UnityEngine.Application.isEditor,"graphics",SystemInfo.graphicsDeviceType.ToString()),
                "screen",D.M("width",Screen.width,"height",Screen.height,"fullscreen",Screen.fullScreen,"mode",Screen.fullScreenMode.ToString()),
                "camera",D.M("position",Vec(camera.transform.position),"rotation",Rot(camera.transform.rotation),"fov",camera.fieldOfView,"aspect",camera.aspect,"near",camera.nearClipPlane,"far",camera.farClipPlane,"orthographic",camera.orthographic,"pixelRect",D.A(camera.pixelRect.x,camera.pixelRect.y,camera.pixelRect.width,camera.pixelRect.height)),
                "player",D.M("region",player.Region,"position",Vec(player.transform.position),"shipLocalPosition",Vec(root.Ship.InverseTransformPoint(player.transform.position)),"rotation",Rot(player.transform.rotation),"external",player.External,"seated",player.Seated,"aboard",player.Aboard),
                "ui",D.M("paused",root.Paused,"panel",root.UI.Panel,"services",root.UI.ServicesOpen,"interaction",root.Interaction),
                "flight",D.M("dock",f.Dock,"destination",f.Destination,"status",f.Status,"position",Vec(f.Position),"rotation",Rot(f.UnityRotation),"speed",f.Speed,"cruise",f.Cruise,"docking",f.Docking,"leg",f.Leg),
                "cargo",D.M("stage",s.Stage,"order",D.S(s.Data,"order_key"),"busy",root.Cargo.Busy,"status",root.Cargo.Status,"bayUnits",Enumerable.Range(0,5).Select(i=>(object)root.Cargo.SeatedUnits(i)).ToList(),"capacity",Economy.Capacity(s.EconomyData)),
                "systems",D.M("broken",ColdChain.Broken(s.Data),"backup",D.B(v,"backup_on"),"backupLeft",D.N(v,"backup_left"),"emergency",root.EmergencyLighting,"boardingExtension",root.Mechanism.Extension,"landingExtension",root.Mechanism.LandingExtension),
                "privacy","Local report, no save file, account data or automatic upload.");
            Select(Mark,false);
        }
        internal Ray RayAt(Vector2 point)
        {
            point=new Vector2(Mathf.Clamp01(point.x),Mathf.Clamp01(point.y));
            return new Ray(Vector3.Lerp(Vector3.Lerp(origins[0],origins[1],point.x),Vector3.Lerp(origins[2],origins[3],point.x),point.y),
                Vector3.Lerp(Vector3.Lerp(directions[0],directions[1],point.x),Vector3.Lerp(directions[2],directions[3],point.x),point.y).normalized);
        }
        Map Identity(Transform t)
        {
            var names=new List<string>();for(var node=t;node&&node!=root.transform;node=node.parent)names.Add(node.name);names.Reverse();
            var part=t.GetComponentInParent<ShipPart>();
            return D.M("path",string.Join("/",names),"sourceId",part?part.sourceId:"","sourcePath",part?part.sourcePath:"","position",Vec(t.position));
        }
        public void Select(Vector2 point,bool marked=true)
        {
            if(SavedFolder!="")return;
            Mark=new Vector2(Mathf.Clamp01(point.x),Mathf.Clamp01(point.y));Marked=marked;
            var ray=RayAt(new Vector2((Mark.x-viewport.x)/viewport.width,(Mark.y-viewport.y)/viewport.height));
            var hits=Physics.RaycastAll(ray,maxDistance,~0,QueryTriggerInteraction.Ignore).Where(h=>!h.transform.IsChildOf(root.Player.transform)).OrderBy(h=>h.distance).ToArray();
            var target=D.M("mark",D.A(Mark.x,Mark.y),"userMarked",marked,"rayOrigin",Vec(ray.origin),"rayDirection",Vec(ray.direction),"maxDistance",maxDistance);
            if(hits.Length>0){var h=hits[0];var collision=Identity(h.transform);collision["point"]=Vec(h.point);collision["normal"]=Vec(h.normal);collision["distance"]=h.distance;target["collisionHit"]=collision;}
            else target["collisionHit"]=null;
            // Decorative models often have no collider. Bounds candidates are hints, never claimed as exact visible hits.
            var candidates=new List<KeyValuePair<float,Map>>();
            foreach(var r in renderers){
                if(!r||!r.enabled||!r.gameObject.activeInHierarchy||(cameraMask&(1<<r.gameObject.layer))==0)continue;
                if(!r.bounds.IntersectRay(ray,out float distance)||distance>maxDistance)continue;
                var item=Identity(r.transform);item["boundsEntryDistance"]=distance;
                item["materials"]=r.sharedMaterials.Select(m=>(object)(m?m.name:"")).ToList();
                candidates.Add(new KeyValuePair<float,Map>(distance,item));
            }
            target["renderBoundsCandidates"]=candidates.OrderBy(c=>c.Key).Take(12).Select(c=>(object)c.Value).ToList();
            target["candidateLimit"]=12;target["candidateNote"]="Bounds intersections only; may include hidden/occluded surfaces. Use screenshot and ray to diagnose.";
            Data["target"]=target;
        }
        public static string DefaultFolder=>UnityEngine.Application.isEditor
            ?Path.GetFullPath(Path.Combine(UnityEngine.Application.dataPath,"..","BugReports"))
            :Path.Combine(UnityEngine.Application.persistentDataPath,"BugReports");
        // Windows may briefly deny a directory rename after its PNG files were
        // closed. Retry only lock/access errors for at most 300 ms; never copy
        // over a destination or claim success while a bundle is incomplete.
        internal static void CommitDirectory(string pending,string final,Action<string,string> move=null,Action<int> delay=null)
        {
            move??=Directory.Move;delay??=System.Threading.Thread.Sleep;
            for(int attempt=0;;attempt++){
                try{move(pending,final);return;}
                catch(IOException e) when(attempt<4&&((e.HResult&0xffff)==5||(e.HResult&0xffff)==32||(e.HResult&0xffff)==33)){
                    delay(20<<attempt);
                }
            }
        }
        public string Save(string parent,string description,Texture2D screenshot,string captureStatus)
        {
            if(SavedFolder!="")return SavedFolder;
            description=(description??"").Trim();if(description.Length>2000)description=description.Substring(0,2000);
            if(description.Length==0)throw new ArgumentException("请写一句问题描述。");
            var data=GameJson.Clone(Data);data["description"]=description;
            data["capture"]=D.M("status",screenshot?"captured":captureStatus,"width",screenshot?screenshot.width:0,"height",screenshot?screenshot.height:0,"file",screenshot?"screenshot.png":"","markedFile",screenshot&&Marked?"marked.png":"");
            var region=D.S(D.Map(data,"player"),"region");
            string summary=$"报告编号：{Id}\n位置：{region}\n问题：{description}\n\n文件：report.json（位置、视角、标记、部件候选与运行状态）\n"+(screenshot?"screenshot.png（原图）\n"+(Marked?"marked.png（标记图）\n":""):"未取得截图："+captureStatus+"\n")+"\n仅保存在本机，未上传；不含存档或账号。部件候选仅为包围盒命中，不能视为可见面的精确判定。\n";
            // Commit a complete directory; on an IO failure leave only an explicitly incomplete directory, never a successful report.
            Directory.CreateDirectory(parent);string pending=Path.Combine(parent,".incomplete-"+Id+"-"+Guid.NewGuid().ToString("N"));Directory.CreateDirectory(pending);
            if(screenshot){
                var png=screenshot.EncodeToPNG();if(png==null||png.Length==0)throw new IOException("Screenshot encoding failed.");
                File.WriteAllBytes(Path.Combine(pending,"screenshot.png"),png);
                if(Marked){
                    var copy=new Texture2D(screenshot.width,screenshot.height,TextureFormat.RGB24,false);
                    try{
                        copy.SetPixels32(screenshot.GetPixels32());int x=Mathf.RoundToInt(Mark.x*(copy.width-1)),y=Mathf.RoundToInt(Mark.y*(copy.height-1));int radius=Mathf.Max(12,Mathf.RoundToInt(copy.height*.014f));
                        for(int dy=-radius-3;dy<=radius+3;dy++)for(int dx=-radius-3;dx<=radius+3;dx++){
                            float d=Mathf.Sqrt(dx*dx+dy*dy);if(Mathf.Abs(d-radius)>2.5f)continue;int px=x+dx,py=y+dy;if(px<0||py<0||px>=copy.width||py>=copy.height)continue;
                            copy.SetPixel(px,py,Mathf.Abs(d-radius)<1.5f?new Color(1,.63f,.12f):Color.black);
                        }
                        copy.Apply();File.WriteAllBytes(Path.Combine(pending,"marked.png"),copy.EncodeToPNG());
                    }finally{UnityEngine.Object.Destroy(copy);}
                }
            }
            File.WriteAllText(Path.Combine(pending,"report.json"),GameJson.Serialize(data),new UTF8Encoding(false));
            File.WriteAllText(Path.Combine(pending,"说明.txt"),summary,new UTF8Encoding(false));
            string final=Path.Combine(parent,Id);CommitDirectory(pending,final);SavedFolder=final;Summary=summary+"\n报告目录："+final;return final;
        }
    }
}
