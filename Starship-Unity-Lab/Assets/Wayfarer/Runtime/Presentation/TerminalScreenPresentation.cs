using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using Wayfarer.ApplicationModel;
namespace Wayfarer.Presentation
{
    // CL-104 round 2: an engaged maintenance terminal shows its page on the fixture's own glowing screen face
    // (stable Godot fixture IDs, like InstrumentPresentation). Rows are ordinary TextMesh labels, so
    // WorldTextPresentation gives them the same depth-tested one-sided material as the static screen labels.
    public sealed class TerminalScreenPresentation:MonoBehaviour
    {
        public const int Rows=9;
        public static readonly Dictionary<string,int> Terminals=new Dictionary<string,int>{{"cargo",21},{"life",31},{"equipment",41},{"engineering",51},{"pump",61}};
        sealed class Face{public Transform holder;public Vector2 size;public TextMesh[] rows;public Renderer[] labels;public Vector3 center;}
        readonly Dictionary<string,Face> faces=new Dictionary<string,Face>();
        public Font font;
        GameRoot game;float clock;
        public string Shown {get;private set;}="";
        public bool Has(string station)=>faces.ContainsKey(station);
        public Vector3 Center(string station)=>faces[station].center;
        public string[] Lines(string station)=>faces[station].rows.Select(r=>r.text).ToArray();
        public bool LabelsVisible(string station)=>faces[station].labels.All(r=>r.enabled);
        public bool RowsVisible(string station)=>faces[station].rows.All(r=>r.GetComponent<Renderer>().enabled);
        public void Bind(GameRoot root)
        {
            game=root;
            foreach(var pair in Terminals){
                var face=root.Mechanism.Resolve("fixture/_Node3D_"+pair.Value+"/_MeshInstance3D_"+(pair.Value+3));
                // A missing face leaves that terminal on the popup panel; the packaged check requires all five.
                if(!face||!face.GetComponent<MeshFilter>()){Debug.LogWarning("Terminal screen face missing: "+pair.Key);continue;}
                // Frame from the mesh itself: thinnest axis is the normal (towards the station), the most vertical is up.
                var b=face.GetComponent<MeshFilter>().sharedMesh.bounds;
                var axes=Enumerable.Range(0,3).Select(i=>{var a=Vector3.zero;a[i]=b.size[i];return face.TransformVector(a);}).ToArray();
                int thin=Enumerable.Range(0,3).OrderBy(i=>axes[i].magnitude).First();
                int up=Enumerable.Range(0,3).Where(i=>i!=thin).OrderByDescending(i=>Mathf.Abs(Vector3.Dot(axes[i].normalized,Vector3.up))).First();
                int across=3-thin-up;
                Vector3 center=face.TransformPoint(b.center),normal=axes[thin].normalized,toward=GameRoot.Stations[pair.Key]-center;toward.y=0;
                if(Vector3.Dot(normal,toward)<0)normal=-normal;
                var holder=new GameObject("Terminal screen "+pair.Key).transform;holder.SetParent(face.parent,false);
                holder.position=center+normal*(axes[thin].magnitude*.5f+.003f);holder.rotation=Quaternion.LookRotation(-normal,Vector3.up);
                var parentScale=face.parent.lossyScale;holder.localScale=new Vector3(1/parentScale.x,1/parentScale.y,1/parentScale.z);
                var rows=new TextMesh[Rows];
                for(int i=0;i<Rows;i++){
                    var t=new GameObject("Terminal screen line "+i).AddComponent<TextMesh>();t.transform.SetParent(holder,false);
                    t.font=font;t.fontSize=128;t.anchor=TextAnchor.UpperLeft;t.GetComponent<Renderer>().sharedMaterial=font.material;t.GetComponent<Renderer>().enabled=false;rows[i]=t;
                }
                var labels=face.parent.GetComponentsInChildren<TextMesh>(true).Where(t=>!rows.Contains(t)).Select(t=>t.GetComponent<Renderer>()).ToArray();
                faces.Add(pair.Key,new Face{holder=holder,size=new Vector2(axes[across].magnitude,axes[up].magnitude),rows=rows,labels=labels,center=center});
            }
        }
        // Show the engaged terminal's page, or restore every static screen when nothing is engaged.
        public void Show(string station)
        {
            if(station!=Shown&&Shown!=""&&faces.TryGetValue(Shown,out var old)){foreach(var r in old.rows)r.GetComponent<Renderer>().enabled=false;foreach(var l in old.labels)l.enabled=true;}
            Shown=Has(station)?station:"";
            if(Shown=="")return;
            var f=faces[Shown];foreach(var l in f.labels)l.enabled=false;foreach(var r in f.rows)r.GetComponent<Renderer>().enabled=true;
            Refresh();
        }
        void Update(){if(Shown==""||!game||game.Session==null)return;clock+=Time.unscaledDeltaTime;if(clock>=.25f){clock=0;Refresh();}}
        public void Refresh()
        {
            if(Shown=="")return;var f=faces[Shown];var page=game.UI.TerminalPage(Shown);
            // CL-109 palette on the screen: title teal (data), first status row fog, numbered actions ochre (actionable),
            // fault hint signal orange-red, the rest muted teal. Screen face is dark since CL-108.
            var teal=new Color(.50f,.84f,.78f);var fog=new Color(.88f,.92f,.91f);var ochre=new Color(.88f,.64f,.30f);var muted=new Color(.55f,.70f,.72f);var signal=new Color(.92f,.42f,.28f);
            float rowStep=.106f,refScale=0;
            for(int i=0;i<Rows;i++){
                var t=f.rows[i];string text=i<page.Length?page[i]:"";
                t.color=i==0?teal:i==1?fog:i>=3&&i<8?ochre:i==8&&game.UI.RepairPending?signal:muted;
                if(t.text==text&&i>0)continue;
                // One glyph height for every row (measured on a CJK reference), shrunk only when a row is too wide.
                if(refScale==0){t.text="冷Ag";font.RequestCharactersInTexture(t.text,t.fontSize);t.characterSize=1;refScale=f.size.y*.075f/Mathf.Max(t.GetComponent<Renderer>().localBounds.size.y,.0001f);}
                t.text=text;font.RequestCharactersInTexture(text,t.fontSize);t.characterSize=1;var b=t.GetComponent<Renderer>().localBounds;
                t.characterSize=Mathf.Min(refScale*(i==0?1.15f:1),f.size.x*.90f/Mathf.Max(b.size.x,.0001f));
                b=t.GetComponent<Renderer>().localBounds;
                t.transform.localPosition=new Vector3(-f.size.x*.45f-b.min.x,f.size.y*(.46f-i*rowStep)-b.max.y,0);
            }
        }
    }
}
