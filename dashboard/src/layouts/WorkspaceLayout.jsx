import React from "react";
import { WorkspaceSidebar } from "../components/navigation/WorkspaceSidebar";
export function WorkspaceLayout({ preferences, page, go, error, status, children }) {
  const { l, lang, setLang, names, intros, large, contrast } = preferences;
  function skipToWorkspace(event) {
    event.preventDefault();
    document.getElementById("workspace")?.focus();
  }

  return (
    <div
      className={
        "shell" + (large ? " large" : "") + (contrast ? " contrast" : "")
      }
    >
      <a className="skip" href="#workspace" onClick={skipToWorkspace}>
        {l("Skip to workspace", "Aller au contenu")}
      </a>
      <WorkspaceSidebar {...{ l, names, page, go }} />
      <main id="workspace" tabIndex="-1">
        <header>
          <span className="crumb">Studio / {names[page]}</span>
          <label className="language">
            <span className="sr">Language / Langue</span>
            <select value={lang} onChange={(e) => setLang(e.target.value)}>
              <option value="en">English</option>
              <option value="fr">Français</option>
            </select>
          </label>
        </header>
        <div className="kicker">
          {l("FIELD CONSOLE", "CONSOLE DE TERRAIN")} <b>/ 0{page + 1}</b>
        </div>
        <h1 tabIndex="-1">{names[page]}</h1>
        {page !== 0 && <p className="intro">{intros[page]}</p>}
        {error && (
          <p className="notice" role="alert">
            {error}
          </p>
        )}
        {status?.metrics?.memory_error === 'SUPABASE_QUOTA' && (
          <p className="notice storage-warning" role="status">
            <strong>{l('New memory saves are paused.','Les nouveaux enregistrements sont suspendus.')}</strong>{' '}
            {l('Supabase rejected a storage reservation. Existing memories remain available; live video and voice can continue. No records have been deleted.', 'Supabase a refusé une réservation de stockage. Les souvenirs existants restent disponibles ; la vidéo et la voix peuvent continuer. Aucun enregistrement n’a été supprimé.')}
          </p>
        )}
        {children}
      </main>
    </div>
  );
}
