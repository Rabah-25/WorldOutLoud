import React from "react";

export function HistoryPage({ active, preferences, data }) {
  const { l, lang, t } = preferences;
  const { historyTerm, setHistoryTerm, history } = data;

  return (
    <section hidden={!active}>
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
  );
}
