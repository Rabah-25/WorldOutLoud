import React from "react";

export function SettingsPage({ preferences, token, connection, assistant, go }) {
  const { l, large, setLarge, contrast, setContrast } = preferences;
  const { backend, readOnly } = connection;
  const { alertsEnabled, setAnnouncements, alertText } = assistant;

  return (
    <section>
      <label className="consent">
        <input type="checkbox" checked={alertsEnabled} disabled={!token || !backend || readOnly}
          onChange={event=>setAnnouncements(event.target.checked)}/>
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
            onChange={(e) => set(e.target.checked)}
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
  );
}
