using System;
using System.IO;
using Meta.XR;
using Unity.InferenceEngine;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.XR.OpenXR;

namespace WorldOutLoud.Editor
{
    public static class BuildQuest
    {
        const string Official = "Assets/OfficialMeta/PassthroughCameraApiSamples/";
        const string Scene = "Assets/Scenes/WorldOutLoud.unity";

        [MenuItem("WorldOutLoud/Validate Local Model On CPU")]
        public static void ValidateLocalModel()
        {
            var asset = AssetDatabase.LoadAssetAtPath<ModelAsset>(Official + "MultiObjectDetection/SentisInference/Model/yolov9sentis.sentis");
            if (asset == null) throw new InvalidOperationException("Official converted model not imported");
            double start = EditorApplication.timeSinceStartup;
            using var worker = new Worker(ModelLoader.Load(asset), BackendType.CPU);
            using var input = new Tensor<float>(new TensorShape(1, 3, 640, 640), new float[3 * 640 * 640]);
            var scheduling = worker.ScheduleIterable(input);
            while (scheduling.MoveNext()) { }
            using var boxes = ((Tensor<float>)worker.PeekOutput(0)).ReadbackAndClone();
            using var classes = ((Tensor<int>)worker.PeekOutput(1)).ReadbackAndClone();
            using var scores = ((Tensor<float>)worker.PeekOutput(2)).ReadbackAndClone();
            if (boxes.shape.rank != 2 || boxes.shape[1] != 4 || classes.shape.rank != 1 || scores.shape.rank != 1 || boxes.shape[0] != scores.shape[0] || classes.shape[0] != scores.shape[0])
                throw new InvalidOperationException("Model output contract does not match the Quest detector");
            for (int i = 0; i < scores.shape[0]; i++)
                if (float.IsNaN(scores[i]) || float.IsInfinity(scores[i]) || scores[i] < 0 || scores[i] > 1 || classes[i] < 0 || classes[i] >= 80)
                    throw new InvalidOperationException("Invalid model confidence or class ID");
            Debug.Log($"WOL CPU model contract PASS; synthetic zero input; raw_candidates={scores.shape[0]}; elapsed_ms={(EditorApplication.timeSinceStartup - start) * 1000:F2}. Not a headset or accuracy test.");
        }

        [MenuItem("WorldOutLoud/Generate Quest Scene")]
        public static void Generate()
        {
            GenerateScene(Scene);
            EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(Scene, true) };
            AssetDatabase.SaveAssets();
        }

        static void GenerateScene(string destination)
        {
            var upstream = Official + "CameraViewer/CameraViewer.unity";
            if (!File.Exists(upstream))
                throw new InvalidOperationException("Run quest/bootstrap.ps1 first");
            EditorSceneManager.OpenScene(upstream);
            foreach (var script in UnityEngine.Object.FindObjectsByType<MonoBehaviour>(FindObjectsInactive.Include, FindObjectsSortMode.None))
            {
                if (script != null && (script.GetType().Name == "CameraViewerManager" || script.GetType().Name == "RequestPermissionsOnce" || script.GetType().Name == "ReturnToStartScene"))
                    UnityEngine.Object.DestroyImmediate(script);
            }

            foreach (var canvas in UnityEngine.Object.FindObjectsByType<Canvas>(FindObjectsInactive.Include, FindObjectsSortMode.None))
                canvas.gameObject.SetActive(false);
            foreach (var transform in UnityEngine.Object.FindObjectsByType<Transform>(FindObjectsInactive.Include, FindObjectsSortMode.None))
                if (transform != null && transform.name.StartsWith("[BuildingBlock] Hand Tracking ", StringComparison.Ordinal))
                    UnityEngine.Object.DestroyImmediate(transform.gameObject);
            var access = UnityEngine.Object.FindFirstObjectByType<PassthroughCameraAccess>(FindObjectsInactive.Include);
            if (access == null)
                throw new InvalidOperationException("Official camera source missing");
            access.gameObject.SetActive(true);
            access.enabled = false;
            access.CameraPosition = PassthroughCameraAccess.CameraPositionType.Left;
            access.RequestedResolution = new Vector2Int(1280, 960);
            access.MaxFramerate = 30;
            UnityEngine.Object.DestroyImmediate(access);
            var root = new GameObject("WorldOutLoud");
            var camera = root.AddComponent<QuestCamera>();
            var detector = root.AddComponent<QuestDetector>();
            detector.Camera = camera;
            detector.Depth = root.AddComponent<EnvironmentRaycastManager>();
            detector.Depth.enabled = false;
            var modelPath = Official + "MultiObjectDetection/SentisInference/Model/";
            detector.Model = AssetDatabase.LoadAssetAtPath<ModelAsset>(modelPath + "yolov9sentis.sentis");
            detector.Labels = AssetDatabase.LoadAssetAtPath<TextAsset>(modelPath + "SentisYoloClasses.txt");
            if (detector.Model == null || detector.Labels == null)
                throw new InvalidOperationException("Official converted model not imported");
            var stream = root.AddComponent<QuestStreamer>();
            stream.Camera = camera;
            var conversation = root.AddComponent<QuestConversation>();
            conversation.Detector = detector;
            conversation.Speaker = root.AddComponent<AudioSource>();
            conversation.Speaker.spatialBlend = 0;
            var session = root.AddComponent<QuestSession>();
            session.Camera = camera;
            session.Streamer = stream;
            session.Conversation = conversation;
            session.Auth = root.AddComponent<QuestAuth>();
            session.Diagnostics = root.AddComponent<QuestDiagnostics>();
            session.Diagnostics.Session = session;
            var overlay=root.AddComponent<QuestDetectionOverlay>();
            overlay.Detector=detector;overlay.Session=session;
            session.DetectionOverlay=overlay;
            ConfigurePlayer();
            Directory.CreateDirectory("Assets/Scenes");
            if (!EditorSceneManager.SaveScene(UnityEngine.SceneManagement.SceneManager.GetActiveScene(), destination))
                throw new InvalidOperationException("Unable to save the Quest build scene");
        }

        static void ConfigurePlayer()
        {
            PlayerSettings.companyName = "WorldOutLoud";
            PlayerSettings.productName = "WorldOutLoud";
            PlayerSettings.SetApplicationIdentifier(UnityEditor.Build.NamedBuildTarget.Android, "org.worldoutloud.quest");
            PlayerSettings.SetScriptingBackend(UnityEditor.Build.NamedBuildTarget.Android, ScriptingImplementation.IL2CPP);
            PlayerSettings.Android.targetArchitectures = AndroidArchitecture.ARM64;
            PlayerSettings.Android.minSdkVersion = AndroidSdkVersions.AndroidApiLevel32;
            PlayerSettings.Android.targetSdkVersion = AndroidSdkVersions.AndroidApiLevel35;
            PlayerSettings.Android.forceInternetPermission = true;
            PlayerSettings.Android.optimizedFramePacing = false;
            PlayerSettings.Android.applicationEntry = AndroidApplicationEntry.GameActivity;
            PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android, false);
            PlayerSettings.SetGraphicsAPIs(BuildTarget.Android, new[] { GraphicsDeviceType.OpenGLES3 });
            var openxr = OpenXRSettings.GetSettingsForBuildTargetGroup(BuildTargetGroup.Android);
            if (openxr == null) throw new InvalidOperationException("Android OpenXR settings missing");
            var subsampled = openxr.GetFeature<MetaXRSubsampledLayout>();
            // This optional rendering optimization requires Vulkan; the stream uses GLES3.
            if (subsampled != null)
            {
                subsampled.enabled = false;
                EditorUtility.SetDirty(subsampled);
            }
            var projectConfig = OVRProjectConfig.CachedProjectConfig;
            projectConfig.targetDeviceTypes = new System.Collections.Generic.List<OVRProjectConfig.DeviceType> { OVRProjectConfig.DeviceType.Quest3, OVRProjectConfig.DeviceType.Quest3S };
            projectConfig.insightPassthroughSupport = OVRProjectConfig.FeatureSupport.Required;
            projectConfig.isPassthroughCameraAccessEnabled = true;
            projectConfig.sceneSupport = OVRProjectConfig.FeatureSupport.Required;
            projectConfig.requiresSystemKeyboard = true;
            OVRProjectConfig.CommitProjectConfig(projectConfig);
            AssetDatabase.SaveAssets();
        }

        [Serializable]
        sealed class BuildEnvironment
        {
            public string editorVersion, activeTarget, scriptingBackend, playbackEngine;
            public bool batchMode, androidSupported, windowsSupported, customKeystore;
            public int androidArchitectures;
        }

        public static void DiagnoseEnvironment()
        {
            var report = new BuildEnvironment {
                editorVersion = Application.unityVersion,
                batchMode = Application.isBatchMode,
                activeTarget = EditorUserBuildSettings.activeBuildTarget.ToString(),
                androidSupported = BuildPipeline.IsBuildTargetSupported(BuildTargetGroup.Android, BuildTarget.Android),
                windowsSupported = BuildPipeline.IsBuildTargetSupported(BuildTargetGroup.Standalone, BuildTarget.StandaloneWindows64),
                scriptingBackend = PlayerSettings.GetScriptingBackend(UnityEditor.Build.NamedBuildTarget.Android).ToString(),
                androidArchitectures = (int)PlayerSettings.Android.targetArchitectures,
                customKeystore = PlayerSettings.Android.useCustomKeystore,
                playbackEngine = BuildPipeline.GetPlaybackEngineDirectory(BuildTarget.Android, BuildOptions.None)
            };
            var path = Environment.GetEnvironmentVariable("WORLDOUTLOUD_BUILD_DIAGNOSTICS");
            if (string.IsNullOrEmpty(path)) throw new InvalidOperationException("Diagnostic output path required");
            File.WriteAllText(path, JsonUtility.ToJson(report, true));
            Debug.Log("WOL build environment diagnostic written; no account or device settings changed");
        }

        [MenuItem("WorldOutLoud/Build Quest APK")]
        public static void ValidateOverlayContracts()
        {
            var root=new GameObject("Overlay contract fixture");root.SetActive(false);
            try
            {
                var detector=root.AddComponent<QuestDetector>();
                detector.Camera=root.AddComponent<QuestCamera>();
                var overlay=root.AddComponent<QuestDetectionOverlay>();overlay.Detector=detector;
                overlay.Bind();overlay.Bind();
                var field=typeof(QuestDetector).GetField("Observed",System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic);
                var callback=(Action<DetectionBatch>)field.GetValue(detector);
                if(callback==null || callback.GetInvocationList().Length!=1)throw new InvalidOperationException("Overlay event subscription duplicated/missing");
                callback(new DetectionBatch {objects=new[]{
                    new ObjectObservation{label="chair",confidence=.9f,box=new[]{.1f,.1f,.3f,.3f},distance_status="depth_not_ready"},
                    new ObjectObservation{label="chair",confidence=.8f,box=new[]{.1f,.1f,.3f,.3f},distance_status="depth_not_ready"},
                    new ObjectObservation{label="bottle",confidence=.8f,box=new[]{.6f,.1f,.8f,.3f},distance_status="depth_low_confidence"}}});
                if(overlay.TrackedCount!=2)throw new InvalidOperationException("Missing depth or duplicate boxes corrupted overlay entries");
                overlay.Unbind();
                if(field.GetValue(detector)!=null || overlay.TrackedCount!=0)throw new InvalidOperationException("Overlay event cleanup failed");
                Debug.Log("WOL overlay event lifecycle/missing-depth/multiple-object contract PASS; synthetic metadata, no hardware rendering claim");
            }
            finally { UnityEngine.Object.DestroyImmediate(root); }
        }

        public static void Build()
        {
            if (!string.IsNullOrEmpty(Environment.GetEnvironmentVariable("WORLDOUTLOUD_BUILD_DIAGNOSTICS"))) DiagnoseEnvironment();
            ValidateLocalModel();
            foreach (var url in new[] { null, "", "http://example.test", "https://user:password@example.test", "https://example.test?token=secret", "https://example.test#fragment" })
                if (new SessionConfig { server_url = url }.HasBackend) throw new InvalidOperationException("Unsafe backend URL accepted");
            if (!new SessionConfig { server_url = "https://example.test" }.HasBackend || new SessionConfig().allow_cloud_images)
                throw new InvalidOperationException("Session defaults invalid");
            Debug.Log("WOL local session defaults and HTTPS URL validation PASS");
            var audioObject = new GameObject("WOL simulated PCM contract");
            audioObject.SetActive(false);
            var conversation = audioObject.AddComponent<QuestConversation>();
            var flags = System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic;
            var pcm = new byte[960100]; pcm[1] = 64;
            typeof(QuestConversation).GetMethod("QueueAudio", flags).Invoke(conversation, new object[] { pcm });
            var queue = (System.Collections.Concurrent.ConcurrentQueue<float>)typeof(QuestConversation).GetField("playback", flags).GetValue(conversation);
            if (queue.Count != 144000) throw new InvalidOperationException("6 second PCM playback bound invalid");
            typeof(QuestConversation).GetField("outputRate", flags).SetValue(conversation, 48000);
            var samples = new float[12];
            var render=typeof(QuestConversation).GetMethod("OnAudioFilterRead", flags);
            render.Invoke(conversation, new object[] { samples, 2 });
            if (samples[0] != .5f || samples[3] != .5f || samples[4] != 0 || queue.Count != 143997) throw new InvalidOperationException("PCM16 incremental stereo mixer output invalid");
            typeof(QuestConversation).GetMethod("ClearPlayback", flags).Invoke(conversation, null);
            render.Invoke(conversation, new object[] { samples, 2 });
            if (samples[0] != 0 || !queue.IsEmpty) throw new InvalidOperationException("Interrupted playback retained old audio");
            typeof(QuestConversation).GetMethod("QueueAudio", flags).Invoke(conversation, new object[] { new byte[] { 0, 64 } });
            using var cancellation = new System.Threading.CancellationTokenSource();
            typeof(QuestConversation).GetField("cancellation", flags).SetValue(conversation, cancellation);
            var notes = (System.Collections.Concurrent.ConcurrentQueue<string>)typeof(QuestConversation).GetField("notifications", flags).GetValue(conversation);
            notes.Enqueue("previous fixture session");
            conversation.StopConversation();
            if (!queue.IsEmpty || !notes.IsEmpty || !cancellation.IsCancellationRequested)
                throw new InvalidOperationException("Stop did not cancel Live and clear playback");
            UnityEngine.Object.DestroyImmediate(audioObject);
            Debug.Log("WOL simulated PCM bounds, decode, drain and stop generation PASS (no microphone/speaker execution)");
            var ice = Newtonsoft.Json.JsonConvert.DeserializeObject<Unity.WebRTC.RTCConfiguration>("{\"iceServers\":[{\"urls\":[\"stun:stun.cloudflare.com:3478\"]}]}");
            if (ice.iceServers.Length != 1 || ice.iceServers[0].urls[0] != "stun:stun.cloudflare.com:3478")
                throw new InvalidOperationException("Authenticated ICE configuration contract invalid");
            var relay = Newtonsoft.Json.JsonConvert.DeserializeObject<Unity.WebRTC.RTCConfiguration>("{\"iceServers\":[{\"urls\":[\"turns:example.test:443?transport=tcp\"],\"username\":\"fixture\",\"credential\":\"fixture-password\"}]}");
            if (relay.iceServers[0].username != "fixture" || relay.iceServers[0].credential != "fixture-password")
                throw new InvalidOperationException("Authenticated TURN deserialization contract invalid");
            Debug.Log("WOL shared ICE configuration contract PASS");
            foreach (var example in new[] { "CameraViewer/CameraViewer.unity", "MultiObjectDetection/MultiObjectDetection.unity", "CameraToWorld/CameraToWorld.unity" })
            {
                var scene = EditorSceneManager.OpenScene(Official + example);
                foreach (var root in scene.GetRootGameObjects())
                    foreach (var child in root.GetComponentsInChildren<Transform>(true))
                        if (GameObjectUtility.GetMonoBehavioursWithMissingScriptCount(child.gameObject) != 0)
                            throw new InvalidOperationException("Missing script in official example: " + example + " / " + child.name);
                Debug.Log("WOL official scene scripts verified: " + example);
            }
            ValidateOverlayContracts();
            string buildScene = "Assets/Scenes/WorldOutLoudBuild-" + Guid.NewGuid().ToString("N") + ".unity";
            try { BuildPlayer(buildScene); }
            finally
            {
                if (File.Exists(buildScene))
                {
                    EditorSceneManager.OpenScene(Scene);
                    AssetDatabase.DeleteAsset(buildScene);
                }
            }
        }

        static void BuildPlayer(string buildScene)
        {
            GenerateScene(buildScene);
            var session = UnityEngine.Object.FindFirstObjectByType<QuestSession>();
            if (session == null || session.Auth == null || session.Camera == null || session.Streamer == null ||
                session.DetectionOverlay == null || session.Conversation?.Detector?.Depth == null)
                throw new InvalidOperationException("WorldOutLoud scene references are incomplete");
            if (UnityEngine.Object.FindObjectsByType<PassthroughCameraAccess>(FindObjectsInactive.Include,FindObjectsSortMode.None).Length != 0)
                throw new InvalidOperationException("Camera SDK components must be created only by app consent");
            Debug.Log("WOL consent-owned camera scene check PASS");
            EditorUserBuildSettings.buildAppBundle = false;
            var output = Environment.GetEnvironmentVariable("WORLDOUTLOUD_APK_OUTPUT");
            if (string.IsNullOrWhiteSpace(output))
                output = "Builds/Recovery/WorldOutLoud-" + DateTime.UtcNow.ToString("yyyyMMdd-HHmmss") + ".apk";
            output = Path.GetFullPath(output);
            if (File.Exists(output)) throw new InvalidOperationException("Refusing to replace an existing APK: " + output);
            Directory.CreateDirectory(Path.GetDirectoryName(output));
            Debug.Log("WOL APK output: " + output);
            bool hil = Environment.GetEnvironmentVariable("WORLDOUTLOUD_HIL_BUILD") == "true";
            if (!hil)
            {
                var production = QuestProduction.Load();
                string fixture = Newtonsoft.Json.JsonConvert.SerializeObject(new {
                    backend_url = "https://fixture.trycloudflare.com", backend_instance = "fixture-instance",
                    environment = "production", project_ref = QuestProduction.Project,
                    expires_at = DateTimeOffset.UtcNow.AddHours(1).ToString("O") });
                if (!production.ReadDiscovery(fixture, out var resolved) || resolved != "https://fixture.trycloudflare.com" ||
                    production.ReadDiscovery(fixture.Replace("production", "disposable"), out _) ||
                    production.ReadDiscovery(fixture.Replace("https://fixture", "http://fixture"), out _) ||
                    production.CheckBackend("{\"supabase_project_ref\":\"wrong\"}"))
                    throw new InvalidOperationException("Production identity boundary contract failed");
                Debug.Log("WOL production configuration and identity boundary PASS; account values omitted");
            }
            var report = BuildPipeline.BuildPlayer(new BuildPlayerOptions { scenes = new[] { buildScene }, locationPathName = output, target = BuildTarget.Android,
                options = hil ? BuildOptions.Development : BuildOptions.None, extraScriptingDefines = hil ? new[] { "WORLDOUTLOUD_HIL" } : new[] { "WORLDOUTLOUD_PRODUCTION" } });
            if (report.summary.result != BuildResult.Succeeded)
                throw new Exception("Quest build failed; inspect Unity log");
        }
    }
}
