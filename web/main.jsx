import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { connect } from "./rtc";
import { AuthSession } from "./auth";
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
    [status, setStatus] = useState(null),
    [error, setError] = useState(""),
    [consent, setConsent] = useState(false),
    [query, setQuery] = useState(""),
    [scope, setScope] = useState("current"),
    [items, setItems] = useState([]),
    [history, setHistory] = useState([]),
    [answer, setAnswer] = useState(""),
    [since, setSince] = useState(""),
    [until, setUntil] = useState(""),
    [facing, setFacing] = useState("environment"),
    [rotation, setRotation] = useState(0),
    [sourceMirrored, setSourceMirrored] = useState(false),
    [previewMirrored, setPreviewMirrored] = useState(false),
    [connection, setConnection] = useState("idle"),
    [conversation, setConversation] = useState("idle"),
    [speechConsent, setSpeechConsent] = useState(false);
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
        setQuery("");
      }
    });
  useEffect(() => {
    let active = true;
    fetch("/api/config")
      .then((response) => response.json())
      .then((config) => {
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
      throw new Error(typeof failure.detail==="string" ? failure.detail : "Request failed / \u00c9chec de la requ\u00eate");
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
    captureGeneration.current++;
    setConnection("idle");
    setConversation("idle");
    peer.current?.close();
    peer.current = null;
    media.current?.getTracks().forEach((t) => t.stop());
    media.current = null;
    if (video.current) video.current.srcObject = null;
    recognition.current?.stop();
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
          setError(lang==="en" ? "Connection ended. Start again to reconnect." : "Connexion termin\u00e9e. Red\u00e9marrez pour reconnecter.");
        }
      };
      setConnection(pc.connectionState);
    } catch (e) {
      if(epoch===captureGeneration.current)stop();
      throw e;
    }
  }
  async function ask(question = query) {
    setConversation("thinking");
    const result = await api("/ask", {
      method: "POST",
      body: JSON.stringify({ question, language: lang, scope }),
    });
    setAnswer(result.answer);
    window.speechSynthesis?.cancel();
    if (!window.speechSynthesis) { setConversation("idle"); return; }
    const voice = new SpeechSynthesisUtterance(result.answer);
    setConversation("speaking");
    voice.onend=()=>setConversation("idle");
    voice.onerror=()=>setConversation("idle");
    voice.lang = lang === "fr" ? "fr-FR" : "en-US";
    speechSynthesis.speak(voice);
    setHistory(await api("/questions"));
  }
  function listen() {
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
      const question=e.results[0][0].transcript;
      setQuery(question);
      run(()=>ask(question));
    };
    recognition.current.onerror = (e) => {setError(e.error);setConversation("idle");};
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
          {status?.cleanup_error && <p role="alert">{status.cleanup_error}</p>}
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
          <button disabled={!token} onClick={() => run(() => start("publish"))}>
            {t.camera}
          </button>
          <button disabled={!token} onClick={() => run(() => start("view"))}>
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
            <option value="current">{t.current}</option>
            <option value="memory">{t.memory}</option>
          </select>
        </label>
        <label className="consent"><input type="checkbox" checked={speechConsent} onChange={e=>{setSpeechConsent(e.target.checked);if(!e.target.checked)recognition.current?.abort();}}/>{lang==="en" ? "Allow browser speech recognition; it may send audio to the browser vendor." : "Autoriser la reconnaissance vocale du navigateur ; l\u2019audio peut \u00eatre envoy\u00e9 \u00e0 son fournisseur."}</label>
        <p role="status">{conversation}</p>
        <div className="actions">
          <button disabled={!token} onClick={() => run(listen)}>
            {t.listen}
          </button>
          <button disabled={!token || !query.trim()} onClick={() => run(()=>ask())}>
            {t.ask}
          </button>
        </div>
        <p aria-live="polite">{answer}</p>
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
              token={token}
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
function Observation({ item, token, remove, text }) {
  const [url, setUrl] = useState("");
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
      .catch(() => {});
    return () => {
      active = false;
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [item.id, token]);
  return (
    <article>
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
      <button onClick={remove}>{text}</button>
    </article>
  );
}
createRoot(document.getElementById("root")).render(<App />);
