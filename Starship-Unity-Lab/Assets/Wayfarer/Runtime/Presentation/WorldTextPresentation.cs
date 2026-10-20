using System.Collections.Generic;
using UnityEngine;
namespace Wayfarer.Presentation
{
    // Retains TextMesh objects/IDs so existing capacity and fault readouts keep updating.
    // Font atlases can be replaced when new Chinese/numeric glyphs are requested.
    public sealed class WorldTextPresentation:MonoBehaviour
    {
        readonly Dictionary<Font,Material> materials=new Dictionary<Font,Material>();
        public int StyledCount {get;private set;}
        public void Bind(Transform root)
        {
            var shader=Resources.Load<Shader>("WorldLabel");
            foreach(var t in root.GetComponentsInChildren<TextMesh>(true)){
                if(!t.font||t.name.StartsWith("Live instrument line"))continue;
                if(!materials.TryGetValue(t.font,out var m)){
                    m=new Material(shader){name="Depth-tested world text",mainTexture=t.font.material.mainTexture};materials.Add(t.font,m);
                }
                if(t.fontSize>0&&t.fontSize<128){t.characterSize*=t.fontSize/128f;t.fontSize=128;}
                t.GetComponent<Renderer>().sharedMaterial=m;StyledCount++;
            }
            Font.textureRebuilt+=Rebuilt;
        }
        void Rebuilt(Font font){if(materials.TryGetValue(font,out var m))m.mainTexture=font.material.mainTexture;}
        void OnDestroy(){Font.textureRebuilt-=Rebuilt;foreach(var m in materials.Values)Destroy(m);}
    }
}
