using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using Wayfarer.Game;

namespace Wayfarer.Editor
{
    public static partial class DrivesP4a
    {
        const string LabelEvidence="../Starship-Interior/artifacts/exterior-labels-v121/";
        static readonly string[] FreightLabelIds={"n01858","n01886"};
        static object LabelSupport(Transform ship,ShipPart part,MeshFilter surface)
        {
            var text=part.GetComponentInChildren<TextMesh>();var renderer=text.GetComponent<Renderer>();
            text.font.RequestCharactersInTexture(text.text,text.fontSize,text.fontStyle);
            var bounds=renderer.localBounds;var (v,t)=ShipMesh(ship,surface);
            var outward=ship.InverseTransformDirection(-text.transform.forward).normalized;
            var centre=ship.InverseTransformPoint(text.transform.TransformPoint(bounds.center));
            var samples=new List<object>();float min=float.PositiveInfinity,max=float.NegativeInfinity,alignment=1;
            for(int x=0;x<=12;x++)for(int y=0;y<=4;y++){
                var local=new Vector3(Mathf.Lerp(bounds.min.x,bounds.max.x,x/12f),Mathf.Lerp(bounds.min.y,bounds.max.y,y/4f),bounds.center.z);
                var p=ship.InverseTransformPoint(text.transform.TransformPoint(local));
                var hit=SurfaceHit(p+outward*.05f,-outward,v,t);float gap=hit.distance-.05f;
                min=Mathf.Min(min,gap);max=Mathf.Max(max,gap);alignment=Mathf.Min(alignment,Vector3.Dot(outward,hit.normal));
                samples.Add(D.M("labelPoint",V(p),"support",V(hit.point),"gap",gap,"normal",V(hit.normal)));
            }
            return D.M("id",part.sourceId,"path",part.sourcePath,"text",text.text,"enabled",renderer.enabled,"localPosition",V(part.transform.localPosition),"localRotation",JsonUtility.ToJson(part.transform.localRotation),"localScale",V(part.transform.localScale),"textBoundsCentre",V(bounds.center),"textBoundsSize",V(bounds.size),"centre",V(centre),"outward",V(outward),"surface",surface.name,"minimumGap",min,"maximumGap",max,"minimumNormalAlignment",alignment,"boundsValid",bounds.size.x>.1f&&bounds.size.y>.02f,"samples",samples);
        }
        public static string FreightLabels(string expected,bool repair=false)
        {
            Guard(expected);var ship=PrefabUtility.LoadPrefabContents(LabBuild.Prefab);
            string dir=LabelEvidence+(repair?"repair-":"inspect-")+DateTime.UtcNow.ToString("yyyyMMdd-HHmmss");Directory.CreateDirectory(dir);
            try{
                var parts=ship.GetComponentsInChildren<ShipPart>(true).ToDictionary(p=>p.sourceId);
                var hull=ship.transform.Find("ExteriorP2");if(!hull)throw new Exception("Replacement hull missing");
                var labels=FreightLabelIds.Select(id=>parts[id]).ToArray();
                foreach(var part in labels){
                    var ts=part.GetComponentsInChildren<TextMesh>(true);
                    if(ts.Length!=1||ts[0].text!="K\u201301 / FREIGHT"||part.transform.parent!=ship.transform||part.GetComponentsInChildren<Collider>(true).Length!=0)throw new Exception("Unexpected freight label contract: "+part.sourceId);
                }
                var unchangedRenderers=new HashSet<Renderer>();
                var original=ship.GetComponentsInChildren<Component>(true).Where(c=>c).ToDictionary(c=>c,c=>State(c,unchangedRenderers));
                var moved=new HashSet<Component>();var before=new List<object>();var after=new List<object>();
                foreach(var part in labels){
                    int sign=part.sourceId=="n01858"?-1:1;
                    // The access hatch sits roughly 28 mm proud of the shoulder.
                    // Text must sit on that visible layer, not beneath it on the skin.
                    var surface=hull.GetComponentsInChildren<MeshFilter>().Single(m=>m.name=="Hull_ShoulderHatch_"+(sign<0?"P":"S"));
                    before.Add(LabelSupport(ship.transform,part,surface));
                    if(repair){
                        var text=part.GetComponentInChildren<TextMesh>();var tr=part.transform;var (v,t)=ShipMesh(ship.transform,surface);
                        var centre=ship.transform.InverseTransformPoint(text.transform.TransformPoint(text.GetComponent<Renderer>().localBounds.center));
                        var hit=SurfaceHit(centre+Vector3.right*sign*.30f,Vector3.left*sign,v,t);
                        if(hit.distance<.22f||hit.distance>2.8f)throw new Exception("Label outside the bounded shoulder repair area");
                        var outward=ship.transform.InverseTransformDirection(-text.transform.forward);
                        tr.localRotation=Quaternion.FromToRotation(outward,hit.normal)*tr.localRotation;
                        var placed=ship.transform.InverseTransformPoint(text.transform.TransformPoint(text.GetComponent<Renderer>().localBounds.center));
                        tr.localPosition+=hit.point+hit.normal*.003f-placed;moved.Add(tr);
                        // The bevelled hatch has a ~1.2 mm face variation across this
                        // label. Centre its measured clearance at 3 mm while retaining
                        // the strict 2-4 mm footprint gate; do not widen that gate.
                        var fit=(System.Collections.Generic.Dictionary<string,object>)LabelSupport(ship.transform,part,surface);
                        float correction=.003f-(float)(D.N(fit,"minimumGap")+D.N(fit,"maximumGap"))*.5f;
                        if(Mathf.Abs(correction)>.002f)throw new Exception("Hatch requires more than a bounded text-clearance adjustment");
                        tr.localPosition+=ship.transform.InverseTransformDirection(-text.transform.forward)*correction;
                    }
                    var result=LabelSupport(ship.transform,part,surface);after.Add(result);
                    if(repair){
                        var r=(System.Collections.Generic.Dictionary<string,object>)result;
                        if(!D.B(r,"boundsValid")||D.N(r,"minimumGap")<.002||D.N(r,"maximumGap")>.004||D.N(r,"minimumNormalAlignment")<.999){
                            File.WriteAllText(dir+"/rejected-candidate.json",GameJson.Serialize(result));
                            throw new Exception("Text footprint is not supported by one shoulder plane; see "+dir+"/rejected-candidate.json");
                        }
                    }
                }
                if(original.Any(c=>!c.Key||(!moved.Contains(c.Key)&&State(c.Key,unchangedRenderers)!=c.Value)))throw new Exception("Protected components changed during label fixture");
                string backup="";
                if(repair){
                    Guard(expected);backup="Automation/Backups/freight-labels-"+Guid.NewGuid().ToString("N");Directory.CreateDirectory(backup);
                    File.Copy(LabBuild.Prefab,backup+"/Kestrel.prefab");File.Copy(LabBuild.Prefab+".meta",backup+"/Kestrel.prefab.meta");
                    PrefabUtility.SaveAsPrefabAsset(ship,LabBuild.Prefab,out bool success);if(!success)throw new Exception("Freight-label save failed; backup "+backup);
                }
                File.WriteAllText(dir+"/labels.json",GameJson.Serialize(D.M("pass",true,"repair",repair,"beforeHash",expected.ToLowerInvariant(),"afterHash",BackgroundBridge.Hash(LabBuild.Prefab),"before",before,"after",after,"backup",backup,"protectedComponents",original.Count,"onlyChangedTransforms",moved.Count,"gpuVerified",false)));
                return dir+"/labels.json";
            }finally{PrefabUtility.UnloadPrefabContents(ship);}
        }
    }
}
