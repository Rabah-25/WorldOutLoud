using System;
using System.Collections;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.Net.WebSockets;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using UnityEngine;
using UnityEngine.Networking;

namespace WorldOutLoud
{
    // Unity APIs stay on the main thread. Network receive only handles JSON/PCM.
    public sealed class QuestConversation : MonoBehaviour
    {
        public QuestDetector Detector;
        public AudioSource Speaker;
        QuestSession session;
        ClientWebSocket socket;
        CancellationTokenSource cancellation;
        readonly SemaphoreSlim sendLock = new SemaphoreSlim(1, 1);
        readonly ConcurrentQueue<byte[]> microphoneChunks = new ConcurrentQueue<byte[]>();
        readonly ConcurrentQueue<string> notifications = new ConcurrentQueue<string>();
        readonly ConcurrentQueue<float> playback = new ConcurrentQueue<float>();
        AudioClip microphoneClip, outputClip;
        Coroutine capture;
        int readPosition;
        string resumeId;
        bool fallback;
        bool telemetryBusy;
        readonly List<byte> utterance = new List<byte>();
        double lastVoice;
        bool fallbackBusy;
        int voiceGeneration;
        UnityWebRequest voiceRequest;
        readonly HashSet<UnityWebRequest> requests = new HashSet<UnityWebRequest>();
        public void Begin(QuestSession owner)
        {
            StopConversation();
            session = owner;
            Detector.Observed += SendTelemetry;
            cancellation = new CancellationTokenSource();
            fallback = !session.Config.enable_live_voice;
            outputClip = AudioClip.Create("WOL output", 24000, 1, 24000, true, FillAudio);
            Speaker.clip = outputClip;
            Speaker.loop = true;
            Speaker.Play();
            StartCoroutine(AlertLoop());
            if (!session.Config.enable_live_voice && !session.Config.enable_fallback_voice) return;
            capture = StartCoroutine(Capture());
            if (!fallback)
                _ = ConnectLoop(cancellation.Token);
        }

        async Task ConnectLoop(CancellationToken token)
        {
            for (int attempt = 0; attempt < 4 && !token.IsCancellationRequested; attempt++)
            {
                var connection = new ClientWebSocket();
                using var attemptCancellation = CancellationTokenSource.CreateLinkedTokenSource(token);
                var attemptToken = attemptCancellation.Token;
                Task sending = null;
                try
                {
                    socket = connection;
                    var uri = new UriBuilder(session.Config.server_url)
                    {
                        Scheme = "wss", Path = "/api/live", Query = ""
                    }.Uri;
                    attemptCancellation.CancelAfter(TimeSpan.FromSeconds(20));
                    await connection.ConnectAsync(uri, attemptToken);
                    attemptCancellation.CancelAfter(Timeout.InfiniteTimeSpan);
                    await Send(connection, new { token = session.Auth.AccessToken, language = session.Config.language, resume_id = resumeId, allow_images = session.Config.allow_cloud_images }, attemptToken);
                    sending = SendAudio(connection, attemptToken);
                    await Receive(connection, attemptToken);
                }
                catch (OperationCanceledException)
                {
                    if (token.IsCancellationRequested) break;
                }
                catch (Exception)
                {
                    if (!token.IsCancellationRequested)
                        notifications.Enqueue("Live disconnected; bounded recovery");
                }
                finally
                {
                    // Drain the sender for THIS connection before another attempt starts.
                    // A previous session must never abort or send through a new socket.
                    attemptCancellation.Cancel();
                    connection.Abort();
                    if (sending != null)
                    {
                        try { await sending; }
                        catch (Exception) { /* Connection cancellation is expected here. */ }
                    }
                    connection.Dispose();
                    if (ReferenceEquals(socket, connection)) socket = null;
                }
                if (fallback || token.IsCancellationRequested) break;
                try { await Task.Delay(Math.Min(8000, 1000 * (1 << attempt)), token); }
                catch (OperationCanceledException) { break; }
            }
            if (!token.IsCancellationRequested && !fallback)
            {
                fallback = session.Config.enable_fallback_voice;
                notifications.Enqueue("Live recovery exhausted; local turn-based fallback " + (fallback ? "enabled" : "disabled"));
            }
        }

        async Task Send(ClientWebSocket connection, object message, CancellationToken token)
        {
            var bytes = Encoding.UTF8.GetBytes(JsonConvert.SerializeObject(message));
            await sendLock.WaitAsync(token);
            try
            {
                await connection.SendAsync(new ArraySegment<byte>(bytes), WebSocketMessageType.Text, true, token);
            }
            finally
            {
                sendLock.Release();
            }
        }

        async Task SendAudio(ClientWebSocket connection, CancellationToken token)
        {
            while (!token.IsCancellationRequested && connection.State == WebSocketState.Open && !fallback)
            {
                if (microphoneChunks.TryDequeue(out var chunk))
                    await Send(connection, new { audio = Convert.ToBase64String(chunk) }, token);
                else
                    await Task.Delay(10, token);
            }
        }

        async Task Receive(ClientWebSocket connection, CancellationToken token)
        {
            var buffer = new byte[8192];
            while (connection.State == WebSocketState.Open && !token.IsCancellationRequested)
            {
                var message = new List<byte>();
                WebSocketReceiveResult result;
                do
                {
                    result = await connection.ReceiveAsync(new ArraySegment<byte>(buffer), token);
                    if (result.MessageType == WebSocketMessageType.Close)
                        return;
                    if (message.Count + result.Count > 2000000)
                        throw new InvalidOperationException("Message limit");
                    for (int i = 0; i < result.Count; i++)
                        message.Add(buffer[i]);
                }
                while (!result.EndOfMessage);
                token.ThrowIfCancellationRequested();
                var data = JObject.Parse(Encoding.UTF8.GetString(message.ToArray()));
                if (data["resume_id"] != null)
                    resumeId = (string)data["resume_id"];
                if (data["ready"] != null)
                    notifications.Enqueue("Live session ready (provider handshake)");
                if (data["error"] != null)
                {
                    fallback = session.Config.enable_fallback_voice;
                    notifications.Enqueue("Live unavailable; fallback " + (fallback ? "enabled" : "disabled"));
                    return;
                }

                if (data["reconnect"] != null)
                    return;
                var content = data["serverContent"];
                if ((bool? )content?["interrupted"] == true)
                    ClearPlayback();
                var parts = content?["modelTurn"]?["parts"] as JArray;
                if (parts != null)
                    foreach (var part in parts)
                    {
                        var inline = part["inlineData"];
                        if (inline != null && ((string)inline["mimeType"]).StartsWith("audio/pcm"))
                            QueueAudio(Convert.FromBase64String((string)inline["data"]));
                    }
            }
        }

        IEnumerator Capture()
        {
            double deadline = Time.realtimeSinceStartupAsDouble + 20;
            while (!UnityEngine.Android.Permission.HasUserAuthorizedPermission(UnityEngine.Android.Permission.Microphone))
            {
                if (!session.Active)
                    yield break;
                if (Time.realtimeSinceStartupAsDouble > deadline)
                {
                    session.Status = "Microphone permission denied; video remains independent";
                    yield break;
                }

                yield return null;
            }

            microphoneClip = Microphone.Start(null, true, 1, 16000);
            if (microphoneClip == null || microphoneClip.frequency != 16000)
            {
                session.Status = "BLOCKED: microphone requires 16kHz PCM";
                yield break;
            }

            var samples = new float[1600];
            while (session.Active)
            {
                int write = Microphone.GetPosition(null);
                int available = (write - readPosition + microphoneClip.samples) % microphoneClip.samples;
                if (available >= samples.Length)
                {
                    microphoneClip.GetData(samples, readPosition);
                    readPosition = (readPosition + samples.Length) % microphoneClip.samples;
                    var bytes = new byte[samples.Length * 2];
                    float energy = 0;
                    for (int i = 0; i < samples.Length; i++)
                    {
                        short pcm = (short)(Mathf.Clamp(samples[i], -1f, 1f) * 32767);
                        bytes[i * 2] = (byte)pcm;
                        bytes[i * 2 + 1] = (byte)(pcm >> 8);
                        energy += samples[i] * samples[i];
                    }

                    bool voiced = energy / samples.Length > .0004f;
                    if (voiced)
                    {
                        lastVoice = Time.realtimeSinceStartupAsDouble;
                        ClearPlayback();
                        if (fallback && fallbackBusy && voiceRequest != null)
                        {
                            voiceGeneration++;
                            voiceRequest.Abort();
                            voiceRequest = null;
                            fallbackBusy = false;
                            utterance.Clear();
                        }
                    }

                    if (!fallback)
                    {
                        if (microphoneChunks.Count < 8)
                            microphoneChunks.Enqueue(bytes);
                    }
                    else if (session.Config.enable_fallback_voice && !fallbackBusy)
                    {
                        if (voiced || utterance.Count > 0)
                            utterance.AddRange(bytes);
                        if (utterance.Count > 0 && (Time.realtimeSinceStartupAsDouble - lastVoice > .7 || utterance.Count >= 192000))
                        {
                            StartCoroutine(Fallback(utterance.ToArray()));
                            utterance.Clear();
                        }
                    }
                }

                while (notifications.TryDequeue(out var note))
                    session.Status = note;
                yield return null;
            }
        }

        IEnumerator Fallback(byte[] pcm)
        {
            fallbackBusy = true;
            int turn = ++voiceGeneration;
            var json = JsonConvert.SerializeObject(new { audio = Convert.ToBase64String(pcm), language = session.Config.language, allow_cloud_images = session.Config.allow_cloud_images });
            using (var request = Post("/api/speech", json))
            {
                voiceRequest = request;
                yield return request.SendWebRequest();
                requests.Remove(request);
                if (turn != voiceGeneration || !session.Active) yield break;
                voiceRequest = null;
                if (request.result == UnityWebRequest.Result.Success)
                {
                    var result = JObject.Parse(request.downloadHandler.text);
                    // Fallback server resamples its output to the same 24kHz playback contract.
                    QueueAudio(Convert.FromBase64String((string)result["audio"]));
                    session.Status = ((string)result["provider"] ?? "provider not reported") + " / local speech: " + (string)result["answer"];
                }
                else
                    session.Status = "Fallback unavailable: " + request.responseCode;
                requests.Remove(request);
            }

            if (turn == voiceGeneration) fallbackBusy = false;
        }

        IEnumerator AlertLoop()
        {
            while (session.Active)
            {
                if (session.Config.enable_proactive_alerts && (fallback || socket == null) && !fallbackBusy && utterance.Count == 0 && playback.IsEmpty)
                {
                    using (var request = Post("/api/alerts", JsonConvert.SerializeObject(new { enabled = true, language = session.Config.language, audio = true })))
                    {
                        request.timeout = 10;
                        yield return request.SendWebRequest();
                        requests.Remove(request);
                        if (request.result == UnityWebRequest.Result.Success && session.Active && session.Config.enable_proactive_alerts && !fallbackBusy && utterance.Count == 0 && Time.realtimeSinceStartupAsDouble - lastVoice > 1)
                        {
                            var item = JObject.Parse(request.downloadHandler.text)["event"] as JObject;
                            if (item?["audio"] != null) QueueAudio(Convert.FromBase64String((string)item["audio"]));
                            if (item?["text"] != null) session.Status = "Experimental alert: " + (string)item["text"] + (item["audio_error"] != null ? " / " + (string)item["audio_error"] : "");
                        }
                    }
                }
                yield return new WaitForSeconds(.5f);
            }
        }

        void SendTelemetry(DetectionBatch batch)
        {
            if (!telemetryBusy && session != null && session.Active)
                StartCoroutine(Upload(batch));
        }

        IEnumerator Upload(DetectionBatch batch)
        {
            telemetryBusy = true;
            using (var request = Post("/api/quest/observations", JsonConvert.SerializeObject(batch)))
            {
                yield return request.SendWebRequest();
                requests.Remove(request);
            }
            telemetryBusy = false;
        }

        UnityWebRequest Post(string path, string json)
        {
            var request = new UnityWebRequest(session.Config.server_url.TrimEnd('/') + path, "POST");
            request.uploadHandler = new UploadHandlerRaw(Encoding.UTF8.GetBytes(json));
            request.downloadHandler = new DownloadHandlerBuffer();
            request.timeout = path == "/api/speech" ? 50 : 30;
            request.SetRequestHeader("Content-Type", "application/json");
            request.SetRequestHeader("Authorization", "Bearer " + session.Auth.AccessToken);
            requests.Add(request);
            return request;
        }

        void FillAudio(float[] samples)
        {
            for (int i = 0; i < samples.Length; i++)
                samples[i] = playback.TryDequeue(out var value) ? value : 0;
        }

        void QueueAudio(byte[] bytes)
        {
            int count = Math.Min(bytes.Length / 2, Math.Max(0, 480000 - playback.Count));
            for (int sample = 0; sample < count; sample++)
            {
                int i = sample * 2;
                playback.Enqueue((short)(bytes[i] | bytes[i + 1] << 8) / 32768f);
            }
        }

        void ClearPlayback()
        {
            while (playback.TryDequeue(out _))
            {
            }
        }

        public void RestartLanguage()
        {
            if (session != null && session.Active)
            {
                var owner = session;
                Begin(owner);
            }
        }

        public void StopConversation()
        {
            if (Detector != null) Detector.Observed -= SendTelemetry;
            voiceGeneration++;
            voiceRequest = null;
            cancellation?.Cancel();
            socket?.Abort();
            StopAllCoroutines();
            foreach (var request in requests) request.Abort();
            requests.Clear();
            telemetryBusy = false;
            fallbackBusy = false;
            if (capture != null)
                StopCoroutine(capture);
            capture = null;
            if (microphoneClip != null) Microphone.End(null);
            while (microphoneChunks.TryDequeue(out _))
            {
            }

            while (notifications.TryDequeue(out _)) { }

            ClearPlayback();
            utterance.Clear();
            if (Speaker != null)
                Speaker.Stop();
            if (microphoneClip != null)
                Destroy(microphoneClip);
            if (outputClip != null)
                Destroy(outputClip);
            readPosition = 0;
            resumeId = null;
        }

        void OnDestroy() => StopConversation();
    }
}
