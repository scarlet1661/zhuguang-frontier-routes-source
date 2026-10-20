using System;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Collections.Generic;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using Object=UnityEngine.Object;
namespace Wayfarer.Editor
{
    public static class WorldImport
    {
        public const string Output="Assets/Wayfarer/World";
        public static string Import()
        {
            if(File.Exists(Output+"/OrbitalWorld.prefab"))throw new Exception("World already imported; existing edited assets must not be overwritten.");
            const string source="Library/WayfarerWorld82";
            if(!Directory.Exists(source))ZipFile.ExtractToDirectory("SourceData/world-v82.zip",source);
            var data=JsonUtility.FromJson<ShipData>(File.ReadAllText(source+"/world.json"));
            var preview=EditorSceneManager.NewPreviewScene();var roots=new List<GameObject>();
            LabBuild.ImportSourceOverride=source;LabBuild.ImportGeneratedOverride=Output;
            try{
                foreach(string part in new[]{"","Meshes","Materials","Textures","Colliders"})Directory.CreateDirectory(Output+"/"+part);
                foreach(var t in data.textures)File.Copy(source+"/"+t.file,Output+"/Textures/texture_"+t.id.ToString("D4")+".png");
                File.Copy(source+"/world-presentation.json",Output+"/world-presentation.json");AssetDatabase.Refresh();
                var meshes=new Mesh[data.meshes.Length];var mats=new Material[data.materials.Length];
                foreach(var t in data.textures){var path=Output+"/Textures/texture_"+t.id.ToString("D4")+".png";var ti=(TextureImporter)AssetImporter.GetAtPath(path);ti.wrapMode=TextureWrapMode.Repeat;ti.mipmapEnabled=true;ti.sRGBTexture=!data.materials.Any(m=>m.detail_map==t.id||m.rough_tex==t.id||m.fabric_map==t.id);if(data.materials.Any(m=>m.normal==t.id))ti.textureType=TextureImporterType.NormalMap;ti.SaveAndReimport();}
                foreach(var m in data.meshes){meshes[m.id]=LabBuild.ConvertMesh(m);AssetDatabase.CreateAsset(meshes[m.id],Output+"/Meshes/Mesh_"+m.id+".asset");}
                foreach(var m in data.materials){mats[m.id]=LabBuild.ConvertMaterial(m);AssetDatabase.CreateAsset(mats[m.id],Output+"/Materials/Material_"+m.id+".mat");}
                var nodes=new GameObject[data.nodes.Length];var visible=new bool[nodes.Length];var font=AssetDatabase.LoadAssetAtPath<Font>("Assets/Wayfarer/Fonts/NotoSansSC.ttf");
                foreach(var n in data.nodes){var go=new GameObject(n.name);SceneManager.MoveGameObjectToScene(go,preview);nodes[n.id]=go;if(n.parent>=0)go.transform.SetParent(nodes[n.parent].transform,false);else roots.Add(go);
                    go.transform.localPosition=LabBuild.V(n.position);go.transform.localRotation=LabBuild.Q(n.rotation);go.transform.localScale=LabBuild.Scale(n.scale);visible[n.id]=n.visible&&(n.parent<0||visible[n.parent]);
                    var tag=go.AddComponent<ShipPart>();tag.sourceId=n.bindingId;tag.sourcePath=n.sourcePath;tag.sourceVisible=visible[n.id];tag.exterior=n.exterior;
                    if(n.mesh>=0){go.AddComponent<MeshFilter>().sharedMesh=meshes[n.mesh];var renderer=go.AddComponent<MeshRenderer>();renderer.sharedMaterials=n.materials.Select(id=>mats[Math.Max(0,id)]).ToArray();renderer.enabled=visible[n.id];}
                    if(!string.IsNullOrEmpty(n.label)){var label=new GameObject("Static label");label.transform.SetParent(go.transform,false);var text=label.AddComponent<TextMesh>();text.font=font;text.text=n.label;text.fontSize=64;text.characterSize=n.textSize/64*10;text.anchor=TextAnchor.MiddleCenter;text.alignment=TextAlignment.Center;text.color=LabBuild.C(n.textColor);label.GetComponent<MeshRenderer>().sharedMaterial=font.material;label.GetComponent<MeshRenderer>().enabled=visible[n.id];}
                    if(!string.IsNullOrEmpty(n.lightType)){var light=go.AddComponent<Light>();light.type=n.lightType=="spot"?LightType.Spot:n.lightType=="directional"?LightType.Directional:LightType.Point;light.color=LabBuild.C(n.lightColor);light.intensity=n.energy;light.range=n.range;light.spotAngle=Mathf.Clamp(n.angle,1,179);light.enabled=visible[n.id];light.shadows=LightShadows.Soft;}
                }
                foreach(var c in data.colliders){LabBuild.Collider(c,nodes[c.node]);var n=data.nodes[c.node];nodes[c.node].layer=n.bindingId.StartsWith("world/")?(n.collisionLayer==16?12:10):(n.collisionLayer==16?8:0);}
                foreach(var root in roots)PrefabUtility.SaveAsPrefabAsset(root,Output+"/"+root.name+".prefab");
                return "Imported "+data.nodes.Length+" source nodes, "+data.meshes.Length+" meshes, "+data.colliders.Length+" colliders";
            }finally{LabBuild.ImportSourceOverride=null;LabBuild.ImportGeneratedOverride=null;EditorSceneManager.ClosePreviewScene(preview);}
        }
    }
}
