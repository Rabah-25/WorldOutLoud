using System;
using System.Collections;
using System.IO;
using UnityEngine;
using UnityEngine.Android;

namespace WorldOutLoud
{
    public sealed class QuestDiagnostics : MonoBehaviour
    {
        public QuestSession Session;
        public string Summary { get; private set; }
        Coroutine audioTest;
        AudioClip clip;
        double last;
        long frames;
        long detectionSequence;
        int detections;
        string error;
        readonly Metrics metrics = new Metrics();

        [Serializable] sealed class Metrics
        {
            public string timestamp, status, last_error, language;
            public bool active, camera_ready, tracking, microphone_permission, speaker_playing;
            public long copied_frames;
            public float camera_fps, render_fps, inference_ms, microphone_peak;
            public int detections_received, objects, valid_depths;
            public float nearest_depth_m = -1;
        }

        void OnEnable() => Application.logMessageReceived += CaptureError;
        void OnDisable() { Application.logMessageReceived -= CaptureError; StopAudio(); }
        void CaptureError(string message, string stack, LogType type)
        {
            if (type == LogType.Error || type == LogType.Exception || type == LogType.Assert)
                error = message.Length > 240 ? message.Substring(0, 240) : message;
        }

        void Update()
        {
            if (Session == null || !Debug.isDebugBuild) return;
            var detector = Session.Conversation.Detector;
            if (detector.Latest != null && detector.Latest.sequence != detectionSequence)
            { detectionSequence = detector.Latest.sequence; detections++; }
            if (Session.Active && !Session.Auth.SignedIn && audioTest == null && OVRInput.GetDown(OVRInput.Button.Three))
                audioTest = StartCoroutine(TestAudio());
            double now = Time.realtimeSinceStartupAsDouble;
            if (now - last < 1) return;
            metrics.timestamp = DateTime.UtcNow.ToString("O");
            metrics.status = Session.Status;
            metrics.language = Session.Config?.language;
            metrics.active = Session.Active;
            metrics.camera_ready = Session.Camera.Ready;
            metrics.tracking = OVRPlugin.GetNodePositionTracked(OVRPlugin.Node.Head);
            metrics.copied_frames = Session.Camera.Sequence;
            metrics.camera_fps = (float)((Session.Camera.Sequence - frames) / (now - last));
            metrics.render_fps = Time.smoothDeltaTime > 0 ? 1 / Time.smoothDeltaTime : 0;
            metrics.detections_received = detections;
            metrics.last_error = error;
            metrics.microphone_permission = Permission.HasUserAuthorizedPermission(Permission.Microphone);
            metrics.speaker_playing = Session.Conversation.Speaker.isPlaying;
            var batch = detector.FreshObservations;
            metrics.objects = batch?.objects.Length ?? 0;
            metrics.valid_depths = 0;
            metrics.nearest_depth_m = -1;
            string labels = "";
            if (batch != null)
            {
                metrics.inference_ms = (float)batch.inference_ms;
                foreach (var obj in batch.objects)
                {
                    if (obj.distance_m.HasValue)
                    {
                        metrics.valid_depths++;
                        if (metrics.nearest_depth_m < 0 || obj.distance_m.Value < metrics.nearest_depth_m)
                            metrics.nearest_depth_m = obj.distance_m.Value;
                    }
                    if (labels.Length < 110) labels += $"\n{obj.label} {obj.confidence:F2}" + (obj.distance_m.HasValue ? $" ~{obj.distance_m:F1}m" : " ?m");
                }
            }
            Summary = $"Camera {metrics.camera_fps:F1} fps | render {metrics.render_fps:F1}\nYOLO {metrics.inference_ms:F1}ms | depth {metrics.valid_depths}" + labels;
            // Development metrics only; never persist images, audioTest, labels, questions or tokens.
            try { File.WriteAllText(Path.Combine(Application.persistentDataPath, "diagnostics.json"), JsonUtility.ToJson(metrics)); }
            catch (IOException) { }
            frames = Session.Camera.Sequence;
            last = now;
        }

        IEnumerator TestAudio()
        {
            int generation = Session.Generation;
            if (!Permission.HasUserAuthorizedPermission(Permission.Microphone))
            {
                bool answered = false;
                var callbacks = new PermissionCallbacks();
                callbacks.PermissionGranted += _ => answered = true;
                callbacks.PermissionDenied += _ => answered = true;
                Permission.RequestUserPermission(Permission.Microphone, callbacks);
                double until = Time.realtimeSinceStartupAsDouble + 20;
                while (!answered && Session.Generation == generation && Time.realtimeSinceStartupAsDouble < until) yield return null;
            }
            if (generation != Session.Generation || !Permission.HasUserAuthorizedPermission(Permission.Microphone))
            { audioTest = null; yield break; }
            Session.Status = "Speak 3 seconds / Parlez 3 secondes";
            clip = Microphone.Start(null, false, 3, 16000);
            if (clip == null) { Session.Status = "Microphone unavailable"; audioTest = null; yield break; }
            yield return new WaitForSecondsRealtime(3);
            Microphone.End(null);
            var samples = new float[clip.samples * clip.channels];
            clip.GetData(samples, 0);
            metrics.microphone_peak = 0;
            foreach (float sample in samples) metrics.microphone_peak = Mathf.Max(metrics.microphone_peak, Mathf.Abs(sample));
            var speaker = Session.Conversation.Speaker;
            speaker.loop = false;
            speaker.clip = clip;
            speaker.Play();
            Session.Status = "Local playback / Lecture locale";
            while (speaker.isPlaying && generation == Session.Generation) yield return null;
            Session.Status = $"Audio peak {metrics.microphone_peak:F3}. X: repeat / repeter";
            StopAudio();
        }

        public void StopAudio()
        {
            if (audioTest != null) StopCoroutine(audioTest);
            audioTest = null;
            if (clip == null) return;
            Microphone.End(null);
            Session.Conversation.Speaker.Stop();
            Session.Conversation.Speaker.clip = null;
            Destroy(clip);
            clip = null;
        }
    }
}
