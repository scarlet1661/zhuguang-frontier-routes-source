using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
namespace Wayfarer.Presentation
{
    // Retains TextMesh objects/IDs so existing capacity and fault readouts keep updating.
    // Font atlases can be replaced when new Chinese/numeric glyphs are requested.
    public sealed class WorldTextPresentation:MonoBehaviour
    {
        readonly Dictionary<Font,Material> materials=new Dictionary<Font,Material>();
        readonly List<TextMesh> labels=new List<TextMesh>();
        public int StyledCount {get;private set;}
        public void Bind(Transform root)
        {
            Register(root);
            if(UnityEngine.Application.isPlaying){Font.textureRebuilt+=Rebuilt;Camera.onPreCull+=BeforeCamera;RenderPipelineManager.beginCameraRendering+=BeforeSrpCamera;}
        }
        public void Register(Transform root)
        {
            var shader=Resources.Load<Shader>("WorldLabel");
            foreach(var t in root.GetComponentsInChildren<TextMesh>(true)){
                if(!t.font||t.name.StartsWith("Live instrument line")||labels.Contains(t))continue;
                if(!materials.TryGetValue(t.font,out var m)){
                    m=new Material(shader){name="Depth-tested world text",mainTexture=t.font.material.mainTexture};materials.Add(t.font,m);
                }
                if(t.fontSize>0&&t.fontSize<128){t.characterSize*=t.fontSize/128f;t.fontSize=128;}
                t.GetComponent<Renderer>().sharedMaterial=m;labels.Add(t);StyledCount++;
            }
        }
        public void RefreshBindings()
        {
            // Reassert after native TextMesh/atlas rebuilds and after dynamic cargo creation.
            foreach(var pair in materials)pair.Value.mainTexture=pair.Key.material.mainTexture;
            for(int i=labels.Count-1;i>=0;i--){var t=labels[i];if(!t){labels.RemoveAt(i);continue;}var r=t.GetComponent<Renderer>();if(r.sharedMaterial!=materials[t.font])r.sharedMaterial=materials[t.font];}
        }
        void LateUpdate(){RefreshBindings();}
        void BeforeCamera(Camera camera){RefreshBindings();}
        void BeforeSrpCamera(ScriptableRenderContext context,Camera camera){RefreshBindings();}
        void Rebuilt(Font font){if(materials.TryGetValue(font,out var m)){m.mainTexture=font.material.mainTexture;RefreshBindings();}}
        public void Release(){Font.textureRebuilt-=Rebuilt;Camera.onPreCull-=BeforeCamera;RenderPipelineManager.beginCameraRendering-=BeforeSrpCamera;foreach(var m in materials.Values){if(UnityEngine.Application.isPlaying)Destroy(m);else DestroyImmediate(m);}materials.Clear();labels.Clear();}
        void OnDestroy(){Release();}
    }
}
