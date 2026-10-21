using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using Wayfarer.Presentation;
namespace Wayfarer.Editor
{
    // CL-113: read-only export of every enabled render mesh around the cockpit (interior, exterior hull, canopy glass,
    // CorridorSample pieces) in Kestrel-local metres, so seams can be ray-traced offline. Writes only the report.
    // CL-114: the same export for the whole exterior hull (ShipPart.exterior), for offline silhouette studies.
    public static class CockpitGeometry
    {
        [Serializable] class Part {public string id,path,name,material,shader;public bool exterior,transparent;public Color color;public Vector3[] vertices;public int[] triangles;}
        [Serializable] class Dump {public string hash;public Vector3 boxMin,boxMax;public Part[] parts;}
        public static string Inspect()
        {
            var box=new Bounds();box.SetMinMax(new Vector3(-3.6f,-.4f,3.9f),new Vector3(3.6f,3.4f,9.8f));
            return Export(box,p=>true,"geometry.json");
        }
        public static string InspectShipExterior()=>Export(new Bounds(Vector3.zero,Vector3.one*200),p=>p.exterior,"exterior.json");
        static string Export(Bounds box,Func<Part,bool> keep,string file)
        {
            var root=PrefabUtility.LoadPrefabContents(LabBuild.Prefab);
            try{
                var parts=new List<Part>();
                foreach(var r in root.GetComponentsInChildren<MeshRenderer>(true)){
                    if(!r.enabled||!r.gameObject.activeInHierarchy)continue;
                    var mf=r.GetComponent<MeshFilter>();if(!mf||!mf.sharedMesh)continue;var mesh=mf.sharedMesh;
                    var verts=mesh.vertices.Select(v=>root.transform.InverseTransformPoint(r.transform.TransformPoint(v))).ToArray();
                    var b=new Bounds(verts[0],Vector3.zero);foreach(var v in verts)b.Encapsulate(v);
                    if(!b.Intersects(box))continue;
                    var ship=r.GetComponentInParent<ShipPart>(true);var m=r.sharedMaterial;
                    bool transparent=m&&(m.shader.name=="Wayfarer/Canopy Glass"||m.renderQueue>=3000);
                    var color=!m?Color.gray:m.HasProperty("_BaseColor")?m.GetColor("_BaseColor"):m.HasProperty("_Color")?m.color:Color.gray;
                    var part=new Part{id=ship&&ship.transform==r.transform?ship.sourceId:"",path=ship?ship.sourcePath:"",name=r.name,material=m?m.name:"",shader=m?m.shader.name:"",
                        exterior=ship&&ship.exterior,transparent=transparent,color=color,vertices=verts,triangles=mesh.triangles};
                    if(keep(part))parts.Add(part);
                }
                string dir="Automation/CockpitGeometry/"+Guid.NewGuid().ToString("N");Directory.CreateDirectory(dir);
                File.WriteAllText(dir+"/"+file,JsonUtility.ToJson(new Dump{hash=BackgroundBridge.Hash(LabBuild.Prefab),boxMin=box.min,boxMax=box.max,parts=parts.ToArray()}));
                return dir+"/"+file;
            }finally{PrefabUtility.UnloadPrefabContents(root);}
        }
    }
}
