import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { connect } from "./rtc";
import { AuthSession, requestError } from "./auth";
import { ViewerRecovery, decoderCounters } from "./viewer-recovery";
import { geminiLive } from "./gemini-live";
import { Icon, Signal, Metric, pages } from "./workspace";
import { cameraPhase, viewerPhase, savedCount } from "./pipeline-status";
import { detectionSource } from "./detection-source";
import "./style.css";

const strings = {
  en: {
    slogan: "See through AI. Understand through sound.",
    email: "Email",
    password: "Password",
    signIn: "Sign in with Supabase",
    signOut: "Sign out",
    join: "Connect",
    camera: "Start camera",
    view: "Watch live",
    stop: "Stop",
    ask: "Ask",
    listen: "Speak question",
    search: "Search memory",
    current: "Current scene",
    memory: "Past observations",
    timeline: "Visual memory",
    questions: "Questions and answers",
    remove: "Delete",
    consent: "I have consent from people visible in this session.",
    warning:
      "This assistant cannot assess safety and does not replace a white cane or guide dog.",
    offline: "Disconnected",
    query: "Question or search text",
    since: "From",
    until: "Until",
  },
  fr: {
    slogan: "Voyez grâce à l’IA. Comprenez grâce au son.",
    email: "E-mail",
    password: "Mot de passe",
    signIn: "Connexion Supabase",
    signOut: "Déconnexion",
    join: "Connexion",
    camera: "Démarrer la caméra",
    view: "Voir le direct",
    stop: "Arrêter",
    ask: "Demander",
    listen: "Dicter la question",
    search: "Chercher en mémoire",
    current: "Scène actuelle",
    memory: "Observations passées",
    timeline: "Mémoire visuelle",
    questions: "Questions et réponses",
    remove: "Supprimer",
    consent: "Les personnes visibles ont consenti à cette session.",
    warning:
      "Cet assistant ne peut pas évaluer la sécurité et ne remplace pas une canne blanche ou un chien guide.",
    offline: "Déconnecté",
    query: "Question ou texte à chercher",
    since: "Depuis",
    until: "Jusqu’à",
  },
};

function App() {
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
  const [page, setPage] = useState(0),
    [config, setConfig] = useState(null),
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
  const intros = [
    "",
    l(
      "Connect a camera or watch a private stream from your Quest.",
      "Connectez une caméra ou regardez le flux privé de votre Quest.",
    ),
    l(
      "Find a sign, an object or a moment you saved.",
      "Retrouvez un panneau, un objet ou un moment enregistré.",
    ),
    l(
      "Ask about what is in front of you or something you saw earlier.",
      "Posez une question sur la scène actuelle ou un souvenir.",
    ),
    l(
      "Revisit questions and the evidence behind each answer.",
      "Retrouvez vos questions et les observations associées.",
    ),
    l(
      "Manage your account, accessibility and local preferences.",
      "Gérez votre compte, l’accessibilité et vos préférences locales.",
    ),
  ];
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
  const go = (i) => {
    setPage(i);
    requestAnimationFrame(() => document.querySelector("main h1")?.focus());
  };
  return (
    <div
      className={
        "shell" + (large ? " large" : "") + (contrast ? " contrast" : "")
      }
    >
      <a className="skip" href="#workspace">
        {l("Skip to workspace", "Aller au contenu")}
      </a>
      <aside>
        <div className="brand">
          <Icon id="brand" />
          WorldOutLoud
        </div>
        <small>{l("WORKSPACE", "ESPACE DE TRAVAIL")}</small>
        <nav aria-label={l("Workspace", "Espace de travail")}>
          {names.map((n, i) => (
            <button
              key={i}
              aria-current={page === i ? "page" : undefined}
              onClick={() => go(i)}
            >
              <Icon id={i} />
              {n}
            </button>
          ))}
        </nav>
        <div className="railfoot">
          WorldOutLoud <span> / </span> Studio
        </div>
      </aside>
      <main id="workspace">
        <header>
          <span className="crumb">Studio / {names[page]}</span>
          <label className="language">
            <span className="sr">Language / Langue</span>
            <select value={lang} onChange={(e) => setLang(e.target.value)}>
              <option value="en">English</option>
              <option value="fr">Français</option>
            </select>
          </label>
        </header>
        <div className="kicker">
          {l("FIELD CONSOLE", "CONSOLE DE TERRAIN")} <b>/ 0{page + 1}</b>
        </div>
        <h1 tabIndex="-1">{names[page]}</h1>
        {page !== 0 && <p className="intro">{intros[page]}</p>}
        {error && (
          <p className="notice" role="alert">
            {error}
          </p>
        )}
        {status?.metrics?.memory_error === 'SUPABASE_QUOTA' && (
          <p className="notice storage-warning" role="status">
            <strong>{l('New memory saves are paused.','Les nouveaux enregistrements sont suspendus.')}</strong>{' '}
            {l('Supabase rejected a storage reservation. Existing memories remain available; live video and voice can continue. No records have been deleted.', 'Supabase a refusé une réservation de stockage. Les souvenirs existants restent disponibles ; la vidéo et la voix peuvent continuer. Aucun enregistrement n’a été supprimé.')}
          </p>
        )}
        {page === 0 && (
          <>
            <div className="hero">
              <div>
                <small>WORLDOUTLOUD / VISION + AUDIO</small>
                <h2>
                  {l("See through AI.", "Voyez grâce à l’IA.")}
                  <br />
                  <em>
                    {l("Understand through sound.", "Comprenez grâce au son.")}
                  </em>
                </h2>
                <p>
                  {token
                    ? l("Welcome, ", "Bienvenue, ") + email
                    : l(
                        "Your space for live vision, visual memory and spoken answers.",
                        "Votre espace de vision en direct, de mémoire visuelle et de réponses vocales.",
                      )}
                </p>
                <button onClick={() => go(1)}>{names[1]} →</button>
              </div>
              <Signal />
            </div>
            <h2>{l("System overview", "État du système")}</h2>
            <div className="metrics">
              {[
                [
                  names[1],
                  cameraLabel,
                  1,
                  status ? `${status.pipeline?.transport?.fps ?? 0} FPS · ${status.metrics?.received ?? 0} ${l('received','reçues')}` : l('Awaiting camera status','En attente de la caméra'),
                  phase === 'live' ? 'live' : phase === 'stale' ? 'warning' : 'neutral',
                ],
                [
                  l("Processing server", "Serveur de traitement"),
                  status ? l("Connected", "Connecté") : backend ? l('Awaiting status','En attente') : l('Laptop required','Ordinateur requis'),
                  0,
                ],
                [
                  "Supabase",
                  token
                    ? l("Signed in", "Connecté")
                    : config?.supabase_configured
                      ? l("Configured", "Configuré")
                      : unknown,
                  2,
                ],
                [
                  l("AI processing", "Traitement IA"),
                  status
                    ? `OCR ${status.ocr ? "✓" : "–"} · YOLO ${status.detector ? "✓" : "–"}`
                    : unknown,
                  3,
                ],
                [
                  l("Live viewer", "Lecteur en direct"),
                  viewerLabel,
                  4,
                  viewing === 'live' ? `${viewerStats?.fps ?? '—'} FPS` : l('Decoded frames confirm playback','Les images décodées confirment la lecture'),
                  viewing === 'live' ? 'live' : viewing === 'stale' ? 'warning' : 'neutral',
                ],
                [names[2], totalSaved ?? '—', 2, l('Saved observations in your account','Observations enregistrées dans votre compte')],
                [l('Voice conversation','Conversation vocale'), status?.pipeline?.voice?.active ? l('Active','Active') : idle, 3],
              ].map(([name, value, id, detail, tone]) => (
                <Metric key={name} {...{ name, value, id, detail, tone }} />
              ))}
            </div>
            <div className="summary">
              <div>
                <small>{names[2]}</small>
                <h3>
                  {latest
                    ? new Date(latest.timestamp).toLocaleString(lang)
                    : l("No observation loaded", "Aucune observation chargée")}
                </h3>
                <p>
                  {latest?.objects?.map((o) => o.label).join(" · ") ||
                    l(
                      "Saved observations appear here when available.",
                      "Les observations enregistrées apparaîtront ici.",
                    )}
                </p>
              </div>
              <button onClick={() => go(2)}>{names[2]} →</button>
            </div>
          </>
        )}
        <div hidden={page !== 5 && page !== 0}>
          <p className="notice" role="status">
            {environment === "disposable"
              ? lang === "en"
                ? "Disposable test environment — use a disposable test account. Your production account is separate."
                : "Environnement de test jetable — utilisez un compte de test. Votre compte de production est distinct."
              : environment === "production"
                ? lang === "en"
                  ? "Production environment — use your production WorldOutLoud account."
                  : "Environnement de production — utilisez votre compte WorldOutLoud de production."
                : lang === "en"
                  ? "Account environment unverified — confirm the Supabase project before signing in."
                  : "Environnement du compte non verifie — verifiez le projet Supabase avant la connexion."}
          </p>
          {readOnly && (
            <p role="status">
              {lang === "en"
                ? "Read-only memory: sign-in and search are available; uploads and changes are disabled."
                : "Mémoire en lecture seule : connexion et recherche disponibles ; envois et modifications desactives."}
            </p>
          )}
          <p>{t.warning}</p>
          <p>
            {lang === "en"
              ? "Only selected images are stored privately in Supabase. Default retention: 24 hours. Deletion hides an image immediately; physical cleanup is asynchronous."
              : "Seules les images s\u00e9lectionn\u00e9es sont stock\u00e9es en priv\u00e9 dans Supabase. Conservation : 24 heures. La suppression masque imm\u00e9diatement l\u2019image ; le nettoyage physique est asynchrone."}
          </p>
          <section className="connection">
            <h2>{l("Your account", "Votre compte")}</h2>
            {!token ? (
              <form
                onSubmit={(e) => {
                  e.preventDefault();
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
                }}
              >
                <label>
                  {t.email}
                  <input
                    type="email"
                    autoComplete="username"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    required
                  />
                </label>
                <label>
                  {t.password}
                  <input
                    type="password"
                    autoComplete="current-password"
                    aria-describedby={loginError ? "login-error" : undefined}
                    aria-invalid={Boolean(loginError)}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    required
                  />
                </label>
                {loginError && <p id="login-error" role="alert" className="error">{loginError}</p>}
                <button type="submit" disabled={signingIn || !config?.supabase_configured}>
                  {t.signIn}
                </button>
              </form>
            ) : (
              <>
                <p>{email}</p>
                <button onClick={() => run(() => auth.current.signOut())}>
                  {t.signOut}
                </button>
                <button onClick={() => run(refresh)}>{t.join}</button>
              </>
            )}
            <div role="status">
              <p>
                {token
                  ? lang === "en"
                    ? "Signed in"
                    : "Connect\u00e9"
                  : t.offline}{" "}
                / {connection}
              </p>
              {status && (
                <p>
                  {lang === "en"
                    ? "Received / Saved"
                    : "Re\u00e7ues / Enregistr\u00e9es"}
                  : {status.metrics.received} / {status.metrics.saved} / OCR:{" "}
                  {status.ocr ? "ON" : "OFF"} / YOLO:{" "}
                  {status.detector ? "ON" : "OFF"}
                </p>
              )}
              {status?.metrics.memory_error && (
                <p role="alert">{status.metrics.memory_error}</p>
              )}
              {status?.cleanup_error && (
                <p>
                  {status.cleanup_error === "SUPABASE_CLEANUP_DISABLED"
                    ? lang === "en"
                      ? "Read-only diagnostics: scheduled cleanup is disabled."
                      : "Diagnostic en lecture seule : nettoyage automatique d\u00e9sactiv\u00e9."
                    : status.cleanup_error}
                </p>
              )}
              {status && (
                <details>
                  <summary>
                    {lang === "en"
                      ? "Developer diagnostics"
                      : "Diagnostic technique"}
                  </summary>
                  <pre>{JSON.stringify(status.metrics, null, 2)}</pre>
                </details>
              )}
            </div>
          </section>
        </div>
        {page === 5 && (
          <section>
            <label className="consent">
              <input type="checkbox" checked={alertsEnabled} disabled={!token || !backend || readOnly}
                onChange={event=>run(async()=>{
                  setAlertsEnabled(event.target.checked);setAlertText('');
                })}/>
              {l('Experimental camera-view object announcements','Annonces expérimentales des objets visibles')}
            </label>
            <p>{l('Off by default; confirmed chair, bottle, backpack or laptop only. No navigation or safety advice.','Désactivé par défaut ; chaise, bouteille, sac ou ordinateur confirmés uniquement. Aucune indication de sécurité.')}</p>
            {alertText && <p role="status">{alertText}</p>}
            <h2>{l("Display preferences", "Préférences d’affichage")}</h2>
            <p>
              {l(
                "Saved in this browser only.",
                "Enregistrées dans ce navigateur uniquement.",
              )}
            </p>
            {[
              [large, setLarge, "wol-large", l("Larger text", "Texte agrandi")],
              [
                contrast,
                setContrast,
                "wol-contrast",
                l("High contrast", "Contraste élevé"),
              ],
            ].map(([v, set, k, label]) => (
              <label className="consent" key={k}>
                <input
                  type="checkbox"
                  checked={v}
                  onChange={(e) => {
                    set(e.target.checked);
                    localStorage.setItem(k, String(e.target.checked));
                  }}
                />
                {label}
              </label>
            ))}
            <button onClick={() => go(1)}>
              {l("Camera preferences", "Préférences caméra")}
            </button>{" "}
            <button onClick={() => go(3)}>
              {l("Speech preferences", "Préférences vocales")}
            </button>
          </section>
        )}
        {config?.processing_available === false && (
          <p className="notice">
            {l(
              "Production dashboard online. The processing server is offline; live vision, semantic search and AI are unavailable. Private memory supports keyword search.",
              "Tableau de bord en ligne. Le serveur de traitement est hors ligne ; le direct, la recherche sémantique et l’IA sont indisponibles. La mémoire privée reste consultable par mots-clés.",
            )}
          </p>
        )}
        <section hidden={page !== 1}>
          <h2>
            {lang === "en" ? "Live surroundings" : "Environnement en direct"}
          </h2>
          <div className="monitor">
            {" "}
            <video
              onPlaying={() => setPlaying(true)}
              onWaiting={() => setPlaying(false)}
              onEmptied={() => setPlaying(false)}
              className={previewMirrored ? "mirrored-preview" : ""}
              ref={video}
              autoPlay
              playsInline
              muted
              aria-label={lang === "en" ? "Live camera" : "Caméra en direct"}
            />
            {!playing && (
              <div className="empty">
                <Icon id={1} />
                <strong>
                  {connection === "waiting"
                    ? l(
                        "No live camera for this account",
                        "Aucune caméra pour ce compte",
                      )
                    : connection === "connecting"
                      ? l("Connecting…", "Connexion…")
                      : l("Waiting for video", "En attente de vidéo")}
                </strong>
                <span>
                  {l(
                    "Start a camera or watch your authenticated Quest publisher.",
                    "Démarrez une caméra ou regardez le flux de votre Quest connecté.",
                  )}
                </span>
              </div>
            )}
            {playing && (
              <b className="live">
                {publisher && connection !== "connected"
                  ? l("LOCAL PREVIEW", "APERÇU LOCAL")
                  : l("LIVE", "DIRECT")}
              </b>
            )}
          </div>
          <div className="telemetry">
            <span>WebRTC · {connection}</span>
            <span>
              {l("Received frames", "Images reçues")} ·{" "}
              {status?.metrics?.received ?? "—"}
            </span>
            <span>
              {l("Saved frames", "Images enregistrées")} ·{" "}
              {status?.metrics?.saved ?? "—"}
            </span>
          </div>
          <div className="telemetry" role="status">
            <span>{l('Quest capture FPS','FPS capture Quest')}: {status?.pipeline?.capture?.age_ms < 5000 ? status.pipeline.capture.capture_fps : '?'}</span>
            <span>{l('Transport FPS','FPS transport')}: {status?.pipeline?.transport?.fps ?? '?'}</span>
            <span>{l('Frame age (ms)','Âge de l’image (ms)')}: {status?.frame_age_ms ?? '?'}</span>
            <span>{l('Stored observations (database)','Observations stockées (base)')}: {status?.pipeline?.storage?.total_ready ?? '?'}</span>
            <span>{l('Processed / skipped','Traitées / ignorées')}: {status?.pipeline?.processing?.processed ?? '?'} / {status?.pipeline?.processing?.skipped ?? '?'}</span>
            <span>{l('Viewer decoded / FPS / dropped','Images décodées / FPS / pertes')}: {viewerStats?.decoded ?? '?'} / {viewerStats?.fps ?? '?'} / {viewerStats?.dropped ?? '?'}</span>
            <span>{l('Viewer last decoded frame (ms)','Dernière image décodée (ms)')}: {viewerStats?.age_ms ?? '?'}</span>
            <span>{l('Cloud visual context','Contexte visuel cloud')}: {status?.pipeline?.voice?.visual_context ?? (cloudImages ? 'ready after voice starts' : 'consent required')}</span>
          </div>
          {devices.length > 0 && (
            <label>
              {l("Camera device", "Appareil caméra")}
              <select
                value={device}
                onChange={(e) => setDevice(e.target.value)}
              >
                <option value="">{l("Automatic", "Automatique")}</option>
                {devices.map((d, i) => (
                  <option key={d.deviceId} value={d.deviceId}>
                    {d.label || `Camera ${i + 1}`}
                  </option>
                ))}
              </select>
            </label>
          )}
          {latest?.text && (
            <details>
              <summary>
                {l("Latest saved OCR", "Dernier texte enregistré")}
              </summary>
              <time>{new Date(latest.timestamp).toLocaleString(lang)}</time>
              <p>{latest.text}</p>
            </details>
          )}
          {status?.quest_observation && <p className="intro">Quest YOLOv9t · {new Date(status.quest_observation.camera_timestamp).toLocaleTimeString(lang)} · {l('Headset snapshot; not aligned to this viewer frame','Capture du casque ; non alignée sur cette image du lecteur')}</p>}
          {status?.quest_observation?.surface_ahead && (
            <p>
              {status.quest_observation.surface_ahead.distance_m == null
                ? l("Surface ahead: distance unavailable", "Surface devant vous : distance indisponible")
                : l("Surface ahead", "Surface devant vous") + " · ≈ " +
                  new Intl.NumberFormat(lang, { maximumFractionDigits: 1 }).format(status.quest_observation.surface_ahead.distance_m) + " m"}
            </p>
          )}
          {status?.quest_observation?.objects?.map((o, i) => (
            <span className="chip" key={i}>
              {detectionSource(o.source,lang)} · {o.label} · {Math.round(o.confidence * 100)}%{" "}
              {o.distance_m != null ? l(`surface ~${o.distance_m} m`, `surface ~${o.distance_m} m`) : o.distance_status === 'camera_moved_since_capture' ? l('hold still','restez immobile') : l('distance uncertain','distance incertaine')}
            </span>
          ))}
          <label className="consent">
            <input
              type="checkbox"
              checked={consent}
              onChange={(e) => {
                setConsent(e.target.checked);
                if (!e.target.checked) stop();
              }}
            />
            {t.consent}
          </label>
          <label>
            {lang === "en" ? "Camera" : "Cam\u00e9ra"}
            <select
              value={facing}
              onChange={(e) => {
                stop();
                setFacing(e.target.value);
                setPreviewMirrored(e.target.value === "user");
              }}
            >
              <option value="environment">
                {lang === "en"
                  ? "Rear / environment"
                  : "Arri\u00e8re / environnement"}
              </option>
              <option value="user">
                {lang === "en" ? "Front / webcam" : "Avant / webcam"}
              </option>
            </select>
          </label>
          <label className="consent">
            <input
              type="checkbox"
              checked={previewMirrored}
              onChange={(e) => setPreviewMirrored(e.target.checked)}
            />
            {lang === "en"
              ? "Mirror preview only"
              : "Miroir de l\u2019aper\u00e7u uniquement"}
          </label>
          <details>
            <summary>
              {lang === "en"
                ? "Source orientation correction"
                : "Correction de l\u2019orientation source"}
            </summary>
            <p>
              {lang === "en"
                ? "Usually leave at 0 degrees and unmirrored. Stop and restart after changing. Preview mirroring never changes analysis pixels."
                : "Normalement 0 degrees et sans miroir. Arr\u00eatez puis red\u00e9marrez apr\u00e8s modification. Le miroir de l\u2019aper\u00e7u ne modifie pas l\u2019analyse."}
            </p>
            <label>
              Rotation
              <select
                value={rotation}
                onChange={(e) => setRotation(Number(e.target.value))}
              >
                {[0, 90, 180, 270].map((v) => (
                  <option key={v} value={v}>
                    {v} degrees
                  </option>
                ))}
              </select>
            </label>
            <label className="consent">
              <input
                type="checkbox"
                checked={sourceMirrored}
                onChange={(e) => setSourceMirrored(e.target.checked)}
              />
              {lang === "en"
                ? "Source pixels are mirrored"
                : "Les pixels source sont invers\u00e9s"}
            </label>
          </details>
          <div className="actions">
            <button
              disabled={!token || !backend || readOnly}
              onClick={() => run(() => start("publish"))}
            >
              {t.camera}
            </button>
            <button
              disabled={!token || !backend || readOnly}
              onClick={() => run(() => start("view"))}
            >
              {t.view}
            </button>
            <button onClick={stop}>{t.stop}</button>
            <button disabled={!token} onClick={() => run(refresh)}>
              {lang === "en" ? "Refresh status" : "Actualiser"}
            </button>
          </div>
        </section>
        <section hidden={page !== 3}>
          <h2>{l("Ask WorldOutLoud", "Demander à WorldOutLoud")}</h2>
          <label>
            {t.query}
            <input
              value={query}
              maxLength={500}
              onChange={(e) => setQuery(e.target.value)}
            />
          </label>
          <label>
            {lang === "en" ? "Evidence" : "Preuves"}
            <select value={scope} onChange={(e) => setScope(e.target.value)}>
              <option value="auto">
                {lang === "en"
                  ? "Automatic question intent"
                  : "Intention automatique"}
              </option>
              <option value="current">{t.current}</option>
              <option value="memory">{t.memory}</option>
            </select>
          </label>
          <label className="consent">
            <input type="checkbox" checked={cloudImages} disabled={!token || readOnly || !status?.gemini_vision || !!status.gemini_vision.error}
              onChange={event=>setCloudImages(event.target.checked)}/>
            {l('Allow redacted images for this configured cloud AI; off by default.','Autoriser les images masquees pour cette IA distante configuree ; desactive par defaut.')}
          </label>
          <p role="status">
            Gemini vision: {status?.gemini_vision?.model || config?.gemini_vision?.model || "gemini-3.5-flash-lite"} - {status?.gemini_vision?.status || config?.gemini_vision?.status || "UNVERIFIED"} {status?.gemini_vision?.error || config?.gemini_vision?.error || ""}
            <br />Gemini Live: {status?.gemini_live?.model || config?.gemini_live?.model || "gemini-3.8-live"} - {status?.gemini_live?.status || config?.gemini_live?.status || "UNVERIFIED"} {status?.gemini_live?.error || config?.gemini_live?.error || ""}
          </p>
          <p>{l("Speech: Gemini Live only (EN / FR)","Voix : Gemini Live uniquement (EN / FR)")}</p>
          <label className="consent">
            <input
              type="checkbox"
              checked={speechConsent}
              onChange={(e) => {
                setSpeechConsent(e.target.checked);
                if (!e.target.checked) {
                  speechGeneration.current++;
                  voiceAbort.current?.abort();
                }
              }}
            />
            {l("Allow microphone audio to Gemini Live through the authenticated server; free-tier content may improve Google products.","Autoriser le microphone vers Gemini Live via le serveur authentifi\u00e9 ; les donn\u00e9es gratuites peuvent am\u00e9liorer les produits Google.")}

          </label>
          <p role="status">
            {{
              en: {
                idle: "Ready",
                listening: "Listening",
                thinking: "Finding evidence",
                speaking: "Speaking",
              },
              fr: {
                idle: "Pr\u00eat",
                listening: "\u00c0 l\u2019\u00e9coute",
                thinking: "Recherche de preuves",
                speaking: "R\u00e9ponse vocale",
              },
            }[lang][conversation] || conversation}
          </p>
          <div className="actions">
            <button
              disabled={!token || !backend || readOnly}
              onClick={() => run(listen)}
            >
              {t.listen}
            </button>
            <button
              disabled={!token || !backend || readOnly || !query.trim()}
              onClick={() => run(() => ask())}
            >
              {t.ask}
            </button>
          </div>
          <button
            onClick={() => {
              speechGeneration.current++;
              voiceAbort.current?.abort();
              setConversation("idle");
            }}
          >
            {t.stop}
          </button>
          {asked && <p className="question">{asked}</p>}
          <p className="reply" aria-live="polite">
            {answer ||
              l(
                "Your evidence-based answer will appear here.",
                "Votre réponse fondée sur des observations apparaîtra ici.",
              )}
          </p>
          {answer && ['gemini','gemini-live'].includes(answerProvider) && <p>{l('Model interpretation; compare with the cited visual evidence.','Interprétation du modèle ; comparez aux preuves visuelles citées.')}</p>}
          {answer && <p role="status">{l("Answer provider: ", "Moteur de réponse : ")}{answerProvider || l("not reported", "non indiqué")}{answerProviderError ? ` (${answerProviderError})` : ""}</p>}
          {supporting.length > 0 && (
            <ul
              aria-label={
                lang === "en"
                  ? "Supporting observations"
                  : "Observations sources"
              }
            >
              {supporting.map((item) => (
                <li key={item.id}>
                  <a onClick={() => go(2)} href={"#observation-" + item.id}>
                    {new Date(item.timestamp).toLocaleString(lang)}
                  </a>
                </li>
              ))}
            </ul>
          )}
        </section>
        <section hidden={page !== 2}>
          <h2>{t.search}</h2>
          {backend && <label>{l("Camera session", "Session caméra")}
            <select value={sessionFilter} onFocus={() => run(async () => setSessions(await api("/sessions")))} onChange={e => {setSessionFilter(e.target.value); setItems([]);}}>
              <option value="">{l("All sessions", "Toutes les sessions")}</option>
              {sessions.map(s => <option key={s.id} value={s.id}>{new Date(s.started_at).toLocaleString(lang)}</option>)}
            </select></label>}
          <label>
            {l("Text or meaning", "Texte ou sens")}
            <input
              type="search"
              value={term}
              onChange={(e) => setTerm(e.target.value)}
            />
          </label>
          <label>
            {l("Object label", "Nom d’objet")}
            <input value={object} onChange={(e) => setObject(e.target.value)} />
          </label>
          <div className="actions">
            <label>
              {t.since}
              <input
                type="datetime-local"
                value={since}
                onChange={(e) => setSince(e.target.value)}
              />
            </label>
            <label>
              {t.until}
              <input
                type="datetime-local"
                value={until}
                onChange={(e) => setUntil(e.target.value)}
              />
            </label>
            <button
              disabled={!token || waiting}
              onClick={() =>
                run(async () => {
                  setWaiting(true);
                  try {
                    setItems(
                      await api(
                        "/observations?" +
                          new URLSearchParams({
                            ...(sessionFilter ? {session_id: sessionFilter} : {}),
                            q: term,
                            label: object,
                            ...(since
                              ? { since: new Date(since).toISOString() }
                              : {}),
                            ...(until
                              ? { until: new Date(until).toISOString() }
                              : {}),
                          }),
                      ),
                    );
                  } finally {
                    setWaiting(false);
                  }
                })
              }
            >
              {t.search}
            </button>
          </div>
          <p role="status">
            {waiting
              ? l("Searching…", "Recherche…")
              : l("Loaded observations: ", "Observations chargées : ") +
                items.length}
          </p>
          <div className="grid">
            {(page === 2 ? items : [])
              .filter(
                (x) =>
                  !object ||
                  x.objects?.some((o) =>
                    o.label.toLowerCase().includes(object.toLowerCase()),
                  ),
              )
              .map((item) => (
                <Observation
                  key={item.id}
                  item={item}
                  lang={lang}
                  token={token}
                  readOnly={readOnly}
                  remove={() =>
                    run(async () => {
                      await api("/observations/" + item.id, {
                        method: "DELETE",
                      });
                      await refresh();
                    })
                  }
                  text={t.remove}
                />
              ))}
          </div>
        </section>
        <section hidden={page !== 4}>
          <h2>{t.questions}</h2>
          <label>
            {l("Filter conversations", "Filtrer les conversations")}
            <input
              type="search"
              value={historyTerm}
              onChange={(e) => setHistoryTerm(e.target.value)}
            />
          </label>
          {!history.length && (
            <p>
              {l("No conversations loaded.", "Aucune conversation chargée.")}
            </p>
          )}
          {history
            .filter((x) =>
              (x.question + " " + x.answer)
                .toLowerCase()
                .includes(historyTerm.toLowerCase()),
            )
            .map((item) => (
              <article key={item.id}>
                <time>{new Date(item.timestamp).toLocaleString(lang)}</time>
                <small>{item.language?.toUpperCase()}</small>
                <h3>{item.question}</h3>
                <p>{item.answer}</p>
                {item.evidence?.length > 0 && (
                  <small>
                    {l("Supporting observations", "Observations sources")} ·{" "}
                    {item.evidence.length}
                  </small>
                )}
              </article>
            ))}
        </section>
      </main>
    </div>
  );
}
function Observation({ item, token, remove, text, lang, readOnly }) {
  const detail = useRef(null);
  const [url, setUrl] = useState("");
  const [imageError, setImageError] = useState(false);
  useEffect(() => {
    let active = true,
      objectUrl;
    fetch("/api/observations/" + item.id + "/image", {
      headers: { Authorization: "Bearer " + token },
    })
      .then((r) => {
        if (!r.ok) throw Error();
        return r.blob();
      })
      .then((blob) => {
        objectUrl = URL.createObjectURL(blob);
        if (active) setUrl(objectUrl);
        else URL.revokeObjectURL(objectUrl);
      })
      .catch(() => {
        if (active) setImageError(true);
      });
    return () => {
      active = false;
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [item.id, token]);
  return (
    <article id={"observation-" + item.id}>
      {imageError && (
        <p role="alert">
          {lang === "en"
            ? "Private image unavailable. Refresh your session."
            : "Image priv\u00e9e indisponible. Actualisez votre session."}
        </p>
      )}
      {url && (
        <div className="observation-image">
          <img
            src={url}
            loading="lazy"
            alt={
              item.text ||
              item.objects.map((o) => o.label).join(", ") ||
              "Observation"
            }
          />
          {item.processing?.width && (
            <svg
              aria-hidden="true"
              viewBox={`0 0 ${item.processing.width} ${item.processing.height}`}
            >
              {item.objects
                .filter((o) => o.box?.length === 4)
                .map((o, i) => (
                  <rect
                    key={i}
                    x={o.box[0]}
                    y={o.box[1]}
                    width={o.box[2] - o.box[0]}
                    height={o.box[3] - o.box[1]}
                    fill="none"
                    stroke="#9de9d4"
                    strokeWidth="2"
                  />
                ))}
            </svg>
          )}
        </div>
      )}
      <button onClick={() => detail.current.showModal()}>
        {lang === "en" ? "View details" : "Voir les détails"}
      </button>
      <dialog ref={detail} aria-label="Observation">
        <h2>Observation</h2>
        {url && <img src={url} alt={item.text || "Observation"} />}
        <p>{item.text}</p>
        <p>{item.objects.map((o) => `${o.label} (${detectionSource(o.source,lang)})`).join(" · ")}</p>
        <time>{new Date(item.timestamp).toLocaleString(lang)}</time>
        <form method="dialog">
          <button autoFocus>{lang === "en" ? "Close" : "Fermer"}</button>
        </form>
      </dialog>
      <time>{new Date(item.timestamp).toLocaleString(lang)}</time>
      <p>{item.text}</p>
      <p>
        {item.objects
          .map((o) => `${o.label} (${Math.round(o.confidence * 100)}%; ${detectionSource(o.source,lang)})`)
          .join(", ")}
      </p>
      <button
        disabled={readOnly}
        onClick={() => {
          if (
            window.confirm(
              lang === "en"
                ? "Delete this private observation?"
                : "Supprimer cette observation privée ?",
            )
          )
            remove();
        }}
      >
        {text}
      </button>
    </article>
  );
}
createRoot(document.getElementById("root")).render(<App />);
