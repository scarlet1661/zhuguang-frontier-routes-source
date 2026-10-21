using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using Wayfarer.Game;
using Wayfarer.Presentation;
namespace Wayfarer.Editor
{
    // CL-110: two labels on light paint used pale text (1.56:1). Fixed scope: only these two TextMesh colours change, to a
    // slightly deeper member of the ship's existing dark-ink family (0.21/0.27/0.28 on the same panels). Shared panel
    // materials, glyphs, sizes, materials, transforms and collision stay as they are; nothing is made emissive.
    public static class LabelContrastRepair
    {
        public static readonly string[][] Targets={new[]{"n01390","n00223"},new[]{"n01727","n00298"}};
        public static readonly Color Ink=new Color(.15f,.20f,.21f,1);
        public static float Luminance(Color c){float F(float v)=>v<=.04045f?v/12.92f:Mathf.Pow((v+.055f)/1.055f,2.4f);return .2126f*F(c.r)+.7152f*F(c.g)+.0722f*F(c.b);}
        public static float Contrast(Color a,Color b){float la=Luminance(a),lb=Luminance(b);return (Mathf.Max(la,lb)+.05f)/(Mathf.Min(la,lb)+.05f);}
        // Distance from the text origin to the panel along the text's facing (+forward is behind the readable side).
        // Positive and a few millimetres: text sits in front of its own panel, readable side away from it, no shared plane.
        public static float FrontGap(TextMesh text,Renderer panel)
        {
            var b=panel.bounds;var p=text.transform.position;if(b.Contains(p))return 0;
            return b.IntersectRay(new Ray(p,text.transform.forward),out float distance)?distance:-1;
        }
        static string Structure(GameObject root)=>string.Join("\n",root.GetComponentsInChildren<Transform>(true).Select(t=>
            t.name+"|"+JsonUtility.ToJson(t.localPosition)+JsonUtility.ToJson(t.localRotation)+JsonUtility.ToJson(t.localScale)+t.gameObject.activeSelf+"|"+
            (t.GetComponent<MeshFilter>()?AssetDatabase.GetAssetPath(t.GetComponent<MeshFilter>().sharedMesh):"")+"|"+
            string.Join(";",t.GetComponents<Collider>().Select(c=>EditorJsonUtility.ToJson(c)))+"|"+
            (t.GetComponent<Renderer>()?string.Join(",",t.GetComponent<Renderer>().sharedMaterials.Select(m=>AssetDatabase.GetAssetPath(m)))+t.GetComponent<Renderer>().enabled:"")+"|"+
            (t.TryGetComponent<TextMesh>(out var tm)?tm.text+(tm.font?tm.font.name:"")+tm.fontSize+tm.characterSize+tm.anchor+tm.alignment:"")));
        static object V(Color c)=>D.A((double)c.r,(double)c.g,(double)c.b);
        public static string Run(string expected,bool repair)
        {
            string path=LabBuild.Prefab;
            if(repair&&(string.IsNullOrEmpty(expected)||!string.Equals(expected,BackgroundBridge.Hash(path),StringComparison.OrdinalIgnoreCase)))throw new Exception("Stale ship prefab hash");
            if(repair&&EditorUtility.IsDirty(AssetDatabase.LoadMainAssetAtPath(path)))throw new Exception("Unsaved ship prefab edits");
            string run=Guid.NewGuid().ToString("N"),dir="Automation/LabelContrast/"+run,backup="";Directory.CreateDirectory(dir);
            string beforeHash=BackgroundBridge.Hash(path);
            var root=PrefabUtility.LoadPrefabContents(path);
            try{
                var parts=root.GetComponentsInChildren<ShipPart>(true).ToDictionary(p=>p.sourceId);string before=Structure(root);var rows=new List<object>();
                foreach(var t in Targets){
                    if(!parts.ContainsKey(t[0])||!parts.ContainsKey(t[1]))throw new Exception("Target missing: "+t[0]+"/"+t[1]);
                    var text=parts[t[0]].GetComponentInChildren<TextMesh>(true);var panel=parts[t[1]].GetComponent<Renderer>();
                    if(!text||!panel||!panel.sharedMaterial)throw new Exception("Label or panel renderer missing: "+t[0]+"/"+t[1]);
                    Color old=text.color,surface=panel.sharedMaterial.color;
                    if(repair)text.color=Ink;
                    rows.Add(D.M("label",t[0],"panel",t[1],"text",text.text,"colorBefore",V(old),"colorAfter",V(text.color),
                        "panelMaterial",AssetDatabase.GetAssetPath(panel.sharedMaterial),"panelColor",V(surface),
                        "contrastBefore",(double)Contrast(old,surface),"contrastAfter",(double)Contrast(text.color,surface),
                        "shader",text.GetComponent<Renderer>().sharedMaterial?text.GetComponent<Renderer>().sharedMaterial.shader.name:"missing","frontGap",(double)FrontGap(text,panel)));
                }
                bool preserved=Structure(root)==before;
                if(repair){
                    if(!preserved)throw new Exception("Protected structure, glyphs, materials or collision changed");
                    backup="Automation/Backups/label-contrast-"+run;Directory.CreateDirectory(backup);
                    File.Copy(path,backup+"/Kestrel.prefab");File.Copy(path+".meta",backup+"/Kestrel.prefab.meta");
                    PrefabUtility.SaveAsPrefabAsset(root,path);
                }
                string report=dir+"/result.json";
                File.WriteAllText(report,GameJson.Serialize(D.M("repair",repair,"backup",backup,"rows",rows,"structurePreserved",preserved,"beforeHash",beforeHash,"afterHash",BackgroundBridge.Hash(path),"gpuVerified",false)));
                return report;
            }finally{PrefabUtility.UnloadPrefabContents(root);}
        }
    }
}
