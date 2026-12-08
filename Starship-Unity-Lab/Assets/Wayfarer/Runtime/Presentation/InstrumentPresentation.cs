using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.Rendering;
using Wayfarer.ApplicationModel;
using Wayfarer.Game;
namespace Wayfarer.Presentation
{
    // These stable face IDs are from the authored kestrel.tscn, not new console geometry.
    public sealed class InstrumentPresentation:MonoBehaviour
    {
        public Font font;
        GameRoot game;readonly List<TextMesh[]> screens=new List<TextMesh[]>();readonly List<Vector2> sizes=new List<Vector2>();float clock;Material textMaterial;
        public void Bind(GameRoot root)
        {
            game=root;textMaterial=new Material(Resources.Load<Shader>("InstrumentText")){mainTexture=font.material.mainTexture};
            foreach(string id in new[]{"n00088","n00130","n00210"}){
                var face=root.Mechanism.Resolve(id);if(!face)throw new InvalidOperationException("Instrument face missing: "+id);
                var bounds=face.GetComponent<MeshFilter>().sharedMesh.bounds;float width=bounds.size.x,height=bounds.size.y;
                var rows=new TextMesh[5];for(int i=0;i<5;i++){var t=new GameObject("Live instrument line "+i).AddComponent<TextMesh>();t.transform.SetParent(face,false);t.font=font;t.fontSize=128;t.anchor=TextAnchor.UpperLeft;t.color=i==0?new Color(.50f,.84f,.78f):i==1?new Color(.88f,.92f,.91f):i==3?new Color(.88f,.64f,.30f):new Color(.55f,.70f,.72f);t.GetComponent<Renderer>().sharedMaterial=textMaterial;rows[i]=t;}screens.Add(rows);sizes.Add(new Vector2(width,height));
                // Keep the imported dark display face and the authored glass/surround materials.
            }if(UnityEngine.Application.isPlaying){Font.textureRebuilt+=FontRebuilt;Camera.onPreCull+=BeforeCamera;RenderPipelineManager.beginCameraRendering+=BeforeSrpCamera;}Refresh();
        }
        void Update(){if(!game||game.Session==null)return;clock+=Time.unscaledDeltaTime;if(clock>=.4f){clock=0;Refresh();}}
        void Text(int screen,params string[] rows)
        {
            var size=sizes[screen];
            for(int i=0;i<5;i++){
                var t=screens[screen][i];if(t.text==rows[i])continue;t.text=rows[i];font.RequestCharactersInTexture(t.text,t.fontSize);
                // characterSize is a font-unit multiplier, not a physical height.
                // Fit the actual glyph mesh, including Chinese and changing numeric widths.
                t.characterSize=1;var b=t.GetComponent<Renderer>().localBounds;
                t.characterSize=Mathf.Min(size.x*.90f/Mathf.Max(b.size.x,.001f),size.y*(i==1?.18f:.14f)/Mathf.Max(b.size.y,.001f));
                b=t.GetComponent<Renderer>().localBounds;
                t.transform.localPosition=new Vector3(-size.x*.45f-b.min.x,size.y*(.44f-i*.19f)-b.max.y,-.006f);
            }
            textMaterial.mainTexture=font.material.mainTexture;
        }
        void FontRebuilt(Font changed){if(changed==font&&textMaterial)textMaterial.mainTexture=font.material.mainTexture;}
        public void RefreshBindings(){if(!textMaterial)return;textMaterial.mainTexture=font.material.mainTexture;foreach(var screen in screens)foreach(var row in screen){if(!row)continue;var r=row.GetComponent<Renderer>();if(r.sharedMaterial!=textMaterial)r.sharedMaterial=textMaterial;}}
        void LateUpdate(){RefreshBindings();}
        void BeforeCamera(Camera camera){RefreshBindings();}
        void BeforeSrpCamera(ScriptableRenderContext context,Camera camera){RefreshBindings();}
        public void Release(){Font.textureRebuilt-=FontRebuilt;Camera.onPreCull-=BeforeCamera;RenderPipelineManager.beginCameraRendering-=BeforeSrpCamera;if(textMaterial){if(UnityEngine.Application.isPlaying)Destroy(textMaterial);else DestroyImmediate(textMaterial);}textMaterial=null;screens.Clear();sizes.Clear();}
        void OnDestroy(){Release();}
        public void Refresh()
        {
            var s=game.Session;var f=game.Flight;int units=Enumerable.Range(0,5).Sum(i=>game.Cargo.SeatedUnits(i));int capacity=Economy.Capacity(s.EconomyData);bool cold=ColdChain.HasCargo(s.Data);
            Text(0,"航行 / FLIGHT",f.Speed.ToString("F0")+" m/s · "+f.Status,f.Dock!=""?Economy.PortNames[f.Dock]:"目的地 · "+Economy.PortNames[f.Destination],"在位货物 · "+units+" / "+capacity+" U",game.Player.Seated?"E · 离座":"E · 入座驾驶");
            string quality=ColdChain.HasContract(s.Data)?"委托 "+D.N(s.Voyage,"quality").ToString("F0")+"%":"";var med=D.Map(D.Map(s.EconomyData,"hold"),"medicine");if(D.I(med,"units")>0)quality+=" 自营 "+D.N(med,"quality").ToString("F0")+"%";
            Text(1,"船务 / SYSTEMS",cold?ColdChain.Status(s.Data):"常温货运",cold?"柜温 · "+D.N(s.Voyage,"temperature").ToString("F1")+"°C":"无需主动制冷",cold?quality:"船务自动运行",game.Cargo.Busy?game.Cargo.Status:"在位货物 · "+units+" U");
            Text(2,"值班 / CREW",D.I(s.Data,"credits")+" CR","当前载货 · "+units+" / "+capacity+" U",ColdChain.Broken(s.Data)?"冷链设备待处理":f.Status,"V · 委托与站点服务");
        }
    }
}
