import React from "react";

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
