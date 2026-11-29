using System;
using System.Collections;
using System.Collections.Generic;
using Meta.XR;
using Unity.InferenceEngine;
using UnityEngine;

namespace WorldOutLoud
{
    [Serializable]
    public class ObjectObservation
    {
        public string label;
        public float confidence;
        public float[] box;
        public float? distance_m;
        public string distance_status;
    }

    [Serializable]
    public class DetectionBatch
    {
        public long sequence;
        public string camera_timestamp;
        public double age_ms;
        public double inference_ms;
        public string eye = "left";
        public ObjectObservation[] objects;
    }

    public sealed class QuestDetector : MonoBehaviour
    {
        public QuestCamera Camera;
        public EnvironmentRaycastManager Depth;
        public ModelAsset Model;
        public TextAsset Labels;
        public float Interval = .5f;
        public event Action<DetectionBatch> Observed;
        public DetectionBatch Latest { get; private set; }
        public string Status { get; private set; } = "Not initialized";
        public long Inferences { get; private set; }
        public double LastInferenceMs { get; private set; }
        public float MaxConfidence { get; private set; }
        public double DepthQueryMs { get; private set; }
        public int DepthAttempts { get; private set; }
        public string DepthStatus { get; private set; } = "Not sampled";

        Worker worker;
        RenderTexture snapshot;
        double publishedAt;
        int publishedGeneration;
        string[] labels;
        bool snapshotRequested, snapshotReady;
        int snapshotGeneration;
        long snapshotSequence;
        DateTime snapshotTimestamp;
        Pose snapshotPose;
        double snapshotCaptured;

        void FreezeFrame()
        {
            if (!enabled || !snapshotRequested || snapshot == null || !Camera.Ready) return;
            var texture = Camera.Access.GetTexture();
            if (texture == null) return;
            // Called from the camera's end-of-frame event, alongside the stream copy.
            // One resize from the original camera pixels preserves more model detail.
            Graphics.Blit(texture, snapshot);
            snapshotGeneration = Camera.Generation; snapshotSequence = Camera.Sequence;
            snapshotTimestamp = Camera.Timestamp; snapshotPose = Camera.Pose;
            snapshotCaptured = Camera.CopiedAt;
            snapshotReady = true; snapshotRequested = false;
        }
        IEnumerator Start()
        {
            if (Model == null || Labels == null)
            {
                Status = "Model missing";
                Debug.LogError("WOL detector model missing");
                yield break;
            }

            labels = Labels.text.Trim().Split('\n');
            // Official converted sample outputs: Nx4 corners, N class IDs, N scores.
            Status = "Initializing GPUCompute";
            try { worker = new Worker(ModelLoader.Load(Model), BackendType.GPUCompute); }
            catch (Exception error) { Status = "GPU initialization failed"; Debug.LogException(error); }
            if (worker == null) yield break;
            Status = "GPUCompute ready";
            snapshot = new RenderTexture(640, 640, 0, RenderTextureFormat.ARGB32);
            snapshot.Create();
            Camera.FrameCopied += FreezeFrame;
            while (enabled)
            {
                double cycle = Time.realtimeSinceStartupAsDouble;
                if (Camera.Ready && Camera.Sequence > 0)
                {
                    snapshotReady = false; snapshotRequested = true;
                    while (Camera.Ready && !snapshotReady) yield return null;
                    snapshotRequested = false;
                    if (snapshotReady) yield return Detect();
                }
                // Interval is the whole cycle, rather than an extra delay after inference.
                yield return new WaitForSecondsRealtime((float)Math.Max(.02, Interval - (Time.realtimeSinceStartupAsDouble - cycle)));
            }
        }

        IEnumerator Detect()
        {
            int generation = snapshotGeneration;
            long sequence = snapshotSequence;
            var stamp = snapshotTimestamp;
            var pose = snapshotPose;
            double captured = snapshotCaptured;
            Status = "GPU inference/readback";
            // Frozen texture is independent of the continuously updated video texture.
            using var input = new Tensor<float>(new TensorShape(1, 3, 640, 640));
            TextureConverter.ToTensor(snapshot, input, new TextureTransform().SetDimensions(640, 640, 3));
            // Spread GPU dispatches across render frames instead of submitting the whole graph at once.
            var schedule = worker.ScheduleIterable(input);
            int layers = 0;
            var dispatch = System.Diagnostics.Stopwatch.StartNew();
            while (schedule.MoveNext())
            {
                // A time budget avoids adding dozens of render-frame waits to a small graph.
                if (++layers >= 128 || dispatch.Elapsed.TotalMilliseconds >= 2)
                { layers = 0; yield return null; dispatch.Restart(); }
            }
            var boxesWait = ((Tensor<float>)worker.PeekOutput(0)).ReadbackAndCloneAsync().GetAwaiter();
            var classesWait = ((Tensor<int>)worker.PeekOutput(1)).ReadbackAndCloneAsync().GetAwaiter();
            var scoresWait = ((Tensor<float>)worker.PeekOutput(2)).ReadbackAndCloneAsync().GetAwaiter();
            while (!boxesWait.IsCompleted || !classesWait.IsCompleted || !scoresWait.IsCompleted)
                yield return null;
            using var boxes = boxesWait.GetResult();
            using var classes = classesWait.GetResult();
            using var scores = scoresWait.GetResult();
            Inferences++;
            LastInferenceMs = (Time.realtimeSinceStartupAsDouble - captured) * 1000;
            if (!Camera.Ready || Camera.Generation != generation || !DetectionMath.Fresh(captured, Time.realtimeSinceStartupAsDouble))
            {
                Latest = null;
                Status = "Stale result discarded";
                yield break;
            }

            var candidates = new List<Box>();
            MaxConfidence = 0;
            for (int i = 0; i < scores.shape[0]; i++)
            {
                if (!float.IsFinite(scores[i])) continue;
                MaxConfidence = Mathf.Max(MaxConfidence, scores[i]);
                if (scores[i] < DetectionMath.MinimumConfidence) continue;
                candidates.Add(new Box { X1 = boxes[i, 0] / 640, Y1 = boxes[i, 1] / 640, X2 = boxes[i, 2] / 640, Y2 = boxes[i, 3] / 640, ClassId = classes[i], Confidence = scores[i] });
            }
            var observations = new List<ObjectObservation>();
            var depthClock = System.Diagnostics.Stopwatch.StartNew();
            DepthAttempts = 0;
            DepthStatus = candidates.Count == 0 ? "no_detected_target" : "depth_not_ready";
            foreach (var box in DetectionMath.Suppress(candidates))
            {
                if (box.ClassId >= labels.Length)
                    continue;
                // Depth is current, not a historical depth map. Reject camera motion before raycasting.
                var currentPose = Camera.Access.GetCameraPose();
                bool aligned = Vector3.Distance(pose.position, currentPose.position) < .03f && Quaternion.Angle(pose.rotation, currentPose.rotation) < 2f;
                var ranges = new List<float>();
                float? centerRange = null;
                bool depthEnabled = EnvironmentRaycastManager.IsSupported && Depth != null && Depth.isActiveAndEnabled;
                string depthStatus = !aligned ? "camera_moved_since_capture" : !EnvironmentRaycastManager.IsSupported ? "depth_unsupported" : "depth_not_ready";
                if (aligned && depthEnabled)
                {
                    foreach (float dx in new[]
                    {
                        -.15f,
                        0f,
                        .15f
                    }

                    )
                        foreach (float dy in new[]
                        {
                            -.15f,
                            0f,
                            .15f
                        }

                        )
                        {
                            var uv = new Vector2((box.X1 + box.X2) / 2 + dx * (box.X2 - box.X1), 1 - ((box.Y1 + box.Y2) / 2 + dy * (box.Y2 - box.Y1)));
                            var ray = Camera.Access.ViewportPointToRay(uv, pose);
                            DepthAttempts++;
                            if (Depth.Raycast(ray, out var hit, 8f))
                            {
                                float range = Vector3.Distance(ray.origin, hit.point);
                                ranges.Add(range);
                                if (dx == 0 && dy == 0) centerRange = range;
                            }
                        }
                }

                var distance = DetectionMath.SurfaceDistance(ranges, centerRange);
                if (aligned && depthEnabled && ranges.Count > 0)
                    depthStatus = !centerRange.HasValue ? "depth_center_unavailable" : centerRange.Value < .2f || centerRange.Value > 4f ? "depth_outside_range" : distance.HasValue ? "approximate_current_depth" : "depth_discontinuous";
                DepthStatus = depthStatus;
                observations.Add(new ObjectObservation { label = labels[box.ClassId].Trim(), confidence = box.Confidence, box = new[] { box.X1, box.Y1, box.X2, box.Y2 }, distance_m = distance, distance_status = depthStatus });
            }
            DepthQueryMs = depthClock.Elapsed.TotalMilliseconds;
            if (!Camera.Ready || Camera.Generation != generation || !DetectionMath.Fresh(captured, Time.realtimeSinceStartupAsDouble))
            { Latest = null; Status = "Stale result discarded after depth"; yield break; }

            publishedGeneration = generation;
            publishedAt = Time.realtimeSinceStartupAsDouble;
            Latest = new DetectionBatch
            {
                sequence = sequence,
                camera_timestamp = stamp.ToUniversalTime().ToString("O"),
                age_ms = (publishedAt - captured) * 1000,
                inference_ms = (publishedAt - captured) * 1000,
                objects = observations.ToArray()
            };
            Observed?.Invoke(Latest);
            Status = "GPU result accepted";
        }

        public DetectionBatch FreshObservations => Camera.Ready && Camera.Generation == publishedGeneration && Latest != null && DetectionMath.Fresh(publishedAt, Time.realtimeSinceStartupAsDouble, .5) ? Latest : null;

        void OnDisable()
        {
            Latest = null;
        }

        void OnDestroy()
        {
            if (Camera != null) Camera.FrameCopied -= FreezeFrame;
            worker?.Dispose();
            if (snapshot != null)
            {
                snapshot.Release();
                Destroy(snapshot);
            }
        }
    }
}
