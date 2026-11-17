export async function connect(api, role, stream, onTrack, source = {}) {
  const config = await api("/rtc/config");
  const pc = new RTCPeerConnection(config);
  try {
    if (role === "publish")
      stream.getVideoTracks().forEach((track) => pc.addTrack(track, stream));
    else pc.addTransceiver("video", { direction: "recvonly" });
    pc.ontrack = (event) => onTrack(new MediaStream([event.track]));
    await pc.setLocalDescription(await pc.createOffer());
    if (pc.iceGatheringState !== "complete")
      await new Promise((resolve, reject) => {
        const timer = setTimeout(() => reject(new Error("ICE timeout")), 15000);
        pc.addEventListener("icegatheringstatechange", () => {
          if (pc.iceGatheringState === "complete") {
            clearTimeout(timer);
            resolve();
          }
        });
      });
    const answer = await api("/rtc", {
      method: "POST",
      body: JSON.stringify({
        sdp: pc.localDescription.sdp,
        type: "offer",
        role,
        ...source,
      }),
    });
    await pc.setRemoteDescription(answer);
    return pc;
  } catch (error) {
    pc.close();
    throw error;
  }
}
