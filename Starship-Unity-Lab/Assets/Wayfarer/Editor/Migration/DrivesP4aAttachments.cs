using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using Wayfarer.Game;
using Map=System.Collections.Generic.Dictionary<string,object>;

namespace Wayfarer.Editor
{
    public static partial class DrivesP4a
    {
        // MAIN-119: these six static AUX labels belonged to retired side service panels.
        // Keep their text, node identity, transforms and material; retire only their renderers.
        static readonly string[] OrphanLabelIds={"n01804","n01805","n01806","n01807","n01808","n01809"};
        static (Vector3[],int[]) ShipMesh(Transform root,MeshFilter mf)
        {
            var (v,t)=ExteriorR10.LocalMesh(mf.sharedMesh);
            return (v.Select(p=>root.InverseTransformPoint(mf.transform.TransformPoint(p))).ToArray(),t);
        }
        static (Vector3 point,Vector3 normal,float distance) SurfaceHit(Vector3 origin,Vector3 direction,Vector3[] vertices,int[] triangles)
        {
            float nearest=float.PositiveInfinity;Vector3 hit=default,normal=default;
            for(int i=0;i<triangles.Length;i+=3){
                var a=vertices[triangles[i]];var e1=vertices[triangles[i+1]]-a;var e2=vertices[triangles[i+2]]-a;
                var p=Vector3.Cross(direction,e2);float det=Vector3.Dot(e1,p);if(Mathf.Abs(det)<1e-8f)continue;
                float inv=1/det;var rel=origin-a;float u=Vector3.Dot(rel,p)*inv;if(u<-.00001f||u>1.00001f)continue;
                var q=Vector3.Cross(rel,e1);float v=Vector3.Dot(direction,q)*inv;if(v<-.00001f||u+v>1.00001f)continue;
                float distance=Vector3.Dot(e2,q)*inv;if(distance<=.000001f||distance>=nearest)continue;
                nearest=distance;hit=origin+direction*distance;normal=Vector3.Cross(e1,e2).normalized;if(Vector3.Dot(normal,direction)>0)normal=-normal;
            }
            if(float.IsPositiveInfinity(nearest))throw new Exception("Navigation marker support ray missed current shoulder");
            return (hit,normal,nearest);
        }
        static object RemountMarker(Transform root,ShipPart marker,Transform hull,int sign)
        {
            // Rebind an existing navigation marker to the replacement shoulder surface.
            // No new mesh/material/light, and no authored collision or mechanism is changed.
            if(marker.transform.parent!=root||marker.GetComponentsInChildren<Collider>(true).Length!=0)throw new Exception("Unexpected navigation marker hierarchy");
            var mf=marker.GetComponent<MeshFilter>();var shoulder=hull.GetComponentsInChildren<MeshFilter>(true).Single(m=>m.name=="Hull_PowerShoulder_"+(sign<0?"P":"S"));
            var (sv,st)=ShipMesh(root,shoulder);var (old,indices)=ShipMesh(root,mf);
            var bounds=new Bounds(old[0],Vector3.zero);foreach(var v in old)bounds.Encapsulate(v);
            var hit=SurfaceHit(bounds.center,Vector3.left*sign,sv,st);var t=marker.transform;
            Vector3 beforePosition=t.localPosition;Quaternion beforeRotation=t.localRotation;Vector3 scale=t.localScale;
            t.localRotation=Quaternion.FromToRotation(Vector3.right*sign,hit.normal)*beforeRotation;
            var (rotated,_)=ShipMesh(root,mf);var rb=new Bounds(rotated[0],Vector3.zero);foreach(var v in rotated)rb.Encapsulate(v);
            float back=rotated.Min(v=>Vector3.Dot(v-rb.center,hit.normal));
            t.localPosition+=hit.point-hit.normal*(back+.004f)-rb.center;
            var (placed,unused)=ShipMesh(root,mf);float backPlane=placed.Min(v=>Vector3.Dot(v,hit.normal));
            var support=placed.Where(v=>Vector3.Dot(v,hit.normal)<backPlane+.0001f).ToArray();
            float maximumGap=support.Max(v=>SurfaceHit(v+hit.normal*.1f,-hit.normal,sv,st).distance-.1f);
            if(support.Length<4||maximumGap>.001f||maximumGap<-.02f||t.localScale!=scale)throw new Exception("Navigation marker cannot attach without an authored mount: "+marker.sourceId+" gap="+maximumGap);
            return D.M("id",marker.sourceId,"beforePosition",V(beforePosition),"beforeRotation",JsonUtility.ToJson(beforeRotation),"afterPosition",V(t.localPosition),"afterRotation",JsonUtility.ToJson(t.localRotation),"surface",shoulder.name,"surfacePoint",V(hit.point),"surfaceNormal",V(hit.normal),"oldCentreToSupport",hit.distance,"supportVertices",support.Length,"maximumBackGap",maximumGap,"scaleUnchanged",t.localScale==scale);
        }
        public static string InspectAttachments(string expected,bool repair=false)
        {
            Guard(expected);
            var root=PrefabUtility.LoadPrefabContents(LabBuild.Prefab);
            string dir=Evidence+"floating/"+(repair?"repair-":"inspect-")+DateTime.UtcNow.ToString("yyyyMMdd-HHmmss");
            Directory.CreateDirectory(dir);
            try{
                var parts=root.GetComponentsInChildren<ShipPart>(true).ToDictionary(p=>p.sourceId);
                var hull=root.transform.Find("ExteriorP2");var drives=root.transform.Find("DrivesP4a");
                if(!hull||!drives)throw new Exception("Requires installed P2 and P4a");
                var labels=new List<TextMesh>();
                for(int i=0;i<OrphanLabelIds.Length;i++){
                    var p=parts[OrphanLabelIds[i]];var ts=p.GetComponentsInChildren<TextMesh>(true);
                    string wanted=i<2?"AUX / 01":i<4?"AUX / 03":"AUX / 06";
                    if(ts.Length!=1||ts[0].text!=wanted||p.GetComponentsInChildren<Collider>(true).Length!=0)throw new Exception("Unexpected legacy label: "+p.sourceId);
                    labels.Add(ts[0]);
                }
                object Label(TextMesh t)=>D.M("id",t.GetComponentInParent<ShipPart>().sourceId,"text",t.text,"position",V(root.transform.InverseTransformPoint(t.transform.position)),"forward",V(root.transform.InverseTransformDirection(t.transform.forward)),"enabled",t.GetComponent<Renderer>().enabled);
                var before=labels.Select(Label).ToArray();
                var retired=new HashSet<Renderer>(labels.Select(t=>t.GetComponent<Renderer>()));
                var original=root.GetComponentsInChildren<Component>(true).Where(c=>c).ToDictionary(c=>c,c=>State(c,retired));
                var meshes=new List<object>();
                var filters=hull.GetComponentsInChildren<MeshFilter>(true).Concat(drives.GetComponentsInChildren<MeshFilter>(true)).Concat(new[]{parts["n01859"].GetComponent<MeshFilter>(),parts["n01887"].GetComponent<MeshFilter>()});
                foreach(var mf in filters){
                    var renderer=mf.GetComponent<Renderer>();if(!renderer.enabled)continue;
                    var (v,t)=ExteriorR10.LocalMesh(mf.sharedMesh);
                    meshes.Add(D.M("name",mf.name,"id",mf.GetComponent<ShipPart>()?mf.GetComponent<ShipPart>().sourceId:"","vertices",v.Select(p=>V(root.transform.InverseTransformPoint(mf.transform.TransformPoint(p)))).ToList(),"triangles",t));
                }
                string backup="";var remounted=new List<object>();var moved=new HashSet<Component>();
                if(repair){
                    if(!labels.Any(t=>t.GetComponent<Renderer>().enabled))throw new Exception("Legacy labels already retired; inspect instead");
                    remounted.Add(RemountMarker(root.transform,parts["n01859"],hull,-1));moved.Add(parts["n01859"].transform);
                    remounted.Add(RemountMarker(root.transform,parts["n01887"],hull,1));moved.Add(parts["n01887"].transform);
                    backup="Automation/Backups/exterior-attachments-"+Guid.NewGuid().ToString("N");Directory.CreateDirectory(backup);
                    File.Copy(LabBuild.Prefab,backup+"/Kestrel.prefab");File.Copy(LabBuild.Prefab+".meta",backup+"/Kestrel.prefab.meta");
                    foreach(var t in labels)t.GetComponent<Renderer>().enabled=false;
                    if(original.Any(c=>!c.Key||(!moved.Contains(c.Key)&&State(c.Key,retired)!=c.Value)))throw new Exception("Unintended change while rebinding old attachments");
                    Guard(expected);PrefabUtility.SaveAsPrefabAsset(root,LabBuild.Prefab,out bool ok);if(!ok)throw new Exception("Could not save label retirement");
                }
                File.WriteAllText(dir+"/attachments.json",GameJson.Serialize(D.M("beforeHash",expected,"afterHash",BackgroundBridge.Hash(LabBuild.Prefab),"repair",repair,"backup",backup,"labelsBefore",before,"labelsAfter",labels.Select(Label).ToArray(),"meshes",meshes,"remountedMarkers",remounted,"protectedComponents",original.Count,"protectedUnchanged",original.All(c=>c.Key&&(moved.Contains(c.Key)||State(c.Key,retired)==c.Value)),"gpuVerified",false)));
                return dir+"/attachments.json";
            }finally{PrefabUtility.UnloadPrefabContents(root);}
        }
    }
}
