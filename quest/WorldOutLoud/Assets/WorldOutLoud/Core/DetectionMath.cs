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
        public static float IoU(Box a, Box b)
        {
            float intersection = Math.Max(0, Math.Min(a.X2, b.X2) - Math.Max(a.X1, b.X1)) * Math.Max(0, Math.Min(a.Y2, b.Y2) - Math.Max(a.Y1, b.Y1));
            float union = (a.X2 - a.X1) * (a.Y2 - a.Y1) + (b.X2 - b.X1) * (b.Y2 - b.Y1) - intersection;
            return union > 0 ? intersection / union : 0;
        }

        public static List<Box> Suppress(IEnumerable<Box> boxes, float threshold = MinimumConfidence, int limit = 30)
        {
            var kept = new List<Box>();
            foreach (var box in boxes.Where(b => b.Valid && b.Confidence >= threshold).OrderByDescending(b => b.Confidence))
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
        public static float? Distance(IEnumerable<float> samples)
        {
            var values = samples.Where(v => float.IsFinite(v) && v >= .15f && v <= 8f).OrderBy(v => v).ToArray();
            if (values.Length < 3 || values[values.Length - 1] - values[0] > .5f)
                return null;
            return values[values.Length / 2];
        }
    }
}
