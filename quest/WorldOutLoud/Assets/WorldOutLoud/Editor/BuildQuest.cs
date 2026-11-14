using System;
using System.IO;
using Meta.XR;
using Unity.InferenceEngine;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

namespace WorldOutLoud.Editor
{
    public static class BuildQuest
    {
        const string Official = "Assets/OfficialMeta/PassthroughCameraApiSamples/";
        const string Scene = "Assets/Scenes/WorldOutLoud.unity";
        [MenuItem("WorldOutLoud/Generate Quest Scene")]
        public static void Generate()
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
            var access = UnityEngine.Object.FindFirstObjectByType<PassthroughCameraAccess>(FindObjectsInactive.Include);
            if (access == null)
                throw new InvalidOperationException("Official camera source missing");
            access.gameObject.SetActive(true);
            access.enabled = false;
            access.CameraPosition = PassthroughCameraAccess.CameraPositionType.Left;
            access.RequestedResolution = new Vector2Int(1280, 960);
            access.MaxFramerate = 30;
            var root = new GameObject("WorldOutLoud");
            var camera = root.AddComponent<QuestCamera>();
            camera.Access = access;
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
            PlayerSettings.companyName = "WorldOutLoud";
            PlayerSettings.productName = "WorldOutLoud";
            PlayerSettings.SetApplicationIdentifier(UnityEditor.Build.NamedBuildTarget.Android, "org.worldoutloud.quest");
            PlayerSettings.SetScriptingBackend(UnityEditor.Build.NamedBuildTarget.Android, ScriptingImplementation.IL2CPP);
            PlayerSettings.Android.targetArchitectures = AndroidArchitecture.ARM64;
            PlayerSettings.Android.minSdkVersion = AndroidSdkVersions.AndroidApiLevel32;
            PlayerSettings.Android.forceInternetPermission = true;
            PlayerSettings.Android.optimizedFramePacing = false;
            PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android, false);
            PlayerSettings.SetGraphicsAPIs(BuildTarget.Android, new[] { GraphicsDeviceType.OpenGLES3 });
            Directory.CreateDirectory("Assets/Scenes");
            EditorSceneManager.SaveScene(UnityEngine.SceneManagement.SceneManager.GetActiveScene(), Scene);
            EditorBuildSettings.scenes = new[]
            {
                new EditorBuildSettingsScene(Scene, true)
            };
            AssetDatabase.SaveAssets();
        }

        [MenuItem("WorldOutLoud/Build Quest APK")]
        public static void Build()
        {
            Generate();
            Directory.CreateDirectory("Builds");
            var report = BuildPipeline.BuildPlayer(new[] { Scene }, "Builds/WorldOutLoud.apk", BuildTarget.Android, BuildOptions.Development);
            if (report.summary.result != BuildResult.Succeeded)
                throw new Exception("Quest build failed; inspect Unity log");
        }
    }
}
