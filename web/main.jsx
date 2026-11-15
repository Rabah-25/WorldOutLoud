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
    [until, setUntil] = useState("");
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
    if (!response.ok) throw new Error((await response.text()).slice(0, 250));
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
    }
  }
  async function refresh() {
    setStatus(await api("/status"));
    setItems(await api("/observations"));
    setHistory(await api("/questions"));
  }
  function stop() {
    peer.current?.close();
    peer.current = null;
    media.current?.getTracks().forEach((t) => t.stop());
    media.current = null;
    if (video.current) video.current.srcObject = null;
    recognition.current?.stop();
    speechSynthesis.cancel();
  }
  async function start(role) {
    await auth.current.accessToken();
    if (!consent)
      throw new Error(
        lang === "en" ? "Confirm consent first." : "Confirmez le consentement.",
      );
    stop();
    try {
      if (role === "publish") {
        media.current = await navigator.mediaDevices.getUserMedia({
          video: {
            facingMode: "environment",
            width: { ideal: 960 },
            height: { ideal: 540 },
          },
          audio: false,
        });
        video.current.srcObject = media.current;
      }
      peer.current = await connect(api, role, media.current, (stream) => {
        video.current.srcObject = stream;
      });
    } catch (e) {
      stop();
      throw e;
    }
  }
  async function ask() {
    const result = await api("/ask", {
      method: "POST",
      body: JSON.stringify({ question: query, language: lang, scope }),
    });
    setAnswer(result.answer);
    speechSynthesis.cancel();
    const voice = new SpeechSynthesisUtterance(result.answer);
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
    recognition.current = new Speech();
    recognition.current.lang = lang === "fr" ? "fr-FR" : "en-US";
    recognition.current.onresult = (e) => setQuery(e.results[0][0].transcript);
    recognition.current.onerror = (e) => setError(e.error);
    recognition.current.start();
  }
  useEffect(() => {
    document.documentElement.lang = lang;
  }, [lang]);
  useEffect(() => () => stop(), []);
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
        <p role="status">{status ? JSON.stringify(status) : t.offline}</p>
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
            onChange={(e) => setConsent(e.target.checked)}
          />
          {t.consent}
        </label>
        <video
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
        <div className="actions">
          <button disabled={!token} onClick={() => run(listen)}>
            {t.listen}
          </button>
          <button disabled={!token || !query.trim()} onClick={() => run(ask)}>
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
        <img
          src={url}
          alt={
            item.text ||
            item.objects.map((o) => o.label).join(", ") ||
            "Observation"
          }
        />
      )}
      <time>{new Date(item.timestamp).toLocaleString()}</time>
      <p>{item.text}</p>
      <p>{item.objects.map((o) => o.label).join(", ")}</p>
      <button onClick={remove}>{text}</button>
    </article>
  );
}
createRoot(document.getElementById("root")).render(<App />);
