import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { connect } from "./rtc";
import { AuthSession, requestError } from "./auth";
import { localSpeechTurn } from "./local-speech";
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
  const [lang, setLang] = useState("en"),
    [token, setToken] = useState(""),
    [email, setEmail] = useState(""),
    [password, setPassword] = useState(""),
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
    [supporting, setSupporting] = useState([]),
    [since, setSince] = useState(""),
    [until, setUntil] = useState(""),
    [facing, setFacing] = useState("environment"),
    [rotation, setRotation] = useState(0),
    [sourceMirrored, setSourceMirrored] = useState(false),
    [previewMirrored, setPreviewMirrored] = useState(false),
    [connection, setConnection] = useState("idle"),
    [conversation, setConversation] = useState("idle"),
    [speechConsent, setSpeechConsent] = useState(false),
    [speechEngine,setSpeechEngine]=useState("browser");
  const localSpeechAbort=useRef();
  const speechGeneration=useRef(0);
  const captureGeneration=useRef(0);
  const video = useRef(),
    peer = useRef(),
    media = useRef(),
    recognition = useRef();
  const t = strings[lang];
  const auth = useRef(null);
  if (!auth.current)
    auth.current = new AuthSession(window.fetch.bind(window), (session) => {
      setToken(session?.access_token || "");
      if (!session) {
        stop();
        setItems([]);
        setHistory([]);
        setStatus(null);
        setAnswer("");
        setSupporting([]);
        setQuery("");
      }
    });
  useEffect(() => {
    let active = true;
    fetch("/api/config")
      .then((response) => response.json())
      .then((config) => {
        if(active)setEnvironment(config.deployment_environment || "unverified");
        if(active)setReadOnly(config.read_only === true);
        if(active && config.local_speech_enabled)setSpeechEngine("local");
        if (active && !config.supabase_configured)
          setError("Supabase is not configured / Supabase non configuré.");
      })
      .catch(() => {
        if (active) setError("Backend unavailable / Serveur indisponible.");
      });
    return () => {
      active = false;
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
      const failure=await response.json().catch(()=>({}));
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
      if(e.name==="AbortError")return;
      setError(e.message);
      setConversation("idle");
    }
  }
  async function refresh() {
    setStatus(await api("/status"));
    setItems(await api("/observations"));
    setHistory(await api("/questions"));
  }
  function stop() {
    speechGeneration.current++;
    captureGeneration.current++;
    setConnection("idle");
    setConversation("idle");
    peer.current?.close();
    peer.current = null;
    media.current?.getTracks().forEach((t) => t.stop());
    media.current = null;
    if (video.current) video.current.srcObject = null;
    recognition.current?.abort();
    localSpeechAbort.current?.abort();
    window.speechSynthesis?.cancel();
  }
  async function start(role) {
    await auth.current.accessToken();
    if (!consent)
      throw new Error(
        lang === "en" ? "Confirm consent first." : "Confirmez le consentement.",
      );
    stop();
    setConnection("connecting");
    const epoch=captureGeneration.current;
    let captured;
    try {
      if (role === "publish") {
        captured = await navigator.mediaDevices.getUserMedia({
          video: {
            facingMode: { ideal: facing },
            width: { ideal: 960 },
            height: { ideal: 540 },
          },
          audio: false,
        });
        if(epoch!==captureGeneration.current){captured.getTracks().forEach(t=>t.stop());return;}
        media.current=captured;
        video.current.srcObject = captured;
      }
      const generation=auth.current.generation;
      const connectedPeer = await connect(api, role, captured, (stream) => {
        if(epoch===captureGeneration.current)video.current.srcObject = stream;
      }, {platform: /Android/i.test(navigator.userAgent) ? "android" : "web", rotation, mirrored: sourceMirrored});
      if(generation!==auth.current.generation || epoch!==captureGeneration.current){ connectedPeer.close();captured?.getTracks().forEach(t=>t.stop()); return; }
      peer.current=connectedPeer;
      const pc=connectedPeer;
      pc.onconnectionstatechange=()=>{
        if(peer.current!==pc)return;
        setConnection(pc.connectionState);
        if(["failed","closed"].includes(pc.connectionState)){
          media.current?.getTracks().forEach(track=>track.stop());
          setError(pc.connectionState==="failed"
            ? (lang==="en" ? "ICE/media connection failed after HTTPS signaling. A relay may be required." : "Connexion ICE/media echouee apres HTTPS. Un relais peut etre necessaire.")
            : (lang==="en" ? "Stream disconnected. Start again to reconnect." : "Flux deconnecte. Redemarrez pour reconnecter."));
        }
      };
      setConnection(pc.connectionState);
    } catch (e) {
      if(epoch===captureGeneration.current)stop();
      throw e;
    }
  }
  async function ask(question = query) {
    const epoch=++speechGeneration.current;
    localSpeechAbort.current?.abort();recognition.current?.abort();
    setConversation("thinking");
    const result = await api("/ask", {
      method: "POST",
      body: JSON.stringify({ question, language: lang, scope }),
    });
    if(epoch!==speechGeneration.current)return;
    setAnswer(result.answer);
    setSupporting(result.supporting_observations || []);
    window.speechSynthesis?.cancel();
    if (!window.speechSynthesis) { setConversation("idle"); return; }
    const voice = new SpeechSynthesisUtterance(result.answer);
    setConversation("speaking");
    voice.onend=()=>{if(epoch===speechGeneration.current)setConversation("idle");};
    voice.onerror=()=>{if(epoch===speechGeneration.current)setConversation("idle");};
    voice.lang = lang === "fr" ? "fr-FR" : "en-US";
    speechSynthesis.speak(voice);
    setHistory(await api("/questions"));
  }
  async function listen() {
    const epoch=++speechGeneration.current;
    if(!speechConsent)throw Error("Microphone consent required / Consentement du microphone requis");
    localSpeechAbort.current?.abort();
    recognition.current?.abort();window.speechSynthesis?.cancel();
    if(speechEngine==="local"){
      const controller=new AbortController();localSpeechAbort.current=controller;
      await localSpeechTurn(api,lang,controller.signal,setConversation,result=>{
        setQuery(result.question);setAnswer(result.answer);setSupporting(result.supporting_observations || []);
        run(async()=>setHistory(await api("/questions")));
      });
      return;
    }
    const Speech = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!Speech)
      throw new Error(
        lang === "en"
          ? "Speech recognition unavailable; type your question."
          : "Reconnaissance vocale indisponible ; saisissez votre question.",
      );
    if(!speechConsent)throw new Error(lang==="en" ? "Consent to browser speech processing first." : "Autorisez le traitement vocal du navigateur.");
    recognition.current?.abort();
    window.speechSynthesis?.cancel();
    recognition.current = new Speech();
    setConversation("listening");
    recognition.current.lang = lang === "fr" ? "fr-FR" : "en-US";
    recognition.current.onresult = (e) => {
      if(epoch!==speechGeneration.current)return;
      const question=e.results[0][0].transcript;
      setQuery(question);
      run(()=>ask(question));
    };
    recognition.current.onerror = (e) => {if(epoch===speechGeneration.current){setError(e.error);setConversation("idle");}};
    recognition.current.onend = () => {if(epoch===speechGeneration.current)setConversation(current=>current==="listening" ? "idle" : current);};
    recognition.current.start();
  }
  useEffect(() => {
    document.documentElement.lang = lang;
  }, [lang]);
  useEffect(() => () => stop(), []);
  useEffect(()=>{
    if(!token || connection!=="connected")return;
    const timer=setInterval(()=>api("/status").then(setStatus).catch(e=>setError(e.message)),5000);
    return ()=>clearInterval(timer);
  },[token,connection]);
  return (
    <main>
      <header>
        <div>
          <p className="eyebrow">WORLDOUTLOUD</p>
          <h1>{t.slogan}</h1>
        </div>
        <label>
          Language / Langue{" "}
          <select value={lang} onChange={(e) => setLang(e.target.value)}>
            <option value="en">English</option>
            <option value="fr">Français</option>
          </select>
        </label>
      </header>
      <p className="notice" role="status">
        {environment === "disposable"
          ? (lang === "en" ? "Disposable test environment — use a disposable test account. Your production account is separate." : "Environnement de test jetable — utilisez un compte de test. Votre compte de production est distinct.")
          : environment === "production"
            ? (lang === "en" ? "Production environment — use your production WorldOutLoud account." : "Environnement de production — utilisez votre compte WorldOutLoud de production.")
            : (lang === "en" ? "Account environment unverified — confirm the Supabase project before signing in." : "Environnement du compte non verifie — verifiez le projet Supabase avant la connexion.")}
      </p>
      {readOnly && <p role="status">{lang === "en" ? "Read-only preview: sign-in and search are available; uploads and changes are disabled." : "Apercu en lecture seule : connexion et recherche disponibles ; envois et modifications desactives."}</p>}
      <p className="notice">{t.warning}</p>
      <p>{lang==="en" ? "Only selected images are stored privately in Supabase. Default retention: 24 hours. Deletion hides an image immediately; physical cleanup is asynchronous." : "Seules les images s\u00e9lectionn\u00e9es sont stock\u00e9es en priv\u00e9 dans Supabase. Conservation : 24 heures. La suppression masque imm\u00e9diatement l\u2019image ; le nettoyage physique est asynchrone."}</p>
      <section className="connection">
        {!token ? (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              run(async () => {
                try {
                  await auth.current.signIn(email, password);
                  await refresh();
                } finally {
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
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
            </label>
            <button type="submit">{t.signIn}</button>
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
          <p>{token ? (lang==="en" ? "Signed in" : "Connect\u00e9") : t.offline} / {connection}</p>
          {status && <p>{lang==="en" ? "Received / Saved" : "Re\u00e7ues / Enregistr\u00e9es"}: {status.metrics.received} / {status.metrics.saved} / OCR: {status.ocr ? "ON" : "OFF"} / YOLO: {status.detector ? "ON" : "OFF"}</p>}
          {status?.metrics.memory_error && <p role="alert">{status.metrics.memory_error}</p>}
          {status?.cleanup_error && <p>{status.cleanup_error==="SUPABASE_CLEANUP_DISABLED" ? (lang==="en" ? "Read-only diagnostics: scheduled cleanup is disabled." : "Diagnostic en lecture seule : nettoyage automatique d\u00e9sactiv\u00e9.") : status.cleanup_error}</p>}
          {status && <details><summary>{lang==="en" ? "Developer diagnostics" : "Diagnostic technique"}</summary><pre>{JSON.stringify(status.metrics,null,2)}</pre></details>}
        </div>
      </section>
      <p role="alert">{error}</p>
      <section>
        <h2>
          {lang === "en" ? "Live surroundings" : "Environnement en direct"}
        </h2>
        <label className="consent">
          <input
            type="checkbox"
            checked={consent}
            onChange={(e) => {setConsent(e.target.checked);if(!e.target.checked)stop();}}
          />
          {t.consent}
        </label>
        <label>{lang==="en" ? "Camera" : "Cam\u00e9ra"}
          <select value={facing} onChange={e=>{stop();setFacing(e.target.value);setPreviewMirrored(e.target.value==="user");}}>
            <option value="environment">{lang==="en" ? "Rear / environment" : "Arri\u00e8re / environnement"}</option>
            <option value="user">{lang==="en" ? "Front / webcam" : "Avant / webcam"}</option>
          </select>
        </label>
        <label className="consent"><input type="checkbox" checked={previewMirrored} onChange={e=>setPreviewMirrored(e.target.checked)}/>{lang==="en" ? "Mirror preview only" : "Miroir de l\u2019aper\u00e7u uniquement"}</label>
        <details><summary>{lang==="en" ? "Source orientation correction" : "Correction de l\u2019orientation source"}</summary>
          <p>{lang==="en" ? "Usually leave at 0 degrees and unmirrored. Stop and restart after changing. Preview mirroring never changes analysis pixels." : "Normalement 0 degrees et sans miroir. Arr\u00eatez puis red\u00e9marrez apr\u00e8s modification. Le miroir de l\u2019aper\u00e7u ne modifie pas l\u2019analyse."}</p>
          <label>Rotation<select value={rotation} onChange={e=>setRotation(Number(e.target.value))}>{[0,90,180,270].map(v=><option key={v} value={v}>{v} degrees</option>)}</select></label>
          <label className="consent"><input type="checkbox" checked={sourceMirrored} onChange={e=>setSourceMirrored(e.target.checked)}/>{lang==="en" ? "Source pixels are mirrored" : "Les pixels source sont invers\u00e9s"}</label>
        </details>
        <video
          className={previewMirrored ? "mirrored-preview" : ""}
          ref={video}
          autoPlay
          playsInline
          muted
          aria-label={lang === "en" ? "Live camera" : "Caméra en direct"}
        />
        <div className="actions">
          <button disabled={!token || readOnly} onClick={() => run(() => start("publish"))}>
            {t.camera}
          </button>
          <button disabled={!token || readOnly} onClick={() => run(() => start("view"))}>
            {t.view}
          </button>
          <button onClick={stop}>{t.stop}</button>
          <button onClick={() => run(refresh)}>
            {lang === "en" ? "Refresh status" : "Actualiser"}
          </button>
        </div>
      </section>
      <section>
        <h2>{t.ask}</h2>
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
            <option value="auto">{lang==="en" ? "Automatic question intent" : "Intention automatique"}</option>
            <option value="current">{t.current}</option>
            <option value="memory">{t.memory}</option>
          </select>
        </label>
        <label>{lang==="en" ? "Speech processing" : "Traitement vocal"}<select value={speechEngine} onChange={e=>{speechGeneration.current++;localSpeechAbort.current?.abort();recognition.current?.abort();setSpeechConsent(false);setSpeechEngine(e.target.value);}}>
          <option value="browser">{lang==="en" ? "Browser recognition (may use vendor service)" : "Reconnaissance navigateur (service externe possible)"}</option>
          <option value="local">{lang==="en" ? "Local Vosk and Piper on the server" : "Vosk et Piper locaux sur le serveur"}</option>
        </select></label>
        <label className="consent"><input type="checkbox" checked={speechConsent} onChange={e=>{setSpeechConsent(e.target.checked);if(!e.target.checked){speechGeneration.current++;recognition.current?.abort();localSpeechAbort.current?.abort();}}}/>{speechEngine==="local" ? (lang==="en" ? "Allow up to six seconds of microphone audio for local server processing." : "Autoriser six secondes d\u2019audio pour le traitement local du serveur.") : (lang==="en" ? "Allow browser speech recognition; it may send audio to the browser vendor." : "Autoriser la reconnaissance vocale du navigateur ; l\u2019audio peut \u00eatre envoy\u00e9 \u00e0 son fournisseur.")}</label>
        <p role="status">{({en:{idle:"Ready",listening:"Listening",thinking:"Finding evidence",speaking:"Speaking"},fr:{idle:"Pr\u00eat",listening:"\u00c0 l\u2019\u00e9coute",thinking:"Recherche de preuves",speaking:"R\u00e9ponse vocale"}})[lang][conversation] || conversation}</p>
        <div className="actions">
          <button disabled={!token || readOnly} onClick={() => run(listen)}>
            {t.listen}
          </button>
          <button disabled={!token || readOnly || !query.trim()} onClick={() => run(()=>ask())}>
            {t.ask}
          </button>
        </div>
        <p aria-live="polite">{answer}</p>
        {supporting.length>0 && <ul aria-label={lang==="en" ? "Supporting observations" : "Observations sources"}>{supporting.map(item=><li key={item.id}><a href={"#observation-"+item.id}>{new Date(item.timestamp).toLocaleString(lang)}</a></li>)}</ul>}
      </section>
      <section>
        <h2>{t.timeline}</h2>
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
            onClick={() =>
              run(async () =>
                setItems(
                  await api(
                    "/observations?" +
                      new URLSearchParams({
                        q: query,
                        ...(since
                          ? { since: new Date(since).toISOString() }
                          : {}),
                        ...(until
                          ? { until: new Date(until).toISOString() }
                          : {}),
                      }),
                  ),
                ),
              )
            }
          >
            {t.search}
          </button>
        </div>
        <div className="grid">
          {items.map((item) => (
            <Observation
              key={item.id}
              item={item}
              lang={lang}
              token={token}
              readOnly={readOnly}
              remove={() =>
                run(async () => {
                  await api("/observations/" + item.id, { method: "DELETE" });
                  await refresh();
                })
              }
              text={t.remove}
            />
          ))}
        </div>
      </section>
      <section>
        <h2>{t.questions}</h2>
        {history.map((item) => (
          <article key={item.id}>
            <time>{new Date(item.timestamp).toLocaleString(lang)}</time>
            <h3>{item.question}</h3>
            <p>{item.answer}</p>
          </article>
        ))}
      </section>
    </main>
  );
}
function Observation({ item, token, remove, text, lang, readOnly }) {
  const [url, setUrl] = useState("");
  const [imageError,setImageError]=useState(false);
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
      .catch(() => {if(active)setImageError(true);});
    return () => {
      active = false;
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [item.id, token]);
  return (
    <article id={"observation-"+item.id}>
      {imageError && <p role="alert">{lang==="en" ? "Private image unavailable. Refresh your session." : "Image priv\u00e9e indisponible. Actualisez votre session."}</p>}
      {url && (
        <div className="observation-image"><img
          src={url}
          alt={
            item.text ||
            item.objects.map((o) => o.label).join(", ") ||
            "Observation"
          }
        />
        {item.processing?.width && <svg aria-hidden="true" viewBox={`0 0 ${item.processing.width} ${item.processing.height}`}>
          {item.objects.filter(o=>o.box?.length===4).map((o,i)=><rect key={i} x={o.box[0]} y={o.box[1]} width={o.box[2]-o.box[0]} height={o.box[3]-o.box[1]} fill="none" stroke="#9de9d4" strokeWidth="2"/>)}</svg>}
        </div>
      )}
      <time>{new Date(item.timestamp).toLocaleString()}</time>
      <p>{item.text}</p>
      <p>{item.objects.map((o) => `${o.label} (${Math.round(o.confidence*100)}%)`).join(", ")}</p>
      <button disabled={readOnly} onClick={remove}>{text}</button>
    </article>
  );
}
createRoot(document.getElementById("root")).render(<App />);
