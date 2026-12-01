import { useCallback, useEffect, useRef, useState } from "react";
import { connect } from "../services/rtc.js";
import { ViewerRecovery, decoderCounters } from "../services/viewer-recovery.js";

export function useCameraSession({ auth, api, lang, l, onError }) {
  const [consent, setConsent] = useState(false);
  const [connection, setConnection] = useState("idle");
  const [viewerStats, setViewerStats] = useState(null);
  const [playing, setPlaying] = useState(false);
  const [role, setRole] = useState(null);
  const [devices, setDevices] = useState([]);
  const [device, setDevice] = useState("");
  const [facing, setFacing] = useState("environment");
  const [rotation, setRotation] = useState(0);
  const [sourceMirrored, setSourceMirrored] = useState(false);
  const [previewMirrored, setPreviewMirrored] = useState(false);

  const video = useRef(null);
  const peer = useRef(null);
  const media = useRef(null);
  const rtcAbort = useRef(null);
  const captureGeneration = useRef(0);
  const recoveryAction = useRef(null);
  const [recovery] = useState(() => new ViewerRecovery(() => recoveryAction.current?.()));
  useEffect(() => {
    recoveryAction.current = () => {
      if (auth.session) start("view", true).catch(reportError);
    };
  });

  function reportError(error) {
    if (error.name !== "AbortError") onError(error.message);
  }

  const releaseVideo = useCallback(() => {
    const tracks = new Set([
      ...(media.current?.getTracks() || []),
      ...(video.current?.srcObject?.getTracks() || []),
    ]);
    tracks.forEach((track) => track.stop());
    media.current = null;
    if (video.current) video.current.srcObject = null;
    setPlaying(false);
    setViewerStats(null);
  }, []);

  const stop = useCallback(() => {
    recovery.cancel();
    captureGeneration.current++;
    rtcAbort.current?.abort();
    setConnection("idle");
    const current = peer.current;
    peer.current = null;
    const stopping = current?.stopRemote?.().catch(() => {});
    current?.close();
    releaseVideo();
    return stopping;
  }, [recovery, releaseVideo]);

  useEffect(() => () => { stop(); }, [stop]);

  function clear() {
    stop();
    setDevices([]);
    setDevice("");
  }

  function changeConsent(allowed) {
    setConsent(allowed);
    if (!allowed) stop();
  }

  async function start(role, retry = false) {
    const requested=captureGeneration.current;
    await auth.accessToken();
    if(requested!==captureGeneration.current)return;
    if (!consent)
      throw new Error(
        lang === "en" ? "Confirm consent first." : "Confirmez le consentement.",
      );
    if (!window.RTCPeerConnection)
      throw Error(
        l(
          "WebRTC is unavailable in this browser.",
          "WebRTC est indisponible dans ce navigateur.",
        ),
      );
    const stopping = stop();
    const epoch = captureGeneration.current;
    await stopping;
    if (epoch !== captureGeneration.current) return;
    if (role === "view") recovery.begin(!retry);
    setRole(role);
    setConnection("connecting");
    const negotiation = new AbortController();
    rtcAbort.current = negotiation;
    let captured;
    try {
      if (role === "publish") {
        captured = await navigator.mediaDevices.getUserMedia({
          video: {
            ...(device
              ? { deviceId: { exact: device } }
              : { facingMode: { ideal: facing } }),
            width: { ideal: 960 },
            height: { ideal: 540 },
          },
          audio: false,
        });
        if (epoch !== captureGeneration.current) {
          captured.getTracks().forEach((t) => t.stop());
          return;
        }
        media.current = captured;
        navigator.mediaDevices
          .enumerateDevices()
          .then((all) => {
            if (epoch === captureGeneration.current)
              setDevices(all.filter((d) => d.kind === "videoinput"));
          })
          .catch(() => {});
        video.current.srcObject = captured;
      }
      const generation = auth.generation;
      const connectedPeer = await connect(
        api,
        role,
        captured,
        (stream) => {
          if (epoch === captureGeneration.current && video.current)
            video.current.srcObject = stream;
          else stream.getTracks().forEach((track) => track.stop());
        },
        {
          platform: /Android/i.test(navigator.userAgent) ? "android" : "web",
          rotation,
          mirrored: sourceMirrored,
        },
        negotiation.signal,
      );
      if (
        generation !== auth.generation ||
        epoch !== captureGeneration.current
      ) {
        if (generation === auth.generation) connectedPeer.stopRemote?.().catch(() => {});
        connectedPeer.close();
        captured?.getTracks().forEach((t) => t.stop());
        return;
      }
      peer.current = connectedPeer;
      const pc = connectedPeer;
      pc.onconnectionstatechange = () => {
        if (peer.current !== pc) return;
        const state = pc.connectionState;
        setConnection(state);
        if (state === "connected") recovery.connected();
        if (["failed", "closed", "disconnected"].includes(state)) {
          peer.current = null;
          releaseVideo();
          pc.stopRemote?.().catch(() => {});
          pc.close();
          if (role === "view") recovery.reconnect();
          onError(
            state === "failed"
              ? lang === "en"
                ? "ICE/media connection failed after HTTPS signaling. A relay may be required."
                : "Connexion ICE/media echouee apres HTTPS. Un relais peut etre necessaire."
              : lang === "en"
                ? "Stream disconnected. Start again to reconnect."
                : "Flux deconnecte. Redemarrez pour reconnecter.",
          );
        }
      };
      setConnection(pc.connectionState);
    } catch (e) {
      if (epoch !== captureGeneration.current) return;
      stop();
      if (role === "view" && e.message.includes("HTTP 409")) {
        setConnection("waiting");
        if (auth.session) {
          recovery.begin(false);
          recovery.reconnect();
        }
        return;
      }
      if (e.name === "NotAllowedError")
        throw Error(
          l("Camera access was denied.", "Accès à la caméra refusé."),
        );
      throw e;
    }
  }

  useEffect(() => {
    let stopped = false, inFlight = false;
    let lastCount = 0, lastTime = performance.now(), lastAdvance = lastTime;
    let oldPeer = null;
    async function measure() {
      if (stopped || inFlight) return;
      inFlight = true;
      try {
        if (video.current) video.current.dataset.viewerRecovery = JSON.stringify(recovery.snapshot());
        const pc = peer.current;
        if (!pc) {
          setViewerStats(null);
          return;
        }
        if (pc !== oldPeer) {
          oldPeer = pc;
          lastCount = 0;
          lastTime = performance.now();
          lastAdvance = lastTime;
        }
        const report = await pc.getStats();
        if (stopped || pc !== peer.current) return;
        const inbound = [...report.values()].find((row) =>
          row.type === "inbound-rtp" && (row.kind === "video" || row.mediaType === "video"));
        // An ended RTP receiver may disappear from getStats while ICE still says connected.
        // Keep checking the actual video decoder instead of abandoning the stale-frame timer.
        const quality = video.current?.getVideoPlaybackQuality?.();
        const { decoded, dropped } = decoderCounters(inbound, quality);
        const now = performance.now();
        const hasCount = typeof decoded === "number";
        const advanced = hasCount ? Math.max(0, decoded - lastCount) : 0;
        if (advanced) lastAdvance = now;
        if (now - lastAdvance > 5000 && recovery.active) recovery.reconnect();
        setViewerStats({
          decoded, dropped, age_ms: Math.round(now - lastAdvance),
          fps: hasCount ? Math.round(advanced * 10000 / Math.max(1, now - lastTime)) / 10 : null,
          jitter_seconds: inbound?.jitter ?? null,
        });
        if (hasCount) {
          lastCount = decoded;
          lastTime = now;
        }
      } catch {
        // Stats may become unavailable while the peer closes.
      } finally {
        inFlight = false;
      }
    }
    const timer = setInterval(measure, 1000);
    return () => {
      stopped = true;
      clearInterval(timer);
    };
  }, [recovery]);

  return {
    consent, changeConsent, connection, viewerStats, playing, setPlaying,
    publisher: role === "publish", video, start, stop, clear, devices, device, setDevice,
    facing, setFacing, rotation, setRotation, sourceMirrored, setSourceMirrored,
    previewMirrored, setPreviewMirrored,
  };
}
