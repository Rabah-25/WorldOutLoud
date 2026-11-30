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
        readonly struct MicrophonePacket
        {
            public readonly byte[] Bytes; public readonly long Captured;
            public MicrophonePacket(byte[] bytes) { Bytes = bytes; Captured = System.Diagnostics.Stopwatch.GetTimestamp(); }
        }
        readonly ConcurrentQueue<MicrophonePacket> microphoneChunks = new ConcurrentQueue<MicrophonePacket>();
        long microphoneQueueUs, callbackDelayUs = -1000, pendingPlaybackStamp, droppedPlaybackSamples;
        long expiredInputChunks, reconnects, underrunBlocks, invalidOutputChunks, inputRoundTripUs = -1000;
        volatile bool microphoneReady;
        int outputRate, outputPhase;
        float heldOutput;
        bool hasOutput, turnPlaying;
        public float MicrophonePeak { get; private set; }
        public int MicrophoneRate { get; private set; }
        public int MicrophoneChannels { get; private set; }
        public double MicrophoneQueueMs => Interlocked.Read(ref microphoneQueueUs) / 1000.0;
        public double PlaybackCallbackDelayMs => Interlocked.Read(ref callbackDelayUs) / 1000.0;
        public long DroppedPlaybackSamples => Interlocked.Read(ref droppedPlaybackSamples);
        public long ExpiredInputChunks => Interlocked.Read(ref expiredInputChunks);
        public long Reconnects => Interlocked.Read(ref reconnects);
        public long UnderrunBlocks => Interlocked.Read(ref underrunBlocks);
        public long InvalidOutputChunks => Interlocked.Read(ref invalidOutputChunks);
        public double InputRoundTripMs => Interlocked.Read(ref inputRoundTripUs) / 1000.0;
        readonly ConcurrentQueue<string> notifications = new ConcurrentQueue<string>();
        readonly ConcurrentQueue<float> playback = new ConcurrentQueue<float>();
        AudioClip microphoneClip, outputClip;
        Coroutine capture;
        int readPosition;
        string resumeId;
        bool telemetryBusy;
        double lastVoice;
        long droppedAudioChunks;
        long outputSamplesConsumed;
        public int MicrophoneQueuedChunks => microphoneChunks.Count;
        public long DroppedMicrophoneChunks => Interlocked.Read(ref droppedAudioChunks);
        public int SpeakerQueuedSamples => playback.Count;
        public long OutputSamplesConsumed => Interlocked.Read(ref outputSamplesConsumed);
        readonly object playbackGate = new object();
        readonly HashSet<UnityWebRequest> requests = new HashSet<UnityWebRequest>();
        public void Begin(QuestSession owner)
        {
            StopConversation();
            session = owner;
            Detector.Observed += SendTelemetry;
            cancellation = new CancellationTokenSource();
            outputRate = AudioSettings.outputSampleRate;
            // A silent carrier keeps the AudioSource running. Mix PCM at DSP-block cadence,
            // avoiding the streaming clip's much larger read-ahead buffer.
            outputClip = AudioClip.Create("WOL output carrier", 1024, 1, outputRate, false);
            Speaker.clip = outputClip;
            Speaker.loop = true;
            Speaker.Play();
            StartCoroutine(AlertLoop());
            if (!session.Config.enable_live_voice) return;
            capture = StartCoroutine(Capture());
            var connectionToken = cancellation.Token;
            _ = Task.Run(() => ConnectLoop(connectionToken));
        }

        async Task ConnectLoop(CancellationToken token)
        {
            int failures = 0;
            while (!token.IsCancellationRequested)
            {
                var connection = new ClientWebSocket();
                using var attemptCancellation = CancellationTokenSource.CreateLinkedTokenSource(token);
                var attemptToken = attemptCancellation.Token;
                Task sending = null;
                (bool Ready, int RetrySeconds) recovery = (false, 0);
                var readySignal = new TaskCompletionSource<bool>(TaskCreationOptions.RunContinuationsAsynchronously);
                try
                {
                    socket = connection;
                    var uri = new UriBuilder(session.Config.server_url)
                    {
                        Scheme = "wss", Path = "/api/live", Query = ""
                    }.Uri;
                    attemptCancellation.CancelAfter(TimeSpan.FromSeconds(20));
                    await connection.ConnectAsync(uri, attemptToken);
                    attemptCancellation.CancelAfter(TimeSpan.FromSeconds(25));
                    var hello = new JObject { ["token"] = session.Auth.AccessToken, ["language"] = session.Config.language,
                        ["resume_id"] = resumeId, ["allow_images"] = session.Config.allow_cloud_images };
#if WORLDOUTLOUD_HIL
                    hello["image_budget_session"] = session.HilRunName;
#endif
                    await Send(connection, hello, attemptToken); hello.RemoveAll();
                    sending = SendAudio(connection, readySignal.Task, attemptToken);
                    var receiving = Receive(connection, attemptCancellation, readySignal);
                    if (await Task.WhenAny(sending, receiving) == sending) attemptCancellation.Cancel();
                    recovery = await receiving;
                }
                catch (OperationCanceledException)
                {
                    if (token.IsCancellationRequested) break;
                }
                catch (Exception)
                {
                    if (!token.IsCancellationRequested)
                        notifications.Enqueue("Live disconnected; automatic recovery");
                }
                finally
                {
                    // Drain the sender for THIS connection before another attempt starts.
                    // A previous session must never abort or send through a new socket.
                    attemptCancellation.Cancel();
                    if (!token.IsCancellationRequested)
                    {
                        microphoneReady = false;
                        while (microphoneChunks.TryDequeue(out _)) Interlocked.Increment(ref expiredInputChunks);
                        // A transport close does not invalidate audio already received.
                        lock (playbackGate) turnPlaying = false;
                    }
                    connection.Abort();
                    if (sending != null)
                    {
                        try { await sending; }
                        catch (Exception) { /* Connection cancellation is expected here. */ }
                    }
                    connection.Dispose();
                    if (ReferenceEquals(socket, connection)) socket = null;
                }
                if (token.IsCancellationRequested) break;
                Interlocked.Increment(ref reconnects);
                failures = recovery.Ready ? 0 : Math.Min(6, failures + 1);
                int delay = Math.Max(recovery.RetrySeconds, recovery.Ready ? 1 : Math.Min(60, 1 << failures));
                if (recovery.Ready || recovery.RetrySeconds == 0)
                    notifications.Enqueue($"Live reconnecting in {delay}s; camera remains independent");
                try { await Task.Delay(TimeSpan.FromSeconds(delay), token); }
                catch (OperationCanceledException) { break; }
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

        async Task SendAudio(ClientWebSocket connection, Task ready, CancellationToken token)
        {
            int packets = 0;
            await Task.WhenAny(ready, Task.Delay(Timeout.Infinite, token));
            while (!token.IsCancellationRequested && connection.State == WebSocketState.Open)
            {
                if (microphoneChunks.TryDequeue(out var chunk))
                {
                    double queued = (System.Diagnostics.Stopwatch.GetTimestamp() - chunk.Captured) * 1000.0 / System.Diagnostics.Stopwatch.Frequency;
                    if (queued > 160) { Interlocked.Increment(ref expiredInputChunks); continue; }
                    Interlocked.Exchange(ref microphoneQueueUs, (long)(queued * 1000));
                    await Send(connection, new { audio = Convert.ToBase64String(chunk.Bytes), queue_chunks = microphoneChunks.Count,
                        dropped_audio_chunks = Interlocked.Read(ref droppedAudioChunks), expired_audio_chunks = ExpiredInputChunks,
                        playback_queue_ms = SpeakerQueuedSamples / 24, underrun_blocks = UnderrunBlocks, reconnects = Reconnects,
                        input_probe = ++packets % 50 == 0 ? System.Diagnostics.Stopwatch.GetTimestamp() : 0L,
                        capture_to_send_ms = queued }, token);
                }
                else
                    await Task.Delay(10, token);
            }
        }

        async Task<(bool Ready, int RetrySeconds)> Receive(ClientWebSocket connection, CancellationTokenSource attempt, TaskCompletionSource<bool> signal)
        {
            var token = attempt.Token;
            bool ready = false;
            var buffer = new byte[8192];
            while (connection.State == WebSocketState.Open && !token.IsCancellationRequested)
            {
                var message = new List<byte>();
                WebSocketReceiveResult result;
                do
                {
                    result = await connection.ReceiveAsync(new ArraySegment<byte>(buffer), token);
                    if (result.MessageType == WebSocketMessageType.Close)
                        return (ready, 0);
                    if (message.Count + result.Count > 2000000)
                        throw new InvalidOperationException("Message limit");
                    for (int i = 0; i < result.Count; i++)
                        message.Add(buffer[i]);
                }
                while (!result.EndOfMessage);
                token.ThrowIfCancellationRequested();
                var data = JObject.Parse(Encoding.UTF8.GetString(message.ToArray()));
                long probe = (long?)data["input_probe"] ?? 0;
                if (probe > 0 && probe <= System.Diagnostics.Stopwatch.GetTimestamp())
                    Interlocked.Exchange(ref inputRoundTripUs, (long)((System.Diagnostics.Stopwatch.GetTimestamp() - probe) * 1000000.0 / System.Diagnostics.Stopwatch.Frequency));
                if (data["resume_id"] != null)
                    resumeId = (string)data["resume_id"];
                if (data["ready"] != null)
                {
                    ready = true;
                    attempt.CancelAfter(Timeout.InfiniteTimeSpan);
                    microphoneReady = true;
                    signal.TrySetResult(true);
                    notifications.Enqueue("Live session ready (provider handshake)");
                }
                if (data["error"] != null)
                {
                    int delay = Math.Clamp((int?)data["retry_after_seconds"] ?? 60, 1, 86400);
                    notifications.Enqueue($"Gemini Live: {(string)data["error"]}; retry in {delay}s. Camera continues.");
                    return (false, delay);
                }

                var content = data["serverContent"];
                if ((bool? )content?["interrupted"] == true)
                    ClearPlayback();
                else if (content?["modelTurn"]?["parts"] is JArray parts)
                    foreach (var part in parts)
                    {
                        var inline = part["inlineData"];
                        if (inline == null || !((string)inline["mimeType"] ?? "").StartsWith("audio/pcm")) continue;
                        if (!TryDecodeAudio((string)inline["mimeType"], (string)inline["data"], out var pcm))
                        { Interlocked.Increment(ref invalidOutputChunks); continue; }
                        lock (playbackGate) { if (!token.IsCancellationRequested) { QueueAudio(pcm); turnPlaying = true; } }
                    }
                if ((bool?)content?["generationComplete"] == true || (bool?)content?["turnComplete"] == true)
                    lock (playbackGate) turnPlaying = false;
                if (data["reconnect"] != null)
                    return (ready, 1);
            }
            return (ready, 0);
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

            MicrophoneRate = microphoneClip.frequency; MicrophoneChannels = microphoneClip.channels;
            const int framesPerChunk = 640;
            if (MicrophoneChannels < 1) yield break;
            var samples = new float[framesPerChunk * MicrophoneChannels];
            double lastCaptureTick = Time.realtimeSinceStartupAsDouble;
            while (session.Active)
            {
                int write = Microphone.GetPosition(null);
                if (write < 0) { yield return null; continue; }
                int available = (write - readPosition + microphoneClip.samples) % microphoneClip.samples;
                if (!microphoneReady) { readPosition = write; lastCaptureTick = Time.realtimeSinceStartupAsDouble; }
                else if (available > framesPerChunk * 4 || Time.realtimeSinceStartupAsDouble - lastCaptureTick > .3)
                {
                    readPosition = (write - framesPerChunk + microphoneClip.samples) % microphoneClip.samples;
                    available = framesPerChunk;
                    Interlocked.Increment(ref droppedAudioChunks);
                }
                lastCaptureTick = Time.realtimeSinceStartupAsDouble;
                if (microphoneReady && available >= framesPerChunk && microphoneClip.GetData(samples, readPosition))
                {
                    readPosition = (readPosition + framesPerChunk) % microphoneClip.samples;
                    var bytes = new byte[framesPerChunk * 2];
                    float energy = 0, peak = 0;
                    for (int i = 0; i < framesPerChunk; i++)
                    {
                        float sample = 0;
                        for (int channel = 0; channel < MicrophoneChannels; channel++) sample += samples[i * MicrophoneChannels + channel];
                        sample /= MicrophoneChannels;
                        short pcm = (short)(Mathf.Clamp(sample, -1f, 1f) * 32767);
                        bytes[i * 2] = (byte)pcm;
                        bytes[i * 2 + 1] = (byte)(pcm >> 8);
                        energy += sample * sample; peak = Mathf.Max(peak, Mathf.Abs(sample));
                    }

                    MicrophonePeak = peak;
                    bool voiced = energy / framesPerChunk > .0004f;
                    if (voiced)
                    {
                        lastVoice = Time.realtimeSinceStartupAsDouble;
                        // Gemini interruption events, not room noise or speaker echo, clear playback.

                    }

                    while (microphoneChunks.Count >= 4 && microphoneChunks.TryDequeue(out _)) Interlocked.Increment(ref droppedAudioChunks);
                    microphoneChunks.Enqueue(new MicrophonePacket(bytes));

                }

                while (notifications.TryDequeue(out var note))
                    session.Status = note;
                yield return null;
            }
        }

        IEnumerator AlertLoop()
        {
            while (session.Active)
            {
                if (session.Config.enable_proactive_alerts && playback.IsEmpty)
                {
                    using (var request = Post("/api/alerts", JsonConvert.SerializeObject(new { enabled = true, language = session.Config.language, audio = true })))
                    {
                        request.timeout = 10;
                        yield return request.SendWebRequest();
                        requests.Remove(request);
                        if (request.result == UnityWebRequest.Result.Success && session.Active && session.Config.enable_proactive_alerts && Time.realtimeSinceStartupAsDouble - lastVoice > 1)
                        {
                            var item = JObject.Parse(request.downloadHandler.text)["event"] as JObject;
                            // Announcements are spoken only by the active Gemini Live socket.
                            if (item?["text"] != null) session.Status = "Experimental alert: " + (string)item["text"] + (item["audio_status"] != null ? " / " + (string)item["audio_status"] : "");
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
            request.timeout = 30;
            request.SetRequestHeader("Content-Type", "application/json");
            request.SetRequestHeader("Authorization", "Bearer " + session.Auth.AccessToken);
            requests.Add(request);
            return request;
        }

        void OnAudioFilterRead(float[] samples, int channels)
        {
            Array.Clear(samples, 0, samples.Length);
            if (outputRate <= 0 || channels <= 0 || !Monitor.TryEnter(playbackGate)) return;
            long consumed = 0;
            bool missing = false;
            try
            {
                // Integer phase preserves duration at any mixer rate. At 48 kHz each
                // 24 kHz speech sample is played for two mixer frames.
                for (int i = 0; i < samples.Length; i += channels)
                {
                    if (!hasOutput)
                    {
                        if (!playback.TryDequeue(out heldOutput)) { missing = true; break; }
                        hasOutput = true;
                        consumed++;
                    }
                    for (int channel = 0; channel < channels; channel++) samples[i + channel] = heldOutput;
                    outputPhase += 24000;
                    while (outputPhase >= outputRate)
                    {
                        outputPhase -= outputRate;
                        if (!hasOutput && playback.TryDequeue(out _)) consumed++;
                        hasOutput = false;
                    }
                }
                if (missing && turnPlaying) Interlocked.Increment(ref underrunBlocks);
                RecordPlayback(consumed);
            }
            finally { Monitor.Exit(playbackGate); }
        }

        static bool TryDecodeAudio(string mime, string encoded, out byte[] pcm)
        {
            pcm = null;
            if (mime != "audio/pcm;rate=24000" || string.IsNullOrEmpty(encoded)) return false;
            try { pcm = Convert.FromBase64String(encoded); }
            catch (FormatException) { return false; }
            return pcm.Length > 0 && pcm.Length % 2 == 0;
        }

        void RecordPlayback(long consumed)
        {
            Interlocked.Add(ref outputSamplesConsumed, consumed);
            if (consumed > 0)
            {
                long stamp = Interlocked.Exchange(ref pendingPlaybackStamp, 0);
                if (stamp > 0) Interlocked.Exchange(ref callbackDelayUs,
                    (long)((System.Diagnostics.Stopwatch.GetTimestamp() - stamp) * 1000000.0 / System.Diagnostics.Stopwatch.Frequency));
            }
        }

        void QueueAudio(byte[] bytes)
        {
            if (playback.IsEmpty) Interlocked.Exchange(ref pendingPlaybackStamp, System.Diagnostics.Stopwatch.GetTimestamp());
            int count = Math.Min(bytes.Length / 2, Math.Max(0, 144000 - playback.Count));
            Interlocked.Add(ref droppedPlaybackSamples, bytes.Length / 2 - count);
            for (int sample = 0; sample < count; sample++)
            {
                int i = sample * 2;
                playback.Enqueue((short)(bytes[i] | bytes[i + 1] << 8) / 32768f);
            }
        }

        void ClearPlayback()
        {
            lock (playbackGate)
            {
                while (playback.TryDequeue(out _)) { }
                hasOutput = false; heldOutput = 0; outputPhase = 0; turnPlaying = false;
                Interlocked.Exchange(ref pendingPlaybackStamp, 0);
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
            microphoneReady = false;
            if (Detector != null) Detector.Observed -= SendTelemetry;
            cancellation?.Cancel();
            socket?.Abort();
            StopAllCoroutines();
            foreach (var request in requests) request.Abort();
            requests.Clear();
            telemetryBusy = false;
            if (capture != null)
                StopCoroutine(capture);
            capture = null;
            if (microphoneClip != null) Microphone.End(null);
            while (microphoneChunks.TryDequeue(out _))
            {
            }

            while (notifications.TryDequeue(out _)) { }

            ClearPlayback();
            if (Speaker != null)
                Speaker.Stop();
            if (microphoneClip != null)
                Destroy(microphoneClip);
            if (outputClip != null)
                Destroy(outputClip);
            MicrophonePeak = 0; MicrophoneRate = 0; MicrophoneChannels = 0;
            readPosition = 0;
            resumeId = null;
        }

        void OnDestroy() => StopConversation();
    }
}
