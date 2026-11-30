using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace WorldOutLoud
{
    // World labels use actual validated Meta surface hits. Missing depth is a head-locked
    // list, never a 2D RGB point projected into an unrelated eye-camera viewport.
    public sealed class QuestDetectionOverlay : MonoBehaviour
    {
        public QuestDetector Detector;
        public QuestSession Session;
        readonly OverlayState state = new OverlayState();
        readonly Dictionary<int,Vector3> points = new Dictionary<int,Vector3>();
        readonly Dictionary<int,string> captions = new Dictionary<int,string>();
        readonly List<string> fallback = new List<string>(4);
        readonly List<Vector2> occupied = new List<Vector2>(4);
        readonly Dictionary<TextMesh,TextMesh> shadows = new Dictionary<TextMesh,TextMesh>();
        bool captionFrench;
        int fallbackMask = -1;
        readonly TextMesh[] labels = new TextMesh[4];
        TextMesh panel;
        QuestDetector bound;
        public int TrackedCount => state.Entries.Count;
        public int VisibleCount { get; private set; }
        public int WorldCount { get; private set; }
        public int FallbackCount { get; private set; }
        bool French => Session?.Config?.language=="fr";

        void OnEnable() => Bind();
        void Start() => Bind();
        public void Bind()
        {
            if (bound==Detector) return;
            Unbind(); bound=Detector;
            if (bound!=null) bound.Observed+=OnObserved;
        }
        public void Unbind()
        {
            if (bound!=null) bound.Observed-=OnObserved;
            bound=null; state.Clear(); points.Clear(); captions.Clear(); Hide();
        }
        void OnDisable() => Unbind();
        void OnDestroy() => Unbind();

        void OnObserved(DetectionBatch batch)
        {
            if (batch==null) { state.Clear(); Hide(); return; }
            var entries=new List<OverlayEntry>();
            foreach (var obj in batch.objects ?? Array.Empty<ObjectObservation>())
            {
                if (obj.box==null || obj.box.Length!=4) continue;
                entries.Add(new OverlayEntry { Label=obj.label, Box=new Box { X1=obj.box[0],Y1=obj.box[1],X2=obj.box[2],Y2=obj.box[3],Confidence=obj.confidence,ClassId=0 }, Distance=obj.distance_m,DepthStatus=obj.distance_status });
            }
            state.Set(entries,Time.realtimeSinceStartupAsDouble);
            points.Clear();
            captions.Clear();captionFrench=French;fallbackMask=-1;
            foreach (var entry in state.Entries)
            {
                captions[entry.Id]=Caption(entry);
                var obj=batch.objects.FirstOrDefault(x=>x.label==entry.Label && x.box!=null && x.box.Length==4 && Math.Abs(x.box[0]-entry.Box.X1)<.0001f && Math.Abs(x.box[1]-entry.Box.Y1)<.0001f && Math.Abs(x.box[2]-entry.Box.X2)<.0001f && Math.Abs(x.box[3]-entry.Box.Y2)<.0001f);
                if (entry.Distance.HasValue && obj?.SurfacePoint is Vector3 point && Finite(point)) points[entry.Id]=point;
            }
            Draw(); // Accepted inference immediately updates text/visibility, independent of diagnostics.
        }
        static bool Finite(Vector3 p) => float.IsFinite(p.x)&&float.IsFinite(p.y)&&float.IsFinite(p.z);
        TextMesh Create(string name)
        {
            var go=new GameObject(name); go.transform.SetParent(transform,false);
            var mesh=go.AddComponent<TextMesh>(); mesh.fontSize=48; mesh.characterSize=.0025f;
            mesh.anchor=TextAnchor.MiddleCenter;mesh.alignment=TextAlignment.Center;
            mesh.color=new Color(.65f,1,.9f);mesh.fontStyle=FontStyle.Bold;
            var shadowObject=new GameObject("Text contrast shadow");shadowObject.transform.SetParent(go.transform,false);
            shadowObject.transform.localPosition=new Vector3(.0015f,-.0015f,.0015f);
            var shadow=shadowObject.AddComponent<TextMesh>();shadow.fontSize=mesh.fontSize;shadow.characterSize=mesh.characterSize;
            shadow.anchor=mesh.anchor;shadow.alignment=mesh.alignment;shadow.fontStyle=mesh.fontStyle;shadow.color=new Color(0,0,0,.95f);
            shadows[mesh]=shadow;
            // Shared built-in font; no per-frame material, texture or mesh object allocation.
            return mesh;
        }
        string Name(string value)
        {
            if (!French) return value;
            return value switch { "person"=>"personne","chair"=>"chaise","bottle"=>"bouteille","laptop"=>"ordinateur portable","tv"=>"téléviseur","couch"=>"canapé","dining table"=>"table","bed"=>"lit","cup"=>"tasse","book"=>"livre","handbag"=>"sac à main","backpack"=>"sac à dos",_=>value };
        }
        string Caption(OverlayEntry entry)
        {
            string range=entry.Distance.HasValue ? (French?"Surface : ~":"Surface: ~")+entry.Distance.Value.ToString("F1",System.Globalization.CultureInfo.InvariantCulture)+" m" : French?"Distance indisponible":"Distance unavailable";
            return Name(entry.Label).ToUpperInvariant()+"\n"+(French?"Confiance : ":"Confidence: ")+entry.Box.Confidence.ToString("P0",System.Globalization.CultureInfo.InvariantCulture)+"\n"+range;
        }
        void LateUpdate() => Draw();
        void Text(TextMesh mesh,string text)
        { if(mesh.text!=text){mesh.text=text;shadows[mesh].text=text;} }
        void Draw()
        {
            var head=UnityEngine.Camera.main;
            if (head==null || Detector==null || Detector.FreshObservations==null || !state.Fresh(Time.realtimeSinceStartupAsDouble)) { Hide(); return; }
            if(captionFrench!=French){captionFrench=French;fallbackMask=-1;foreach(var entry in state.Entries)captions[entry.Id]=Caption(entry);}
            int used=0,mask=0,index=0;fallback.Clear();occupied.Clear();
            foreach (var entry in state.Entries)
            {
                bool placed=false;
                if (points.TryGetValue(entry.Id,out var point))
                {
                    var view=head.WorldToViewportPoint(point);
                    bool overlaps=false;
                    foreach(var p in occupied)if(Mathf.Abs(p.x-view.x)<.12f && Mathf.Abs(p.y-view.y)<.12f){overlaps=true;break;}
                    if (!overlaps && view.z>.2f && view.x>.06f && view.x<.94f && view.y>.08f && view.y<.92f)
                    {
                        var label=labels[used] ?? (labels[used]=Create("World object label"));
                        Text(label,captions[entry.Id]);occupied.Add(new Vector2(view.x,view.y));
                        label.transform.SetPositionAndRotation(point,head.transform.rotation);
                        label.transform.localScale=Vector3.one*Mathf.Clamp(Vector3.Distance(point,head.transform.position)*.6f,.35f,2.4f);
                        label.gameObject.SetActive(true); used++;placed=true;
                    }
                }
                if (!placed){fallback.Add(captions[entry.Id]);mask|=1<<index;}
                index++;
            }
            for (int i=used;i<labels.Length;i++) if(labels[i]!=null)labels[i].gameObject.SetActive(false);
            if (fallback.Count>0)
            {
                panel ??= Create("Unpositioned detections - distance independent");
                if(mask!=fallbackMask)Text(panel,string.Join("\n\n",fallback));
                panel.transform.SetPositionAndRotation(head.transform.TransformPoint(new Vector3(.35f,-.18f,1.5f)),head.transform.rotation);
                panel.gameObject.SetActive(true);
            }
            else if(panel!=null)panel.gameObject.SetActive(false);
            fallbackMask=mask;
            WorldCount=used;FallbackCount=fallback.Count;VisibleCount=used+fallback.Count;
        }
        void Hide()
        {
            foreach(var label in labels)if(label!=null)label.gameObject.SetActive(false);
            if(panel!=null)panel.gameObject.SetActive(false);
            VisibleCount=WorldCount=FallbackCount=0;
        }
    }
}
