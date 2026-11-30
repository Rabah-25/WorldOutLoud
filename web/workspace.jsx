import React from "react";
export const pages = {
  en: [
    "Overview",
    "Live vision",
    "Visual memory",
    "AI assistant",
    "History",
    "Settings",
  ],
  fr: [
    "Vue d’ensemble",
    "Vision en direct",
    "Mémoire visuelle",
    "Assistant IA",
    "Historique",
    "Réglages",
  ],
};
const paths = [
  "M3 3h7v8H3z M14 3h7v5h-7z M14 12h7v9h-7z M3 15h7v6H3z",
  "M3 8V4h4m10 0h4v4m0 8v4h-4M7 20H3v-4 M7 12q5-7 10 0-5 7-10 0z",
  "M3 8l9-5 9 5-9 5z M3 12l9 5 9-5 M3 16l9 5 9-5",
  "M3 10v4m4-8v12m5-16v20m5-16v12m4-8v4",
  "M3 11a9 9 0 1 1 2 7 M3 4v7h7 M12 7v6l4 2",
  "M3 7h10m4 0h4M3 17h4m4 0h10 M13 4v6 M7 14v6",
];
export function Icon({ id }) {
  return (
    <svg className="ico" viewBox="0 0 24 24" aria-hidden="true">
      <path d={id === "brand" ? paths[3] : paths[id]} />
    </svg>
  );
}
export function Metric({ id, name, value, detail, tone = 'neutral' }) {
  return (
    <div className="metric" data-tone={tone}>
      <Icon id={id} />
      <span>{name}</span>
      <strong>{value}</strong>
      {detail && <small>{detail}</small>}
    </div>
  );
}
export function Signal() {
  return (
    <svg className="signal" viewBox="0 0 420 240" aria-hidden="true">
      <defs>
        <linearGradient id="wave">
          <stop stopColor="#417e85" />
          <stop offset=".45" stopColor="#80f3d8" />
          <stop offset=".75" stopColor="#92c7ef" />
          <stop offset="1" stopColor="#566f90" />
        </linearGradient>
      </defs>
      <g fill="none" stroke="url(#wave)" strokeWidth="1.3">
        {Array.from({ length: 35 }, (_, i) => (
          <path
            key={i}
            d={
              "M -10 " +
              (116 + i * 0.2) +
              " C 82 " +
              (104 + i * 2) +
              " 105 " +
              (-100 + i * 10) +
              " 200 " +
              (84 + i * 2) +
              " S 303 " +
              (241 - i * 10) +
              " 430 " +
              (95 + i * 0.55)
            }
          />
        ))}
      </g>
      <g fill="#849aaf" fontSize="8" fontFamily="monospace">
        <text x="20" y="222">
          FIG. 01
        </text>
        <text x="313" y="222">
          WOL / STUDIO
        </text>
      </g>
    </svg>
  );
}
