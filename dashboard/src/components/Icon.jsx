import React from "react";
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
