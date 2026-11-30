import React from "react";
import { Icon } from "../common/WorkspaceGraphics";
export function WorkspaceSidebar({ l, names, page, go }) {
  return (
    <aside>
      <div className="brand">
        <Icon id="brand" />
        WorldOutLoud
      </div>
      <small>{l("WORKSPACE", "ESPACE DE TRAVAIL")}</small>
      <nav aria-label={l("Workspace", "Espace de travail")}>
        {names.map((n, i) => (
          <button
            key={i}
            aria-current={page === i ? "page" : undefined}
            onClick={() => go(i)}
          >
            <Icon id={i} />
            {n}
          </button>
        ))}
      </nav>
      <div className="railfoot">
        WorldOutLoud <span> / </span> Studio
      </div>
    </aside>
  );
}
