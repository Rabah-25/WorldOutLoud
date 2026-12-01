import React from "react";
import { Icon } from "./Icon";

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
