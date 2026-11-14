using System;
using System.Collections;
using System.IO;
using Meta.XR;
using UnityEngine;
using UnityEngine.Android;

namespace WorldOutLoud
{
    [Serializable]
    public class SessionConfig
    {
        public string server_url;
        public string language = "en";
        public bool enable_live_voice;
        public bool enable_fallback_voice;
        public bool allow_cloud_images;
    }

    public sealed class QuestSession : MonoBehaviour
    {
        public QuestCamera Camera;
        public QuestStreamer Streamer;
        public QuestConversation Conversation;
        public QuestAuth Auth;
        public SessionConfig Config { get; private set; }
        public string Status { get; set; } = "Loading configuration";
        public bool Active => Camera.Consented;

        TextMesh display;
        IEnumerator Start()
        {
            var path = Path.Combine(Application.persistentDataPath, "session.json");
            if (!File.Exists(path))
            {
                Status = "BLOCKED: provision private session.json";
                yield break;
            }

            Config = JsonUtility.FromJson<SessionConfig>(File.ReadAllText(path));
            if (!Uri.TryCreate(Config.server_url, UriKind.Absolute, out var uri) || uri.Scheme != "https" || (Config.language != "en" && Config.language != "fr"))
            {
                Status = "BLOCKED: HTTPS and EN/FR config required";
                yield break;
            }

            Status = "A: consent and start. B: stop. Thumbstick: EN/FR. Not mobility equipment.";
            while (enabled)
            {
                while (!OVRInput.GetDown(OVRInput.Button.One))
                    yield return null;
                yield return Auth.SignIn(this);
                if (!Auth.SignedIn)
                    continue;
                // No microphone starts before consent. Internet permission is manifest-only.
                Permission.RequestUserPermissions(new[] { "horizonos.permission.HEADSET_CAMERA", "com.oculus.permission.USE_SCENE", Permission.Microphone });
                double permissionDeadline = Time.realtimeSinceStartupAsDouble + 20;
                while (!Permission.HasUserAuthorizedPermission("horizonos.permission.HEADSET_CAMERA") && Time.realtimeSinceStartupAsDouble < permissionDeadline)
                    yield return null;
                if (!Permission.HasUserAuthorizedPermission("horizonos.permission.HEADSET_CAMERA"))
                {
                    Status = "Camera permission denied. A: retry consent.";
                    continue;
                }

                Camera.Access.enabled = true;
                Conversation.Detector.Depth.enabled = Permission.HasUserAuthorizedPermission("com.oculus.permission.USE_SCENE");
                Camera.Consented = true;
                Auth.StartRefresh(this);
                Streamer.Begin(this);
                Conversation.Begin(this);
                Status = "Starting real camera and streaming";
                while (Active)
                    yield return null;
                Status = "Stopped. A: consent and restart. B: stop.";
            }
        }

        void Update()
        {
            if (OVRInput.GetDown(OVRInput.Button.Two))
                StopSession();
            if (Config != null && OVRInput.GetDown(OVRInput.Button.PrimaryThumbstick))
            {
                Config.language = Config.language == "en" ? "fr" : "en";
                Conversation.RestartLanguage();
            }

            if (display == null && UnityEngine.Camera.main != null)
            {
                var panel = new GameObject("Session status");
                panel.transform.SetParent(UnityEngine.Camera.main.transform, false);
                panel.transform.localPosition = new Vector3(-.55f, .2f, 1.5f);
                display = panel.AddComponent<TextMesh>();
                display.font = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
                display.GetComponent<MeshRenderer>().sharedMaterial = display.font.material;
                display.characterSize = .012f;
                display.fontSize = 40;
                display.color = Color.white;
                display.anchor = TextAnchor.UpperLeft;
            }

            if (display != null)
                display.text = Status + "\n" + (Config?.language ?? "en");
        }

        public void StopSession()
        {
            Camera.Consented = false;
            Camera.Access.enabled = false;
            Conversation.Detector.Depth.enabled = false;
            Streamer.StopPublishing();
            Conversation.StopConversation();
            Auth.SignOut(this);
            Status = "Stopped";
        }

        void OnApplicationPause(bool paused)
        {
            if (paused)
                StopSession();
        }
    }
}
