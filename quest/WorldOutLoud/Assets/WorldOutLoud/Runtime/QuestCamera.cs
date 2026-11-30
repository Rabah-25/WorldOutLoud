using System;
using System.Collections;
using Meta.XR;
using UnityEngine;

namespace WorldOutLoud
{
    // End-of-frame copy avoids PCA's documented previous-frame Graphics.Blit trap.
    public sealed class QuestCamera : MonoBehaviour
    {
        public PassthroughCameraAccess Access;
        public RenderTexture Video { get; private set; }

        readonly CaptureLifecycle lifetime = new CaptureLifecycle();
        public bool Consented
        {
            get => lifetime.Active;
            set { if (value && !lifetime.Active) lifetime.Begin(); else if (!value && lifetime.Active) lifetime.Stop(); }
        }
        public int Generation => lifetime.Generation;
        public long Sequence => lifetime.Frames;
        public DateTime Timestamp { get; private set; }
        public Pose Pose { get; private set; }
        public double CopiedAt { get; private set; }
        public bool Ready => Consented && Access != null && Access.IsPlaying && Video != null;

        public void StartCapture()
        {
            StopCapture();
            var source = new GameObject("WorldOutLoud left camera");
            source.SetActive(false);
            Access = source.AddComponent<PassthroughCameraAccess>();
            Access.enabled = false;
            Access.CameraPosition = PassthroughCameraAccess.CameraPositionType.Left;
            Access.RequestedResolution = new Vector2Int(1280, 960);
            Access.MaxFramerate = 30;
            Consented = true;
            Access.enabled = true;
            source.SetActive(true);
        }

        public void StopCapture()
        {
            lifetime.Stop();
            Timestamp = default;
            CopiedAt = 0;
            if (Video != null)
            {
                var previous = RenderTexture.active;
                RenderTexture.active = Video;
                GL.Clear(true, true, Color.black);
                RenderTexture.active = previous;
            }
            if (Access == null) return;
            // A fresh SDK component prevents its automatic pause-resume Play racing app consent.
            Access.gameObject.SetActive(false);
            Destroy(Access.gameObject);
            Access = null;
        }

        public event Action FrameCopied;
        IEnumerator Start()
        {
            Video = new RenderTexture(640, 480, 0)
            {
                graphicsFormat = Unity.WebRTC.WebRTC.GetSupportedGraphicsFormat(SystemInfo.graphicsDeviceType)
            };
            Video.Create();
            while (enabled)
            {
                yield return new WaitForEndOfFrame();
                if (!Consented || Access == null || !Access.IsPlaying || !Access.IsUpdatedThisFrame)
                    continue;
                if (!OVRPlugin.GetNodePositionTracked(OVRPlugin.Node.Head) || !OVRPlugin.GetNodeOrientationTracked(OVRPlugin.Node.Head))
                    continue;
                var texture = Access.GetTexture();
                if (texture == null || Access.Timestamp == default)
                    continue;
                var age = (DateTime.UtcNow - Access.Timestamp.ToUniversalTime()).TotalSeconds;
                if (age < -.1 || age > .35)
                    continue;
                // Keep the source aspect ratio. Recreate stream resources only before publishing.
                if (Sequence == 0 && Video.width * texture.height != Video.height * texture.width)
                {
                    Video.Release();
                    Video.width = 640;
                    Video.height = Mathf.RoundToInt(640f * texture.height / texture.width);
                    Video.Create();
                }

                Timestamp = Access.Timestamp;
                Pose = Access.GetCameraPose();
                Graphics.Blit(texture, Video);
                CopiedAt = Time.realtimeSinceStartupAsDouble;
                lifetime.Copied();
                FrameCopied?.Invoke();
            }
        }

        void OnApplicationPause(bool paused)
        {
            if (paused)
                StopCapture();
        }

        void OnDestroy()
        {
            if (Video != null)
            {
                Video.Release();
                Destroy(Video);
            }
        }
    }
}
