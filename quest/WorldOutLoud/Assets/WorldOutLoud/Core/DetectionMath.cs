using System;
using System.Collections.Generic;
using System.Linq;

namespace WorldOutLoud
{
    // Normalized top-left coordinates, independent of Unity and inference backend.
    public struct Box
    {
        public float X1, Y1, X2, Y2, Confidence;
        public int ClassId;
        public bool Valid => float.IsFinite(X1) && float.IsFinite(Y1) && float.IsFinite(X2) && float.IsFinite(Y2) && float.IsFinite(Confidence) && X1 >= 0 && Y1 >= 0 && X2 <= 1 && Y2 <= 1 && X2 > X1 && Y2 > Y1 && Confidence >= 0 && Confidence <= 1 && ClassId >= 0;
    }

    public static class DetectionMath
    {
        public const float MinimumConfidence = .45f;
        public static Box Clip(Box box)
        {
            if (!float.IsFinite(box.X1) || !float.IsFinite(box.Y1) || !float.IsFinite(box.X2) || !float.IsFinite(box.Y2)) return box;
            box.X1 = Math.Clamp(box.X1, 0f, 1f); box.Y1 = Math.Clamp(box.Y1, 0f, 1f);
            box.X2 = Math.Clamp(box.X2, 0f, 1f); box.Y2 = Math.Clamp(box.Y2, 0f, 1f);
            return box;
        }
        public static float IoU(Box a, Box b)
        {
            float intersection = Math.Max(0, Math.Min(a.X2, b.X2) - Math.Max(a.X1, b.X1)) * Math.Max(0, Math.Min(a.Y2, b.Y2) - Math.Max(a.Y1, b.Y1));
            float union = (a.X2 - a.X1) * (a.Y2 - a.Y1) + (b.X2 - b.X1) * (b.Y2 - b.Y1) - intersection;
            return union > 0 ? intersection / union : 0;
        }

        public static List<Box> Suppress(IEnumerable<Box> boxes, float threshold = MinimumConfidence, int limit = 30)
        {
            var kept = new List<Box>();
            foreach (var box in boxes.Select(Clip).Where(b => b.Valid && b.Confidence >= threshold).OrderByDescending(b => b.Confidence))
            {
                if (kept.Any(k => k.ClassId == box.ClassId && IoU(k, box) > .5f))
                    continue;
                kept.Add(box);
                if (kept.Count == limit)
                    break;
            }

            return kept;
        }

        public static bool Fresh(double captured, double now, double maxAge = .35) => double.IsFinite(captured) && double.IsFinite(now) && now >= captured && now - captured <= maxAge;
        // Detection boxes are top-left; Meta's calibrated PCA viewport is bottom-left.
        public static (float X, float Y) Viewport(Box box, float dx = 0, float dy = 0)
        {
            if (!box.Valid || !float.IsFinite(dx) || !float.IsFinite(dy) || Math.Abs(dx)>.5f || Math.Abs(dy)>.5f) throw new ArgumentException("Invalid camera box/sample");
            return ((box.X1+box.X2)/2+dx*(box.X2-box.X1), 1-((box.Y1+box.Y2)/2+dy*(box.Y2-box.Y1)));
        }
        public static bool NormalTrusted(float confidence) => float.IsFinite(confidence) && confidence >= .5f && confidence <= 1;
        public static bool RayAligned(float along,float perpendicular,float range) => float.IsFinite(along)&&float.IsFinite(perpendicular)&&float.IsFinite(range)&&along>0&&perpendicular>=0&&perpendicular<Math.Max(.02f,range*.01f);
        // Reprojection is permitted only in a small envelope for mostly stationary furniture,
        // and still requires a second current-view hit on the same measured surface.
        public static int MotionPolicy(float metres, float degrees, int category)
        {
            if (!float.IsFinite(metres) || !float.IsFinite(degrees) || metres<0 || degrees<0) return 0;
            if (metres<.03f && degrees<2) return 1;
            bool furniture=category==56 || category==57 || category==59 || category==60 || category==61 || category==62;
            return furniture && metres<=.10f && degrees<=10 ? 2 : 0;
        }
        public static float? Distance(IEnumerable<float> samples)
        {
            var values = samples.Where(v => float.IsFinite(v) && v >= .15f && v <= 8f).OrderBy(v => v).ToArray();
            if (values.Length < 3 || values[values.Length - 1] - values[0] > .5f)
                return null;
            return values[values.Length / 2];
        }

        public static float? SurfaceDistance(IEnumerable<float> samples, float? center)
        {
            if (!center.HasValue || !float.IsFinite(center.Value) || center.Value < .2f || center.Value > 4f) return null;
            var valid = samples.Where(v => float.IsFinite(v) && v >= .2f && v <= 4f).ToArray();
            if (valid.Length < 5) return null;
            float tolerance = Math.Clamp(center.Value * .1f, .15f, .5f);
            var consensus = valid.Where(v => Math.Abs(v - center.Value) <= tolerance).OrderBy(v => v).ToArray();
            if (consensus.Length < Math.Max(5, (valid.Length + 1) / 2)) return null;
            return consensus[consensus.Length / 2];
        }
    }
}
