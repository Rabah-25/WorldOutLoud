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
        long inferences;
        long detectionSequence;
        int detections;
        string error;
        readonly Metrics metrics = new Metrics();

        [Serializable] sealed class Metrics
        {
            public string timestamp, status, last_error, error_stack, language, backend_host, backend_status;
            public string session_status;
            public bool production_mode, authenticated;
            public bool online;
            public bool camera_permission;
            public bool scene_permission;
            public string camera_status, yolo_status, stream_status;
            public float inference_fps;
            public float maximum_confidence;
            public long completed_inferences;
            public bool active, camera_ready, tracking, microphone_permission, speaker_playing;
            public long copied_frames, microphone_dropped_chunks, speaker_samples_consumed;
            public int microphone_queue_chunks, speaker_queue_samples;
            public float camera_fps, render_fps, inference_ms, microphone_peak;
            public int detections_received, objects, valid_depths;
            public int stream_width, stream_height, microphone_rate, microphone_channels;
            public string capture_timestamp;
            public bool app_focused;
            public double microphone_capture_to_send_ms, output_queue_to_callback_ms;
            public long dropped_playback_samples;
            public long expired_input_chunks, voice_reconnects, playback_underrun_blocks, invalid_output_chunks;
            public double audio_input_round_trip_ms;
            public double depth_query_ms;
            public int depth_ray_attempts;
            public string depth_status;
            public float nearest_depth_m = -1;
            public int overlay_visible, overlay_world, overlay_fallback;
            public long depth_motion_rejected, depth_reprojected;
            public float depth_motion_metres,depth_motion_degrees,projection_error_pixels;
            public string depth_failure_counts;
            public MeasuredObject[] detected_objects;
        }
        [Serializable] sealed class MeasuredObject
        {
            public string label,distance_status,depth_association;
            public float confidence,range_m,normal_confidence;
        }

        void OnEnable() => Application.logMessageReceived += CaptureError;
        void OnDisable() { Application.logMessageReceived -= CaptureError; StopAudio(); }
        void CaptureError(string message, string stack, LogType type)
        {
            if (type == LogType.Error || type == LogType.Exception || type == LogType.Assert)
            {
                error = message.Length > 240 ? message.Substring(0, 240) : message;
            }
        }

        void Update()
        {
            if (Session == null) return;
            var detector = Session.Conversation.Detector;
            if (detector.Latest != null && detector.Latest.sequence != detectionSequence)
            { detectionSequence = detector.Latest.sequence; detections++; }
            if (Debug.isDebugBuild && Session.Production == null && Session.Active && !Session.Auth.SignedIn && audioTest == null && OVRInput.GetDown(OVRInput.Button.SecondaryThumbstick))
                audioTest = StartCoroutine(TestAudio());
            double now = Time.realtimeSinceStartupAsDouble;
            if (now - last < 1) return;
            metrics.timestamp = DateTime.UtcNow.ToString("O");
            metrics.status = Session.Active ? "running" : Session.Auth != null && Session.Auth.SignedIn ? "authenticated" : "stopped";
            metrics.session_status = Session.Status;
            metrics.production_mode = Session.Production != null;
            metrics.authenticated = Session.Auth != null && Session.Auth.SignedIn;
            metrics.language = Session.Config?.language;
            metrics.active = Session.Active;
            metrics.camera_ready = Session.Camera.Ready;
            metrics.tracking = OVRPlugin.GetNodePositionTracked(OVRPlugin.Node.Head);
            metrics.copied_frames = Session.Camera.Sequence;
            metrics.camera_fps = (float)(Math.Max(0, Session.Camera.Sequence - frames) / (now - last));
            metrics.render_fps = Time.smoothDeltaTime > 0 ? 1 / Time.smoothDeltaTime : 0;
            metrics.detections_received = detections;
            metrics.last_error = string.IsNullOrEmpty(error) ? null : "APPLICATION_ERROR";
            metrics.error_stack = null;
            metrics.backend_host = Session.HasBackend ? new Uri(Session.Config.server_url).Host : "";
            metrics.backend_status = Session.BackendStatus;
            metrics.online = Session.UseBackend;
            metrics.camera_permission = Permission.HasUserAuthorizedPermission("horizonos.permission.HEADSET_CAMERA");
            metrics.scene_permission = Permission.HasUserAuthorizedPermission("com.oculus.permission.USE_SCENE");
            metrics.camera_status = !Session.Active ? "Stopped" : Session.Camera.Access == null ? "Missing source" : Session.Camera.Access.IsPlaying ? "Playing" : "Initializing";
            metrics.yolo_status = detector.Status;
            metrics.stream_status = Session.Streamer.Status;
            metrics.completed_inferences = detector.Inferences;
            metrics.inference_fps = (float)((detector.Inferences - inferences) / (now - last));
            metrics.inference_ms = (float)detector.LastInferenceMs;
            metrics.maximum_confidence = detector.MaxConfidence;
            metrics.depth_query_ms = detector.DepthQueryMs;
            metrics.depth_ray_attempts = detector.DepthAttempts;
            metrics.depth_status = detector.DepthStatus;
            metrics.overlay_visible=Session.DetectionOverlay?.VisibleCount ?? 0;
            metrics.overlay_world=Session.DetectionOverlay?.WorldCount ?? 0;
            metrics.overlay_fallback=Session.DetectionOverlay?.FallbackCount ?? 0;
            metrics.depth_motion_rejected=detector.MotionRejected;metrics.depth_reprojected=detector.ReprojectedDepths;
            metrics.depth_motion_metres=detector.MotionMetres;metrics.depth_motion_degrees=detector.MotionDegrees;
            metrics.projection_error_pixels=detector.ProjectionErrorPixels;
            metrics.depth_failure_counts=string.Join(";",detector.DepthFailures);
            metrics.microphone_permission = Permission.HasUserAuthorizedPermission(Permission.Microphone);
            metrics.speaker_playing = Session.Conversation.Speaker.isPlaying;
            metrics.app_focused = Application.isFocused;
            metrics.capture_timestamp = Session.Camera.Timestamp == default ? null : Session.Camera.Timestamp.ToUniversalTime().ToString("O");
            metrics.stream_width = Session.Camera.Video != null ? Session.Camera.Video.width : 0;
            metrics.stream_height = Session.Camera.Video != null ? Session.Camera.Video.height : 0;
            metrics.microphone_peak = Session.Conversation.MicrophonePeak;
            metrics.microphone_rate = Session.Conversation.MicrophoneRate;
            metrics.microphone_channels = Session.Conversation.MicrophoneChannels;
            metrics.microphone_capture_to_send_ms = Session.Conversation.MicrophoneQueueMs;
            metrics.output_queue_to_callback_ms = Session.Conversation.PlaybackCallbackDelayMs;
            metrics.dropped_playback_samples = Session.Conversation.DroppedPlaybackSamples;
            metrics.expired_input_chunks = Session.Conversation.ExpiredInputChunks;
            metrics.voice_reconnects = Session.Conversation.Reconnects;
            metrics.playback_underrun_blocks = Session.Conversation.UnderrunBlocks;
            metrics.invalid_output_chunks = Session.Conversation.InvalidOutputChunks;
            metrics.audio_input_round_trip_ms = Session.Conversation.InputRoundTripMs;
            metrics.microphone_queue_chunks = Session.Conversation.MicrophoneQueuedChunks;
            metrics.microphone_dropped_chunks = Session.Conversation.DroppedMicrophoneChunks;
            metrics.speaker_queue_samples = Session.Conversation.SpeakerQueuedSamples;
            metrics.speaker_samples_consumed = Session.Conversation.OutputSamplesConsumed;
            var batch = detector.FreshObservations;
            metrics.detected_objects=batch==null ? Array.Empty<MeasuredObject>() : Array.ConvertAll(batch.objects,obj=>new MeasuredObject {label=obj.label,confidence=obj.confidence,range_m=obj.distance_m ?? -1,normal_confidence=obj.depth_normal_confidence,distance_status=obj.distance_status,depth_association=obj.depth_association});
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
                    if (labels.Length < 160) labels += $"\n{obj.label} {obj.confidence:P0}" + (obj.distance_m.HasValue ? $" | surface ~{obj.distance_m:F1}m" : obj.distance_status == "camera_moved_since_capture" ? " | hold still" : " | depth uncertain");
                }
            }
            Summary = $"Camera permission: {(metrics.camera_permission ? "granted" : "denied")}\nCamera: {metrics.camera_status} | frames {metrics.copied_frames}\nCamera {metrics.camera_fps:F1} fps | render {metrics.render_fps:F1}\nYOLO: {metrics.yolo_status}\nInference {metrics.inference_fps:F1} fps / {metrics.inference_ms:F1}ms\nDepth: {metrics.valid_depths}" + labels + "\nError: " + (error ?? "none");
            Summary += "\nStream: " + metrics.stream_status;
            Summary += $"\nMaximum model confidence: {metrics.maximum_confidence:F2}";
            // Non-sensitive application health in normal/HIL builds; never persist images,
            // audio, entered email/password, OCR, questions or session tokens.
            // COCO class names and numeric per-object depth support owner-measured trials.
            try { File.WriteAllText(Path.Combine(Application.persistentDataPath, "diagnostics.json"), JsonUtility.ToJson(metrics)); }
            catch (IOException) { }
            frames = Session.Camera.Sequence;
            inferences = detector.Inferences;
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
            Session.Status = $"Audio peak {metrics.microphone_peak:F3}. Right stick: repeat / repeter";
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
