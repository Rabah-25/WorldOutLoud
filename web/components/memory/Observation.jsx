import React, { useEffect, useRef, useState } from "react";
import { detectionSource } from "../../detection-source";

export function Observation({ item, token, remove, text, lang, readOnly }) {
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
    <article id={"observation-" + item.id} tabIndex="-1">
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
