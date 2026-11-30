using System;
using System.Collections.Generic;
using System.Linq;

namespace WorldOutLoud
{
    public sealed class OverlayEntry
    {
        public int Id;
        public Box Box;
        public string Label;
        public float? Distance;
        public string DepthStatus;
    }
    // Rendering-independent association/freshness; never extends the detector's 0.5s lifetime.
    public sealed class OverlayState
    {
        public IReadOnlyList<OverlayEntry> Entries => entries;
        readonly List<OverlayEntry> entries = new List<OverlayEntry>();
        double updated = double.NegativeInfinity;
        int next;
        public bool Fresh(double now) => DetectionMath.Fresh(updated,now,.5);
        public void Clear() { entries.Clear(); updated=double.NegativeInfinity; }
        public void Set(IEnumerable<OverlayEntry> input, double now)
        {
            var old=entries.ToArray(); entries.Clear();
            foreach (var item in input.Where(x=>x.Box.Valid && !string.IsNullOrWhiteSpace(x.Label) && x.Box.Confidence>=DetectionMath.MinimumConfidence).OrderByDescending(x=>x.Box.Confidence))
            {
                if (entries.Any(x=>x.Label==item.Label && DetectionMath.IoU(x.Box,item.Box)>.5f)) continue;
                var match=old.Where(x=>x.Label==item.Label && !entries.Any(y=>y.Id==x.Id) && DetectionMath.IoU(x.Box,item.Box)>.3f).OrderByDescending(x=>DetectionMath.IoU(x.Box,item.Box)).FirstOrDefault();
                item.Id=match?.Id ?? ++next;
                if (item.DepthStatus!="approximate_current_depth" || !item.Distance.HasValue || !float.IsFinite(item.Distance.Value) || item.Distance<.2f || item.Distance>4) item.Distance=null;
                entries.Add(item);
                if (entries.Count==4) break;
            }
            updated=now;
        }
    }
}
