export async function connect(api, role, stream, onTrack, source = {}, signal) {
  signal?.throwIfAborted();
  const config = await api("/rtc/config", {signal});
  signal?.throwIfAborted();
  const pc = new RTCPeerConnection(config);
  try {
    if (role === "publish")
      stream.getVideoTracks().forEach((track) => pc.addTrack(track, stream));
    else pc.addTransceiver("video", { direction: "recvonly" });
    pc.ontrack = (event) => onTrack(new MediaStream([event.track]));
    await pc.setLocalDescription(await pc.createOffer());
    if (pc.iceGatheringState !== "complete")
      await new Promise((resolve, reject) => {
        const finish = (error) => {
          clearTimeout(timer);
          pc.removeEventListener("icegatheringstatechange", gathered);
          signal?.removeEventListener("abort", aborted);
          error ? reject(error) : resolve();
        };
        const gathered = () => { if (pc.iceGatheringState === "complete") finish(); };
        const aborted = () => finish(new DOMException("Capture canceled", "AbortError"));
        const timer = setTimeout(() => finish(new Error("ICE timeout")), 15000);
        pc.addEventListener("icegatheringstatechange", gathered);
        signal?.addEventListener("abort", aborted, {once:true});
        if (signal?.aborted) aborted(); else gathered();
      });
    signal?.throwIfAborted();
    const answer = await api("/rtc", {
      method: "POST", signal,
      body: JSON.stringify({sdp:pc.localDescription.sdp,type:"offer",role,...source}),
    });
    if (answer.peer_id) pc.stopRemote = () => api("/rtc/" + answer.peer_id, {method:"DELETE"});
    signal?.throwIfAborted();
    await pc.setRemoteDescription({sdp:answer.sdp,type:answer.type});
    return pc;
  } catch (error) {
    pc.close();
    await pc.stopRemote?.().catch(() => {});
    throw error;
  }
}
