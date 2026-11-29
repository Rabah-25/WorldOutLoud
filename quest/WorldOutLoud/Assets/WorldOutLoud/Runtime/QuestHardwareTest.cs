#if WORLDOUTLOUD_HIL && UNITY_ANDROID && DEVELOPMENT_BUILD
using System;
using System.Collections;
using System.Collections.Concurrent;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using Newtonsoft.Json.Linq;
using UnityEngine;
using UnityEngine.Networking;

namespace WorldOutLoud
{
    // Not compiled into ordinary builds. Loopback only; reached through serial-targeted USB ADB forward.
    public sealed class QuestHardwareTest : MonoBehaviour
    {
        TcpListener listener;
        Thread thread;
        volatile bool alive;
        readonly ConcurrentQueue<string> commands = new ConcurrentQueue<string>();
        string capability, path;
        QuestSession session;
        double deadline;
        bool authenticating;
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Bootstrap() { new GameObject("Local hardware test only").AddComponent<QuestHardwareTest>(); }
        void Start()
        {
            if (!Debug.isDebugBuild) { Destroy(gameObject); return; }
            var bytes = new byte[32]; using (var rng = RandomNumberGenerator.Create()) rng.GetBytes(bytes);
            capability = Convert.ToBase64String(bytes);
            path = Path.Combine(Application.persistentDataPath, "hil-capability.txt");
            File.WriteAllText(path, capability); // Local capability, never an account token or password.
            listener = new TcpListener(IPAddress.Loopback, 39991); listener.Start(1); alive = true;
            thread = new Thread(Listen) { IsBackground = true }; thread.Start();
        }
        void Listen()
        {
            while (alive)
            {
                try
                {
                    using var client = listener.AcceptTcpClient(); client.ReceiveTimeout = 2000; client.SendTimeout = 2000;
                    using var stream = client.GetStream(); var bytes = new byte[32768]; int count = 0;
                    while (count < bytes.Length) { int n = stream.ReadByte(); if (n < 0 || n == 10) break; bytes[count++] = (byte)n; }
                    var command = JObject.Parse(Encoding.UTF8.GetString(bytes, 0, count));
                    string supplied = (string)command["capability"] ?? ""; int difference = supplied.Length ^ capability.Length;
                    for (int i = 0; i < capability.Length; i++) difference |= capability[i] ^ (i < supplied.Length ? supplied[i] : 0);
                    if (difference == 0 && commands.IsEmpty) commands.Enqueue(command.ToString(Newtonsoft.Json.Formatting.None));
                    var answer = Encoding.UTF8.GetBytes("{\"queued\":true}\n"); stream.Write(answer, 0, answer.Length);
                    Array.Clear(bytes, 0, bytes.Length); command.RemoveAll();
                }
                catch (Exception) { /* No payloads, credentials or raw exception logging. */ }
            }
        }
        void Update()
        {
            if (session == null) session = FindFirstObjectByType<QuestSession>();
            if (session == null || session.Config == null) return;
            if (deadline > 0 && Time.realtimeSinceStartupAsDouble > deadline) { session.StopSession(); session.Config.allow_cloud_images = false; deadline = 0; }
            if (!authenticating && commands.TryDequeue(out var raw))
            {
                JObject command;
                try { command = JObject.Parse(raw); } catch { return; }
                string action = (string)command["action"];
                if (action == "stop") { session.StopSession(); session.Config.allow_cloud_images = false; deadline = 0; command.RemoveAll(); }
                else if (action == "start" && !session.Active) StartCoroutine(Authenticate(command));
                else command.RemoveAll();
            }
        }
        IEnumerator Authenticate(JObject command)
        {
            authenticating = true;
            try
            {
                string url = (string)command["url"];
                if (!Uri.TryCreate(url, UriKind.Absolute, out var uri) || uri.Scheme != "https" || uri.UserInfo.Length > 0 || uri.Query.Length > 0 || uri.Fragment.Length > 0) yield break;
                var grant = command["grant"] as JObject;
                if (grant == null || grant["access_token"] == null || grant["refresh_token"] == null) yield break;
                using var verify = UnityWebRequest.Get(url.TrimEnd('/') + "/api/status"); verify.timeout = 15;
                verify.SetRequestHeader("Authorization", "Bearer " + (string)grant["access_token"]);
                yield return verify.SendWebRequest();
                if (verify.result != UnityWebRequest.Result.Success) { session.Status = "HIL normal JWT verification failed: " + verify.responseCode; yield break; }
                string runName = (string)command["run_id"] ?? "HIL";
                if (!System.Text.RegularExpressions.Regex.IsMatch(runName, "^[A-Za-z0-9_-]{1,48}$")) yield break;
                session.HilConfigure(url.TrimEnd('/'), (bool?)command["allow_images"] == true, runName, (string)command["language"]); session.Auth.HilAccept(grant.ToString()); session.HilStart = true;
                deadline = Time.realtimeSinceStartupAsDouble + Math.Clamp((int?)command["duration_seconds"] ?? 120, 10, 600);
            }
            finally { command.RemoveAll(); authenticating = false; }
        }
        void OnDestroy()
        {
            alive = false; listener?.Stop();
            if (path != null && File.Exists(path)) File.Delete(path);
            while (commands.TryDequeue(out _)) { }
        }
    }
}
#endif
