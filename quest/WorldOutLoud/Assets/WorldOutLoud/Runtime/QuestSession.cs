using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using Meta.XR;
using UnityEngine;
using UnityEngine.Android;
using UnityEngine.Networking;
using Newtonsoft.Json;

namespace WorldOutLoud
{
    [Serializable]
    public class SessionConfig
    {
        public string server_url;
        public string language = "en";
        public bool enable_live_voice;
        public bool allow_cloud_images;
        public bool enable_proactive_alerts;
        public bool HasBackend => Uri.TryCreate(server_url, UriKind.Absolute, out var uri) && uri.Scheme == "https" && uri.UserInfo.Length == 0 && uri.Query.Length == 0 && uri.Fragment.Length == 0;
    }

    public sealed class QuestSession : MonoBehaviour
    {
        public QuestCamera Camera;
        public QuestStreamer Streamer;
        public QuestConversation Conversation;
        public QuestAuth Auth;
        public QuestDiagnostics Diagnostics;
        public QuestDetectionOverlay DetectionOverlay;
        bool detailedDiagnostics;
        public SessionConfig Config { get; private set; }
        public string Status { get; set; } = "Loading configuration";
        public bool Active => Camera.Consented;
        public bool HasBackend => Config?.HasBackend == true;
        public bool NetworkEnabled { get; private set; }
        public bool UseBackend => NetworkEnabled && HasBackend;
        public string BackendStatus { get; private set; } = "Unconfigured";

        public int Generation { get; private set; }
        internal QuestProduction Production { get; private set; }
        internal bool ProductionResolved { get; private set; }
        bool automaticStart;
        readonly SessionIntent intent = new SessionIntent();
#if WORLDOUTLOUD_PRODUCTION
        const bool ProductionBuild = true;
#else
        const bool ProductionBuild = false;
#endif
#if WORLDOUTLOUD_HIL
        internal bool HilStart;
        internal string HilRunName { get; private set; } = "HIL";
        internal void HilConfigure(string url, bool imagesConsented, string runName, string language)
        { Config.server_url = url; Config.allow_cloud_images = imagesConsented; Config.language = language == "fr" ? "fr" : "en"; HilRunName = runName; NetworkEnabled = true; }
#endif
        TextMesh display;
        bool starting;
        bool configuring;
        bool French => Config?.language == "fr";
        OVRInput.Button StartButton => (Production == null ? NetworkEnabled : Auth.NeedsEnrollment)
            ? OVRInput.Button.Three : OVRInput.Button.One;
        IEnumerator Start()
        {
            var path = Path.Combine(Application.persistentDataPath, "session.json");
            Config = new SessionConfig();
            if (File.Exists(path))
                try { Config = JsonUtility.FromJson<SessionConfig>(File.ReadAllText(path)) ?? new SessionConfig(); }
                catch (Exception) { Debug.LogWarning("WOL invalid private configuration; local diagnostics available"); }
            if (Config.language != "en" && Config.language != "fr") Config.language = "en";
#if WORLDOUTLOUD_PRODUCTION
            try { Production = QuestProduction.Load(); }
            catch (Exception) { Status = "Production configuration invalid; startup blocked."; yield break; }
            NetworkEnabled = true;
            Config.server_url = null; // Never trust a surviving test endpoint in app-private session.json.
            Config.enable_live_voice = true;
            automaticStart = true;
            intent.Request();
#endif
            Status = Production != null ? "Connecting to production" : "A: camera. B: stop. X: online sign-in. Y: HTTPS. Left stick: EN/FR. Right stick: online/local.";
            if (HasBackend) StartCoroutine(ProbeBackend());
            StartCoroutine(ReportCapture());
            while (enabled)
            {
                while (
#if WORLDOUTLOUD_HIL
                    !HilStart &&
#endif
                    (!automaticStart && !OVRInput.GetDown(StartButton) || configuring))
                    yield return null;
                automaticStart = false;
                intent.Request();
                if (Production != null)
                {
                    int resolvingGeneration = Generation;
                    starting = true;
                    yield return ResolveProduction();
                    starting = false;
                    if (resolvingGeneration != Generation) continue;
                    if (!HasBackend) { yield return new WaitForSecondsRealtime(5); automaticStart = true; continue; }
                }
                if (NetworkEnabled && !HasBackend) { Status = "Configure HTTPS first (Y)."; yield return null; continue; }
                int generation = ++Generation;
                starting = true;
#if WORLDOUTLOUD_HIL
                bool automated = HilStart; HilStart = false;
                if (UseBackend && !automated) yield return Auth.SignIn(this);
#else
                if (UseBackend) { if (Production != null) yield return Auth.SignInProduction(this); else yield return Auth.SignIn(this); }
#endif
                starting = false;
                if (generation != Generation) continue;
                if (UseBackend && !Auth.SignedIn)
                {
                    if (Production != null && !Auth.NeedsEnrollment) { yield return new WaitForSecondsRealtime(5); automaticStart = true; }
                    else if (Production != null) Status += French ? " X : se connecter." : " X: sign in.";
                    continue;
                }
                if (Production != null)
                {
                    Status = "Loading production memory";
                    using var memory = UnityWebRequest.Get(Config.server_url + "/api/observations?limit=1");
                    memory.timeout = 15; memory.SetRequestHeader("Authorization", "Bearer " + Auth.AccessToken);
                    yield return memory.SendWebRequest();
                    if (generation != Generation) continue;
                    if (memory.result != UnityWebRequest.Result.Success)
                    { Status = "Production memory unavailable: HTTP " + memory.responseCode; Auth.SignOut(this); yield return new WaitForSecondsRealtime(5); automaticStart = true; continue; }
                }
                if (!PassthroughCameraAccess.IsSupported)
                {
                    Status = French ? "Camera non prise en charge; aucun changement systeme." : "Camera API unsupported; no system changes.";
                    intent.Stop();
                    continue;
                }
                // No microphone starts before consent. Internet permission is manifest-only.
                var permissions = new List<string> { "horizonos.permission.HEADSET_CAMERA", "com.oculus.permission.USE_SCENE" };
                if (UseBackend && Config.enable_live_voice)
                    permissions.Add(Permission.Microphone);
                var pending = new HashSet<string>();
                foreach (var permission in permissions)
                    if (!Permission.HasUserAuthorizedPermission(permission)) pending.Add(permission);
                var callbacks = new PermissionCallbacks();
                callbacks.PermissionGranted += permission => pending.Remove(permission);
                callbacks.PermissionDenied += permission => pending.Remove(permission);
                if (pending.Count > 0)
                    Permission.RequestUserPermissions(new List<string>(pending).ToArray(), callbacks);
                Debug.Log($"WOL permissions requested: {pending.Count}; camera already granted: {Permission.HasUserAuthorizedPermission("horizonos.permission.HEADSET_CAMERA")}");
                double permissionDeadline = Time.realtimeSinceStartupAsDouble + 20;
                while (pending.Count > 0 && generation == Generation && Time.realtimeSinceStartupAsDouble < permissionDeadline)
                    yield return null;
                if (generation != Generation) continue;
                if (!Permission.HasUserAuthorizedPermission("horizonos.permission.HEADSET_CAMERA"))
                {
                    Status = "Camera permission denied. A: retry consent.";
                    intent.Stop();
                    continue;
                }

                Status = "Initializing camera";
                Camera.StartCapture();
                Conversation.Detector.Depth.enabled = Permission.HasUserAuthorizedPermission("com.oculus.permission.USE_SCENE");
                Camera.Consented = true;
                if (UseBackend)
                {
                    Auth.StartRefresh(this);
                    Streamer.Begin(this);
                    Conversation.Begin(this);
                    Status = French ? "Camera et connexion en cours" : "Starting camera and connection";
                }
                else Status = French ? "Diagnostic local; aucune connexion serveur." : "Local diagnostics; no backend connection.";
                while (Active)
                    yield return null;
                Status = "Stopped. A: consent and restart. B: stop.";
            }
        }

        void Update()
        {
            if(ProductionBuild && !Auth.Editing && OVRInput.GetDown(OVRInput.Button.Four)) detailedDiagnostics=!detailedDiagnostics;
            if (Active && !Auth.Editing && OVRInput.GetDown(OVRInput.Button.PrimaryHandTrigger))
            {
                Config.enable_proactive_alerts = !Config.enable_proactive_alerts;
                Status = Config.enable_proactive_alerts ? "Experimental camera-view alerts ON (left grip toggles)" : "Camera-view alerts OFF";
            }
            if (!Auth.Editing && !starting && !configuring && OVRInput.GetDown(OVRInput.Button.SecondaryHandTrigger))
            {
                Config.allow_cloud_images = !Config.allow_cloud_images;
                File.WriteAllText(Path.Combine(Application.persistentDataPath, "session.json"), JsonUtility.ToJson(Config));
                if (Active && UseBackend) Conversation.RestartLanguage();
                Status = Config.allow_cloud_images ? "Selected redacted images may be sent to Gemini." : "Cloud image sharing OFF; voice remains available.";
            }
            if (!Auth.Editing && OVRInput.GetDown(OVRInput.Button.Two))
                StopSession();
            if (!starting && Config != null && OVRInput.GetDown(OVRInput.Button.PrimaryThumbstick))
            {
                Config.language = Config.language == "en" ? "fr" : "en";
                if (Auth.SignedIn) Conversation.RestartLanguage();
            }
            if (!ProductionBuild && Config != null && !Active && !starting && !configuring && OVRInput.GetDown(OVRInput.Button.Four))
                StartCoroutine(ConfigureBackend());
            if (!ProductionBuild && !Active && !starting && !configuring && OVRInput.GetDown(OVRInput.Button.SecondaryThumbstick))
            {
                NetworkEnabled = !NetworkEnabled;
                Status = NetworkEnabled ? "Online selected. X: sign in and start camera." : "Local selected. A: camera without backend.";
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
                display.richText = false;
                display.color = Color.white;
                display.anchor = TextAnchor.UpperLeft;
            }

            if (display != null)
            {
                var depth = Conversation?.Detector?.FreshObservations?.surface_ahead;
                string surface = depth?.distance_m is float metres
                    ? (French ? "Surface devant : " : "Surface ahead: ") + $"~{metres:F1} m\n"
                    : "";
                display.text = (Auth.Editing ? Auth.InputPreview + "\n" : "") + Status + "\n" + (Config?.language ?? "en") + (ProductionBuild ? " | production" : UseBackend ? " | online" : " | local") + "\nCloud images: " + (Config?.allow_cloud_images == true ? "ON" : "OFF (right grip to enable)") + "\n" + surface + (ProductionBuild && !detailedDiagnostics ? "YOLO overlay: " + (DetectionOverlay?.VisibleCount ?? 0) + " | Y: diagnostics" : BackendStatus + "\n" + Diagnostics?.Summary);
            }
        }

        IEnumerator ReportCapture()
        {
            long previousFrames = 0;
            double previousTime = Time.realtimeSinceStartupAsDouble;
            while (enabled)
            {
                yield return new WaitForSecondsRealtime(2);
                double now = Time.realtimeSinceStartupAsDouble;
                long count = Camera.Sequence;
                float fps = (float)(Math.Max(0, count - previousFrames) / Math.Max(.01, now - previousTime));
                previousFrames = count; previousTime = now;
                if (!Active || !UseBackend || !Auth.SignedIn) continue;
                var body = new { frame_count = count, capture_fps = fps, camera_ready = Camera.Ready,
                    latest_capture_utc = count > 0 ? Camera.Timestamp.ToUniversalTime().ToString("O") : null,
                    completed_inferences = Conversation.Detector.Inferences };
                using var request = new UnityWebRequest(Config.server_url + "/api/quest/telemetry", "POST");
                request.uploadHandler = new UploadHandlerRaw(System.Text.Encoding.UTF8.GetBytes(JsonConvert.SerializeObject(body)));
                request.downloadHandler = new DownloadHandlerBuffer(); request.timeout = 3;
                request.SetRequestHeader("Content-Type", "application/json");
                request.SetRequestHeader("Authorization", "Bearer " + Auth.AccessToken);
                yield return request.SendWebRequest();
            }
        }

        IEnumerator ProbeBackend()
        {
            using var request = UnityWebRequest.Get(Config.server_url + "/api/config");
            request.timeout = 15;
            yield return request.SendWebRequest();
            BackendStatus = $"HTTPS /api/config: {request.result}, HTTP {request.responseCode}, {request.error}";
            Debug.Log("WOL " + BackendStatus);
        }

        internal IEnumerator ResolveProduction()
        {
            ProductionResolved = false;
            if (!Active) Config.server_url = null;
            Status = "Connecting to production discovery";
            int generation = Generation;
            using var discovery = UnityWebRequest.Get(QuestProduction.Discovery);
            discovery.timeout = 15;
            yield return discovery.SendWebRequest();
            if (generation != Generation) yield break;
            if (discovery.result != UnityWebRequest.Result.Success || !Production.ReadDiscovery(discovery.downloadHandler.text, out var endpoint))
            { Status = "Production backend unavailable; reconnecting"; yield break; }
            using var config = UnityWebRequest.Get(endpoint + "/api/config");
            config.timeout = 15;
            yield return config.SendWebRequest();
            if (generation != Generation) yield break;
            if (config.result != UnityWebRequest.Result.Success || !Production.CheckBackend(config.downloadHandler.text))
            { Status = "Production backend identity rejected; reconnecting"; yield break; }
            Config.server_url = endpoint; ProductionResolved = true; BackendStatus = "Production HTTPS identity verified";
        }

        IEnumerator ConfigureBackend()
        {
            configuring = true;
            int generation = Generation;
            var keyboard = TouchScreenKeyboard.Open(Config.server_url ?? "https://", TouchScreenKeyboardType.URL, false, false, false, false, "Trusted HTTPS backend");
            if (keyboard != null)
            {
                while (keyboard.status == TouchScreenKeyboard.Status.Visible && generation == Generation) yield return null;
                if (generation == Generation && keyboard.status == TouchScreenKeyboard.Status.Done)
                {
                    var value = keyboard.text.Trim().TrimEnd('/');
                    if (new SessionConfig { server_url = value }.HasBackend)
                    {
                        using var request = UnityWebRequest.Get(value + "/api/config");
                        request.timeout = 15;
                        yield return request.SendWebRequest();
                        BackendStatus = $"HTTPS /api/config: {request.result}, HTTP {request.responseCode}, {request.error}";
                        Debug.Log("WOL " + BackendStatus);
                        if (generation == Generation && request.result == UnityWebRequest.Result.Success && request.downloadHandler.text.Contains("Supabase"))
                        {
                            Config.server_url = value;
                            Config.enable_live_voice = true;
                            File.WriteAllText(Path.Combine(Application.persistentDataPath, "session.json"), JsonUtility.ToJson(Config));
                            Status = French ? "HTTPS verifie. X: connexion et consentement." : "HTTPS verified. X: sign in and consent.";
                        }
                        else Status = French ? "HTTPS indisponible; diagnostic local." : "HTTPS unavailable; local diagnostics.";
                    }
                    else Status = "HTTPS required / HTTPS requis";
                }
                keyboard.active = false;
            }
            configuring = false;
        }

        public void StopSession()
        { StopSessionCore(false); }

        void StopSessionCore(bool preserveIntent)
        {
            if(!preserveIntent)intent.Stop();
            automaticStart = false;
            Generation++;
            Camera.StopCapture();
            Conversation.Detector.Depth.enabled = false;
            Streamer.StopPublishing();
            Conversation.StopConversation();
            Diagnostics?.StopAudio();
            Auth.SignOut(this);
            Status = "Stopped";
        }

        void OnApplicationPause(bool paused)
        {
            if (paused && !(starting && Auth.Editing && !Active))
            {
                intent.Pause(Production != null);
                StopSessionCore(true);
            }
            else if (!paused && intent.TakeResume()) automaticStart = true;
        }
    }
}
