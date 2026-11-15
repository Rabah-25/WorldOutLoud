using System;
using System.Collections;
using System.Collections.Generic;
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

        public int Generation { get; private set; }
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
                int generation = ++Generation;
                yield return Auth.SignIn(this);
                if (generation != Generation || !Auth.SignedIn)
                    continue;
                // No microphone starts before consent. Internet permission is manifest-only.
                var permissions = new List<string> { "horizonos.permission.HEADSET_CAMERA", "com.oculus.permission.USE_SCENE" };
                if (Config.enable_live_voice || Config.enable_fallback_voice)
                    permissions.Add(Permission.Microphone);
                var pending = new HashSet<string>();
                foreach (var permission in permissions)
                    if (!Permission.HasUserAuthorizedPermission(permission)) pending.Add(permission);
                var callbacks = new PermissionCallbacks();
                callbacks.PermissionGranted += permission => pending.Remove(permission);
                callbacks.PermissionDenied += permission => pending.Remove(permission);
                Permission.RequestUserPermissions(permissions.ToArray(), callbacks);
                double permissionDeadline = Time.realtimeSinceStartupAsDouble + 20;
                while (pending.Count > 0 && generation == Generation && Time.realtimeSinceStartupAsDouble < permissionDeadline)
                    yield return null;
                if (generation != Generation) continue;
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
            Generation++;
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
