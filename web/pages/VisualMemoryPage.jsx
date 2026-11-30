import React, { useEffect, useRef } from "react";
import { Observation } from "../components/memory/Observation";
export function VisualMemoryPage({ active, observation, l, lang, t, backend, sessionFilter, setSessionFilter, run, setSessions, api, sessions, setItems, term, setTerm, object, setObject, since, setSince, until, setUntil, token, waiting, setWaiting, items, readOnly, refresh }) {
  const focused = useRef(null);
  useEffect(() => {
    if (!active || !observation) {
      focused.current = null;
      return;
    }
    if (focused.current === observation) return;
    const target = document.getElementById(observation);
    if (target) {
      target.focus();
      focused.current = observation;
    }
  }, [active, observation, items]);

  return (
    <section hidden={!active}>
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
        {(active ? items : [])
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
  );
}
