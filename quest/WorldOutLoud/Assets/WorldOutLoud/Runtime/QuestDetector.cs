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
        public string source = "quest_yolov9t";
        public string depth_association;
        public float depth_normal_confidence;
        [Newtonsoft.Json.JsonIgnore] public Vector3? SurfacePoint;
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
        public SurfaceObservation surface_ahead;
    }

    [Serializable]
    public class SurfaceObservation
    {
        public float? distance_m;
        public string distance_status;
        public string measured_at;
        public string camera_timestamp;
        public string source = "meta_environment_raycast";
        public int valid_samples;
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
        public Dictionary<string,long> DepthFailures { get; } = new Dictionary<string,long>();
        public long MotionRejected { get; private set; }
        public long ReprojectedDepths { get; private set; }
        public float MotionMetres { get; private set; }
        public float MotionDegrees { get; private set; }
        public float ProjectionErrorPixels { get; private set; }
        void Failure(string reason) { DepthFailures.TryGetValue(reason,out var count); DepthFailures[reason]=count+1; }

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
            // Freshness includes sensor-to-copy age, not only work performed after the blit.
            snapshotCaptured = Camera.CopiedAt-Math.Max(0,(DateTime.UtcNow-snapshotTimestamp.ToUniversalTime()).TotalSeconds);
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
            double inferenceStarted = Time.realtimeSinceStartupAsDouble;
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
            LastInferenceMs = (Time.realtimeSinceStartupAsDouble - inferenceStarted) * 1000;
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
                var observation=Measure(box,pose);
                DepthStatus=observation.distance_status;
                observations.Add(observation);
            }
            var surface = MeasureSurface();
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
                inference_ms = (publishedAt - inferenceStarted) * 1000,
                objects = observations.ToArray(),
                surface_ahead = surface
            };
            Observed?.Invoke(Latest);
            Status = "GPU result accepted";
        }

        static bool Finite(Vector3 point) => float.IsFinite(point.x)&&float.IsFinite(point.y)&&float.IsFinite(point.z);
        SurfaceObservation MeasureSurface()
        {
            var result = new SurfaceObservation { measured_at = DateTime.UtcNow.ToString("O"),
                distance_status = "depth_not_ready" };
            if (!EnvironmentRaycastManager.IsSupported)
            { result.distance_status = "depth_unsupported"; return result; }
            if (Depth == null || !Depth.isActiveAndEnabled) return result;
            var timestamp = Camera.Access.Timestamp.ToUniversalTime();
            var pose = Camera.Access.GetCameraPose();
            result.camera_timestamp = timestamp.ToString("O");
            if (Math.Abs((DateTime.UtcNow - timestamp).TotalSeconds) > .15)
            { result.distance_status = "stale_camera_pose"; return result; }
            var ranges = new List<float>(5);
            float? center = null;
            var points = new[] { Vector2.zero, Vector2.left, Vector2.right, Vector2.up, Vector2.down };
            for (int i = 0; i < points.Length; i++)
            {
                var raw = Camera.Access.ViewportPointToRay(Vector2.one * .5f + points[i] * .025f, pose);
                var ray = new Ray(raw.origin, raw.direction.normalized);
                if (!Cast(ray, out var hit, out var reason))
                {
                    if (i == 0) { result.distance_status = reason; return result; }
                    continue;
                }
                float range = Vector3.Distance(ray.origin, hit.point);
                if (i == 0) center = range;
                ranges.Add(range);
            }
            result.valid_samples = ranges.Count;
            if (center < .2f || center > 4f)
            { result.distance_status = "depth_outside_range"; return result; }
            result.distance_m = DetectionMath.SurfaceDistance(ranges, center);
            result.distance_status = result.distance_m.HasValue ? "approximate_current_depth" : "depth_discontinuous";
            return result;
        }

        bool Cast(Ray ray, out EnvironmentRaycastHit hit, out string reason)
        {
            DepthAttempts++;
            bool success=Depth.Raycast(ray,out hit,8);
            reason=hit.status switch {
                EnvironmentRaycastHitStatus.NotReady=>"depth_not_ready",
                EnvironmentRaycastHitStatus.NotSupported=>"depth_unsupported",
                EnvironmentRaycastHitStatus.HitPointOutsideOfCameraFrustum=>"depth_outside_frustum",
                EnvironmentRaycastHitStatus.HitPointOccluded or EnvironmentRaycastHitStatus.RayOccluded=>"depth_occluded",
                EnvironmentRaycastHitStatus.NoHit=>"depth_no_hit", _=>"invalid_or_unaligned" };
            if (success && hit.status==EnvironmentRaycastHitStatus.Hit)
            {
                if (!Finite(hit.point) || !Finite(hit.normal) || hit.normal.sqrMagnitude<.01f) reason="depth_low_confidence";
                else if (!DetectionMath.NormalTrusted(hit.normalConfidence)) reason="depth_low_confidence";
                else
                {
                    var delta=hit.point-ray.origin;
                    float along=Vector3.Dot(delta,ray.direction);
                    if (DetectionMath.RayAligned(along,(delta-ray.direction*along).magnitude,delta.magnitude)) return true;
                    reason="invalid_or_unaligned";
                }
            }
            Failure(reason);return false;
        }
        ObjectObservation Measure(Box box, Pose capturePose)
        {
            var result=new ObjectObservation { label=labels[box.ClassId].Trim(),confidence=box.Confidence,box=new[]{box.X1,box.Y1,box.X2,box.Y2},distance_status="depth_not_ready" };
            if (!EnvironmentRaycastManager.IsSupported) { result.distance_status="depth_unsupported";Failure(result.distance_status);return result; }
            if (Depth==null || !Depth.isActiveAndEnabled) { Failure(result.distance_status);return result; }
            var currentPose=Camera.Access.GetCameraPose();
            MotionMetres=Vector3.Distance(capturePose.position,currentPose.position);MotionDegrees=Quaternion.Angle(capturePose.rotation,currentPose.rotation);
            int policy=DetectionMath.MotionPolicy(MotionMetres,MotionDegrees,box.ClassId);
            if (policy==0) { MotionRejected++;result.distance_status="camera_moved_since_capture";Failure(result.distance_status);return result; }
            var ranges=new List<float>();float? center=null;Vector3? centerPoint=null;string centerFailure="depth_center_unavailable";float normalConfidence=0;
            for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++)
            {
                var uv=DetectionMath.Viewport(box,x*.15f,y*.15f);
                var raw=Camera.Access.ViewportPointToRay(new Vector2(uv.X,uv.Y),capturePose);
                var ray=new Ray(raw.origin,raw.direction.normalized);
                if (Cast(ray,out var hit,out var failure))
                {
                    float range=Vector3.Distance(ray.origin,hit.point);ranges.Add(range);
                    if(x==0 && y==0){center=range;centerPoint=hit.point;normalConfidence=hit.normalConfidence;}
                }
                else if(x==0 && y==0) centerFailure=failure;
            }
            if(!center.HasValue){result.distance_status=centerFailure;return result;}
            var sourceUv=DetectionMath.Viewport(box);
            var recoveredUv=Camera.Access.WorldToViewportPoint(centerPoint.Value,capturePose);
            ProjectionErrorPixels=Vector2.Distance(recoveredUv,new Vector2(sourceUv.X,sourceUv.Y))*Mathf.Max(Camera.Access.CurrentResolution.x,Camera.Access.CurrentResolution.y);
            if(!float.IsFinite(ProjectionErrorPixels) || ProjectionErrorPixels>2)
            {result.distance_status="invalid_or_unaligned";Failure(result.distance_status);return result;}
            if(center.Value<.2f || center.Value>4){result.distance_status="depth_outside_range";Failure(result.distance_status);return result;}
            var distance=DetectionMath.SurfaceDistance(ranges,center);
            if(!distance.HasValue){result.distance_status="depth_discontinuous";Failure(result.distance_status);return result;}
            if(policy==2)
            {
                // A cached PCA world ray compensates camera extrinsics. Require that the
                // measured surface is ALSO visible and consistent from the current camera.
                var uv=Camera.Access.WorldToViewportPoint(centerPoint.Value,currentPose);
                var local=Quaternion.Inverse(currentPose.rotation)*(centerPoint.Value-currentPose.position);
                if(!float.IsFinite(uv.x)||!float.IsFinite(uv.y)||uv.x<0||uv.x>1||uv.y<0||uv.y>1||local.z<=0)
                { result.distance_status="depth_outside_frustum";Failure(result.distance_status);return result; }
                var raw=Camera.Access.ViewportPointToRay(uv,currentPose);var checkRay=new Ray(raw.origin,raw.direction.normalized);
                if(!Cast(checkRay,out var check,out var failure)) {result.distance_status=failure;return result;}
                if(Vector3.Distance(check.point,centerPoint.Value)>Mathf.Max(.03f,center.Value*.02f))
                {result.distance_status="depth_reprojection_inconsistent";Failure(result.distance_status);return result;}
                ReprojectedDepths++;
            }
            result.distance_m=distance;result.SurfacePoint=centerPoint;
            result.depth_association=policy==2?"current_view_reprojection_verified":"capture_ray_current_depth";
            result.depth_normal_confidence=normalConfidence;result.distance_status="approximate_current_depth";
            return result;
        }

        public DetectionBatch FreshObservations => Camera != null && Camera.Ready && Camera.Generation == publishedGeneration && Latest != null && DetectionMath.Fresh(publishedAt, Time.realtimeSinceStartupAsDouble, .5) ? Latest : null;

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
