import React, { useEffect, useRef, useState } from "react";
import { connect } from "../rtc";
import { AuthSession, requestError } from "../auth";
import { ViewerRecovery, decoderCounters } from "../viewer-recovery";
import { geminiLive } from "../gemini-live";
import { strings, pages, pageIntros } from "../i18n/translations";
import { cameraPhase, viewerPhase, savedCount } from "../pipeline-status";
import { useDashboardRoute } from "./router.js";
import { WorkspaceLayout } from "../layouts/WorkspaceLayout";
import { OverviewPage } from "../pages/OverviewPage";
import { LiveVisionPage } from "../pages/LiveVisionPage";
import { VisualMemoryPage } from "../pages/VisualMemoryPage";
import { AssistantPage } from "../pages/AssistantPage";
import { HistoryPage } from "../pages/HistoryPage";
import { SettingsPage } from "../pages/SettingsPage";
import { AccountPanel } from "../components/settings/AccountPanel";

export function App() {
  const [lang, setLang] = useState(
      localStorage.getItem("wol-language") === "fr" ? "fr" : "en",
    ),
    [token, setToken] = useState(""),
    [email, setEmail] = useState(""),
    [password, setPassword] = useState(""),
    [loginError, setLoginError] = useState(""),
    [signingIn, setSigningIn] = useState(false),
    [environment, setEnvironment] = useState("unverified"),
    [readOnly, setReadOnly] = useState(false),
    [status, setStatus] = useState(null),
    [error, setError] = useState(""),
    [consent, setConsent] = useState(false),
    [query, setQuery] = useState(""),
    [scope, setScope] = useState("auto"),
    [items, setItems] = useState([]),
    [history, setHistory] = useState([]),
    [answer, setAnswer] = useState(""),
    [answerProvider, setAnswerProvider] = useState(""),
    [answerProviderError, setAnswerProviderError] = useState(""),
    [supporting, setSupporting] = useState([]),
    [since, setSince] = useState(""),
    [sessionFilter, setSessionFilter] = useState(""),
    [sessions, setSessions] = useState([]),
    [until, setUntil] = useState(""),
    [facing, setFacing] = useState("environment"),
    [rotation, setRotation] = useState(0),
    [sourceMirrored, setSourceMirrored] = useState(false),
    [previewMirrored, setPreviewMirrored] = useState(false),
    [connection, setConnection] = useState("idle"),
    [conversation, setConversation] = useState("idle"),
    [speechConsent, setSpeechConsent] = useState(false);
  const { page, observation, go } = useDashboardRoute();
  const [config, setConfig] = useState(null),
    [backend, setBackend] = useState(false),
    [term, setTerm] = useState(""),
    [object, setObject] = useState(""),
    [historyTerm, setHistoryTerm] = useState(""),
    [large, setLarge] = useState(localStorage.getItem("wol-large") === "true"),
    [contrast, setContrast] = useState(
      localStorage.getItem("wol-contrast") === "true",
    ),
    [waiting, setWaiting] = useState(false);
  const [cloudImages,setCloudImages]=useState(false);
  const [alertsEnabled,setAlertsEnabled]=useState(false), [alertText,setAlertText]=useState('');
  const alertAbort=useRef(null);
  const l = (en, fr) => (lang === "en" ? en : fr);
  const unknown = l("Unavailable", "Indisponible");
  const [latest, setLatest] = useState(null);
  const [viewerStats,setViewerStats]=useState(null);
  const [playing, setPlaying] = useState(false),
    [role, setRole] = useState(null),
    [devices, setDevices] = useState([]),
    [device, setDevice] = useState(""),
    [asked, setAsked] = useState("");
  const publisher = role === "publish";
  const intros = pageIntros(l);
  const voiceAbort = useRef();
  const speechGeneration = useRef(0);
  const captureGeneration = useRef(0);
  const rtcAbort = useRef();
  const video = useRef(),
    peer = useRef(),
    media = useRef();
  const recoveryAction=useRef();
  const viewerRecovery=useRef();
  if(!viewerRecovery.current)viewerRecovery.current=new ViewerRecovery(()=>recoveryAction.current?.());
  recoveryAction.current=()=>{if(auth.current?.session)run(()=>start('view',true));};
  const t = strings[lang];
  const auth = useRef(null);
  if (!auth.current)
    auth.current = new AuthSession(window.fetch.bind(window), (session) => {
      setToken(session?.access_token || "");
      if (!session) {
        stop();
        setAsked("");
        setDevices([]);
        setDevice("");
        setItems([]);
        setLatest(null);
        setTerm("");
        setSince("");
        setUntil("");
        setHistoryTerm("");
        setObject("");
        setSessionFilter("");
        setSessions([]);
        setHistory([]);
        setStatus(null);
        setAnswer("");
        setAnswerProvider("");
        setAnswerProviderError("");
        setSupporting([]);
        setQuery("");
      }
    });
  useEffect(() => {
    let active = true;
    let timer;
    const controller = new AbortController();
    const refresh = () => fetch("/api/config", { signal: controller.signal, cache: "no-store" })
      .then(async (response) => {
        if (!response.ok) throw Error();
        return response.json();
      })
      .then((config) => {
        if (active) {
          setConfig(config);
          setBackend(config.processing_available !== false);
        }
        if (active)
          setEnvironment(config.deployment_environment || "unverified");
        if (active) setReadOnly(config.read_only === true);
        if (active && !config.supabase_configured)
          setError("Supabase is not configured / Supabase non configuré.");
      })
      .catch(() => {
        if (active) {
          setBackend(false);
          setReadOnly(true);
          setStatus(null);
        }
      })
      .finally(() => {
        if (active) timer = setTimeout(refresh, 15000);
      });
    refresh();
    return () => {
      active = false;
      clearTimeout(timer);
      controller.abort();
    };
  }, []);
  async function api(path, options = {}) {
    const accessToken = await auth.current.accessToken();
    const generation = auth.current.generation;
    const response = await fetch("/api" + path, {
      ...options,
      headers: {
        "Content-Type": "application/json",
        Authorization: "Bearer " + accessToken,
        ...options.headers,
      },
    });
    if (!response.ok) {
      const failure = await response.json().catch(() => ({}));
      throw requestError("/api" + path, response.status, failure.detail);
    }
    const data = await response.json();
    if (generation !== auth.current.generation)
      throw new Error("AUTH_SESSION_CHANGED");
    return data;
  }
  async function run(action) {
    setError("");
    try {
      await action();
    } catch (e) {
      if (e.name === "AbortError") return;
      setError(e.message);
      setConversation("idle");
    }
  }
  async function refresh() {
    if (backend) setStatus(await api("/status"));
    const rows = await api("/observations");
    setItems(rows);
    setLatest(rows[0] ?? null);
    setHistory(await api("/questions"));
  }
  function stop() {
    viewerRecovery.current.cancel();
    speechGeneration.current++;
    captureGeneration.current++;
    rtcAbort.current?.abort();
    setPlaying(false);
    setConnection("idle");
    setConversation("idle");
    const stopping=peer.current?.stopRemote?.().catch(() => {});
    peer.current?.close();
    peer.current = null;
    media.current?.getTracks().forEach((t) => t.stop());
    media.current = null;
    if (video.current) video.current.srcObject = null;
    voiceAbort.current?.abort();
    return stopping;
  }
  async function start(role,retry=false) {
    const requested=captureGeneration.current;
    await auth.current.accessToken();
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
    await stop();
    if(role==='view')viewerRecovery.current.begin(!retry);
    setRole(role);
    setConnection("connecting");
    const epoch = captureGeneration.current;
    const negotiation=new AbortController();rtcAbort.current=negotiation;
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
      const generation = auth.current.generation;
      const connectedPeer = await connect(
        api,
        role,
        captured,
        (stream) => {
          if (epoch === captureGeneration.current)
            video.current.srcObject = stream;
        },
        {
          platform: /Android/i.test(navigator.userAgent) ? "android" : "web",
          rotation,
          mirrored: sourceMirrored,
        },
        negotiation.signal,
      );
      if (
        generation !== auth.current.generation ||
        epoch !== captureGeneration.current
      ) {
        connectedPeer.close();
        captured?.getTracks().forEach((t) => t.stop());
        return;
      }
      peer.current = connectedPeer;
      const pc = connectedPeer;
      pc.onconnectionstatechange = () => {
        if (peer.current !== pc) return;
        setConnection(pc.connectionState);
        if(pc.connectionState==='connected')viewerRecovery.current.connected();
        if (["failed", "closed", "disconnected"].includes(pc.connectionState)) {
          peer.current=null;
          video.current?.srcObject?.getTracks().forEach(track=>track.stop());
          if(video.current)video.current.srcObject=null;
          setPlaying(false);setViewerStats(null);
          pc.stopRemote?.().catch(()=>{});pc.close();
          if(role==='view')viewerRecovery.current.reconnect();
          media.current?.getTracks().forEach((track) => track.stop());
          setError(
            pc.connectionState === "failed"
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
      if (epoch === captureGeneration.current) stop();
      if (role === "view" && e.message.includes("HTTP 409")) {
        setConnection("waiting");
        if(auth.current.session){viewerRecovery.current.begin(false);viewerRecovery.current.reconnect();}
        return;
      }
      if (e.name === "NotAllowedError")
        throw Error(
          l("Camera access was denied.", "Accès à la caméra refusé."),
        );
      throw e;
    }
  }
  async function ask(question = query) {
    const epoch = ++speechGeneration.current;
    alertAbort.current?.abort();
    voiceAbort.current?.abort();
    setAsked(question);
    setAnswer("");
    setSupporting([]);
    setAnswerProvider("");
    setAnswerProviderError("");
    setConversation("thinking");
    const controller = new AbortController();
    voiceAbort.current = controller;
    const result = await api("/ask", {
      method: "POST", signal: controller.signal,
      body: JSON.stringify({ question, language: lang, scope, allow_cloud_images:cloudImages, ...(scope === "memory" && sessionFilter ? {session_id: sessionFilter} : {}) }),
    });
    if (epoch !== speechGeneration.current) return;
    setAnswer(result.answer);
    setAnswerProvider(result.provider || "not-reported");
    setAnswerProviderError(result.provider_error || result.history_error || "");
    setSupporting(result.supporting_observations || []);
    setHistory(await api("/questions"));
    setConversation("idle");
  }
  async function listen() {
    const epoch=++speechGeneration.current;
    if(!speechConsent)throw Error("Microphone consent required / Consentement du microphone requis");
    voiceAbort.current?.abort();
    const controller=new AbortController();voiceAbort.current=controller;
    await geminiLive(auth.current,lang,controller.signal,setConversation,(result)=>{
      if(epoch!==speechGeneration.current)return;
      setAsked(result.question);setAnswer(result.answer);setAnswerProvider(result.provider);setAnswerProviderError("");
      run(async()=>setHistory(await api("/questions")));
    },cloudImages,scope === "memory" ? sessionFilter || null : null);
  }
  useEffect(()=>{
    let stopped=false,inFlight=false,lastCount=0,lastTime=performance.now(),lastAdvance=null,oldPeer=null;
    async function measure(){
      if(stopped||inFlight)return;inFlight=true;
      try{
        if(video.current)video.current.dataset.viewerRecovery=JSON.stringify(viewerRecovery.current.snapshot());
        const pc=peer.current;if(!pc){if(!stopped)setViewerStats(null);return;}
        if(pc!==oldPeer){oldPeer=pc;lastCount=0;lastTime=performance.now();lastAdvance=lastTime;}
        const report=await pc.getStats();if(stopped||pc!==peer.current)return;
        const inbound=[...report.values()].find(row=>row.type==='inbound-rtp'&&(row.kind==='video'||row.mediaType==='video'));
        // An ended RTP receiver may disappear from getStats while ICE still says connected.
        // Keep checking the actual video decoder instead of abandoning the stale-frame timer.
        const quality=video.current?.getVideoPlaybackQuality?.();
        const counters=decoderCounters(inbound,quality);
        const now=performance.now(),count=counters.decoded;
        if(typeof count!=='number'){if(now-lastAdvance>5000)viewerRecovery.current.reconnect();setViewerStats({decoded:null,fps:null,age_ms:Math.round(now-lastAdvance),dropped:null});return;}
        const advanced=Math.max(0,count-lastCount);if(advanced)lastAdvance=now;
        if(lastAdvance!==null&&now-lastAdvance>5000&&viewerRecovery.current.active)viewerRecovery.current.reconnect();
        setViewerStats({decoded:count,fps:Math.round(advanced*10000/Math.max(1,now-lastTime))/10,age_ms:Math.round(now-lastAdvance),dropped:counters.dropped,jitter_seconds:inbound?.jitter??null});
        lastCount=count;lastTime=now;
      }catch{/* Availability is unknown when a peer is closing. */}finally{inFlight=false;}
    }
    const timer=setInterval(measure,1000);return()=>{stopped=true;clearInterval(timer);};
  },[]);
  useEffect(() => {
    document.documentElement.lang = lang;
    localStorage.setItem("wol-language", lang);
  }, [lang]);
  useEffect(() => () => stop(), []);
  useEffect(() => {
    if (!token || !backend) return;
    let disposed = false, timer, inFlight=false;
    const controller=new AbortController();
    async function poll() {
      if(disposed || inFlight)return;
      inFlight=true;
      try {
        if (!document.hidden) {
          const next = await api("/status",{signal:controller.signal});
          if (!disposed) setStatus(next);
          if (!disposed && [0,1,2].includes(page)) {
            const params = page===2 ? new URLSearchParams({...(term?{q:term}:{}),...(since?{since:new Date(since).toISOString()}:{}),...(until?{until:new Date(until).toISOString()}:{}),...(object?{label:object}:{}),...(sessionFilter?{session_id:sessionFilter}:{})}) : new URLSearchParams();
            const rows=await api('/observations'+(params.size?'?'+params.toString():''),{signal:controller.signal});
            if (!disposed) {setItems(rows);if(page!==2 || !params.size)setLatest(rows[0]??null);}
          }
          if (!disposed && page === 4) {
            const rows = await api("/questions",{signal:controller.signal});
            if (!disposed) setHistory(rows);
          }
        }
      } catch (e) {
        if (!disposed) {
          setStatus(null);
          setError(e.message);
        }
      } finally {
        inFlight=false;
        if (!disposed) timer = setTimeout(poll, 3000);
      }
    }
    timer=setTimeout(poll,page===2?250:0);
    const visible=()=>{if(!document.hidden){clearTimeout(timer);timer=setTimeout(poll,0);}};
    document.addEventListener('visibilitychange',visible);
    return () => {
      disposed = true;
      clearTimeout(timer);
      document.removeEventListener('visibilitychange',visible);
      controller.abort();
    };
  }, [token, page, backend, term, since, until, object, sessionFilter]);
  useEffect(()=>{
    if(!alertsEnabled || !token || !backend || readOnly)return;
    let stopped=false,timer;
    const controller=new AbortController();alertAbort.current=controller;
    async function poll(){
      try{
        if(!document.hidden){
          const data=await api('/alerts',{method:'POST',signal:controller.signal,body:JSON.stringify({enabled:true,language:lang,audio:true})});
          if(!stopped && data.event){
            setAlertText(data.event.text+(data.event.audio_status ? ` (${data.event.audio_status})` : ''));
          }
        }
      }catch(error){if(!stopped && error.name!=='AbortError')setAlertText(error.message);}
      finally{if(!stopped)timer=setTimeout(poll,500);}
    }
    poll();return()=>{stopped=true;controller.abort();clearTimeout(timer);};
  },[alertsEnabled,token,backend,readOnly,lang,conversation]);
  useEffect(()=>{
    if(!alertsEnabled || !token){if(!token){setAlertsEnabled(false);setCloudImages(false);}alertAbort.current?.abort();}
  },[alertsEnabled,token]);
  useEffect(()=>()=>{alertAbort.current?.abort();},[]);
  const names = pages[lang];
  const idle = l("Standby", "En attente");
  const phase = cameraPhase(status);
  const cameraLabel = {live:l('Receiving video','Vidéo reçue'), connecting:l('Connecting','Connexion'), stale:l('Video stale','Vidéo périmée'), idle, unknown}[phase];
  const viewing = viewerPhase(connection, viewerStats);
  const viewerLabel = {live:l('Playing live','Lecture en direct'), stale:l('Playback stale','Lecture périmée'), waiting_frames:l('Waiting for frames','En attente des images'), connecting:l('Connecting','Connexion'), idle}[viewing];
  const totalSaved = savedCount(status);

  const signIn = (event) => {
    event.preventDefault();
    if (signingIn) return;
    setLoginError("");
    setSigningIn(true);
    run(async () => {
      try {
        await auth.current.signIn(email, password);
        await refresh();
      } catch (failure) {
        setLoginError(failure.message);
        throw failure;
      } finally {
        setSigningIn(false);
        setPassword("");
      }
    });
  };
  function stopVoice() {
    speechGeneration.current++;
    voiceAbort.current?.abort();
    setConversation("idle");
  }
  function changeSpeechConsent(allowed) {
    setSpeechConsent(allowed);
    if (!allowed) stopVoice();
  }
  function setAnnouncements(enabled) {
    setAlertsEnabled(enabled);
    setAlertText("");
  }
  function skipToWorkspace(event) {
    event.preventDefault();
    document.getElementById("workspace")?.focus();
  }

  return (
    <WorkspaceLayout {...{l, lang, setLang, names, page, go, intros, large, contrast, error, status, skipToWorkspace}}>
      {page === 0 && <OverviewPage {...{l, lang, names, token, email, config, backend, status, latest, go, cameraLabel, phase, viewerLabel, viewing, viewerStats, totalSaved, idle, unknown}} />}
      <AccountPanel hidden={page !== 5 && page !== 0} {...{lang, l, t, environment, readOnly, token, email, password, loginError, signingIn, setEmail, setPassword, signIn, config, connection, status}}
        signOut={() => run(() => auth.current.signOut())} refresh={() => run(refresh)} />
      {page === 5 && <SettingsPage {...{l, token, backend, readOnly, alertsEnabled, setAnnouncements, alertText, large, setLarge, contrast, setContrast, go}} />}
        {config?.processing_available === false && (
          <p className="notice">
            {l(
              "Production dashboard online. The processing server is offline; live vision, semantic search and AI are unavailable. Private memory supports keyword search.",
              "Tableau de bord en ligne. Le serveur de traitement est hors ligne ; le direct, la recherche sémantique et l’IA sont indisponibles. La mémoire privée reste consultable par mots-clés.",
            )}
          </p>
        )}
      <LiveVisionPage active={page === 1} {...{l, lang, t, video, role, playing, setPlaying, previewMirrored, connection, status, viewerStats, cloudImages, devices, device, setDevice, latest, consent, setConsent, stop, facing, setFacing, rotation, setRotation, setPreviewMirrored, sourceMirrored, setSourceMirrored, token, backend, readOnly, run, start, refresh, publisher}} />
      <AssistantPage active={page === 3} {...{l, lang, t, query, setQuery, scope, setScope, cloudImages, setCloudImages, token, readOnly, status, config, speechConsent, changeSpeechConsent, conversation, backend, run, listen, ask, stopVoice, asked, answer, answerProvider, answerProviderError, supporting}} />
      <VisualMemoryPage active={page === 2} {...{observation, l, lang, t, backend, sessionFilter, setSessionFilter, run, setSessions, api, sessions, setItems, term, setTerm, object, setObject, since, setSince, until, setUntil, token, waiting, setWaiting, items, readOnly, refresh}} />
      <HistoryPage active={page === 4} {...{l, lang, t, historyTerm, setHistoryTerm, history}} />
    </WorkspaceLayout>
  );
}
