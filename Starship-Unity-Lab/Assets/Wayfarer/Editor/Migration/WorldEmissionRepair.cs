using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
using Wayfarer.Game;
namespace Wayfarer.Editor
{
    // Fixed authored Standard materials identified in MAIN-089. No world/mesh reimport.
    public static class WorldEmissionRepair
    {
        static readonly int[] Ids={8,13,16,17,18,27,28,30};
        static readonly int[] ShipIds={11,14,15,16,22,24,29,30,82,83,84,85,86,87,88,89,90,91,92,93,94,95,96,97,100,101,102,103,104,105,106,107,108,109,110,213,214,228};
        static string PathFor(int id)=>WorldImport.Output+"/Materials/Material_"+id+".mat";
        static string[] Paths()=>Ids.Select(PathFor).Concat(ShipIds.Select(id=>Directory.GetFiles(LabBuild.Generated+"/Materials",id.ToString("D3")+"_*.mat").Single().Replace('\\','/'))).ToArray();
        public static string Hash()
        {
            string text=string.Join("\n",Paths().SelectMany(p=>new[]{p,p+".meta"}).Select(p=>p+":"+BackgroundBridge.Hash(p)));
            using(var sha=SHA256.Create())return BitConverter.ToString(sha.ComputeHash(Encoding.UTF8.GetBytes(text))).Replace("-","").ToLowerInvariant();
        }
        public static string Run(bool repair,string expected)
        {
            if(repair&&(string.IsNullOrEmpty(expected)||!string.Equals(Hash(),expected,StringComparison.OrdinalIgnoreCase)))throw new Exception("Stale emission asset set");
            var paths=Paths();var materials=paths.Select(p=>AssetDatabase.LoadAssetAtPath<Material>(p)).ToArray();
            for(int i=0;i<materials.Length;i++){
                var m=materials[i];
                if(!m||m.shader.name!="Standard"||!m.HasProperty("_EmissionColor")||m.GetColor("_EmissionColor").maxColorComponent<=0)throw new Exception("Authored emission changed; inspect before repairing "+paths[i]);
                if(repair&&EditorUtility.IsDirty(m))throw new Exception("Unsaved material edits: "+paths[i]);
            }
            string dir="Automation/WorldEmission/"+Guid.NewGuid().ToString("N");Directory.CreateDirectory(dir);
            var checks=new System.Collections.Generic.List<object>();
            for(int i=0;i<materials.Length;i++){
                var m=materials[i];var color=m.GetColor("_EmissionColor");var baseColor=m.color;float metal=m.GetFloat("_Metallic"),gloss=m.GetFloat("_Glossiness");
                bool before=m.IsKeywordEnabled("_EMISSION");int flags=(int)m.globalIlluminationFlags;
                if(repair){
                    File.Copy(paths[i],dir+"/"+Path.GetFileName(paths[i]));
                    File.Copy(paths[i]+".meta",dir+"/"+Path.GetFileName(paths[i])+".meta");
                    m.globalIlluminationFlags&=~MaterialGlobalIlluminationFlags.EmissiveIsBlack;
                    m.EnableKeyword("_EMISSION");EditorUtility.SetDirty(m);AssetDatabase.SaveAssetIfDirty(m);
                }
                bool preserved=m.GetColor("_EmissionColor")==color&&m.color==baseColor&&m.GetFloat("_Metallic")==metal&&m.GetFloat("_Glossiness")==gloss;
                bool pass=m.IsKeywordEnabled("_EMISSION")&&(m.globalIlluminationFlags&MaterialGlobalIlluminationFlags.EmissiveIsBlack)==0&&preserved;
                checks.Add(D.M("path",paths[i],"keywordBefore",before,"flagsBefore",flags,"color",D.A(color.r,color.g,color.b,color.a),"preserved",preserved,"unsaved",EditorUtility.IsDirty(m),"pass",pass));
            }
            string report=dir+"/result.json";File.WriteAllText(report,GameJson.Serialize(D.M("repair",repair,"checks",checks,"graphicsValidated",false,"afterHash",Hash())));return report;
        }
    }
}
