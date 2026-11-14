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
        public void Begin(QuestSession session)
        {
            StopPublishing();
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
                var config = new RTCConfiguration
                {
                    iceServers = Array.Empty<RTCIceServer>()
                };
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
                    ClosePeer();
                    yield return Delay(++failures);
                    continue;
                }

                var description = offer.Desc;
                var local = peer.SetLocalDescription(ref description);
                yield return local;
                if (local.IsError)
                {
                    ClosePeer();
                    yield return Delay(++failures);
                    continue;
                }

                double deadline = Time.realtimeSinceStartupAsDouble + 15;
                while (peer.IceGatheringState != RTCIceGatheringState.Complete && Time.realtimeSinceStartupAsDouble < deadline)
                    yield return null;
                if (peer.IceGatheringState != RTCIceGatheringState.Complete)
                {
                    ClosePeer();
                    yield return Delay(++failures);
                    continue;
                }

                var authorizedToken = session.Auth.AccessToken;
                var body = JsonConvert.SerializeObject(new { sdp = peer.LocalDescription.sdp, type = "offer", role = "publish", platform = "quest", device_name = "Quest 3S" });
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
                        session.Status = "Stream negotiation failed: " + request.responseCode;
                        ClosePeer();
                        yield return Delay(++failures);
                        continue;
                    }

                    var answer = JsonConvert.DeserializeObject<Answer>(request.downloadHandler.text);
                    var remote = new RTCSessionDescription
                    {
                        type = RTCSdpType.Answer,
                        sdp = answer.sdp
                    };
                    var operation = peer.SetRemoteDescription(ref remote);
                    yield return operation;
                    if (operation.IsError)
                    {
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
                    session.Status = "Camera video connected (WebRTC)";
                    while (session.Active && session.Auth.AccessToken == authorizedToken && peer.ConnectionState == RTCPeerConnectionState.Connected)
                        yield return null;
                }

                ClosePeer();
                yield return Delay(++failures);
            }

            ClosePeer();
        }

        WaitForSecondsRealtime Delay(int failures) => new WaitForSecondsRealtime(Math.Min(20, Math.Pow(2, Math.Min(4, failures))));
        void ClosePeer()
        {
            peer?.Close();
            peer?.Dispose();
            peer = null;
            video?.Dispose();
            video = null;
        }

        public void StopPublishing()
        {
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
        }
    }
}
