using System;
using System.Collections;
using System.Text;
using Newtonsoft.Json;
using Unity.WebRTC;
using UnityEngine;
using UnityEngine.Networking;

namespace WorldOutLoud
{
    public sealed class QuestStreamer : MonoBehaviour
    {
        public QuestCamera Camera;
        RTCPeerConnection peer;
        VideoStreamTrack video;
        Coroutine publishing;
        Coroutine pump;
        QuestSession owner;
        string peerId;
        public string Status { get; private set; } = "Stopped";
        public void Begin(QuestSession session)
        {
            StopPublishing();
            owner = session;
            Status = "Waiting for camera frames";
            pump = StartCoroutine(WebRTC.Update());
            publishing = StartCoroutine(Publish(session));
        }

        IEnumerator Publish(QuestSession session)
        {
            int failures = 0;
            while (session.Active)
            {
                while (session.Active && (!Camera.Ready || Camera.Sequence == 0))
                    yield return null;
                if (!session.Active)
                    break;
                RTCConfiguration config;
                using (var settings = UnityWebRequest.Get(session.Config.server_url.TrimEnd('/') + "/api/rtc/config"))
                {
                    settings.timeout = 15;
                    settings.SetRequestHeader("Authorization", "Bearer " + session.Auth.AccessToken);
                    yield return settings.SendWebRequest();
                    if (settings.result != UnityWebRequest.Result.Success)
                    {
                        session.Status = Status = $"ICE configuration: HTTP {settings.responseCode}, {settings.error}";
                        if (session.Production != null && session.Active) yield return session.ResolveProduction();
                        yield return Delay(++failures);
                        continue;
                    }
                    config = JsonConvert.DeserializeObject<RTCConfiguration>(settings.downloadHandler.text);
                }
                Status = "Creating WebRTC camera offer";
                peer = new RTCPeerConnection(ref config);
                video = new VideoStreamTrack(Camera.Video);
                var sender = peer.AddTrack(video);
                var parameters = sender.GetParameters();
                if (parameters.encodings != null)
                    foreach (var encoding in parameters.encodings)
                    {
                        encoding.maxFramerate = 24;
                        encoding.maxBitrate = 1500000;
                    }

                if (parameters.encodings != null)
                    sender.SetParameters(parameters);
                var offer = peer.CreateOffer();
                yield return offer;
                if (offer.IsError)
                {
                    session.Status = Status = "WebRTC offer failed: " + offer.Error.message;
                    ClosePeer();
                    yield return Delay(++failures);
                    continue;
                }

                var description = offer.Desc;
                var local = peer.SetLocalDescription(ref description);
                yield return local;
                if (local.IsError)
                {
                    session.Status = Status = "WebRTC local description failed: " + local.Error.message;
                    ClosePeer();
                    yield return Delay(++failures);
                    continue;
                }

                double deadline = Time.realtimeSinceStartupAsDouble + 15;
                while (peer.GatheringState != RTCIceGatheringState.Complete && Time.realtimeSinceStartupAsDouble < deadline)
                    yield return null;
                if (peer.GatheringState != RTCIceGatheringState.Complete)
                {
                    session.Status = Status = "ICE candidate gathering timed out";
                    ClosePeer();
                    yield return Delay(++failures);
                    continue;
                }

                var authorizedToken = session.Auth.AccessToken;
                string deviceName = "Quest 3S";
#if WORLDOUTLOUD_HIL
                deviceName = "Acceptance " + session.HilRunName;
#endif
                var body = JsonConvert.SerializeObject(new { sdp = peer.LocalDescription.sdp, type = "offer", role = "publish", platform = "quest", device_name = deviceName });
                using (var request = new UnityWebRequest(session.Config.server_url.TrimEnd('/') + "/api/rtc", "POST"))
                {
                    request.uploadHandler = new UploadHandlerRaw(Encoding.UTF8.GetBytes(body));
                    request.downloadHandler = new DownloadHandlerBuffer();
                    request.timeout = 15;
                    request.SetRequestHeader("Content-Type", "application/json");
                    request.SetRequestHeader("Authorization", "Bearer " + authorizedToken);
                    yield return request.SendWebRequest();
                    if (request.result != UnityWebRequest.Result.Success)
                    {
                        session.Status = Status = $"Publisher /api/rtc: HTTP {request.responseCode}, {request.error}";
                        ClosePeer();
                        yield return Delay(++failures);
                        continue;
                    }

                    var answer = JsonConvert.DeserializeObject<Answer>(request.downloadHandler.text);
                    peerId = answer.peer_id;
                    var remote = new RTCSessionDescription
                    {
                        type = RTCSdpType.Answer,
                        sdp = answer.sdp
                    };
                    var operation = peer.SetRemoteDescription(ref remote);
                    yield return operation;
                    if (operation.IsError)
                    {
                        session.Status = Status = "WebRTC answer rejected: " + operation.Error.message;
                        ClosePeer();
                        yield return Delay(++failures);
                        continue;
                    }
                }

                deadline = Time.realtimeSinceStartupAsDouble + 20;
                while (peer.ConnectionState != RTCPeerConnectionState.Connected && Time.realtimeSinceStartupAsDouble < deadline && peer.ConnectionState != RTCPeerConnectionState.Failed)
                    yield return null;
                if (peer.ConnectionState == RTCPeerConnectionState.Connected)
                {
                    failures = 0;
                    session.Status = Status = "Camera video connected (WebRTC)";
                    while (session.Active && session.Auth.AccessToken == authorizedToken && peer.ConnectionState == RTCPeerConnectionState.Connected)
                        yield return null;
                }

                session.Status = Status = "ICE/media disconnected; reconnecting";
                ClosePeer();
                yield return Delay(++failures);
            }

            ClosePeer();
        }

        WaitForSecondsRealtime Delay(int failures) => new WaitForSecondsRealtime(Mathf.Min(20, Mathf.Pow(2, Mathf.Min(4, failures))));
        IEnumerator ReleaseRemote(string url, string token)
        {
            using var request = UnityWebRequest.Delete(url);
            request.timeout = 10;
            request.SetRequestHeader("Authorization", "Bearer " + token);
            yield return request.SendWebRequest();
        }

        void ClosePeer()
        {
            if (!string.IsNullOrEmpty(peerId) && owner != null && owner.HasBackend && isActiveAndEnabled && !string.IsNullOrEmpty(owner.Auth.AccessToken))
                StartCoroutine(ReleaseRemote(owner.Config.server_url.TrimEnd('/') + "/api/rtc/" + peerId, owner.Auth.AccessToken));
            peerId = null;
            peer?.Close();
            peer?.Dispose();
            peer = null;
            video?.Dispose();
            video = null;
        }

        public void StopPublishing()
        {
            Status = "Stopped";
            if (publishing != null)
                StopCoroutine(publishing);
            publishing = null;
            ClosePeer();
            if (pump != null)
                StopCoroutine(pump);
            pump = null;
        }

        void OnDestroy() => StopPublishing();
        class Answer
        {
            public string sdp;
            public string type;
            public string peer_id;
        }
    }
}
