import React from "react";
import { Link } from "react-router";
import { observationPath } from "../app/router.js";
export function AssistantPage({ active, preferences, connection, assistant, token, status, run }) {
  const { l, lang, t } = preferences;
  const { backend, readOnly, config } = connection;
  const { query, setQuery, scope, setScope, cloudImages, changeCloudImages,
    speechConsent, changeSpeechConsent, conversation, listen, ask, stopVoice,
    asked, answer, answerProvider, answerProviderError, supporting } = assistant;

  return (
    <section hidden={!active}>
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
          onChange={(event) => changeCloudImages(event.target.checked)} />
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
          onChange={(e) => changeSpeechConsent(e.target.checked)}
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
        onClick={stopVoice}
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
              <Link to={observationPath(item.id)}>
                {new Date(item.timestamp).toLocaleString(lang)}
              </Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
